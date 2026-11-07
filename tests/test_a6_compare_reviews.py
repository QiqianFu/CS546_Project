import unittest

from scripts.a6_compare_reviews import compare, reference_only


class A6ComparisonTests(unittest.TestCase):
    def test_reference_only_requires_exclusive_alce_evidence(self):
        claim = {"label": "S", "evidence": '[{"document_id":"alce_reference"}]'}
        self.assertTrue(reference_only(claim))
        claim["evidence"] = '[{"document_id":"alce_reference"},{"document_id":"3"}]'
        self.assertFalse(reference_only(claim))
        claim["label"] = "U"
        self.assertFalse(reference_only(claim))

    def test_abstentions_and_reference_only_do_not_enter_matrix(self):
        rows = [
            {"automated_label": "S", "human_label": "U", "reference_only": False},
            {"automated_label": "U", "human_label": "U", "reference_only": False},
            {"automated_label": "U", "human_label": "ABSTAIN", "reference_only": False},
            {"automated_label": "S", "human_label": "S", "reference_only": True},
        ]
        result = compare(rows)
        self.assertEqual(result["sampled"], 4)
        self.assertEqual(result["reference_only_sampled"], 1)
        self.assertEqual(result["abstained"], 1)
        self.assertEqual(result["comparable_scored"], 2)
        self.assertEqual(result["agreed"], 1)
        self.assertEqual(result["disagreed"], 1)
        self.assertEqual(result["agreement"], 0.5)
        self.assertEqual(result["matrix_automated_rows_human_columns"]["S"]["U"], 1)


if __name__ == "__main__":
    unittest.main()
