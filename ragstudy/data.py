import json
import random
from pathlib import Path

from .common import CONDITIONS, digest, identifier, read_json, save_json
from .schemas import TOPIC_PLAN


def records(path):
    text = Path(path).read_text(encoding="utf-8")
    if text.lstrip().startswith("["):
        return json.loads(text)
    if text.lstrip().startswith("{"):
        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            return [json.loads(line) for line in text.splitlines() if line.strip()]
        if isinstance(value, dict) and isinstance(value.get("data"), list):
            return value["data"]
        return [value]
    raise ValueError("Expected JSON array, {data: [...]}, or JSONL")


def validate_topics(topics):
    if not topics:
        raise ValueError("No topics")
    seen = set()
    for topic in topics:
        tid = identifier(topic["id"])
        if tid in seen:
            raise ValueError("Duplicate topic ID")
        seen.add(tid)
        for field in ("question", "followup", "provenance"):
            if not topic.get(field):
                raise ValueError(f"{tid}: missing {field}")
        docs = topic["documents"]
        ids = [x["id"] for x in docs]
        if len(set(ids)) != len(ids) or any(not x.get("text", "").strip() for x in docs):
            raise ValueError(f"{tid}: duplicate/empty documents")
        for field in ("relevant_ids", "noisy_ids", "evaluation_ids"):
            values = topic[field]
            if not values or len(set(values)) != len(values) or not set(values) <= set(ids):
                raise ValueError(f"{tid}: invalid {field}")
        if len(topic["relevant_ids"]) != 4 or len(topic["noisy_ids"]) != 4:
            raise ValueError("Protocol requires four passages per RAG condition")
        if len(set(topic["relevant_ids"]) & set(topic["noisy_ids"])) != 2:
            raise ValueError("Noisy condition must retain exactly two relevant passages")
        if not set(topic["relevant_ids"]) <= set(topic["evaluation_ids"]):
            raise ValueError("Common evaluation dossier must include relevant evidence")
        reference_ids = {d["id"] for d in docs if d.get("evaluation_only")}
        if reference_ids & (set(topic["relevant_ids"]) | set(topic["noisy_ids"])):
            raise ValueError("Evaluation-only references must not be visible to generation")
        if not reference_ids <= set(topic["evaluation_ids"]):
            raise ValueError("Evaluation-only references must be included in the dossier")
    return topics


def selected_docs(topic, ids):
    lookup = {d["id"]: d for d in topic["documents"]}
    return [lookup[i] for i in ids]


def generation_docs(topic, condition):
    if condition not in CONDITIONS:
        raise ValueError("Unknown condition")
    if condition == "no_retrieval":
        return []
    ids = topic["noisy_ids"] if condition == "noisy_rag" else topic["relevant_ids"]
    return [{"id": str(i + 1), "source_id": doc["id"], "title": doc.get("title", ""), "text": doc["text"]}
            for i, doc in enumerate(selected_docs(topic, ids))]


def import_alce(source, output, limit, seed):
    values = records(source)
    # Deterministic sampling occurs before any generator output is available.
    indexed = list(enumerate(values))
    random.Random(seed).shuffle(indexed)
    source_hash = digest(values)
    candidates = []
    for original_index, item in indexed:
        docs = item.get("docs", [])
        if not item.get("question") or len(docs) < 6:
            continue
        candidate = {"id": "alce_eli5_" + str(original_index), "question": item["question"],
                     "documents": [{"id": "d" + str(i + 1), "title": d.get("title", ""),
                                    "text": d["text"], "url": d.get("url", "")}
                                   for i, d in enumerate(docs[:20])],
                     "provenance": {"dataset": "ALCE-ELI5", "source_file": str(Path(source).resolve()),
                                    "source_sha256": source_hash, "original_index": original_index,
                                    "original_id": str(item.get("id", item.get("_id", ""))),
                                    "selection_seed": seed},
                     "reference_answer": item.get("answer", ""), "original_claims": item.get("claims", [])}
        candidates.append(candidate)
        if len(candidates) == limit:
            break
    if len(candidates) < limit:
        raise ValueError(f"Only {len(candidates)} eligible records; requested {limit}")
    save_json(output, candidates)
    return candidates


def add_evaluation_reference(topic):
    """Return a new topic with ALCE annotations reserved for the judge."""
    answer = topic.get("reference_answer", "")
    claims = topic.get("original_claims", [])
    parts = []
    if answer:
        parts.append("ALCE reference answer:\n" + (answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)))
    if claims:
        parts.append("ALCE original claims:\n" + json.dumps(claims, ensure_ascii=False))
    if not parts:
        return topic
    reference_id = "alce_reference"
    if any(d["id"] == reference_id for d in topic["documents"]):
        raise ValueError("Reserved ALCE reference document ID already exists")
    document = {"id": reference_id, "title": "ALCE supplied reference annotations",
                "text": "\n\n".join(parts), "evaluation_only": True}
    return dict(topic, documents=[*topic["documents"], document],
                evaluation_ids=[*topic["evaluation_ids"], reference_id])


def prepare_topics(candidates, judge, logs):
    topics = []
    for item in candidates:
        def check(plan):
            test = dict(item, **plan, evaluation_ids=[d["id"] for d in item["documents"]])
            validate_topics([test])
        plan = judge.call("prepare", item, TOPIC_PLAN, Path(logs) / item["id"], check=check)
        topics.append(add_evaluation_reference(dict(item, **plan, evaluation_ids=[d["id"] for d in item["documents"]],
                           preparation="automatic candidate selection; source truth not independently verified")))
    return validate_topics(topics)


def import_benchmark(source, kind, output, count, seed):
    raw = records(source)
    rng = random.Random(seed)
    rng.shuffle(raw)
    rows = []
    if kind == "halueval":
        if count % 2:
            raise ValueError("HaluEval count must be even to retain paired source items")
        for i, item in enumerate(raw[:count // 2]):
            for key, label in (("right_response", False), ("hallucinated_response", True)):
                if key not in item:
                    raise ValueError(f"Expected HaluEval dialogue fields, missing {key}")
                rows.append({"id": f"h{i}_{int(label)}", "group_id": f"h{i}", "kind": kind,
                             "input": {"knowledge": item["knowledge"], "dialogue_history": item["dialogue_history"],
                                       "response": item[key]}, "gold": label})
    else:
        by_label = {False: [], True: []}
        for item in raw:
            if item.get("label") not in (0, 1, "0", "1"):
                raise ValueError("DiaHalu labels must be binary")
            label = str(item["label"]) == "1"
            by_label[label].append(item)
        if count % 2:
            raise ValueError("Balanced DiaHalu count must be even")
        for label in (False, True):
            for i, item in enumerate(by_label[label][:count // 2]):
                rows.append({"id": f"d{int(label)}_{i}", "group_id": str(item.get("ID", f"d{int(label)}_{i}")),
                             "kind": kind, "input": {"dialogue": item["text"]}, "gold": label})
    if len(rows) != count:
        raise ValueError(f"Insufficient source data for {count} balanced examples")
    rng.shuffle(rows)
    save_json(output, {"source_sha256": digest(raw), "kind": kind, "seed": seed,
                       "purpose": "heldout_validation_do_not_tune_prompts", "examples": rows})
    return rows
