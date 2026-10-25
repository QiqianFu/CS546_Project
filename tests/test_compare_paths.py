"""A4 portability repair: immutable semantics, portable provenance, offline resume."""
import json
import re
import tempfile
import unittest
from pathlib import Path, PurePosixPath, PureWindowsPath
from unittest.mock import patch

from compare.evaluate import (ROOT, INPUTS, Judge, evaluate, load_plan, portable_attempt,
                              protocol_hash, relative_id)
from ragstudy.common import digest, read_json


BASE = ROOT / "compare/evaluations"
EXPECTED_SEMANTICS = {
    "trial-20261020-v2-a4-v1": "0a0bac4491d2c561c6402b7bd67725d395367c67e396aa499ec937c404d89797",
    "trial-20261020-v2-a4-v2": "ff27035e67941edd44166a879264a68ba1579c2e29d7e53d9aa627f51aaf624a",
}


def semantic_snapshot(base):
    def scrub(value):
        if isinstance(value, dict):
            return {k: scrub(v) for k, v in value.items()
                    if k not in {"command", "reuse_from", "reused_from", "protocol_sha256"}}
        if isinstance(value, list):
            return [scrub(v) for v in value]
        return value
    return digest({p.relative_to(base).as_posix(): scrub(read_json(p)) if p.suffix == ".json"
                   else p.read_text(encoding="utf-8")
                   for p in base.rglob("*") if p.is_file() and p.name != ".lock"})


class PortableEvaluationTests(unittest.TestCase):
    def test_windows_posix_ids_and_newlines_produce_same_protocol_digest(self):
        windows = {r"compare\evaluate.py": "alpha\r\nbeta\r", r"compare\prompts\judge.txt": "gamma\r\n"}
        posix = {"compare/evaluate.py": "alpha\nbeta\n", "compare/prompts/judge.txt": "gamma\n"}
        self.assertEqual(protocol_hash(windows), protocol_hash(posix))
        self.assertNotEqual(protocol_hash(posix), protocol_hash({**posix, "compare/evaluate.py": "changed"}))
        with self.assertRaises(ValueError):
            protocol_hash({"compare/evaluate.py": "a", r"compare\evaluate.py": "b"})

    def test_protocol_digest_is_independent_of_checkout_root(self):
        names = ["compare/evaluate.py", "compare/generate.py", "ragstudy/clients.py",
                 "ragstudy/common.py", "ragstudy/cli.py", "ragstudy/metrics.py",
                 "compare/prompts/decompose.txt", "compare/prompts/judge.txt"]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in names:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                text = (ROOT / name).read_text(encoding="utf-8")
                target.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
            expected = protocol_hash()
            with patch("compare.evaluate.ROOT", root):
                self.assertEqual(protocol_hash(), expected)

    def test_relative_identifiers_reject_absolute_and_escape_paths(self):
        self.assertEqual(relative_id(r"compare\evaluations\trial"), "compare/evaluations/trial")
        for invalid in ("/tmp/run", r"D:\private\run", r"\\server\share\run", "../run", "D:run"):
            with self.assertRaises(ValueError):
                relative_id(invalid)

    def test_attempt_paths_are_portable_for_windows_and_posix_runtime(self):
        directory = ROOT / "compare/evaluations/fixture/stages/R001/judge"
        for runtime in (r"D:\private\compare-eval-fixture", "/tmp/compare-eval-fixture"):
            cls = PureWindowsPath if ":" in runtime else PurePosixPath
            source = cls(runtime)
            command = ["codex", "--cd", str(source), "--output-last-message", str(source / "answer.json"),
                       "-c", "model_instructions_file=" + json.dumps(str(source / "instructions.txt"))]
            record = {"command": command, "stderr": str(source / "schema.json"),
                      "events": "", "output_text": "semantic output stays exactly unchanged"}
            result = portable_attempt(record, runtime, directory)
            self.assertEqual(result["output_text"], record["output_text"])
            self.assertEqual(result["command"][2], "compare/evaluations/fixture/stages/R001/judge/runtime")
            self.assertNotRegex(json.dumps(result), r"[A-Za-z]:|/tmp/")
            self.assertNotIn("\\", result["command"][4])
            self.assertNotIn("\\", result["command"][-1])

    def test_committed_artifacts_have_no_absolute_local_paths(self):
        local = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]|(?<![A-Za-z0-9:])/(?:Users|home|tmp|var|private)/")
        def check_strings(value):
            if isinstance(value, dict):
                for v in value.values():
                    check_strings(v)
            elif isinstance(value, list):
                for v in value:
                    check_strings(v)
            elif isinstance(value, str):
                self.assertFalse(PurePosixPath(value).is_absolute())
        for name in EXPECTED_SEMANTICS:
            for path in (BASE / name).rglob("*.json"):
                with self.subTest(path=path.relative_to(ROOT).as_posix()):
                    self.assertIsNone(local.search(path.read_text(encoding="utf-8")))
                value = read_json(path)
                check_strings(value)
                if not isinstance(value, dict):
                    continue
                for key in ("reuse_from", "reused_from"):
                    if value.get(key):
                        self.assertEqual(relative_id(value[key]), value[key])
                        self.assertTrue((ROOT / value[key]).exists())

    def test_labels_raw_model_outputs_and_all_reports_are_unchanged(self):
        for name, expected in EXPECTED_SEMANTICS.items():
            self.assertEqual(semantic_snapshot(BASE / name), expected)

    def test_existing_cache_resumes_without_calls_or_disk_mutation(self):
        out = BASE / "trial-20261020-v2-a4-v2"
        self.assertEqual(read_json(out / "manifest.json")["protocol_sha256"],
                         "d2b70a4ae43581a8687553028ccd91258836cbb4094129df1357c1f21eb638e4")
        self.assertNotEqual(read_json(out / "manifest.json")["protocol_sha256"], protocol_hash())
        original = semantic_snapshot(out)
        scratch = ROOT / "work"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            new_out = Path(temporary) / "replay"
            with patch("compare.evaluate.subprocess.run", side_effect=AssertionError("No model calls")) as calls:
                report = evaluate(ROOT / "compare/outputs/trial-20261020-v2", new_out,
                                  judge=Judge(reuse_from=out))
                calls.assert_not_called()
            self.assertEqual(report, read_json(out / "report.json"))
            self.assertEqual(read_json(new_out / "manifest.json")["protocol_sha256"], protocol_hash())
        self.assertEqual(semantic_snapshot(out), original)
        entries, _ = load_plan(ROOT / "compare/outputs/trial-20261020-v2", INPUTS)
        self.assertEqual([e["answer_id"] for e in entries], ["R001", "R002"])


if __name__ == "__main__":
    unittest.main()
