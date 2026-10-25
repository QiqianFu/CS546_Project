"""Validate the saved A5 one-topic run without calling any model."""

import csv
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compare.evaluate import INPUTS, load_plan  # noqa: E402
from ragstudy.clients import inspect_events  # noqa: E402

RUN = ROOT / "compare/outputs/a5-live-alce_eli5_750-v1"
EVALUATION = ROOT / "compare/evaluations/a5-live-alce_eli5_750-v1"
REVIEW = ROOT / "arena/reviews/a5-20261025/live-trial"
OUT = ROOT / "arena/reviews/a5-20261025/live-checks.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    entries, provenance = load_plan(RUN, INPUTS)
    generation = read(RUN / "manifest.json")
    evaluation = read(EVALUATION / "manifest.json")
    claims = read(EVALUATION / "claims.json")
    report = read(EVALUATION / "report.json")
    expected_mapping = [{key: entry[key] for key in
                         ("answer_id", "topic_id", "model_role", "model", "answer_sha256")}
                        for entry in entries]
    assert evaluation["mapping"] == expected_mapping
    assert evaluation["source_manifest_sha256"] == provenance["source_manifest_sha256"]
    assert set(generation["models"]) == {"weak", "strong"}
    assert len(entries) == 2 and {entry["topic_id"] for entry in entries} == {"alce_eli5_750"}
    for entry in entries:
        record = entry["record"]
        assert record["returned_model"] == entry["model"]
        assert record["attempt"] == 1 and not record["previous_failures"]
        assert record["citation_markers"] == 0 and record["usage"] is not None

    by_answer = {entry["answer_id"]: entry for entry in entries}
    labels = Counter()
    per_answer = Counter()
    evidence_quotes = 0
    for claim in claims:
        entry = by_answer[claim["answer_id"]]
        assert claim["original_quote"] in entry["record"]["answer"]
        assert claim["model_role"] == entry["model_role"]
        assert claim["model"] == entry["model"]
        assert claim["label"] in {"S", "C", "U"}
        evidence = json.loads(claim["evidence"])
        docs = {doc["id"]: doc for doc in entry["references"]}
        if claim["label"] in {"S", "C"}:
            assert evidence
            for item in evidence:
                doc = docs[item["document_id"]]
                assert item["quote"] and any(item["quote"] in doc.get(field, "")
                                             for field in ("text", "title"))
                evidence_quotes += 1
        else:
            assert not evidence
        labels[claim["label"]] += 1
        per_answer[claim["answer_id"]] += 1
    for group in report["groups"]:
        rows = [claim for claim in claims if claim["model_role"] == group["model_role"]]
        assert group["expected"] == group["scored"] == 1
        assert group["failed"] == group["missing"] == 0
        assert group["claims"] == len(rows)
        assert all(group[label] == sum(claim["label"] == label for claim in rows)
                   for label in ("S", "C", "U"))
    assert report["C_quantitative_comparison"] is False

    stage_inputs = sorted((EVALUATION / "stages").rglob("input.json"))
    stage_results = sorted((EVALUATION / "stages").rglob("result.json"))
    attempts = sorted((EVALUATION / "stages").rglob("attempt-*.json"))
    assert len(stage_inputs) == len(stage_results) == len(attempts) == 4
    assert all(read(path).get("success") is True for path in attempts)
    for path in attempts:
        inspect_events(read(path)["events"])
    forbidden = ("model_role", "qwen-flash", "gpt-5.6-sol", "DASHSCOPE_API_KEY")
    assert all(not any(term in path.read_text(encoding="utf-8") for term in forbidden)
               for path in stage_inputs)

    with (REVIEW / "human_review.csv").open(encoding="utf-8", newline="") as stream:
        review_rows = list(csv.DictReader(stream))
    assert len(review_rows) == sum(math.ceil(count * 0.2) for count in per_answer.values())
    assert Counter(row["answer_id"] for row in review_rows) == {
        aid: math.ceil(count * 0.2) for aid, count in per_answer.items()}
    assert all(not row["review_label"] and not row["reviewer_name"] for row in review_rows)
    assert all("model_role" not in row and "automated_label" not in row for row in review_rows)
    if (RUN / "failures").exists():
        assert not list((RUN / "failures").rglob("*.json"))

    checks = {
        "scope": "A5 one-topic live workflow check; not formal results or human validation",
        "topic_id": "alce_eli5_750",
        "source_manifest_sha256": sha256(RUN / "manifest.json"),
        "evaluation_manifest_sha256": sha256(EVALUATION / "manifest.json"),
        "report_sha256": sha256(EVALUATION / "report.json"),
        "protocol_sha256": evaluation["protocol_sha256"],
        "answers": len(entries), "failed_generation": 0,
        "judged_stage_results": len(stage_results), "judge_attempts": len(attempts),
        "judge_stage_failures": 0, "anonymous_judge_inputs": True,
        "exact_source_evidence_quotes": evidence_quotes,
        "claims": len(claims), "labels": dict(labels),
        "C_quantitative_comparison": report["C_quantitative_comparison"],
        "blind_review_rows_prepared": len(review_rows), "human_reviews_completed": 0,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
