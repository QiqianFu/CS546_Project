import argparse
import fcntl
import json
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path

from .clients import CodexJudge, DeepSeek
from .common import ROOT, load_key, read_json, redact, save_json
from .data import import_alce, import_benchmark, prepare_topics, validate_topics
from .metrics import summarize
from .pipeline import benchmark, evaluate, generate
from .schemas import SMOKE


@contextmanager
def run_lock(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("Another process is already using this run directory") from exc
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def main():
    parser = argparse.ArgumentParser(description="CS546: DeepSeek generation + Codex Luna medium evaluation")
    parser.add_argument("--config", default=str(ROOT / "config.json"))
    sub = parser.add_subparsers(dest="command", required=True)
    doctor = sub.add_parser("doctor", help="Check dependencies; optional tiny live calls")
    doctor.add_argument("--live", action="store_true")
    doctor.add_argument("--out", default="work/doctor")
    imp = sub.add_parser("import-alce", help="Import candidates from an ALCE ELI5 JSON file")
    imp.add_argument("source")
    imp.add_argument("--out", required=True)
    imp.add_argument("--count", type=int, default=10)
    prep = sub.add_parser("prepare", help="Use Luna to select frozen source bundles and follow-up questions")
    prep.add_argument("candidates")
    prep.add_argument("--out", required=True)
    prep.add_argument("--logs", default="work/prepare")
    check = sub.add_parser("validate-topics")
    check.add_argument("topics")
    gen = sub.add_parser("generate")
    gen.add_argument("topics")
    gen.add_argument("--run", required=True)
    gen.add_argument("--purpose", choices=["smoke", "pilot", "main"], default="pilot")
    gen.add_argument("--conditions", nargs="+")
    gen.add_argument("--max-new-responses", type=int)
    ev = sub.add_parser("evaluate")
    ev.add_argument("--run", required=True)
    ev.add_argument("--max-dialogues", type=int)
    ev.add_argument("--revision", default="v1")
    ev.add_argument("--reuse-revision", help="Reuse only fingerprint-identical valid stages from this earlier revision")
    report = sub.add_parser("summarize")
    report.add_argument("--run", required=True)
    report.add_argument("--revision", default="v1")
    impb = sub.add_parser("import-benchmark")
    impb.add_argument("source")
    impb.add_argument("--kind", choices=["halueval", "diahalu"], required=True)
    impb.add_argument("--out", required=True)
    impb.add_argument("--count", type=int, default=100)
    bench = sub.add_parser("benchmark")
    bench.add_argument("examples")
    bench.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        config = read_json(args.config)
        for name in ("count", "max_new_responses", "max_dialogues"):
            if hasattr(args, name) and getattr(args, name) is not None and getattr(args, name) < 1:
                raise ValueError(f"{name} must be positive")
        if args.command == "doctor":
            report = {"curl": shutil.which("curl"), "codex": shutil.which(config["judge"]["executable"]),
                      "generation_model": config["generator"]["model"], "judge": config["judge"]["model"],
                      "reasoning_effort": config["judge"]["reasoning_effort"], "key_present": bool(load_key())}
            if not report["curl"] or not report["codex"]:
                raise ValueError("curl/codex missing from PATH")
            if args.live:
                result = DeepSeek(config["generator"]).complete([{"role": "user", "content": "Reply exactly OK."}], Path(args.out) / "deepseek")
                report["deepseek_live"] = {"text": result["text"], "returned_model": result["returned_model"]}
                report["codex_live"] = CodexJudge(config["judge"]).call("smoke", {}, SMOKE, Path(args.out) / "codex")
        elif args.command == "import-alce":
            report = {"imported": len(import_alce(args.source, args.out, args.count, config["experiment"]["seed"]))}
        elif args.command == "prepare":
            if Path(args.out).exists():
                raise ValueError("Output already exists; choose a new topics file")
            topics = prepare_topics(read_json(args.candidates), CodexJudge(config["judge"]), args.logs)
            save_json(args.out, topics)
            report = {"prepared": len(topics), "output": args.out}
        elif args.command == "validate-topics":
            report = {"valid_topics": len(validate_topics(read_json(args.topics)))}
        elif args.command == "generate":
            with run_lock(args.run):
                report = generate(read_json(args.topics), config, args.run, args.conditions, args.max_new_responses, args.purpose)
        elif args.command == "evaluate":
            with run_lock(args.run):
                report = evaluate(args.run, max_dialogues=args.max_dialogues, revision=args.revision, reuse_revision=args.reuse_revision)
            if report["failures"]:
                print(json.dumps(report, ensure_ascii=False, indent=2))
                sys.exit(1)
        elif args.command == "summarize":
            with run_lock(args.run):
                result = summarize(args.run, revision=args.revision)
                report = {"scored_dialogues": result["scored_dialogues"], "expected_dialogues": result["expected_dialogues"],
                          "report": str(Path(args.run) / "summary" / args.revision / "REPORT.md")}
        elif args.command == "import-benchmark":
            report = {"examples": len(import_benchmark(args.source, args.kind, args.out, args.count, config["experiment"]["seed"]))}
        else:
            with run_lock(args.out):
                report = benchmark(args.examples, args.out, CodexJudge(config["judge"]))
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (Exception, KeyboardInterrupt) as exc:
        print("Error: " + redact(str(exc)), file=sys.stderr)
        sys.exit(1)
