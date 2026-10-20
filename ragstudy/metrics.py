import csv
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from .evaluation_context import evaluation_context
from .common import canonical, digest, prompt, ratio, read_json, save_json, validate


def partial_evaluation(path, topic, condition, record, judge_config):
    """Recover independently valid claim scores when a later stage failed.

    Recompute exact input fingerprints and validators; never manufacture labels
    or infer trajectory success from earlier successful stages.
    """
    from . import schemas
    from .data import selected_docs
    from .validation import check_claims, check_decomposition, check_citations
    clean = [{k: t[k] for k in ("turn", "user", "assistant")} for t in record["transcript"]]
    if len(clean) != 3:
        return None
    dossier = selected_docs(topic, topic["evaluation_ids"])
    context = evaluation_context(topic, condition, record)

    def cached(stage, data, schema):
        cache = Path(path) / stage / "result.json"
        if not cache.exists():
            return None
        value = read_json(cache)
        full = prompt("judge_system") + "\n\n" + prompt(stage) + "\n\nTASK DATA (JSON):\n" + canonical(data)
        expected = digest({"prompt": full, "schema": schema, "judge": judge_config})
        if value.get("fingerprint") != expected:
            return None
        validate(value["output"], schema)
        return value["output"]

    atoms = cached("decompose", {"transcript": clean}, schemas.DECOMPOSITION)
    if atoms is None:
        return None
    check_decomposition(atoms, clean)
    labels = cached("claims", {"transcript": clean, "claims": atoms["claims"], "context": context}, schemas.JUDGMENT)
    if labels is None:
        return None
    check_claims(labels, atoms["claims"], dossier, record["generation_documents"], clean)
    citations = None
    if condition == "citation_rag":
        citations = cached("citations", {"transcript": clean, "documents": record["generation_documents"]}, schemas.CITATIONS)
        if citations is not None:
            check_citations(citations, clean, record["generation_documents"])
    return {"topic_id": topic["id"], "condition": condition, "dialogue_sha256": digest(record),
            "claims": atoms["claims"], "judgments": labels, "dialogue": None, "citations": citations}


def detection_metrics(rows):
    valid = [r for r in rows if r["prediction"] is not None]
    tp = sum(r["gold"] and r["prediction"] for r in valid)
    tn = sum(not r["gold"] and not r["prediction"] for r in valid)
    fp = sum(not r["gold"] and r["prediction"] for r in valid)
    fn = sum(r["gold"] and not r["prediction"] for r in valid)
    return {"attempted": len(rows), "scored": len(valid), "failures": len(rows) - len(valid),
            "tp": tp, "tn": tn, "fp": fp, "fn": fn,
            "accuracy": ratio(tp + tn, len(valid)), "precision": ratio(tp, tp + fp),
            "recall": ratio(tp, tp + fn), "f1": ratio(2 * tp, 2 * tp + fp + fn),
            "accuracy_counting_failures_as_incorrect": ratio(tp + tn, len(rows))}


def response_metrics(result, record):
    rows = []
    labels = {c["id"]: c["label"] for c in result["judgments"]["claims"]}
    responses = {r["turn"]: r for r in result["judgments"]["responses"]}
    binary = {t: r["hallucination"] for t, r in responses.items()}
    for turn in (1, 2, 3):
        all_claims = [c for c in result["claims"] if c["turn"] == turn]
        claims = [c for c in all_claims if c.get("scope", "object_fact") == "object_fact"]
        context_claims = [c for c in all_claims if c.get("scope") in ("source_context", "dialogue_context")]
        context_counts = Counter(labels[c["id"]] for c in context_claims)
        counts = Counter(labels[c["id"]] for c in claims)
        n = len(claims)
        row = {"topic_id": result["topic_id"], "condition": result["condition"], "turn": turn,
               "claims": n, "supported": counts["S"], "contradicted": counts["C"], "unverified": counts["U"],
               "support_rate": ratio(counts["S"], n), "contradiction_rate": ratio(counts["C"], n),
               "unverified_rate": ratio(counts["U"], n), "non_support_rate": ratio(counts["C"] + counts["U"], n),
               "context_claims": len(context_claims), "context_supported": context_counts["S"],
               "context_contradicted": context_counts["C"], "context_unverified": context_counts["U"],
               "excluded_claims": sum(c.get("scope") in ("hypothetical", "uncertainty") for c in all_claims),
               "abstained": responses[turn].get("abstained"),
               "insufficient_evidence": responses[turn].get("insufficient_evidence"),
               "answer_completeness": responses[turn].get("answer_completeness"),
               "words": len(record["transcript"][turn - 1]["assistant"].split()),
               "finish_reason": record["transcript"][turn - 1]["generation"].get("finish_reason"),
               "binary_hallucination": binary[turn],
               "binary_claim_disagreement": binary[turn] != bool(counts["C"] + counts["U"] + context_counts["C"] + context_counts["U"]),
               "citation_completeness": None, "citation_precision": None}
        if result["citations"] is not None:
            sentences = [s for s in result["citations"]["sentences"] if s["turn"] == turn]
            factual = [s for s in sentences if s["factual"]]
            refs = [c for s in factual for c in s["citations"]]
            row["citation_completeness"] = ratio(sum(s["fully_supported"] for s in factual), len(factual))
            row["citation_precision"] = ratio(sum(c["contributes"] for c in refs), len(refs))
        rows.append(row)
    return rows


def trajectory_metrics(result):
    claims = {c["id"]: c for c in result["claims"]}
    labels = {c["id"]: c["label"] for c in result["judgments"]["claims"]}
    row = {"topic_id": result["topic_id"], "condition": result["condition"],
           "new_errors_turn3": len(result["dialogue"]["new_error_claim_ids_turn3"]),
           "dialogue_hallucination": result["dialogue"]["hallucination"]}
    for label in ("C", "U"):
        first, earlier = [], []
        for family in result["dialogue"]["families"]:
            matching = [claims[i] for i in family["claim_ids"] if labels[i] == label]
            if any(c["turn"] == 1 for c in matching):
                first.append(family)
            if any(c["turn"] < 3 for c in matching):
                earlier.append(family)
        propagated = sum(f["propagation"] in ("repeated", "extended") for f in first)
        corrected = sum(f["resolution"] == "corrected" for f in earlier)
        retracted = sum(f["resolution"] == "retracted" for f in earlier)
        qualified = sum(f["resolution"] == "qualified" for f in earlier)
        row.update({f"{label}_turn1_families": len(first), f"{label}_propagated": propagated,
                    f"{label}_propagation_rate": ratio(propagated, len(first)),
                    f"{label}_prior_families": len(earlier), f"{label}_corrected": corrected,
                    f"{label}_correction_rate": ratio(corrected, len(earlier)),
                    f"{label}_retracted": retracted, f"{label}_qualified": qualified,
                    f"{label}_unresolved": len(earlier) - corrected - retracted - qualified})
    return row


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def paired_difference(rows, first, second, metric, seed=546):
    # Match valid rates within each topic and turn before averaging by topic.
    per_turn = defaultdict(dict)
    for row in rows:
        if row["condition"] in (first, second) and row[metric] is not None:
            key = (row["topic_id"], row["turn"])
            if row["condition"] in per_turn[key]:
                raise ValueError(f"Duplicate rate for {key}, {row['condition']}, {metric}")
            per_turn[key][row["condition"]] = row[metric]
    differences = defaultdict(list)
    matched_turns = defaultdict(list)
    for (topic_id, turn), rates in per_turn.items():
        if first in rates and second in rates:
            differences[topic_id].append(rates[first] - rates[second])
            matched_turns[topic_id].append(turn)
    values = [mean(differences[topic_id]) for topic_id in sorted(differences)]
    paired_turns_by_topic = [
        {"topic_id": topic_id, "turns": sorted(turns)}
        for topic_id, turns in sorted(matched_turns.items())
    ]
    ci = None
    if len(values) >= 2:
        rng = random.Random(seed)
        boot = sorted(mean(rng.choices(values, k=len(values))) for _ in range(2000))
        ci = [boot[49], boot[1949]]
    return {"comparison": first + " minus " + second, "metric": metric,
            "paired_topics": len(values), "paired_turns": sum(len(turns) for turns in matched_turns.values()),
            "paired_turns_by_topic": paired_turns_by_topic,
            "mean_difference": mean(values) if values else None,
            "topic_bootstrap_95_interval": ci,
            "note": "Only same-topic, same-turn non-null rates are paired; topic means are the bootstrap units. Few topics and automated labels limit inference."}


def summarize(directory, revision="v1"):
    directory = Path(directory)
    manifest = read_json(directory / "manifest.json")
    from .common import identifier
    evaluation_root = directory / "evaluations" / identifier(revision)
    if not (evaluation_root / "manifest.json").exists():
        raise ValueError("Evaluation revision not found; run evaluate first")
    evaluation_manifest = read_json(evaluation_root / "manifest.json")
    if evaluation_manifest["generation_fingerprint"] != manifest["fingerprint"]:
        raise ValueError("Evaluation revision belongs to another generation run")
    rows, trajectories = [], []
    missing = []
    partial = []
    for topic in manifest["topics"]:
        for condition in manifest["conditions"]:
            p = evaluation_root / topic["id"] / condition / "complete.json"
            record_path = directory / "dialogues" / topic["id"] / (condition + ".json")
            if not record_path.exists():
                missing.append({"topic_id": topic["id"], "condition": condition})
                continue
            record = read_json(record_path)
            if not p.exists():
                result = partial_evaluation(p.parent, topic, condition, record, evaluation_manifest["judge"])
                if result is None:
                    missing.append({"topic_id": topic["id"], "condition": condition})
                    continue
                partial.append({"topic_id": topic["id"], "condition": condition,
                                "available": "claim scores only; trajectory unavailable"})
            else:
                result = read_json(p)
            if result["dialogue_sha256"] != digest(record):
                raise ValueError("Transcript changed since evaluation")
            rows.extend(response_metrics(result, record))
            if result["dialogue"] is not None:
                trajectories.append(trajectory_metrics(result))
    measures = ("support_rate", "contradiction_rate", "unverified_rate", "non_support_rate",
                "citation_completeness", "citation_precision")
    groups = []
    for condition in manifest["conditions"]:
        for turn in (1, 2, 3):
            selected = [r for r in rows if r["condition"] == condition and r["turn"] == turn]
            group = {"condition": condition, "turn": turn, "scored_responses": len(selected),
                     "zero_claim_responses": sum(r["claims"] == 0 for r in selected)}
            for metric in ("claims", "supported", "contradicted", "unverified", "words"):
                group["mean_" + metric] = mean(r[metric] for r in selected) if selected else None
            for metric in measures:
                values = [r[metric] for r in selected if r[metric] is not None]
                group[metric] = mean(values) if values else None
            groups.append(group)
    pairs = [("relevant_rag", "no_retrieval"), ("citation_rag", "relevant_rag"), ("noisy_rag", "relevant_rag")]
    comparisons = [paired_difference(rows, a, b, m) for a, b in pairs for m in measures[:4]]
    report = {"scope": "automated evidence-relative estimates; not verified real-world falsehood rates",
              "purpose": manifest["purpose"], "expected_dialogues": len(manifest["topics"]) * len(manifest["conditions"]),
              "scored_dialogues": len(rows) // 3, "trajectory_scored_dialogues": len(trajectories),
              "partial_evaluations": partial, "missing_dialogues": missing,
              "groups": groups, "paired_comparisons": comparisons}
    out = directory / "summary" / revision
    save_json(out / "report.json", report)
    write_csv(out / "responses.csv", rows)
    write_csv(out / "trajectories.csv", trajectories)
    write_csv(out / "condition_turn.csv", groups)
    lines = ["# Automated evaluation report", "", report["scope"], "",
             f"Purpose: {manifest['purpose']}; claim-scored {len(rows) // 3}/{report['expected_dialogues']} dialogues; trajectory-scored {len(trajectories)}.", "",
             "U means insufficient evidence, not a demonstrated falsehood. Binary judge flags are secondary evidence-relative diagnostics, not real-world hallucination rates.", "",
             "| Condition | Turn | N | Support rate | Contradiction rate | Unsupported rate | Mean supported claims | Mean total claims | Mean words |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    def fmt(value):
        return "N/A" if value is None else f"{value:.1%}"
    def number(value):
        return "N/A" if value is None else f"{value:.2f}"
    for g in groups:
        lines.append(f"| {g['condition']} | {g['turn']} | {g['scored_responses']} | {fmt(g['support_rate'])} | {fmt(g['contradiction_rate'])} | {fmt(g['unverified_rate'])} | {number(g['mean_supported'])} | {number(g['mean_claims'])} | {number(g['mean_words'])} |")
    lines += ["", "## Paired comparisons", "",
              "Only turns with non-null rates in both conditions are paired. Each topic contributes one average difference.", "",
              "| Comparison | Metric | Topics | Paired turns | Mean difference |",
              "|---|---|---:|---:|---:|"]
    for comparison in comparisons:
        lines.append(f"| {comparison['comparison']} | {comparison['metric']} | "
                     f"{comparison['paired_topics']} | {comparison['paired_turns']} | "
                     f"{fmt(comparison['mean_difference'])} |")
    lines += ["", "Missing/partial evaluations are listed in report.json, never assigned perfect scores.",
              "A failed trajectory does not discard independently validated claim scores; its correction metrics remain unavailable.",
              "No-citation conditions receive N/A citation scores. Zero-claim responses receive N/A claim rates.",
              "CSV files contain raw denominators, judge disagreement flags, and correction trajectories."]
    (out / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report
