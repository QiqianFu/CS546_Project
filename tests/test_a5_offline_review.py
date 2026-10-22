"""Protect independent review forms and prevent identity leakage in A5 materials."""
import csv
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from scripts import a5_offline_review


class OfflineReviewMaterialsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.review = Path(self.temp.name) / "review"
        override = patch.object(a5_offline_review, "REVIEW", self.review)
        override.start()
        self.addCleanup(override.stop)

    def test_sample_covers_each_model_without_revealing_original_labels(self):
        self.assertEqual(a5_offline_review.prepare_review(), 9)
        with (self.review / "human_review.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(Counter(row["answer_id"] for row in rows), {"R001": 5, "R002": 4})
        for row in rows:
            self.assertNotIn("model", row)
            self.assertNotIn("model_role", row)
            self.assertNotIn("automated_label", row)
            self.assertEqual(row["review_label"], "")
            self.assertEqual(row["reviewer_name"], "")
        context = json.loads((self.review / "human_review_context.json").read_text(encoding="utf-8"))
        for answer in context["answers"]:
            self.assertEqual(set(answer), {"answer_id", "question", "answer", "reference_documents"})
            self.assertEqual(len(answer["reference_documents"]), 6)

    def test_completed_review_form_is_preserved(self):
        a5_offline_review.prepare_review()
        form = self.review / "human_review.csv"
        with form.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        rows[0].update(reviewer_name="Independent reviewer", review_label="U", notes="Keep this review")
        with form.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        before = {p.name: p.read_bytes() for p in self.review.iterdir()}
        with self.assertRaisesRegex(ValueError, "already contains changes"):
            a5_offline_review.prepare_review()
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.review.iterdir()})

    def test_untouched_materials_are_repeatable(self):
        a5_offline_review.prepare_review()
        before = {p.name: p.read_bytes() for p in self.review.iterdir()}
        a5_offline_review.prepare_review()
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.review.iterdir()})

    def test_original_evaluation_directories_cannot_be_used_as_outputs(self):
        for path in ("compare/evaluations", "compare/evaluations/trial-20261020-v2-a4-v1",
                     "compare/evaluations/trial-20261020-v2-a4-v2/nested", "compare/outputs/escape"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                a5_offline_review.resolve_output(Path(path))
        self.assertEqual(a5_offline_review.resolve_output(Path("compare/evaluations/safe-new-replay")),
                         a5_offline_review.ROOT / "compare/evaluations/safe-new-replay")


if __name__ == "__main__":
    unittest.main()
