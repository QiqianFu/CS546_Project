"""A6 preparations must be offline, complete, blind and preserve reviewer edits."""
import copy
import csv
import io
import json
import math
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import a6_prepare as a6


def fixture():
    entries, claims = [], []
    for index, tid in enumerate(a6.TOPICS):
        for role in ("weak", "strong"):
            aid = f"R{len(entries) + 1:03d}"
            entries.append({"topic_id": tid, "model_role": role, "model": "SECRET_AUTHOR_" + role,
                            "answer_id": aid, "question": "Question", "record": {"answer": "Fact"}, "references": []})
            for n in range(index + 1):
                claims.append({"topic_id": tid, "answer_id": aid, "model_role": role, "claim_id": f"C{n + 1}",
                               "claim": "Fact", "original_quote": "Fact", "label": "S", "reason": "SECRET_LABEL_REASON"})
    return entries, claims


class A6PreparationTests(unittest.TestCase):
    def test_preflight_is_offline_and_explicitly_includes_all_expected_topics(self):
        with patch("compare.generate.call_qwen", side_effect=AssertionError("No calls")), \
             patch("compare.generate.call_sol", side_effect=AssertionError("No calls")), \
             patch("compare.evaluate.Judge.call", side_effect=AssertionError("No calls")), \
             patch.object(a6, "FORMAL_RUN", "compare/outputs/test-a6-plan-not-created"), \
             patch.object(a6, "FORMAL_EVALUATION", "compare/evaluations/test-a6-plan-not-created"):
            value = a6.preflight()
        self.assertEqual(value["expected_answers"], 16)
        self.assertEqual(value["a5_saved_checks"]["labels"], {"S": 30, "C": 0, "U": 5})
        self.assertEqual(value["initial_judge_stage_calls_up_to"], 32)
        self.assertEqual(value["single_pass_attempt_upper_bound"], 144)
        self.assertIn("explicit confirmation", value["authorization"])
        for command in value["commands_after_authorization_only"]:
            for topic in a6.TOPICS:
                self.assertIn(topic, command)

    def test_review_quota_is_per_model_and_identity_and_labels_are_withheld(self):
        entries, claims = fixture()
        package = a6.review_package(entries, claims)
        rows = list(csv.DictReader(io.StringIO(package["human_review.csv"])))
        status = package["review_status.json"]
        for role in ("weak", "strong"):
            count = sum(c["model_role"] == role for c in claims)
            self.assertGreaterEqual(status["per_model_prepared"][role], math.ceil(count * .2))
        self.assertEqual(status["human_reviews_completed"], 0)
        self.assertEqual(len(package["human_review_context.json"]["answers"]), 16)
        blind = package["human_review.csv"] + json.dumps(package["human_review_context.json"])
        self.assertNotIn("SECRET_AUTHOR", blind)
        self.assertNotIn("SECRET_LABEL_REASON", blind)
        self.assertTrue(all(not row["review_label"] and not row["reviewer_name"] for row in rows))
        self.assertTrue(all("model_role" not in row and "label" not in row for row in rows))

    def test_sampling_is_repeatable_and_does_not_depend_on_auto_labels(self):
        entries, claims = fixture()
        expected = a6.review_package(entries, claims)
        changed = copy.deepcopy(claims)
        for claim in changed:
            claim.update(label="U", reason="Different automated reason")
        actual = a6.review_package(entries, changed)
        self.assertEqual(expected["human_review.csv"], actual["human_review.csv"])

    def test_trial_or_missing_answers_cannot_be_mislabeled_formal(self):
        entries, claims = fixture()
        with self.assertRaises(ValueError):
            a6.review_package(entries[:2], claims[:2])
        entries[0]["record"] = None
        with self.assertRaises(ValueError):
            a6.review_package(entries, claims)

    def test_zero_claim_answers_remain_in_review_context(self):
        entries, claims = fixture()
        claims = [c for c in claims if c["answer_id"] != "R001"]
        result = a6.review_package(entries, claims)
        self.assertEqual(result["review_status.json"]["zero_claim_answers"], ["R001"])
        self.assertEqual(len(result["human_review_context.json"]["answers"]), 16)

    def test_rerun_preserves_human_changes_and_refuses_source_output_paths(self):
        entries, claims = fixture()
        package = a6.review_package(entries, claims)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            out = root / "arena/reviews/a6"
            with patch.object(a6, "ROOT", root):
                a6.write_package(out, package)
                a6.write_package(out, package)
                form = out / "human_review.csv"
                form.write_text(form.read_text(encoding="utf-8") + "Human edit\n", encoding="utf-8")
                before = {p.name: p.read_bytes() for p in out.iterdir()}
                with self.assertRaisesRegex(ValueError, "preserve reviewer edits"):
                    a6.write_package(out, package)
                self.assertEqual(before, {p.name: p.read_bytes() for p in out.iterdir()})
                for path in (root / "compare/inputs", root / "arena/reviews", root / "outside"):
                    with self.assertRaises(ValueError):
                        a6.write_package(path, package)

    def test_audit_rejects_changed_claim_exports_without_calling_judge(self):
        with tempfile.TemporaryDirectory() as temporary:
            copied = Path(temporary) / "evaluation"
            shutil.copytree(a6.ROOT / a6.SOURCE_EVALUATION, copied)
            path = copied / "claims.json"
            claims = json.loads(path.read_text(encoding="utf-8"))
            claims[0]["label"] = "C" if claims[0]["label"] != "C" else "U"
            path.write_text(json.dumps(claims), encoding="utf-8")
            with patch("compare.evaluate.Judge.call", side_effect=AssertionError("No calls")):
                with self.assertRaisesRegex(ValueError, "Exported claims differ"):
                    a6.audit_saved(a6.ROOT / a6.SOURCE_RUN, copied, ["alce_eli5_750"])


if __name__ == "__main__":
    unittest.main()
