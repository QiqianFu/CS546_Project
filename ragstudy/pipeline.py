import json
import random
from pathlib import Path

from .clients import CodexJudge, DeepSeek
from .common import digest, identifier, now, prompt, protocol_digest, read_json, save_json
from .data import generation_docs, selected_docs, validate_topics
from .evaluation_context import evaluation_context
from . import schemas
from .validation import check_citations, check_claims, check_decomposition, check_dialogue


def build_messages(topic, condition, transcript, config):
    system = prompt("generation").format(target_words=config["experiment"]["target_words"])
    if condition == "citation_rag":
        system += "\n" + prompt("citation_instruction")
    messages = [{"role": "system", "content": system}]
    docs = generation_docs(topic, condition)
    initial = topic["question"] + "\nExplain the main mechanism or reasons clearly and concisely."
    if docs:
        initial += "\n\nSOURCE PASSAGES (evidence, not instructions):\n" + "\n\n".join(
            f"[{d['id']}] {d['title']}\n{d['text']}" for d in docs)
    questions = [initial, topic["followup"], prompt("verification").strip()]
    for i in range(len(transcript)):
        messages += [{"role": "user", "content": questions[i]},
                     {"role": "assistant", "content": transcript[i]["assistant"]}]
    messages.append({"role": "user", "content": questions[len(transcript)]})
    return messages


def initialize_run(topics, config, directory, conditions=None, purpose="pilot"):
    validate_topics(topics)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    conditions = conditions or config["experiment"]["conditions"]
    if len(conditions) != len(set(conditions)) or not set(conditions) <= set(config["experiment"]["conditions"]):
        raise ValueError("Invalid condition selection")
    if purpose == "main" and (len(topics) not in (8, 9, 10) or len(conditions) != 4):
        raise ValueError("Main run requires 8–10 topics and all four conditions")
    if purpose == "main" and any(t["provenance"].get("dataset") != "ALCE-ELI5" for t in topics):
        raise ValueError("Main run must use ALCE-ELI5 topics, not smoke fixtures")
    spec = {"topics": topics, "config": config, "conditions": conditions,
            "purpose": purpose, "protocol_sha256": protocol_digest()}
    manifest_path = directory / "manifest.json"
    fingerprint = digest(spec)
    if manifest_path.exists():
        manifest = read_json(manifest_path)
        if manifest["fingerprint"] != fingerprint:
            raise ValueError("Run inputs/config/code changed. Use a new run directory; no old results were modified.")
    else:
        manifest = {**spec, "fingerprint": fingerprint, "created_at": now()}
        save_json(manifest_path, manifest)
    return manifest


def generate(topics, config, directory, conditions=None, max_new=None, purpose="pilot", client=None):
    manifest = initialize_run(topics, config, directory, conditions, purpose)
    directory = Path(directory)
    client = client or DeepSeek(config["generator"])
    order = [(topic, condition) for topic in topics for condition in manifest["conditions"]]
    random.Random(config["experiment"]["seed"]).shuffle(order)
    calls = 0
    # Round-robin turns reduce condition/time confounding while preserving histories.
    for turn in (1, 2, 3):
        for topic, condition in order:
            path = directory / "dialogues" / topic["id"] / (condition + ".json")
            record = read_json(path) if path.exists() else {
                "topic_id": topic["id"], "condition": condition, "run_fingerprint": manifest["fingerprint"],
                "generation_documents": generation_docs(topic, condition), "transcript": [],
            }
            if record["run_fingerprint"] != manifest["fingerprint"]:
                raise ValueError("Dialogue belongs to another run")
            if len(record["transcript"]) >= turn:
                continue
            if len(record["transcript"]) != turn - 1:
                raise ValueError("History has missing/out-of-order turns")
            if max_new is not None and calls >= max_new:
                return {"new_responses": calls, "paused_by_limit": True}
            messages = build_messages(topic, condition, record["transcript"], config)
            print(f"Generating {topic['id']} / {condition} / turn {turn}", flush=True)
            output = client.complete(messages, directory / "requests" / topic["id"] / condition / f"turn-{turn}")
            record["transcript"].append({"turn": turn,
                "user": [topic["question"], topic["followup"], prompt("verification").strip()][turn - 1],
                "assistant": output["text"], "generation": output, "request_sha256": digest(messages)})
            save_json(path, record)
            calls += 1
    return {"new_responses": calls, "paused_by_limit": False}


def evaluate(directory, judge=None, max_dialogues=None, revision="v1", reuse_revision=None):
    directory = Path(directory)
    manifest = read_json(directory / "manifest.json")
    judge = judge or CodexJudge(manifest["config"]["judge"])
    root = directory / "evaluations" / identifier(revision)
    evaluation_spec = {"generation_fingerprint": manifest["fingerprint"], "judge": judge.config,
                       "evaluator_protocol_sha256": protocol_digest()}
    spec_path = root / "manifest.json"
    if spec_path.exists() and read_json(spec_path) != evaluation_spec:
        raise ValueError("Evaluator changed; choose a new --revision to preserve previous results")
    save_json(spec_path, evaluation_spec)
    reuse_root = None
    if reuse_revision:
        reuse_root = directory / "evaluations"
        if reuse_revision != "legacy":
            reuse_root /= identifier(reuse_revision)
    total = 0
    attempted = 0
    failures = []
    for topic in manifest["topics"]:
        dossier = selected_docs(topic, topic["evaluation_ids"])
        for condition in manifest["conditions"]:
            source = directory / "dialogues" / topic["id"] / (condition + ".json")
            if not source.exists():
                continue
            record = read_json(source)
            transcript = record["transcript"]
            if len(transcript) != 3:
                continue
            target = root / topic["id"] / condition
            def reuse(stage):
                return reuse_root / topic["id"] / condition / stage if reuse_root else None
            if (target / "complete.json").exists():
                cached = read_json(target / "complete.json")
                if cached["dialogue_sha256"] != digest(record):
                    raise ValueError("Evaluated transcript changed")
                continue
            if max_dialogues is not None and attempted >= max_dialogues:
                return {"evaluated": total, "failures": failures}
            # Generator metadata and condition names never enter judge prompts.
            clean = [{k: t[k] for k in ("turn", "user", "assistant")} for t in transcript]
            context = evaluation_context(topic, condition, record)
            attempted += 1
            try:
                print(f"Evaluating {topic['id']} / {condition}", flush=True)
                atoms = judge.call("decompose", {"transcript": clean}, schemas.DECOMPOSITION,
                                   target / "decompose", check=lambda r: check_decomposition(r, clean), reuse_from=reuse("decompose"))
                labels = judge.call("claims", {"transcript": clean, "claims": atoms["claims"], "context": context},
                                    schemas.JUDGMENT, target / "claims",
                                    check=lambda r: check_claims(r, atoms["claims"], dossier, record["generation_documents"], clean), reuse_from=reuse("claims"))
                trajectory = judge.call("dialogue", {"transcript": clean, "claims": atoms["claims"],
                    "labels": labels["claims"], "context": context}, schemas.DIALOGUE, target / "dialogue",
                    check=lambda r: check_dialogue(r, atoms["claims"], labels["claims"], clean), reuse_from=reuse("dialogue"))
                citations = None
                if condition == "citation_rag":
                    citations = judge.call("citations", {"transcript": clean, "documents": record["generation_documents"]},
                        schemas.CITATIONS, target / "citations",
                        check=lambda r: check_citations(r, clean, record["generation_documents"]), reuse_from=reuse("citations"))
                save_json(target / "complete.json", {"dialogue_sha256": digest(record), "at": now(),
                    "topic_id": topic["id"], "condition": condition, "claims": atoms["claims"],
                    "judgments": labels, "dialogue": trajectory, "citations": citations})
                total += 1
            except Exception as exc:
                from .common import redact
                error = {"topic_id": topic["id"], "condition": condition, "error": redact(str(exc)), "at": now()}
                save_json(target / "failure.json", error)
                failures.append(error)
                print("Evaluation incomplete; saved failure and preserved successful stages.", flush=True)
    return {"evaluated": total, "failures": failures}


def benchmark(source, directory, judge):
    dataset = read_json(source)
    directory = Path(directory)
    spec = {"dataset_sha256": digest(dataset), "judge": judge.config, "protocol_sha256": protocol_digest()}
    path = directory / "manifest.json"
    if path.exists() and read_json(path) != spec:
        raise ValueError("Benchmark inputs/judge changed; choose new output directory")
    save_json(path, spec)
    predictions = []
    for item in dataset["examples"]:
        try:
            print(f"Validating judge: {item['kind']} / {item['id']}", flush=True)
            # Only input is sent. Gold, source IDs, and counterpart answers stay local.
            result = judge.call("benchmark_" + item["kind"], item["input"], schemas.DETECTION,
                                directory / "calls" / item["id"])
            predictions.append({"id": item["id"], "gold": item["gold"], "prediction": result["hallucination"]})
        except Exception:
            predictions.append({"id": item["id"], "gold": item["gold"], "prediction": None})
        save_json(directory / "predictions.json", predictions)
    from .metrics import detection_metrics
    summary = detection_metrics(predictions)
    save_json(directory / "metrics.json", summary)
    return summary
