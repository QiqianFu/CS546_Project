"""Prepare the formal A6 blind human-review packet from saved evaluation outputs.

Run from the repository root after all 16 answers have been scored:
  python -B scripts/a6_prepare_review.py
No model is called. Existing reviewer files are never overwritten with different data.
"""
import csv
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compare.evaluate import INPUTS, load_plan, protocol_hash  # noqa: E402
from ragstudy.common import read_json, save_json  # noqa: E402

RUN = ROOT / "compare/outputs/a6-formal-20261026-v2"
EVALUATION = ROOT / "compare/evaluations/a6-formal-20261026-v1"
OUT = ROOT / "arena/reviews/a6-formal-20261026-v1"
SEED = 546
FIELDS = ("answer_id", "claim_id", "claim", "original_quote", "reviewer_name",
          "review_label", "evidence_document_ids", "evidence_quotes", "split_issue", "notes")


def preserve_json(path, value):
    if path.exists():
        if read_json(path) != value:
            raise ValueError(f"Existing review artifact changed: {path}")
        return
    save_json(path, value)


def prepare(run=RUN, evaluation=EVALUATION, out=OUT):
    run, evaluation, out = Path(run), Path(evaluation), Path(out)
    entries, provenance = load_plan(run, INPUTS, read_json(INPUTS / "manifest.json")["selected"])
    manifest = read_json(evaluation / "manifest.json")
    mapping = [{key: entry[key] for key in
                ("answer_id", "topic_id", "model_role", "model", "answer_sha256")}
               for entry in entries]
    if (manifest["source_manifest_sha256"] != provenance["source_manifest_sha256"]
            or manifest["mapping"] != mapping or manifest["protocol_sha256"] != protocol_hash()):
        raise ValueError("Evaluation and frozen source/protocol do not match")
    report = read_json(evaluation / "report.json")
    if len(entries) != 16 or any(r["status"] != "scored" for r in report["responses"]):
        raise ValueError("A6 review requires all 16 formal answers to be scored")
    claims = read_json(evaluation / "claims.json")
    if sum(r["claims"] for r in report["responses"]) != len(claims):
        raise ValueError("Claim count disagrees with response report")

    rng = random.Random(SEED)
    selected = []
    for aid in sorted({entry["answer_id"] for entry in entries}):
        pool = sorted((c for c in claims if c["answer_id"] == aid),
                      key=lambda c: int(c["claim_id"][1:]))
        selected.extend(rng.sample(pool, math.ceil(len(pool) * 0.2)))
    selected.sort(key=lambda c: (c["answer_id"], int(c["claim_id"][1:])))
    rows = [{**{field: claim[field] for field in FIELDS[:4]},
             **{field: "" for field in FIELDS[4:]}} for claim in selected]
    worksheet = out / "human_review.csv"
    if worksheet.exists():
        with worksheet.open(encoding="utf-8", newline="") as stream:
            existing = list(csv.DictReader(stream))
        if existing != rows:
            raise ValueError("Review worksheet has been edited; preserve the human judgments")

    context = {"scope": "A6 formal human spot check; no human judgments recorded yet",
               "answers": [{"answer_id": e["answer_id"], "question": e["question"],
                            "answer": e["record"]["answer"],
                            "reference_documents": e["references"]} for e in entries]}
    counts = Counter(c["model_role"] for c in claims)
    sample_counts = Counter(c["model_role"] for c in selected)
    key = {"visibility": "Coordinator only; open after independent review",
           "sampling": "seed 546; ceil(20% of claims per anonymous answer); labels ignored",
           "source_generation_manifest_sha256": provenance["source_manifest_sha256"],
           "evaluation_protocol_sha256": manifest["protocol_sha256"],
           "coverage": {role: {"sampled": sample_counts[role], "claims": counts[role]}
                        for role in ("weak", "strong")},
           "mapping": [{"answer_id": e["answer_id"], "topic_id": e["topic_id"],
                        "model_role": e["model_role"], "model": e["model"]} for e in entries],
           "sample": [{"answer_id": c["answer_id"], "claim_id": c["claim_id"],
                       "automated_label": c["label"], "automated_reason": c["reason"],
                       "automated_evidence": c["evidence"]} for c in selected]}
    instructions = """# A6 blind hand check

`human_review.csv` and `human_review_context.json` are the materials for the reviewers; they contain neither model identities nor automatic labels. `coordinator_key.json` is for the coordinator only; do not open it before your independent review is finished and saved. Answer style may still reveal which model wrote an answer, so the review is not fully blind.

While going through the CSV row by row, read the question's full answer and all reference material in the context file. Check whether each claim can be verified on its own and keeps the qualifications of the original sentence; also read the full answer to look for factual statements that were missed or split twice.

Fill in `reviewer_name` and `review_label` (S/C/U): S means the material supports the full claim, C means the material clearly contradicts it, and U means the material neither fully supports nor clearly contradicts it. U does not mean the claim is false. For S/C, put the document ID and an evidence quote that can be found word for word in `evidence_document_ids` and `evidence_quotes`; write problems with the claim split in `split_issue` and anything else in `notes`.

After the CSV is saved, the coordinator opens `coordinator_key.json`, compares it with the automatic labels, and saves the disagreements separately. The original automatic labels and the main tables do not change. An empty review sheet does not count as a completed hand check.

Sampling rule: fixed random seed 546; without looking at the automatic labels, take `ceil(20%)` of the claims of each anonymous answer. All 16 answers were scored, so each model's sample is at least 20% of its claims.
"""
    out.mkdir(parents=True, exist_ok=True)
    preserve_json(out / "human_review_context.json", context)
    preserve_json(out / "coordinator_key.json", key)
    readme = out / "README.md"
    if readme.exists() and readme.read_text(encoding="utf-8") != instructions:
        raise ValueError("Existing reviewer instructions changed")
    if not readme.exists():
        readme.write_text(instructions, encoding="utf-8")
    if not worksheet.exists():
        with worksheet.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    return key["coverage"]


if __name__ == "__main__":
    print(json.dumps(prepare(), ensure_ascii=False, indent=2))
