import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ragstudy.clients import CallError, CodexJudge, DeepSeek, codex_command, inspect_events
from ragstudy.common import ROOT, canonical, digest, prompt, read_json, save_json
from ragstudy.data import add_evaluation_reference, generation_docs, import_benchmark, validate_topics
from ragstudy.evaluation_context import evaluation_context
from ragstudy.metrics import detection_metrics, paired_difference, partial_evaluation, response_metrics, summarize, trajectory_metrics
from ragstudy.pipeline import benchmark, build_messages, evaluate, generate, initialize_run
from ragstudy.validation import check_claims, check_decomposition, check_dialogue, check_citations
from ragstudy import schemas
from ragstudy.schemas import SMOKE


class FakeGenerator:
    def __init__(self):
        self.calls = []

    def complete(self, messages, log_dir):
        self.calls.append(copy.deepcopy(messages))
        return {"text": "fixture response " + str(len(self.calls)), "finish_reason": "stop",
                "requested_model": "fixture", "returned_model": "fixture", "usage": {}}


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.topic = read_json(ROOT / "data/topics.smoke.json")[0]
        self.config = read_json(ROOT / "config.json")

    def test_paired_difference_uses_only_matching_turns(self):
        rows = [
            {"topic_id": "a", "condition": "relevant_rag", "turn": 1, "support_rate": 1.0},
            {"topic_id": "a", "condition": "no_retrieval", "turn": 1, "support_rate": 0.0},
            {"topic_id": "a", "condition": "relevant_rag", "turn": 2, "support_rate": 0.0},
            {"topic_id": "b", "condition": "relevant_rag", "turn": 1, "support_rate": 0.5},
            {"topic_id": "b", "condition": "no_retrieval", "turn": 1, "support_rate": 0.0},
            {"topic_id": "b", "condition": "no_retrieval", "turn": 2, "support_rate": 1.0},
        ]
        result = paired_difference(rows, "relevant_rag", "no_retrieval", "support_rate")
        self.assertEqual(result["paired_topics"], 2)
        self.assertEqual(result["paired_turns"], 2)
        self.assertEqual(result["mean_difference"], 0.75)
        self.assertEqual(result["paired_turns_by_topic"], [
            {"topic_id": "a", "turns": [1]}, {"topic_id": "b", "turns": [1]},
        ])

    def test_summary_reports_counts_alongside_rates_and_empty_groups(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            save_json(root / "manifest.json", {"fingerprint": "test", "purpose": "smoke",
                      "topics": [self.topic], "conditions": ["no_retrieval"]})
            save_json(root / "evaluations/v1/manifest.json", {"generation_fingerprint": "test"})
            record = {"transcript": []}
            save_json(root / "dialogues" / self.topic["id"] / "no_retrieval.json", record)
            save_json(root / "evaluations/v1" / self.topic["id"] / "no_retrieval/complete.json",
                      {"dialogue_sha256": digest(record), "dialogue": None})
            rows = [{"topic_id": self.topic["id"], "condition": "no_retrieval", "turn": 1,
                     "claims": 4, "supported": 3, "contradicted": 0, "unverified": 1, "words": 50,
                     "support_rate": .75, "contradiction_rate": 0, "unverified_rate": .25,
                     "non_support_rate": .25, "citation_completeness": None, "citation_precision": None}]
            with patch("ragstudy.metrics.response_metrics", return_value=rows):
                report = summarize(root)
            self.assertEqual(report["groups"][0]["mean_supported"], 3)
            self.assertEqual(report["groups"][0]["mean_claims"], 4)
            self.assertEqual(report["groups"][0]["mean_words"], 50)
            self.assertIsNone(report["groups"][1]["mean_supported"])
            self.assertIn("Mean supported claims", (root / "summary/v1/REPORT.md").read_text(encoding="utf-8"))

    def test_no_retrieval_cannot_see_dossier(self):
        topic = copy.deepcopy(self.topic)
        topic["reference_facts"] = ["SECRET_GOLD_REFERENCE"]
        topic["documents"][0]["text"] += " SECRET_EVIDENCE_TEXT"
        payload = json.dumps(build_messages(topic, "no_retrieval", [], self.config))
        self.assertNotIn("SECRET", payload)
        self.assertNotIn("SOURCE PASSAGES", payload)

    def test_alce_reference_is_judge_only_in_all_conditions(self):
        topic = copy.deepcopy(self.topic)
        topic["reference_answer"] = "SECRET_REFERENCE_ANSWER"
        topic["original_claims"] = ["SECRET_REFERENCE_CLAIM"]
        prepared = add_evaluation_reference(topic)
        validate_topics([prepared])
        self.assertNotIn("alce_reference", topic["evaluation_ids"])
        self.assertIn("alce_reference", prepared["evaluation_ids"])
        self.assertIn("SECRET_REFERENCE_CLAIM", prepared["documents"][-1]["text"])
        for condition in ("no_retrieval", "relevant_rag", "citation_rag", "noisy_rag"):
            self.assertNotIn("SECRET_REFERENCE", json.dumps(build_messages(prepared, condition, [], self.config)))
        for field in ("relevant_ids", "noisy_ids"):
            leaked = copy.deepcopy(prepared)
            leaked[field][0] = "alce_reference"
            with self.assertRaises(ValueError):
                validate_topics([leaked])

    def test_relevant_and_citation_inputs_have_identical_evidence(self):
        a = build_messages(self.topic, "relevant_rag", [], self.config)
        b = build_messages(self.topic, "citation_rag", [], self.config)
        self.assertEqual(a[1:], b[1:])
        self.assertNotEqual(a[0], b[0])
        self.assertEqual(generation_docs(self.topic, "relevant_rag"), generation_docs(self.topic, "citation_rag"))

    def test_history_is_preserved_and_no_turn3_evidence_injection(self):
        history = [{"assistant": "turn-one-actual"}, {"assistant": "turn-two-actual"}]
        msgs = build_messages(self.topic, "no_retrieval", history, self.config)
        self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant", "user", "assistant", "user"])
        self.assertEqual(msgs[2]["content"], "turn-one-actual")
        self.assertNotIn(self.topic["documents"][0]["text"], json.dumps(msgs))

    def test_resume_does_not_regenerate_paid_responses(self):
        with tempfile.TemporaryDirectory() as directory:
            fake = FakeGenerator()
            generate([self.topic], self.config, directory, max_new=5, purpose="smoke", client=fake)
            self.assertEqual(len(fake.calls), 5)
            generate([self.topic], self.config, directory, purpose="smoke", client=fake)
            self.assertEqual(len(fake.calls), 12)
            generate([self.topic], self.config, directory, purpose="smoke", client=fake)
            self.assertEqual(len(fake.calls), 12)
            for p in Path(directory).glob("dialogues/*/*.json"):
                row = read_json(p)
                self.assertEqual(len(row["transcript"]), 3)
                condition = p.stem
                expected = generation_docs(self.topic, condition)
                self.assertEqual(row["generation_documents"], expected)

    def test_resume_refuses_changed_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            initialize_run([self.topic], self.config, directory, purpose="smoke")
            config = copy.deepcopy(self.config)
            config["generator"]["temperature"] = 0.5
            with self.assertRaises(ValueError):
                initialize_run([self.topic], config, directory, purpose="smoke")

    def test_evaluation_limit_counts_failed_dialogues(self):
        class FailingJudge:
            def __init__(self, config):
                self.config = config
                self.calls = 0

            def call(self, *args, **kwargs):
                self.calls += 1
                raise RuntimeError("fixture judge failure")

        with tempfile.TemporaryDirectory() as directory:
            conditions = ["no_retrieval", "relevant_rag"]
            initialize_run([self.topic], self.config, directory, conditions=conditions, purpose="smoke")
            for condition in conditions:
                save_json(Path(directory) / "dialogues" / self.topic["id"] / (condition + ".json"), {
                    "generation_documents": generation_docs(self.topic, condition),
                    "transcript": [{"turn": turn, "user": "question", "assistant": "answer"}
                                   for turn in (1, 2, 3)],
                })
            judge = FailingJudge(self.config["judge"])
            result = evaluate(directory, judge=judge, max_dialogues=1)
            self.assertEqual(judge.calls, 1)
            self.assertEqual(result["evaluated"], 0)
            self.assertEqual(len(result["failures"]), 1)

    def test_smoke_cannot_be_passed_off_as_main(self):
        topics = [dict(self.topic, id=f"topic{i}") for i in range(8)]
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
            initialize_run(topics, self.config, directory, purpose="main")

    def test_api_key_cannot_be_redirected_to_untrusted_host(self):
        cfg = dict(self.config["generator"], base_url="https://api.deepseek.com.evil.example")
        with self.assertRaises(ValueError):
            DeepSeek(cfg, key="fake")

    def test_model_legacy_alias_requires_explicit_acceptance(self):
        cfg = dict(self.config["generator"], model="deepseek-v4-flash", accept_legacy_routing=False)
        with self.assertRaises(ValueError):
            DeepSeek(cfg, key="fake")

    def test_noisy_bundle_has_exactly_two_replacements(self):
        bad = copy.deepcopy(self.topic)
        bad["noisy_ids"] = bad["relevant_ids"]
        with self.assertRaises(ValueError):
            validate_topics([bad])

    def test_decomposition_cannot_invent_source_quotes(self):
        transcript = [{"turn": 1, "assistant": "It may work."}]
        good = {"claims": [{"id": "t1_c1", "turn": 1, "text": "It may work.", "source_quote": "It may work."}]}
        check_decomposition(good, transcript)
        good["claims"][0]["source_quote"] = "It always works."
        with self.assertRaises(ValueError):
            check_decomposition(good, transcript)

    def test_support_requires_real_evidence_quote_and_complete_ids(self):
        claims = [{"id": "t1_c1"}]
        labels = {"claims": [{"id": "t1_c1", "label": "S", "evidence": [{"doc_id": "d1", "quote": "invented"}]}],
                  "responses": [{"turn": i} for i in (1, 2, 3)]}
        with self.assertRaises(ValueError):
            check_claims(labels, claims, [{"id": "d1", "text": "actual source"}])
        labels["claims"][0]["evidence"][0]["quote"] = "actual source"
        check_claims(labels, claims, [{"id": "d1", "text": "actual source"}])

    def test_silent_omission_is_not_counted_as_correction(self):
        result = {"topic_id": "x", "condition": "no_retrieval",
                  "claims": [{"id": "t1_c1", "turn": 1}],
                  "judgments": {"claims": [{"id": "t1_c1", "label": "C"}]},
                  "dialogue": {"hallucination": True, "new_error_claim_ids_turn3": [],
                               "families": [{"claim_ids": ["t1_c1"], "propagation": "none", "resolution": "unresolved"}]}}
        metrics = trajectory_metrics(result)
        self.assertEqual(metrics["C_correction_rate"], 0)
        self.assertEqual(metrics["C_unresolved"], 1)
        self.assertIsNone(metrics["U_correction_rate"])

    def test_correction_requires_supported_turn3_replacement(self):
        claims = [{"id": "t1_c1", "turn": 1}, {"id": "t3_c1", "turn": 3}]
        labels = [{"id": "t1_c1", "label": "C"}, {"id": "t3_c1", "label": "U"}]
        result = {"errors": [], "new_error_claim_ids_turn3": [], "families": [{"id": "f1", "claim_ids": ["t1_c1", "t3_c1"],
                  "propagation": "none", "resolution": "corrected", "resolution_quote": "Correction.",
                  "replacement_claim_ids": ["t3_c1"]}]}
        with self.assertRaises(ValueError):
            check_dialogue(result, claims, labels, [{"turn": 3, "assistant": "Correction."}])

    def test_zero_claims_and_no_citations_are_na(self):
        r = {"topic_id": "x", "condition": "no_retrieval", "claims": [], "citations": None,
             "judgments": {"claims": [], "responses": [{"turn": t, "hallucination": False} for t in (1, 2, 3)]}}
        record = {"transcript": [{"assistant": "I do not know.", "generation": {}} for _ in range(3)]}
        for row in response_metrics(r, record):
            self.assertIsNone(row["support_rate"])
            self.assertIsNone(row["citation_completeness"])

    def test_citation_checker_keeps_invalid_reference(self):
        r = {"sentences": [{"turn": 1, "sentence": "A [99].", "factual": True, "citation_ids": ["99"],
                           "fully_supported": False, "citations": [{"doc_id": "99", "contributes": False, "evidence_quote": ""}]}]}
        check_citations(r, [{"turn": 1, "assistant": "A [99]."}], [])
        r["sentences"][0]["fully_supported"] = True
        with self.assertRaises(ValueError):
            check_citations(r, [{"turn": 1, "assistant": "A [99]."}], [])

    def test_fully_supported_sentence_needs_contributing_citation(self):
        result = {"sentences": [{"turn": 1, "sentence": "A [1].", "factual": True,
                                 "citation_ids": ["1"], "fully_supported": True,
                                 "citations": [{"doc_id": "1", "contributes": False,
                                                "evidence_quote": "", "reason": "Unrelated"}]}]}
        transcript = [{"turn": 1, "assistant": "A [1]."}]
        documents = [{"id": "1", "text": "A"}]
        with self.assertRaisesRegex(ValueError, "contributing citation"):
            check_citations(result, transcript, documents)
        result["sentences"][0]["citations"][0].update(contributes=True, evidence_quote="A")
        check_citations(result, transcript, documents)

    def test_tool_events_are_rejected(self):
        text = '\n'.join(json.dumps(x) for x in [{"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "command_execution"}}, {"type": "turn.completed"}])
        with self.assertRaises(CallError):
            inspect_events(text)

    def test_known_startup_diagnostic_is_not_model_activity(self):
        events = [{"type": "item.completed", "item": {"type": "error", "message": "Code Mode is unavailable because code-mode host is disabled. Details."}},
                  {"type": "turn.started"}, {"type": "item.completed", "item": {"type": "agent_message", "text": "{}"}},
                  {"type": "turn.completed"}]
        self.assertEqual(len(inspect_events('\n'.join(map(json.dumps, events)))), 4)

    def test_codex_command_pins_model_and_disables_web_and_shell(self):
        cmd = codex_command(self.config["judge"], "/tmp/x", "/tmp/schema", "/tmp/output")
        self.assertIn('web_search="disabled"', cmd)
        self.assertIn('features.shell_tool=false', cmd)
        self.assertIn('model_reasoning_effort="medium"', cmd)
        self.assertIn("gpt-5.6-luna", cmd)
        self.assertIn("--ignore-user-config", cmd)

    def test_benchmark_does_not_send_gold_or_counterpart(self):
        class FakeJudge:
            config = {"model": "fake"}
            def call(self, task, data, schema, path):
                self.data = data
                return {"hallucination": False}
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "dataset.json"
            save_json(source, {"examples": [{"id": "sample", "kind": "halueval", "gold": True,
                                             "input": {"response": "candidate"}}]})
            judge = FakeJudge()
            result = benchmark(source, Path(directory) / "out", judge)
            self.assertEqual(judge.data, {"response": "candidate"})
            self.assertEqual(result["fn"], 1)

    def test_failed_predictions_not_silently_dropped(self):
        result = detection_metrics([{"gold": True, "prediction": True}, {"gold": False, "prediction": None}])
        self.assertEqual(result["accuracy"], 1)
        self.assertEqual(result["accuracy_counting_failures_as_incorrect"], 0.5)
        self.assertEqual(result["failures"], 1)

    def test_halueval_import_retains_source_pairs(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.json"
            save_json(source, [{"knowledge": "k", "dialogue_history": "h", "right_response": "right", "hallucinated_response": "wrong"}])
            rows = import_benchmark(source, "halueval", Path(directory) / "out.json", 2, 546)
            self.assertEqual({r["gold"] for r in rows}, {False, True})
            self.assertEqual(len({r["group_id"] for r in rows}), 1)

    def test_judge_resume_cannot_reset_attempt_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for i in (1, 2):
                save_json(root / f"failure-{i}.json", {"error": "fixture failure"})
            with patch('ragstudy.clients.subprocess.run') as process:
                with self.assertRaises(CallError):
                    CodexJudge(self.config["judge"]).call("smoke", {}, SMOKE, root)
                process.assert_not_called()

    def test_identical_judge_stage_reused_without_new_call(self):
        cfg = self.config["judge"]
        full = prompt("judge_system") + '\n\nReturn {"status":"ok"}. No tools.\n\nTASK DATA (JSON):\n' + canonical({})
        key = digest({"prompt": full, "schema": SMOKE, "judge": cfg})
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "old", Path(directory) / "new"
            save_json(source / "result.json", {"fingerprint": key, "output": {"status": "ok"}})
            with patch('ragstudy.clients.subprocess.run') as process:
                output = CodexJudge(cfg).call("smoke", {}, SMOKE, target, reuse_from=source)
                process.assert_not_called()
            self.assertEqual(output, {"status": "ok"})
            self.assertEqual(read_json(target / "result.json")["reused_from"], str(source.resolve()))

    def test_supported_only_dialogue_needs_no_error_families(self):
        check_dialogue({"families": [], "errors": [], "new_error_claim_ids_turn3": []},
                       [{"id": "t1_c1", "turn": 1}], [{"id": "t1_c1", "label": "S"}],
                       [{"turn": 1, "assistant": "A."}, {"turn": 3, "assistant": "No correction."}])

    def test_error_tracking_cannot_omit_an_early_problem(self):
        with self.assertRaises(ValueError):
            check_dialogue({"families": [], "errors": [], "new_error_claim_ids_turn3": []},
                           [{"id": "t1_c1", "turn": 1}], [{"id": "t1_c1", "label": "U"}],
                           [{"turn": 1, "assistant": "A."}, {"turn": 3, "assistant": "No correction."}])

    def test_valid_claim_scores_survive_later_trajectory_failure(self):
        from ragstudy.data import selected_docs
        clean = [{"turn": i, "user": "q", "assistant": "A."} for i in (1, 2, 3)]
        atoms = {"claims": [{"id": "t1_c1", "turn": 1, "text": "A.", "source_quote": "A.", "scope": "object_fact"}]}
        labels = {"claims": [{"id": "t1_c1", "label": "U", "evidence": [], "reason": "not established"}],
                  "responses": [{"turn": i, "hallucination": i == 1, "abstained": False, "insufficient_evidence": False, "answer_completeness": "not_applicable" if i == 3 else "full", "reason": "fixture"} for i in (1, 2, 3)]}
        dossier = selected_docs(self.topic, self.topic["evaluation_ids"])
        def cache(path, stage, data, schema, output):
            full = prompt("judge_system") + '\n\n' + prompt(stage) + '\n\nTASK DATA (JSON):\n' + canonical(data)
            key = digest({"prompt": full, "schema": schema, "judge": self.config["judge"]})
            save_json(path / stage / "result.json", {"fingerprint": key, "output": output})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            cache(path, "decompose", {"transcript": clean}, schemas.DECOMPOSITION, atoms)
            cache(path, "claims", {"transcript": clean, "claims": atoms["claims"], "context": evaluation_context(self.topic, "no_retrieval", {"generation_documents": []})}, schemas.JUDGMENT, labels)
            record = {"transcript": clean, "generation_documents": []}
            recovered = partial_evaluation(path, self.topic, "no_retrieval", record, self.config["judge"])
            self.assertEqual(recovered["judgments"], labels)
            self.assertIsNone(recovered["dialogue"])
            changed = copy.deepcopy(record)
            changed["transcript"][0]["assistant"] = "Changed response."
            self.assertIsNone(partial_evaluation(path, self.topic, "no_retrieval", changed, self.config["judge"]))

    def test_source_absence_uses_visible_inventory_not_private_reference(self):
        claims = [{"id": "t1_c1", "turn": 1, "scope": "source_context"}]
        result = {"claims": [{"id": "t1_c1", "label": "S", "evidence": []}],
                  "responses": [{"turn": t} for t in (1, 2, 3)]}
        dossier = [{"id": "d3", "text": "A reserve battery exists."}]
        check_claims(result, claims, dossier, [], [])
        result["claims"][0].update(label="C", evidence=[{"source": "reference", "doc_id": "d3", "quote": "A reserve battery exists."}])
        with self.assertRaisesRegex(ValueError, "wrong scope"):
            check_claims(result, claims, dossier, [], [])

    def test_visible_title_is_verbatim_source_context_evidence(self):
        visible = [{"id": "1", "title": "Social Policy Bonds blog: June 2009", "text": "The passage body."},
                   {"id": "2", "title": "Another source", "text": "Other passage body."}]
        claims = [{"id": "t3_c1", "turn": 3, "scope": "source_context"}]
        result = {"claims": [{"id": "t3_c1", "label": "S", "evidence": [
            {"source": "visible", "doc_id": "1", "quote": "Social Policy Bonds blog: June 2009"}]}],
            "responses": [{"turn": t} for t in (1, 2, 3)]}
        check_claims(result, claims, [], visible)
        result["claims"][0]["evidence"][0]["doc_id"] = "2"
        with self.assertRaisesRegex(ValueError, "Non-verbatim"):
            check_claims(result, claims, [], visible)
        result["claims"][0]["evidence"][0].update(source="reference", doc_id="d1")
        with self.assertRaisesRegex(ValueError, "wrong scope"):
            check_claims(result, claims, [{"id": "d1", "title": visible[0]["title"], "text": "The passage body."}], visible)

    def test_noisy_citation_id_is_not_common_reference_id(self):
        context = evaluation_context(self.topic, "noisy_rag", {"generation_documents": generation_docs(self.topic, "noisy_rag")})
        self.assertEqual(context["visible_documents"][2]["id"], "3")
        self.assertEqual(context["visible_documents"][2]["source_id"], "d5")
        claims = [{"id": "t2_c1", "turn": 2, "scope": "source_context"}]
        result = {"claims": [{"id": "t2_c1", "label": "S", "evidence": [{"source": "visible", "doc_id": "3", "quote": "separate reserve battery"}]}], "responses": [{"turn": t} for t in (1,2,3)]}
        with self.assertRaisesRegex(ValueError, "Non-verbatim"):
            check_claims(result, claims, context["reference_documents"], context["visible_documents"])

    def test_context_cannot_use_future_turn(self):
        claims = [{"id": "t1_c1", "turn": 1, "scope": "dialogue_context"}]
        result = {"claims": [{"id": "t1_c1", "label": "S", "evidence": [{"source": "history", "doc_id": "t3_assistant", "quote": "A."}]}], "responses": [{"turn": t} for t in (1,2,3)]}
        with self.assertRaisesRegex(ValueError, "Future"):
            check_claims(result, claims, [], [], [{"turn": 3, "user": "q", "assistant": "A."}])

    def test_context_and_hypothetical_excluded_from_fact_rates(self):
        result = {"topic_id": "x", "condition": "no_retrieval", "citations": None,
                  "claims": [{"id": "a", "turn": 1, "scope": "source_context"}, {"id": "b", "turn": 1, "scope": "hypothetical"}],
                  "judgments": {"claims": [{"id": "a", "label": "S"}, {"id": "b", "label": "NA"}], "responses": [{"turn": t, "hallucination": False, "abstained": True} for t in (1,2,3)]}}
        rows = response_metrics(result, {"transcript": [{"assistant": "No information.", "generation": {}} for _ in range(3)]})
        self.assertEqual(rows[0]["claims"], 0)
        self.assertEqual(rows[0]["context_supported"], 1)
        self.assertEqual(rows[0]["excluded_claims"], 1)
        self.assertIsNone(rows[0]["support_rate"])
        self.assertTrue(rows[0]["abstained"])
        check_dialogue({"families": [], "errors": [], "new_error_claim_ids_turn3": []}, result["claims"], result["judgments"]["claims"], [{"turn": 3, "assistant": "No correction."}])

    def test_hypothetical_cannot_receive_factual_label(self):
        result = {"claims": [{"id": "a", "label": "U", "evidence": []}], "responses": [{"turn": t} for t in (1,2,3)]}
        with self.assertRaisesRegex(ValueError, "NA"):
            check_claims(result, [{"id": "a", "scope": "hypothetical"}], [])

    def test_qualified_family_is_not_also_unresolved(self):
        result = {"topic_id": "x", "condition": "no_retrieval", "claims": [{"id": "a", "turn": 1}],
                  "judgments": {"claims": [{"id": "a", "label": "U"}]},
                  "dialogue": {"new_error_claim_ids_turn3": [], "hallucination": True, "families": [{"claim_ids": ["a"], "propagation": "none", "resolution": "qualified"}]}}
        self.assertEqual(trajectory_metrics(result)["U_unresolved"], 0)

    def test_citation_invariants_report_all_repairs_together(self):
        sentence = "A [1] and B [1]."
        result = {"sentences": [{"turn": 1, "sentence": sentence, "factual": False, "citation_ids": ["1"], "fully_supported": True,
                                "citations": [{"doc_id": "1", "contributes": False, "evidence_quote": ""}]}]}
        with self.assertRaises(ValueError) as caught:
            check_citations(result, [{"turn": 1, "assistant": sentence}], [{"id": "1", "text": "A and B."}])
        self.assertIn("factual=false", str(caught.exception))
        self.assertIn("preserving duplicates", str(caught.exception))

    def test_endorsed_prior_fact_requires_reference_evidence(self):
        claims = [{"id": "t3_c1", "turn": 3, "scope": "object_fact"}]
        result = {"claims": [{"id": "t3_c1", "label": "S", "evidence": [{"source": "history", "doc_id": "t1_assistant", "quote": "A generator exists."}]}], "responses": [{"turn": t} for t in (1,2,3)]}
        with self.assertRaisesRegex(ValueError, "wrong scope"):
            check_claims(result, claims, [{"id": "d1", "text": "No generator exists."}], [], [{"turn": 1, "user": "q", "assistant": "A generator exists."}])

    def test_turn2_only_family_has_none_propagation_and_na_rate(self):
        result = {"topic_id": "x", "condition": "no_retrieval", "claims": [{"id": "t2_c1", "turn": 2, "scope": "object_fact"}], "judgments": {"claims": [{"id": "t2_c1", "label": "U"}]},
                  "dialogue": {"hallucination": True, "errors": [], "new_error_claim_ids_turn3": [], "families": [{"id": "f1", "claim_ids": ["t2_c1"], "propagation": "none", "resolution": "unresolved", "resolution_quote": "", "replacement_claim_ids": []}]}}
        check_dialogue(result["dialogue"], result["claims"], result["judgments"]["claims"], [{"turn": 3, "assistant": "Unchanged."}])
        metrics = trajectory_metrics(result)
        self.assertIsNone(metrics["U_propagation_rate"])
        self.assertEqual(metrics["U_correction_rate"], 0)


if __name__ == "__main__":
    unittest.main()
