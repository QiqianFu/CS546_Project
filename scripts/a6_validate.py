"""Independently check saved A6 artifacts; no model calls or reviewer edits."""
import csv
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compare.evaluate import INPUTS, load_plan, protocol_hash  # noqa: E402
from ragstudy.clients import inspect_events  # noqa: E402
from ragstudy.common import read_json, save_json  # noqa: E402

RUN = ROOT / "compare/outputs/a6-formal-20261026-v2"
EVALUATION = ROOT / "compare/evaluations/a6-formal-20261026-v1"
REVIEW = ROOT / "arena/reviews/a6-formal-20261026-v1"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    frozen = read_json(INPUTS / "manifest.json")["selected"]
    entries, provenance = load_plan(RUN, INPUTS, frozen)
    assert len(entries) == 16
    assert Counter(e["topic_id"] for e in entries) == Counter({tid: 2 for tid in frozen})
    assert all(e["record"] is not None for e in entries)
    generation = read_json(RUN / "manifest.json")
    evaluation = read_json(EVALUATION / "manifest.json")
    report = read_json(EVALUATION / "report.json")
    claims = read_json(EVALUATION / "claims.json")
    assert set(generation["models"]) == {"weak", "strong"}
    assert evaluation["selected_topics"] == sorted(frozen)
    assert evaluation["source_manifest_sha256"] == provenance["source_manifest_sha256"]
    assert evaluation["protocol_sha256"] == protocol_hash()
    assert evaluation["mapping"] == [
        {key: e[key] for key in ("answer_id", "topic_id", "model_role", "model", "answer_sha256")}
        for e in entries]
    by_answer = {e["answer_id"]: e for e in entries}
    for e in entries:
        r = e["record"]
        assert r["returned_model"] == e["model"]
        assert 1 <= r["attempt"] <= 3 and len(r["previous_failures"]) == r["attempt"] - 1
        assert r["citation_markers"] == 0 and r["usage"] is not None
        assert r["finish_reason"] in {"stop", "turn.completed"}
    assert len(report["responses"]) == 16
    assert all(r["status"] == "scored" for r in report["responses"])
    assert len(report["paired_topics"]) == 8
    assert all(p["both_scored"] for p in report["paired_topics"])
    assert sum(r["claims"] for r in report["responses"]) == len(claims)
    quote_count = 0
    for claim in claims:
        e = by_answer[claim["answer_id"]]
        assert claim["model_role"] == e["model_role"] and claim["model"] == e["model"]
        assert claim["original_quote"] in e["record"]["answer"]
        assert claim["label"] in {"S", "C", "U"}
        evidence = json.loads(claim["evidence"])
        if claim["label"] in {"S", "C"}:
            assert evidence
            docs = {doc["id"]: doc for doc in e["references"]}
            for item in evidence:
                doc = docs[item["document_id"]]
                assert item["quote"] and any(item["quote"] in doc.get(field, "")
                                             for field in ("text", "title"))
                quote_count += 1
        else:
            assert not evidence
    for group in report["groups"]:
        subset = [c for c in claims if c["model_role"] == group["model_role"]]
        assert group["expected"] == group["scored"] == 8
        assert group["failed"] == group["missing"] == 0
        assert group["claims"] == len(subset)
        assert all(group[label] == sum(c["label"] == label for c in subset)
                   for label in ("S", "C", "U"))
    stages = EVALUATION / "stages"
    stage_inputs = sorted(stages.rglob("input.json"))
    stage_results = sorted(stages.rglob("result.json"))
    attempts = sorted(stages.rglob("attempt-*.json"))
    assert len(stage_inputs) == len(stage_results) == 16 + sum(r["claims"] > 0 for r in report["responses"])
    assert all(not any(term in path.read_text(encoding="utf-8")
                       for term in ("model_role", "DASHSCOPE_API_KEY")) for path in stage_inputs)
    for path in attempts:
        item = read_json(path)
        if item.get("success"):
            inspect_events(item["events"])

    with (REVIEW / "human_review.csv").open(encoding="utf-8", newline="") as stream:
        review_rows = list(csv.DictReader(stream))
    assert len(review_rows) == sum(math.ceil(r["claims"] * 0.2) for r in report["responses"])
    assert all(row["review_label"] in {"", "S", "C", "U"} for row in review_rows)
    assert all(not row["review_label"] or row["reviewer_name"].strip() for row in review_rows)
    assert all("model_role" not in row and "automated_label" not in row for row in review_rows)
    completed_reviews = sum(bool(row["review_label"]) for row in review_rows)
    coordinator = read_json(REVIEW / "coordinator_key.json")
    for role in ("weak", "strong"):
        count = coordinator["coverage"][role]
        assert count["sampled"] >= math.ceil(count["claims"] * 0.2)
    result = {"scope": "A6 structural validation; automatic labels not semantically confirmed",
              "source_manifest_sha256": sha256(RUN / "manifest.json"),
              "evaluation_manifest_sha256": sha256(EVALUATION / "manifest.json"),
              "report_sha256": sha256(EVALUATION / "report.json"),
              "answers": len(entries), "claims": len(claims),
              "stage_results": len(stage_results), "judge_attempts": len(attempts),
              "judge_stage_failures": sum(not read_json(p).get("success") for p in attempts),
              "exact_source_evidence_quotes": quote_count,
              "blind_review_rows_prepared": len(review_rows),
              "review_coverage": coordinator["coverage"],
              "human_reviews_completed": completed_reviews}
    save_json(REVIEW / "checks.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
