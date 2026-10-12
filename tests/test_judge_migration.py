"""Evaluator model changes must leave generated answers and old revisions intact."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ragstudy.cli import main
from ragstudy.clients import CodexJudge
from ragstudy.common import read_json, save_json
from ragstudy.metrics import summarize
from ragstudy.pipeline import evaluate


LUNA = {"executable": "codex", "model": "gpt-5.6-luna", "reasoning_effort": "medium",
        "timeout_seconds": 240, "max_attempts": 2}
ASTRA = {**LUNA, "model": "gpt-6-astra", "reasoning_effort": "high"}


class JudgeMigrationTests(unittest.TestCase):
    def test_model_pair_is_explicitly_allowed(self):
        self.assertEqual(CodexJudge(ASTRA).config, ASTRA)
        with self.assertRaises(ValueError):
            CodexJudge({**ASTRA, "reasoning_effort": "medium"})

    def test_cli_passes_override_without_changing_generation_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp)
            original = {"fingerprint": "generation", "config": {"judge": LUNA}}
            save_json(run / "manifest.json", original)
            argv = ["ragstudy", "evaluate", "--run", str(run), "--revision", "v3",
                    "--judge-model", "gpt-6-astra", "--judge-reasoning-effort", "high"]
            with patch.object(sys, "argv", argv), patch("ragstudy.cli.evaluate", return_value={"evaluated": 0, "failures": []}) as call:
                main()
            self.assertEqual(call.call_args.kwargs["judge"].config, ASTRA)
            self.assertEqual(call.call_args.kwargs["revision"], "v3")
            self.assertEqual(read_json(run / "manifest.json"), original)

    def test_new_revision_records_judge_and_summary_uses_it_for_partial(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp)
            manifest = {"fingerprint": "generation", "config": {"judge": LUNA},
                        "topics": [{"id": "topic", "evaluation_ids": [], "documents": []}],
                        "conditions": ["no_retrieval"], "purpose": "pilot"}
            save_json(run / "manifest.json", manifest)
            self.assertEqual(evaluate(run, judge=CodexJudge(ASTRA), revision="v3")["evaluated"], 0)
            self.assertEqual(read_json(run / "evaluations" / "v3" / "manifest.json")["judge"], ASTRA)
            save_json(run / "dialogues" / "topic" / "no_retrieval.json",
                      {"transcript": [{"turn": turn, "user": "q", "assistant": "a"} for turn in (1, 2, 3)]})
            with patch("ragstudy.metrics.partial_evaluation", return_value=None) as partial:
                summarize(run, revision="v3")
            self.assertEqual(partial.call_args.args[-1], ASTRA)
            self.assertEqual(read_json(run / "manifest.json"), manifest)


if __name__ == "__main__":
    unittest.main()
