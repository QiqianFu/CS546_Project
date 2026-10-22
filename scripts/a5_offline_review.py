"""Replay the saved one-topic trial without model calls and prepare blind review forms.

This validates saved model outputs; it never generates replacement answers or labels.
Run from any directory: python -B scripts/a5_offline_review.py
"""
import argparse
import csv
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compare.evaluate import Judge, evaluate, load_plan, INPUTS, protocol_hash  # noqa: E402
from ragstudy.cli import run_lock  # noqa: E402

RUN = ROOT / "compare/outputs/trial-20261020-v2"
CACHE = ROOT / "compare/evaluations/trial-20261020-v2-a4-v2"
REVIEW = ROOT / "arena/reviews/a5-20261022"


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def hashes():
    roots = [INPUTS, RUN, ROOT / "compare/evaluations/trial-20261020-v2-a4-v1", CACHE]
    files = {p for base in roots for p in base.rglob("*") if p.is_file() and p.name != ".lock"}
    files.update(ROOT / name for name in (
        "compare/generate.py", "compare/evaluate.py", "compare/prompts/generation.txt",
        "compare/prompts/decompose.txt", "compare/prompts/judge.txt", "ragstudy/clients.py",
        "ragstudy/common.py", "ragstudy/cli.py", "ragstudy/metrics.py"))
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(files)}


def prepare_review():
    # Sample by anonymous answer, without inspecting the original labels or reasons.
    claims = json.loads((CACHE / "claims.json").read_text(encoding="utf-8"))
    entries, _ = load_plan(RUN, INPUTS)
    rng = random.Random(546)
    sample = []
    for aid in sorted({c["answer_id"] for c in claims}):
        pool = sorted((c for c in claims if c["answer_id"] == aid), key=lambda c: int(c["claim_id"][1:]))
        sample.extend(rng.sample(pool, math.ceil(len(pool) * 0.2)))
    sample.sort(key=lambda c: (c["answer_id"], int(c["claim_id"][1:])))

    # A rerun must never replace a reviewer-completed form.
    worksheet = REVIEW / "human_review.csv"
    fields = ["answer_id", "claim_id", "claim", "original_quote", "reviewer_name",
              "review_label", "evidence_document_ids", "evidence_quotes", "notes"]
    expected = [{**{k: c[k] for k in fields[:4]}, **{k: "" for k in fields[4:]}} for c in sample]
    if worksheet.exists():
        with worksheet.open(encoding="utf-8", newline="") as stream:
            previous = list(csv.DictReader(stream))
        if previous != expected:
            raise ValueError("Review form already contains changes; preserve it and choose a separate review revision")
    REVIEW.mkdir(parents=True, exist_ok=True)
    with worksheet.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(expected)

    save(REVIEW / "human_review_context.json", {
        "scope": "One-topic trial only; blind review preparation, no completed human reviews",
        "answers": [{"answer_id": e["answer_id"], "question": e["question"],
                     "answer": e["record"]["answer"], "reference_documents": e["references"]}
                    for e in entries]})
    save(REVIEW / "coordinator_key.json", {
        "visibility": "Coordinator only; do not show before independent labeling",
        "sampling": "seed 546; ceil(20% of each answer's claims); no label-dependent selection",
        "trial_only": True,
        "mapping": [{"answer_id": e["answer_id"], "model_role": e["model_role"], "model": e["model"]}
                    for e in entries],
        "sample": [{"answer_id": c["answer_id"], "claim_id": c["claim_id"],
                    "automated_label": c["label"], "automated_reason": c["reason"]} for c in sample]})
    instructions = """# A5 trial review materials

This package prepares independent human review; it does not contain completed human judgments.
The sample covers 5 of R001's 23 claims and 4 of R002's 18 claims. It was selected
with seed 546 using ceil(20%) per answer, without filtering on the automatic labels.
This is a one-topic trial, not the formal experiment's human-review requirement.

Give the reviewer `human_review.csv` and `human_review_context.json` first. Keep
`coordinator_key.json` separate until independent labels are recorded. The worksheet
and context omit model roles and original automatic labels. Answer style may still
reveal identity, so blinding is incomplete.

For each sampled claim, read its original answer and all supplied references. Record
reviewer name, S/C/U, and exact document IDs and quotes for S/C. Use U when the full
claim is neither established nor explicitly contradicted; U does not mean false.
Also inspect the complete answers for omitted facts, altered qualifications, combined
claims, and overlapping causal assertions; record disagreements in notes.

After independent review, compare with the coordinator key and log discrepancies in
a separate file. Preserve the automatic labels and original reports. A rerun of the
helper refuses to overwrite a changed review form.

Regenerate an untouched package from the repository root with:

```bash
python -B scripts/a5_offline_review.py
```

The helper prohibits model subprocess calls and aborts if an exact validated stage
cache is unavailable. It uses real saved outputs, not synthetic model responses.
"""
    (REVIEW / "README.md").write_text(instructions, encoding="utf-8")
    return len(sample)


def resolve_output(value):
    out = (ROOT / value).resolve()
    base = (ROOT / "compare/evaluations").resolve()
    out.relative_to(base)
    if out == base:
        raise ValueError("Choose a named replay directory below compare/evaluations")
    originals = (CACHE.resolve(), (ROOT / "compare/evaluations/trial-20261020-v2-a4-v1").resolve())
    for original in originals:
        if out == original or original in out.parents or out in original.parents:
            raise ValueError("Replay output must not overlap an original evaluation")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("compare/evaluations/a5-cache-replay-20261022"))
    args = parser.parse_args()
    out = resolve_output(args.out)
    before = hashes()
    with run_lock(out), patch("compare.evaluate.subprocess.run", side_effect=RuntimeError(
            "Cache-only replay attempted a model call; no subprocess was started")) as calls:
        report = evaluate(RUN, out, judge=Judge(reuse_from=CACHE))
        calls.assert_not_called()
    # Use LF record separators in new replay files for a portable Git patch.
    # Re-read CSV records so any newlines inside quoted fields remain intact.
    for path in out.glob("*.csv"):
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        with path.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream, lineterminator="\n").writerows(rows)
    expected = json.loads((CACHE / "report.json").read_text(encoding="utf-8"))
    if report != expected:
        raise ValueError("Replay differs from the frozen saved report")
    if hashes() != before:
        raise ValueError("An original source or experiment artifact changed")
    sample_size = prepare_review()
    checks = {
        "scope": "Existing one-topic trial; not new generation or formal results",
        "source_run": RUN.relative_to(ROOT).as_posix(),
        "source_cache": CACHE.relative_to(ROOT).as_posix(),
        "replay_output": out.relative_to(ROOT).as_posix(),
        "protocol_sha256": protocol_hash(),
        "source_artifacts_unchanged": True, "report_exactly_matches_original": True,
        "new_model_subprocess_calls": 0,
        "human_review_rows_prepared": sample_size, "human_reviews_completed": 0,
        "groups": report["groups"],
        "protected_source_sha256": before}
    save(REVIEW / "checks.json", checks)
    print(json.dumps({k: v for k, v in checks.items() if k != "protected_source_sha256"}, indent=2))


if __name__ == "__main__":
    main()
