"""Offline A6 preflight and formal-review preparation. Never calls a model.

python -B scripts/a6_prepare.py
python -B scripts/a6_prepare.py --formal-review --run ... --evaluation ... --out ...
"""
import argparse
import csv
import io
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compare.evaluate import (INPUTS, JUDGE, check_decomposition, check_judgments,
                              load_plan, protocol_hash, text_hash)  # noqa: E402
from compare.generate import MAX_ATTEMPTS, MODELS  # noqa: E402
from ragstudy.clients import inspect_events  # noqa: E402
from ragstudy.common import canonical, digest, read_json  # noqa: E402

TOPICS = ["alce_eli5_" + str(i) for i in (611, 750, 777, 909, 512, 18, 627, 363)]
FORMAL_RUN = "compare/outputs/a6-main-20261026-v1"
FORMAL_EVALUATION = "compare/evaluations/a6-main-20261026-v1"
SOURCE_RUN = "compare/outputs/a5-live-alce_eli5_750-v1"
SOURCE_EVALUATION = "compare/evaluations/a5-live-alce_eli5_750-v1"


def audit_saved(run, evaluation, expected_topics):
    """Validate only saved stages, never fall back to a live Judge or export."""
    entries, provenance = load_plan(run, INPUTS, topic_ids=expected_topics)
    manifest = read_json(Path(evaluation) / "manifest.json")
    if manifest["judge"] != JUDGE:
        raise ValueError("Saved judge configuration differs from the agreed model")
    mapping = [{k: e[k] for k in ("answer_id", "topic_id", "model_role", "model", "answer_sha256")} for e in entries]
    if manifest["mapping"] != mapping or manifest["source_manifest_sha256"] != provenance["source_manifest_sha256"]:
        raise ValueError("Saved source mapping differs")
    report = read_json(Path(evaluation) / "report.json")
    exported = read_json(Path(evaluation) / "claims.json")
    validated = []
    for entry in entries:
        if entry["record"] is None:
            raise ValueError("A formal review requires all expected answers")
        base = Path(evaluation) / "stages" / entry["answer_id"]
        atoms_input = read_json(base / "decompose/input.json")
        atoms = read_json(base / "decompose/result.json")
        if atoms["fingerprint"] != digest(atoms_input) or atoms_input["judge"] != JUDGE:
            raise ValueError("Decomposition fingerprint differs")
        data = {"answer_id": entry["answer_id"], "question": entry["question"], "answer": entry["record"]["answer"]}
        if atoms_input["data"] != data:
            raise ValueError("Saved decomposition input differs from answer")
        check_decomposition(atoms["output"], entry["record"]["answer"])
        claims = atoms["output"]["claims"]
        labels = {"judgments": []}
        if claims:
            label_input = read_json(base / "judge/input.json")
            label_result = read_json(base / "judge/result.json")
            if label_result["fingerprint"] != digest(label_input) or label_input["judge"] != JUDGE:
                raise ValueError("Judgment fingerprint differs")
            if label_input["data"] != {**data, "claims": claims, "reference_documents": entry["references"]}:
                raise ValueError("Saved judgment input differs from references")
            labels = label_result["output"]
        check_judgments(labels, claims, entry["references"])
        by_id = {j["id"]: j for j in labels["judgments"]}
        for claim in claims:
            j = by_id[claim["id"]]
            validated.append({"answer_id": entry["answer_id"], "topic_id": entry["topic_id"],
                "model_role": entry["model_role"], "model": entry["model"], "claim_id": claim["id"],
                "claim": claim["text"], "original_quote": claim["quote"], "label": j["label"],
                "reason": j["reason"], "evidence": canonical(j["evidence"])})
    if validated != exported:
        raise ValueError("Exported claims differ from validated cached stages")
    for role in ("weak", "strong"):
        group = next(g for g in report["groups"] if g["model_role"] == role)
        rows = [c for c in validated if c["model_role"] == role]
        if group["expected"] != len(expected_topics) or group["scored"] != len(expected_topics) or group["failed"] or group["missing"]:
            raise ValueError("Report is incomplete")
        if group["claims"] != len(rows) or any(group[k] != sum(c["label"] == k for c in rows) for k in ("S", "C", "U")):
            raise ValueError("Summary counts differ from claims")
    attempts = [read_json(p) for p in Path(evaluation).rglob("attempt-*.json")]
    for attempt in attempts:
        if attempt.get("success"):
            inspect_events(attempt["events"])
    return entries, validated, {"answers": len(entries), "claims": len(validated),
        "labels": {k: sum(c["label"] == k for c in validated) for k in ("S", "C", "U")},
        "failed_stage_attempts": sum(not a.get("success") for a in attempts),
        "report_sha256": text_hash(Path(evaluation) / "report.json"), "model_calls": 0}


def preflight():
    manifest = read_json(INPUTS / "manifest.json")
    topics = read_json(INPUTS / "topics.json")
    if manifest["selected"] != TOPICS or [t["id"] for t in topics] != TOPICS:
        raise ValueError("Frozen eight-topic selection changed")
    for name, expected in manifest["output_sha256"].items():
        if text_hash(INPUTS / name) != expected:
            raise ValueError("Frozen input hash differs: " + name)
    if text_hash(ROOT / "compare/prompts/generation.txt") != manifest["prompt_sha256"]:
        raise ValueError("Frozen generation prompt differs")
    _, _, source = audit_saved(ROOT / SOURCE_RUN, ROOT / SOURCE_EVALUATION, ["alce_eli5_750"])
    for name in (FORMAL_RUN, FORMAL_EVALUATION):
        if (ROOT / name).exists():
            raise ValueError("Planned formal directory already exists; choose and record a new revision")
    topic_args = " ".join(TOPICS)
    return {"scope": "A6 offline preparation only; no formal generation, labels or human reviews",
        "executor": "Zhe", "relay_source": "archive/arena/handoffs/2026-10-26-a5-consolidated.zh-CN.md",
        "base_commit": "8f4aa309dcf0cf05211fe4a688b0858a4130b5ee", "topics": TOPICS,
        "inputs_sha256": manifest["output_sha256"], "protocol_sha256": protocol_hash(),
        "generation_script_sha256": text_hash(ROOT / "compare/generate.py"),
        "models": MODELS, "judge": JUDGE, "a5_saved_checks": source,
        "planned_run": FORMAL_RUN, "planned_evaluation": FORMAL_EVALUATION,
        "expected_answers": 16, "initial_generation_calls": 16, "initial_judge_stage_calls_up_to": 32,
        "single_pass_attempt_upper_bound": 16 * MAX_ATTEMPTS + 32 * JUDGE["max_attempts"],
        "authorization": "Formal paid calls require explicit confirmation before these commands are executed",
        "commands_after_authorization_only": [
            f"python -B compare/generate.py --run {FORMAL_RUN} --topics {topic_args} --models weak strong",
            f"python -B compare/evaluate.py --run {FORMAL_RUN} --out {FORMAL_EVALUATION} --topics {topic_args}"],
        "notes": ["Generate all 16 answers afresh; never reuse A4/A5 trial answers as formal answers.",
                  "Explicitly list all eight expected topics, so wholly missing topics are not silently omitted.",
                  "The generation script resets failed-attempt counters on a new invocation; do not retry indefinitely.",
                  "Each model requires at least 20% actual human review; blank forms and agent checks do not satisfy it."]}


def review_package(entries, claims):
    expected_pairs = {(tid, role) for tid in TOPICS for role in ("weak", "strong")}
    if ({(e["topic_id"], e["model_role"]) for e in entries} != expected_pairs or len(entries) != 16
            or len({e["answer_id"] for e in entries}) != 16 or any(e["record"] is None for e in entries)):
        raise ValueError("Formal review requires eight topics and sixteen answers")
    rng = random.Random(546)
    sample = []
    for entry in sorted(entries, key=lambda e: e["answer_id"]):
        pool = sorted((c for c in claims if c["answer_id"] == entry["answer_id"]), key=lambda c: c["claim_id"])
        sample.extend(rng.sample(pool, math.ceil(len(pool) * .2)))
    sample.sort(key=lambda c: (c["answer_id"], c["claim_id"]))
    fields = ["answer_id", "claim_id", "claim", "original_quote", "reviewer_name", "review_label",
              "evidence_document_ids", "evidence_quotes", "notes"]
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows({**{k: c[k] for k in fields[:4]}, **{k: "" for k in fields[4:]}} for c in sample)
    return {"human_review.csv": stream.getvalue(),
        "human_review_context.json": {"scope": "A6 formal independent review; labels not yet completed",
            "answers": [{"answer_id": e["answer_id"], "question": e["question"], "answer": e["record"]["answer"],
                         "reference_documents": e["references"]} for e in entries]},
        "coordinator_key.json": {"visibility": "Coordinator only; withhold until independent labeling",
            "sampling": "seed 546; ceil(20%) per answer, guaranteeing at least 20% per model; no label filtering",
            "mapping": [{k: e[k] for k in ("answer_id", "model_role", "model")} for e in entries],
            "sample": [{k: c[k] for k in ("answer_id", "claim_id", "label", "reason")} for c in sample]},
        "review_status.json": {"human_reviews_completed": 0, "sample_size": len(sample),
            "per_model_required": {role: math.ceil(sum(c["model_role"] == role for c in claims) * .2) for role in ("weak", "strong")},
            "per_model_prepared": {role: sum(c["model_role"] == role for c in sample) for role in ("weak", "strong")},
            "zero_claim_answers": [e["answer_id"] for e in entries if not any(c["answer_id"] == e["answer_id"] for c in claims)]}}


def write_package(out, package):
    out = Path(out).resolve()
    allowed = (ROOT / "arena/reviews").resolve()
    if out == allowed or allowed not in out.parents:
        raise ValueError("Write only to a named directory below arena/reviews")
    rendered = {name: value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2) + "\n"
                for name, value in package.items()}
    for name, content in rendered.items():
        path = out / name
        if path.exists() and path.read_text(encoding="utf-8") != content:
            raise ValueError("Existing package changed; preserve reviewer edits and choose a new directory")
    out.mkdir(parents=True, exist_ok=True)
    for name, content in rendered.items():
        if not (out / name).exists():
            (out / name).write_text(content, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "arena/reviews/a6-20261026")
    parser.add_argument("--formal-review", action="store_true")
    parser.add_argument("--run", type=Path, default=ROOT / FORMAL_RUN)
    parser.add_argument("--evaluation", type=Path, default=ROOT / FORMAL_EVALUATION)
    args = parser.parse_args()
    if args.formal_review:
        entries, claims, checks = audit_saved(args.run, args.evaluation, TOPICS)
        package = {**review_package(entries, claims), "formal_checks.json": checks}
    else:
        package = {"preflight.json": preflight()}
    write_package(args.out, package)
    print("Offline package ready; no model calls and no completed human reviews claimed.")


if __name__ == "__main__":
    main()
