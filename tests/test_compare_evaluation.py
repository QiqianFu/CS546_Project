"""A4 regression tests: blinding, evidence integrity, resumability and denominators."""
import copy
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from compare.evaluate import (DECOMPOSITION, JUDGE, Judge, check_decomposition, check_judgments,
                              child_environment, evaluate, export, load_plan, text_hash)
from compare.generate import sha256_file
from ragstudy.clients import CallError
from ragstudy.common import read_json, save_json


class FakeJudge:
    config = JUDGE

    def __init__(self, empty=False, fail_id=None):
        self.calls = []
        self.empty = empty
        self.fail_id = fail_id

    def call(self, stage, data, schema, directory, check):
        self.calls.append((stage, copy.deepcopy(data)))
        if data["answer_id"] == self.fail_id:
            raise CallError("fixture failure")
        if stage == "decompose":
            output = {"claims": [] if self.empty else [{"id": "c1", "text": data["answer"], "quote": data["answer"]}],
                      "excluded": [], "rationale": "fixture"}
        else:
            output = {"judgments": [{"id": c["id"], "label": "S", "reason": "fixture support",
                                     "evidence": [{"document_id": "1", "quote": "Example evidence."}]} for c in data["claims"]]}
        check(output)
        return output


class ComparisonEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        root_patch = patch("compare.evaluate.PATH_ROOT", self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        self.run, self.inputs, self.out = (self.root / p for p in ("source", "inputs", "evaluation"))
        self.topic = {"id": "topic", "question": "Question?",
                      "generation_passages": [{"id": "1", "title": "Title", "text": "Example evidence."}],
                      "judge_reference": {"evaluation_only": {"id": "alce_reference", "text": "PRIVATE_REFERENCE"}}}
        save_json(self.inputs / "topics.json", [self.topic])
        save_json(self.inputs / "generation_inputs.json", [{"topic_id": "topic", "system": "COMMON_SYSTEM", "user": "COMMON_USER"}])
        save_json(self.inputs / "manifest.json", {"output_sha256": {
            name: text_hash(self.inputs / name) for name in ("topics.json", "generation_inputs.json")}})
        save_json(self.run / "manifest.json", {"inputs_sha256": text_hash(self.inputs / "generation_inputs.json"),
                  "models": {"weak": {"model": "GENERATOR_SECRET_WEAK"}, "strong": {"model": "GENERATOR_SECRET_STRONG"}}})
        for role in ("weak", "strong"):
            request = {"model_instructions": "COMMON_SYSTEM", "stdin": "COMMON_USER"} if role == "strong" else {
                "messages": [{"content": "COMMON_SYSTEM"}, {"content": "COMMON_USER"}]}
            save_json(self.answer_path(role), {"topic_id": "topic", "model_role": role,
                      "model": "GENERATOR_SECRET_" + role.upper(), "answer": "Example evidence.", "request": request})

    def answer_path(self, role):
        return self.run / "answers/topic" / (role + ".json")

    def test_blind_two_stage_payload_and_deterministic_order(self):
        judge = FakeJudge()
        evaluate(self.run, self.out, self.inputs, judge=judge)
        first = read_json(self.out / "manifest.json")
        second, _ = load_plan(self.run, self.inputs)
        self.assertEqual([e["model_role"] for e in second], [e["model_role"] for e in first["mapping"]])
        self.assertEqual([e["answer_id"] for e in second], ["R001", "R002"])
        for stage, data in judge.calls:
            serialized = json.dumps(data)
            self.assertNotIn("GENERATOR_SECRET", serialized)
            self.assertNotIn("model_role", serialized)
            self.assertNotIn("PRIVATE_REFERENCE", serialized) if stage == "decompose" else self.assertIn("PRIVATE_REFERENCE", serialized)
        rows = read_json(self.out / "claims.json")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["original_quote"], "Example evidence.")
        self.assertEqual(json.loads(rows[0]["evidence"])[0]["document_id"], "1")
        self.assertTrue((self.out / "paired_topics.csv").exists())

    def test_zero_claims_are_scored_but_rates_are_null_no_judge_call(self):
        judge = FakeJudge(empty=True)
        report = evaluate(self.run, self.out, self.inputs, judge=judge)
        self.assertEqual([c[0] for c in judge.calls], ["decompose", "decompose"])
        for group in report["groups"]:
            self.assertEqual(group["scored"], 1)
            self.assertEqual(group["zero_claim_responses"], 1)
            self.assertEqual(group["S"], 0)
            self.assertEqual(group["mean_supported"], 0)
            self.assertIsNone(group["support_rate"])
        self.assertIsNone(report["paired_topics"][0]["strong_minus_weak_support_rate"])
        self.assertEqual(report["paired_topics"][0]["strong_minus_weak_S"], 0)

    def test_missing_partner_not_silently_removed_or_scored_zero(self):
        self.answer_path("strong").unlink()
        report = evaluate(self.run, self.out, self.inputs, judge=FakeJudge())
        group = next(g for g in report["groups"] if g["model_role"] == "strong")
        self.assertEqual(group["expected"], 1)
        self.assertEqual(group["missing"], 1)
        self.assertIsNone(group["S"])
        self.assertFalse(report["paired_topics"][0]["both_scored"])
        self.assertIsNone(report["paired_topics"][0]["strong_minus_weak_S"])

    def test_explicit_expected_topic_preserves_both_missing_answers(self):
        for role in ("weak", "strong"):
            self.answer_path(role).unlink()
        judge = FakeJudge()
        report = evaluate(self.run, self.out, self.inputs, topic_ids=["topic"], judge=judge)
        self.assertEqual(judge.calls, [])
        self.assertEqual(sum(g["missing"] for g in report["groups"]), 2)
        self.assertTrue(all(g["claims"] is None and g["support_rate"] is None for g in report["groups"]))

    def test_failure_retained_without_aborting_other_answer(self):
        report = evaluate(self.run, self.out, self.inputs, judge=FakeJudge(fail_id="R001"))
        failed = next(r for r in report["responses"] if r["status"] == "failed")
        self.assertIsNone(failed["claims"])
        self.assertIn("fixture failure", failed["error"])
        self.assertEqual(sum(g["scored"] for g in report["groups"]), 1)
        self.assertEqual(sum(g["failed"] for g in report["groups"]), 1)

    def test_mutated_answer_refuses_resume_and_does_not_overwrite_manifest(self):
        evaluate(self.run, self.out, self.inputs, judge=FakeJudge())
        original = (self.out / "manifest.json").read_bytes()
        record = read_json(self.answer_path("weak"))
        record["answer"] = "Changed answer."
        save_json(self.answer_path("weak"), record)
        with self.assertRaisesRegex(ValueError, "changed"):
            evaluate(self.run, self.out, self.inputs, judge=FakeJudge())
        self.assertEqual((self.out / "manifest.json").read_bytes(), original)

    def test_changed_frozen_reference_or_generation_request_is_rejected(self):
        self.topic["judge_reference"]["evaluation_only"]["text"] = "CHANGED"
        save_json(self.inputs / "topics.json", [self.topic])
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            load_plan(self.run, self.inputs)

    def test_saved_generation_request_must_match_frozen_text(self):
        record = read_json(self.answer_path("strong"))
        record["request"]["stdin"] = "Different question"
        save_json(self.answer_path("strong"), record)
        with self.assertRaisesRegex(ValueError, "request differs"):
            load_plan(self.run, self.inputs)

    def test_output_cannot_write_into_generation_source(self):
        with self.assertRaisesRegex(ValueError, "separate"):
            evaluate(self.run, self.run / "evaluation", self.inputs, judge=FakeJudge())

    def test_lf_and_crlf_inputs_have_same_frozen_hash(self):
        path = self.inputs / "topics.json"
        before = text_hash(path)
        path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        self.assertEqual(text_hash(path), before)
        generation_input = self.inputs / "generation_inputs.json"
        self.assertEqual(sha256_file(generation_input), text_hash(generation_input))
        generation_input.write_bytes(generation_input.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        self.assertEqual(sha256_file(generation_input), text_hash(generation_input))
        load_plan(self.run, self.inputs)

    def test_quote_checks_reject_fabricated_quotes_and_duplicate_claims(self):
        output = {"claims": [{"id": "c", "text": "Fact.", "quote": "Invented quote"}], "excluded": [], "rationale": "test"}
        with self.assertRaisesRegex(ValueError, "substring"):
            check_decomposition(output, "Fact.")
        output["claims"][0]["quote"] = "Fact."
        output["claims"] *= 2
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            check_decomposition(output, "Fact.")

    def test_evidence_requires_real_id_exact_quote_and_full_claim_coverage(self):
        claims = [{"id": "c", "text": "Fact", "quote": "Fact"}]
        refs = [{"id": "1", "text": "Fact.", "title": "Title"}]
        good = {"judgments": [{"id": "c", "label": "S", "reason": "support", "evidence": [{"document_id": "1", "quote": "Fact."}]}]}
        check_judgments(good, claims, refs)
        for field, value in (("document_id", "absent"), ("quote", "Fabrication"), ("quote", " ")):
            bad = copy.deepcopy(good)
            bad["judgments"][0]["evidence"][0][field] = value
            with self.assertRaises(ValueError):
                check_judgments(bad, claims, refs)
        for output in ({"judgments": []}, {"judgments": good["judgments"] * 2}):
            with self.assertRaisesRegex(ValueError, "exactly once"):
                check_judgments(output, claims, refs)
        bad = copy.deepcopy(good)
        bad["judgments"][0]["evidence"] = []
        with self.assertRaisesRegex(ValueError, "require evidence"):
            check_judgments(bad, claims, refs)
        bad["judgments"][0]["label"] = "U"
        check_judgments(bad, claims, refs)
        bad["judgments"][0]["evidence"] = good["judgments"][0]["evidence"]
        with self.assertRaisesRegex(ValueError, "U requires"):
            check_judgments(bad, claims, refs)

    def test_environment_does_not_inherit_api_secrets(self):
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "SECRET", "OPENAI_API_KEY": "SECRET",
                                     "DEEPSEEK_API_KEY": "SECRET", "CODEX_APP_RUNTIME_CLI_PATH": "runtime-cli",
                                     "HTTPS_PROXY": "https://proxy.example"}):
            env = child_environment()
            self.assertNotIn("SECRET", json.dumps(env))
            self.assertEqual(env["CODEX_APP_RUNTIME_CLI_PATH"], "runtime-cli")
            self.assertEqual(env["HTTPS_PROXY"], "https://proxy.example")

    def test_judge_uses_fixed_model_and_structured_schema_resumes_without_call(self):
        calls = []
        def subprocess_stub(command, **kwargs):
            calls.append(command)
            output_path = Path(command[command.index("--output-last-message") + 1])
            save_json(output_path, {"claims": [], "excluded": [], "rationale": "No facts"})
            return subprocess.CompletedProcess(command, 0, '{"type":"turn.started"}\n{"type":"turn.completed","usage":{}}', "")
        directory = self.out / "stage"
        checker = lambda output: check_decomposition(output, "I do not know.")
        with patch("compare.evaluate.subprocess.run", side_effect=subprocess_stub):
            judge = Judge()
            for _ in range(2):
                judge.call("decompose", {"answer": "I do not know."}, DECOMPOSITION, directory, checker)
        self.assertEqual(len(calls), 1)
        self.assertIn("--output-schema", calls[0])
        self.assertEqual(calls[0][calls[0].index("--model") + 1], "gpt-6.1-sol")
        self.assertIn('model_reasoning_effort="medium"', calls[0])
        self.assertIn('web_search="disabled"', calls[0])
        self.assertTrue(read_json(directory / "attempt-1.json")["success"])
        with self.assertRaises(ValueError):
            Judge({**JUDGE, "model": "other"})

    def test_tool_activity_is_rejected_and_attempt_budget_survives_restart(self):
        def subprocess_stub(command, **kwargs):
            return subprocess.CompletedProcess(command, 0,
                '{"type":"turn.started"}\n{"type":"item.completed","item":{"type":"command_execution"}}\n{"type":"turn.completed"}', "")
        with patch("compare.evaluate.subprocess.run", side_effect=subprocess_stub) as call:
            for _ in range(2):
                with self.assertRaises(CallError):
                    Judge().call("decompose", {"answer": "x"}, DECOMPOSITION, self.out / "stage", lambda output: None)
        self.assertEqual(call.call_count, JUDGE["max_attempts"])
        self.assertIn("prohibited", read_json(self.out / "stage/attempt-1.json")["error"])

    def test_summary_distinguishes_pooled_rates_from_per_response_means(self):
        rows = []
        for tid, role, counts in (("t1", "weak", (1, 0, 0)), ("t2", "weak", (0, 0, 9)),
                                  ("t1", "strong", (1, 0, 1)), ("t2", "strong", (1, 0, 0))):
            s, c, u = counts
            n = s + c + u
            rows.append({"topic_id": tid, "model_role": role, "model": role, "status": "scored",
                         "claims": n, "S": s, "C": c, "U": u, "support_rate": s / n,
                         "contradiction_rate": c / n, "unverified_rate": u / n, "words": 100})
        report = export(self.out, {"selected_topics": ["t1", "t2"], "scope": "fixture", "judge": JUDGE}, rows, [], [])
        weak = next(g for g in report["groups"] if g["model_role"] == "weak")
        self.assertEqual(weak["support_rate"], .1)
        self.assertEqual(weak["mean_response_support_rate"], .5)
        self.assertEqual(weak["mean_supported"], .5)
        self.assertEqual(report["paired_topics"][0]["strong_minus_weak_support_rate"], -.5)
        self.assertFalse(report["C_quantitative_comparison"])
        self.assertIsNone(report["paired_topics"][0]["strong_minus_weak_contradiction_rate"])

    def test_bad_structured_output_is_logged_and_retried(self):
        outputs = iter([{"claims": [], "excluded": []}, {"claims": [], "excluded": [], "rationale": "No facts"}])
        def subprocess_stub(command, **kwargs):
            save_json(Path(command[command.index("--output-last-message") + 1]), next(outputs))
            return subprocess.CompletedProcess(command, 0, '{"type":"turn.completed"}', "")
        with patch("compare.evaluate.subprocess.run", side_effect=subprocess_stub) as call:
            Judge().call("decompose", {"answer": "Unknown"}, DECOMPOSITION, self.out / "stage",
                         lambda output: check_decomposition(output, "Unknown"))
        self.assertEqual(call.call_count, 2)
        self.assertFalse(read_json(self.out / "stage/attempt-1.json")["success"])
        self.assertTrue(read_json(self.out / "stage/attempt-2.json")["success"])

    def test_stage_request_change_is_rejected_without_new_subprocess(self):
        directory = self.out / "stage"
        save_json(directory / "input.json", {"instructions": "different"})
        with patch("compare.evaluate.subprocess.run") as call:
            with self.assertRaisesRegex(ValueError, "Stage input changed"):
                Judge().call("decompose", {}, DECOMPOSITION, directory, lambda output: None)
        call.assert_not_called()

    def test_cross_revision_reuse_requires_identical_inputs_and_valid_quotes(self):
        output = {"claims": [], "excluded": [], "rationale": "No facts"}
        def subprocess_stub(command, **kwargs):
            save_json(Path(command[command.index("--output-last-message") + 1]), output)
            return subprocess.CompletedProcess(command, 0, '{"type":"turn.completed"}', "")
        old = self.root / "old"
        data = {"answer": "Unknown"}
        check = lambda value: check_decomposition(value, "Unknown")
        with patch("compare.evaluate.subprocess.run", side_effect=subprocess_stub) as call:
            Judge().call("decompose", data, DECOMPOSITION, old / "stages/R001/decompose", check)
            Judge(reuse_from=old).call("decompose", data, DECOMPOSITION, self.out / "stages/R001/decompose", check)
            self.assertEqual(call.call_count, 1)
            Judge(reuse_from=old).call("decompose", {"answer": "Changed"}, DECOMPOSITION,
                                      self.root / "changed/stages/R001/decompose", lambda value: None)
            self.assertEqual(call.call_count, 2)
        result = read_json(self.out / "stages/R001/decompose/result.json")
        self.assertIn("reused_from", result)
        cached = read_json(old / "stages/R001/decompose/result.json")
        cached["output"]["claims"] = [{"id": "c", "text": "Invented", "quote": "Invented"}]
        save_json(old / "stages/R001/decompose/result.json", cached)
        with patch("compare.evaluate.subprocess.run") as call:
            with self.assertRaisesRegex(ValueError, "substring"):
                Judge(reuse_from=old).call("decompose", data, DECOMPOSITION, self.root / "bad/stages/R001/decompose", check)
            call.assert_not_called()

    def test_c_rate_comparisons_only_when_both_thresholds_met(self):
        rows = [{"topic_id": "t", "model_role": role, "model": role, "status": "scored", "claims": 100,
                 "S": 90, "C": 10, "U": 0, "support_rate": .9, "contradiction_rate": .1,
                 "unverified_rate": 0, "words": 100} for role in ("weak", "strong")]
        manifest = {"selected_topics": ["t"], "scope": "fixture", "judge": JUDGE}
        report = export(self.out, manifest, rows, [], [])
        self.assertTrue(report["C_quantitative_comparison"])
        self.assertEqual(report["paired_topics"][0]["strong_minus_weak_contradiction_rate"], 0)
        for row in rows:
            row.update(claims=1000, U=900, contradiction_rate=.01)
        report = export(self.out, manifest, rows, [], [])
        self.assertFalse(report["C_quantitative_comparison"])
        self.assertIsNone(report["paired_topics"][0]["strong_minus_weak_contradiction_rate"])


if __name__ == "__main__":
    unittest.main()
