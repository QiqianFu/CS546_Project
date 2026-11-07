"""Validate submitted A6 reviews and compare them with the saved automatic labels.

No model calls, reviewer edits, or changes to the automatic evaluation are made.
"""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "review"))
from server import ReviewStore  # noqa: E402

EVALUATION = ROOT / "compare/evaluations/a6-formal-20261026-v1"
REVIEW = ROOT / "arena/reviews/a6-formal-20261026-v1"
OUT = ROOT / "reports/a6-formal-20261026"
LABELS = ("S", "C", "U")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference_only(claim):
    evidence = json.loads(claim["evidence"])
    return claim["label"] in {"S", "C"} and bool(evidence) and all(
        item["document_id"] == "alce_reference" for item in evidence
    )


def compare(rows):
    """Return totals for passage-comparable rows; report abstentions separately."""
    eligible = [r for r in rows if not r["reference_only"]]
    scored = [r for r in eligible if r["human_label"] in LABELS]
    matrix = {a: {h: sum(r["automated_label"] == a and r["human_label"] == h
                     for r in scored) for h in LABELS} for a in LABELS}
    return {
        "sampled": len(rows),
        "reference_only_sampled": len(rows) - len(eligible),
        "abstained": sum(r["human_label"] == "ABSTAIN" for r in eligible),
        "comparable_scored": len(scored),
        "agreed": sum(r["automated_label"] == r["human_label"] for r in scored),
        "disagreed": sum(r["automated_label"] != r["human_label"] for r in scored),
        "agreement": (sum(r["automated_label"] == r["human_label"] for r in scored) / len(scored)
                      if scored else None),
        "matrix_automated_rows_human_columns": matrix,
        "human_labels": dict(Counter(r["human_label"] for r in scored)),
        "automated_labels": dict(Counter(r["automated_label"] for r in scored)),
    }


def main():
    store = ReviewStore()
    coordinator = read_json(REVIEW / "coordinator_key.json")
    claims = read_json(EVALUATION / "claims.json")
    by_key = {(c["answer_id"], c["claim_id"]): c for c in claims}
    sample_key = {(c["answer_id"], c["claim_id"]): c for c in coordinator["sample"]}
    assert len(by_key) == len(claims) == 284
    assert len(sample_key) == len(coordinator["sample"]) == len(store.items) == 65
    assert sample_key.keys() == {(i["answer_id"], i["claim_id"]) for i in store.items.values()}
    for key, item in sample_key.items():
        source = by_key[key]
        assert item["automated_label"] == source["label"]
        assert item["automated_reason"] == source["reason"]
        assert item["automated_evidence"] == source["evidence"]
    mapping = {m["answer_id"]: m for m in coordinator["mapping"]}
    assert len(mapping) == 16
    assert sum(reference_only(c) for c in claims) == 6

    rows = []
    submission_hashes = {}
    for name in store.names():
        path = store.path(name)
        submission = store.load(name)
        tasks = {t["key"]: t for t in store.tasks(name)}
        results = submission["results"]
        assert submission["reviewer"] == name
        assert submission["review_set"] == REVIEW.name
        assert submission["assignment_sha256"] == store.assignment_sha256
        assert set(results) == set(tasks), f"{name}: missing or extra review keys"
        submission_hashes[name] = sha256(path)
        for key, raw in results.items():
            validated = store.validate(name, {**raw, "key": key})
            assert raw["answer_id"] == validated["answer_id"]
            assert raw["claim_id"] == validated["claim_id"]
            assert raw["label"] == validated["label"]
            assert raw["evidence"] == validated["evidence"]
            task = tasks[key]
            claim = by_key[(task["answer_id"], task["claim_id"])]
            role = mapping[task["answer_id"]]["model_role"]
            assert role == claim["model_role"]
            assert task["topic_id"] == claim["topic_id"]
            rows.append({
                "reviewer": name, "topic_id": task["topic_id"], "model_role": role,
                "answer_id": task["answer_id"], "claim_id": task["claim_id"],
                "claim": claim["claim"], "automated_label": claim["label"],
                "human_label": raw["label"], "reference_only": reference_only(claim),
                "automated_reason": claim["reason"], "automated_evidence": claim["evidence"],
                "human_evidence": json.dumps(raw["evidence"], ensure_ascii=False),
            })
    rows.sort(key=lambda r: (r["answer_id"], int(r["claim_id"][1:])))
    assert len(rows) == 65
    assert Counter(r["model_role"] for r in rows) == {"weak": 33, "strong": 32}
    totals = compare(rows)
    result = {
        "scope": "A6 human review compared with automatic labels; human evidence limited to passages 1-5",
        "sources": {
            "automatic_claims_sha256": sha256(EVALUATION / "claims.json"),
            "coordinator_key_sha256": sha256(REVIEW / "coordinator_key.json"),
            "assignment_sha256": store.assignment_sha256,
            "submissions_sha256": submission_hashes,
        },
        "all_automatic_claims": len(claims),
        "all_reference_only_sc": sum(reference_only(c) for c in claims),
        "by_model": {role: compare([r for r in rows if r["model_role"] == role])
                     for role in ("weak", "strong")},
        "overall": totals,
        "disagreements": [f"{r['answer_id']}/{r['claim_id']}" for r in rows
                          if not r["reference_only"] and r["human_label"] in LABELS
                          and r["automated_label"] != r["human_label"]],
        "abstentions": [f"{r['answer_id']}/{r['claim_id']}" for r in rows
                        if r["human_label"] == "ABSTAIN"],
        "reference_only_sampled": [f"{r['answer_id']}/{r['claim_id']}" for r in rows
                                   if r["reference_only"]],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "human_comparison.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    with (OUT / "human_comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
