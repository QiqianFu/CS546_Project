"""Blind, two-stage S/C/U evaluation of EXISTING comparison answers only.

python compare/evaluate.py --run compare/outputs/trial-20261020-v2 \
    --out compare/evaluations/trial-20261020-v2-a4-v1
No generator is called. Use a new --out when inputs or evaluation code change.
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path, PurePosixPath, PureWindowsPath
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compare.generate import codex_command  # noqa: E402
from ragstudy.cli import run_lock  # noqa: E402
from ragstudy.clients import CallError, inspect_events  # noqa: E402
from ragstudy.common import canonical, digest, identifier, now, read_json, redact, save_json, validate, ratio  # noqa: E402
from ragstudy.metrics import write_csv  # noqa: E402

INPUTS = ROOT / "compare/inputs"
PATH_ROOT = ROOT
PROMPTS = Path(__file__).parent / "prompts"
JUDGE = {"model": "gpt-6.1-sol", "reasoning_effort": "medium", "timeout_seconds": 300,
         "max_attempts": 3}
SEED = 546


def obj(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


STRING = {"type": "string", "minLength": 1}
CLAIM = obj({"id": STRING, "text": STRING, "quote": STRING})
DECOMPOSITION = obj({"claims": {"type": "array", "items": CLAIM},
                     "excluded": {"type": "array", "items": obj({"quote": STRING, "reason": STRING})},
                     "rationale": STRING})
JUDGMENTS = obj({"judgments": {"type": "array", "items": obj({"id": STRING,
    "label": {"type": "string", "enum": ["S", "C", "U"]}, "reason": STRING,
    "evidence": {"type": "array", "items": obj({"document_id": STRING, "quote": STRING})}})}})


def text_hash(path):
    """A2/A3 hashes were made on LF files; Windows Git may check out CRLF."""
    return hashlib.sha256(Path(path).read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def relative_id(value):
    """Canonical serialized identifiers have no drive, anchor or parent traversal."""
    value = str(value).replace("\\", "/")
    path = PurePosixPath(value)
    if path.is_absolute() or PureWindowsPath(value).drive or ".." in path.parts:
        raise ValueError("Expected a repository-relative path")
    return path.as_posix()


def repo_path(path):
    return relative_id(Path(path).resolve().relative_to(PATH_ROOT.resolve()).as_posix())


def protocol_hash(contents=None):
    """Hash LF-normalized content under canonical relative IDs, independently of OS/root."""
    if contents is None:
        names = ["compare/evaluate.py", "compare/generate.py", "ragstudy/clients.py",
                 "ragstudy/common.py", "ragstudy/cli.py", "ragstudy/metrics.py",
                 "compare/prompts/decompose.txt", "compare/prompts/judge.txt"]
        contents = {name: (ROOT / name).read_text(encoding="utf-8") for name in names}
    normalized = {}
    for name, text in contents.items():
        key = relative_id(name)
        if key in normalized:
            raise ValueError("Duplicate normalized protocol identifier")
        normalized[key] = hashlib.sha256(text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")).hexdigest()
    return digest(normalized)


def portable_attempt(record, runtime, directory):
    """Serialize ephemeral runtime paths as virtual paths beside the attempt log.

    The process still receives real temporary paths; persisted command paths are
    provenance identifiers, not a shell command to execute from the repository.
    Model output_text is deliberately never transformed.
    """
    prefix = repo_path(directory) + "/runtime"
    replacements = {}
    runtime_path = PureWindowsPath(str(runtime)) if PureWindowsPath(str(runtime)).drive else PurePosixPath(str(runtime))
    for name in ("", "instructions.txt", "schema.json", "answer.json"):
        original = str(runtime_path / name) if name else str(runtime_path)
        target = prefix + ("/" + name if name else "")
        for variant in (original, original.replace("\\", "/"), json.dumps(original, ensure_ascii=False)[1:-1]):
            replacements[variant] = target

    def clean(value):
        if isinstance(value, list):
            return [clean(v) for v in value]
        if isinstance(value, str):
            for old in sorted(replacements, key=len, reverse=True):
                value = value.replace(old, replacements[old])
        return value

    return {key: clean(value) if key in ("command", "events", "stderr", "error") else value
            for key, value in record.items()}


def nonempty(value):
    if not value.strip():
        raise ValueError("Whitespace-only text is not valid")


def check_decomposition(output, answer):
    validate(output, DECOMPOSITION)
    ids = [c["id"] for c in output["claims"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate claim IDs")
    for claim in output["claims"]:
        for value in claim.values():
            nonempty(value)
        if claim["quote"] not in answer:
            raise ValueError("Claim quote is not an exact answer substring")
    nonempty(output["rationale"])
    for excluded in output["excluded"]:
        nonempty(excluded["quote"])
        nonempty(excluded["reason"])
        if excluded["quote"] not in answer:
            raise ValueError("Excluded quote is not an exact answer substring")


def check_judgments(output, claims, references):
    validate(output, JUDGMENTS)
    ids = [j["id"] for j in output["judgments"]]
    if len(ids) != len(set(ids)) or set(ids) != {c["id"] for c in claims}:
        raise ValueError("Judgments must match claim IDs exactly once")
    docs = {d["id"]: d for d in references}
    for judgment in output["judgments"]:
        nonempty(judgment["reason"])
        if bool(judgment["evidence"]) != (judgment["label"] in ("S", "C")):
            raise ValueError("S/C require evidence; U requires empty evidence")
        for evidence in judgment["evidence"]:
            doc = docs.get(evidence["document_id"])
            nonempty(evidence["quote"])
            if doc is None or not any(evidence["quote"] in doc.get(k, "") for k in ("text", "title")):
                raise ValueError("Evidence must exactly quote an identified reference document")


def child_environment():
    allowed = {"PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "TMPDIR", "CODEX_HOME"}
    if os.name == "nt":
        allowed.update({"USERPROFILE", "APPDATA", "LOCALAPPDATA", "SYSTEMROOT", "SystemRoot",
                        "WINDIR", "TEMP", "TMP", "HOMEDRIVE", "HOMEPATH"})
    return {k: v for k, v in os.environ.items() if k in allowed}


class Judge:
    """Bounded attempts persist across resumes; raw attempts and exact inputs are retained."""

    def __init__(self, config=None, reuse_from=None):
        self.config = dict(JUDGE if config is None else config)
        self.reuse_from = Path(reuse_from) if reuse_from is not None else None
        if (self.config["model"], self.config["reasoning_effort"]) != ("gpt-6.1-sol", "medium"):
            raise ValueError("Comparison judge must be gpt-6.1-sol / medium")

    def call(self, stage, data, schema, directory, check):
        directory = Path(directory)
        instructions = (PROMPTS / (stage + ".txt")).read_text(encoding="utf-8")
        request = {"instructions": instructions, "data": data, "schema": schema, "judge": self.config}
        fingerprint = digest(request)
        input_path = directory / "input.json"
        if input_path.exists() and read_json(input_path) != request:
            raise ValueError("Stage input changed; choose a new output directory")
        save_json(input_path, request)
        result_path = directory / "result.json"
        if result_path.exists():
            cached = read_json(result_path)
            if cached["fingerprint"] != fingerprint:
                raise ValueError("Cached stage fingerprint differs")
            check(cached["output"])
            return cached["output"]
        if self.reuse_from is not None:
            source = self.reuse_from / "stages" / directory.parent.name / directory.name
            if (source / "result.json").exists() and (source / "input.json").exists():
                cached = read_json(source / "result.json")
                if cached.get("fingerprint") == fingerprint and read_json(source / "input.json") == request:
                    check(cached["output"])
                    save_json(result_path, {**cached, "reused_from": repo_path(source / "result.json")})
                    return cached["output"]
        previous = sorted(directory.glob("attempt-*.json"))
        completed = max((int(p.stem.split("-")[-1]) for p in previous), default=0)
        error = ""
        for attempt in range(completed + 1, self.config["max_attempts"] + 1):
            log = {"attempt": attempt, "started_at": now(), "fingerprint": fingerprint}
            try:
                with tempfile.TemporaryDirectory(prefix="compare-eval-") as temporary:
                    temp = Path(temporary)
                    instructions_path, schema_path, output_path = temp / "instructions.txt", temp / "schema.json", temp / "answer.json"
                    instructions_path.write_text(instructions, encoding="utf-8")
                    save_json(schema_path, schema)
                    command = codex_command(self.config, temporary, output_path, instructions_path)
                    command[-1:-1] = ["--output-schema", str(schema_path)]
                    log["command"] = command
                    proc = subprocess.run(command, input=canonical(data), text=True, encoding="utf-8",
                                          capture_output=True, env=child_environment(), cwd=temp,
                                          timeout=self.config["timeout_seconds"])
                    log.update(exit_code=proc.returncode, events=redact(proc.stdout), stderr=redact(proc.stderr),
                               output_text=redact(output_path.read_text(encoding="utf-8")) if output_path.exists() else None)
                    if proc.returncode:
                        raise CallError("Codex exit " + str(proc.returncode) + "; inspect attempt log")
                    events = inspect_events(proc.stdout)
                    output = json.loads(output_path.read_text(encoding="utf-8"))
                    check(output)
                log.update(finished_at=now(), success=True)
                save_json(directory / f"attempt-{attempt}.json", portable_attempt(log, temporary, directory))
                save_json(result_path, {"fingerprint": fingerprint, "output": output, "at": now(),
                                       "usage": [e for e in events if e.get("type") == "turn.completed"]})
                return output
            except (ValueError, OSError, subprocess.TimeoutExpired, CallError) as exc:
                error = redact(str(exc))[:2000]
            except Exception as exc:
                from jsonschema.exceptions import ValidationError
                if not isinstance(exc, ValidationError):
                    raise
                error = redact(exc.message)[:2000]
            log.update(finished_at=now(), success=False, error=error)
            save_json(directory / f"attempt-{attempt}.json", portable_attempt(log, temporary, directory))
        raise CallError(f"{stage}: attempt limit reached ({self.config['max_attempts']}); {error or 'see saved attempts'}")


def load_plan(run, inputs, topic_ids=None, seed=SEED):
    """Freeze every expected answer, including missing model partners; never generate."""
    run, inputs = Path(run), Path(inputs)
    manifest = read_json(run / "manifest.json")
    frozen = read_json(inputs / "manifest.json")
    for name in ("topics.json", "generation_inputs.json"):
        if text_hash(inputs / name) != frozen["output_sha256"][name]:
            raise ValueError("Frozen A2 input hash mismatch: " + name)
    if manifest["inputs_sha256"] != text_hash(inputs / "generation_inputs.json"):
        raise ValueError("A3 run used different generation inputs")
    topics = {t["id"]: t for t in read_json(inputs / "topics.json")}
    generation = {t["topic_id"]: t for t in read_json(inputs / "generation_inputs.json")}
    available = {p.name for p in (run / "answers").iterdir() if p.is_dir()} if (run / "answers").exists() else set()
    selected = sorted(set(topic_ids) if topic_ids else available)
    if not selected or not set(selected) <= topics.keys():
        raise ValueError("Select at least one known topic with existing answers")
    roles = sorted(manifest["models"])
    if roles != ["strong", "weak"]:
        raise ValueError("A4 expects the A3 weak and strong model pair")
    entries = []
    for topic_id in selected:
        identifier(topic_id)
        topic = topics[topic_id]
        refs = [*topic["generation_passages"], topic["judge_reference"]["evaluation_only"]]
        if len({d["id"] for d in refs}) != len(refs) or any(not d["text"].strip() for d in refs):
            raise ValueError("Duplicate/empty reference documents")
        for role in roles:
            path = run / "answers" / topic_id / (role + ".json")
            record = read_json(path) if path.exists() else None
            if record is not None:
                if record["topic_id"] != topic_id or record["model_role"] != role or record["model"] != manifest["models"][role]["model"]:
                    raise ValueError("Answer metadata mismatch")
                nonempty(record["answer"])
                req = record["request"]
                actual = (req["model_instructions"], req["stdin"]) if role == "strong" else tuple(m["content"] for m in req["messages"])
                if actual != (generation[topic_id]["system"], generation[topic_id]["user"]):
                    raise ValueError("Saved answer request differs from frozen common input")
            entries.append({"topic_id": topic_id, "model_role": role,
                            "model": manifest["models"][role]["model"], "record": record,
                            "answer_sha256": digest(record) if record else None,
                            "question": topic["question"], "references": refs})
    random.Random(seed).shuffle(entries)
    for index, entry in enumerate(entries, 1):
        entry["answer_id"] = f"R{index:03d}"
    return entries, {"source_manifest_sha256": digest(manifest), "topics_sha256": text_hash(inputs / "topics.json"),
                     "generation_inputs_sha256": text_hash(inputs / "generation_inputs.json"), "seed": seed,
                     "hash_policy": "UTF-8 text SHA-256 after CRLF/CR normalization to LF (A2 Git portability)",
                     "selected_topics": selected}


def evaluate(run, out, inputs=INPUTS, topic_ids=None, judge=None):
    run, out = Path(run), Path(out)
    if out.resolve() == run.resolve() or run.resolve() in out.resolve().parents or out.resolve() in run.resolve().parents:
        raise ValueError("Evaluation output must be separate from the generation run")
    judge = judge or Judge()
    entries, provenance = load_plan(run, inputs, topic_ids)
    mapping = [{k: e[k] for k in ("answer_id", "topic_id", "model_role", "model", "answer_sha256")} for e in entries]
    manifest = {**provenance, "judge": judge.config, "protocol_sha256": protocol_hash(), "mapping": mapping,
                "reuse_from": repo_path(judge.reuse_from) if getattr(judge, "reuse_from", None) else None,
                "scope": "Existing answers only; automated evidence-relative estimates, U is not falsehood"}
    manifest_path = out / "manifest.json"
    if manifest_path.exists() and read_json(manifest_path) != manifest:
        raise ValueError("Inputs, evaluator, order or config changed; use a new --out")
    save_json(manifest_path, manifest)
    responses, claims_rows, exclusions = [], [], []
    for entry in entries:
        aid, record = entry["answer_id"], entry["record"]
        row = {k: entry[k] for k in ("answer_id", "topic_id", "model_role", "model")}
        row.update(status="missing", claims=None, S=None, C=None, U=None, support_rate=None,
                   contradiction_rate=None, unverified_rate=None, words=len(record["answer"].split()) if record else None,
                   error=None)
        if record is not None:
            try:
                data = {"answer_id": aid, "question": entry["question"], "answer": record["answer"]}
                atoms = judge.call("decompose", data, DECOMPOSITION, out / "stages" / aid / "decompose",
                                   lambda value: check_decomposition(value, record["answer"]))
                check_decomposition(atoms, record["answer"])
                labels_data = {**data, "claims": atoms["claims"], "reference_documents": entry["references"]}
                if atoms["claims"]:
                    labels = judge.call("judge", labels_data, JUDGMENTS, out / "stages" / aid / "judge",
                                        lambda value: check_judgments(value, atoms["claims"], entry["references"]))
                else:
                    labels = {"judgments": []}  # No paid call or fabricated label for an empty claim set.
                check_judgments(labels, atoms["claims"], entry["references"])
                by_id = {j["id"]: j for j in labels["judgments"]}
                counts = Counter(j["label"] for j in labels["judgments"])
                n = len(atoms["claims"])
                row.update(status="scored", claims=n, **{k: counts[k] for k in ("S", "C", "U")},
                           support_rate=ratio(counts["S"], n), contradiction_rate=ratio(counts["C"], n),
                           unverified_rate=ratio(counts["U"], n))
                for claim in atoms["claims"]:
                    label = by_id[claim["id"]]
                    claims_rows.append({"answer_id": aid, "topic_id": entry["topic_id"], "model_role": entry["model_role"],
                                        "model": entry["model"], "claim_id": claim["id"], "claim": claim["text"],
                                        "original_quote": claim["quote"], "label": label["label"], "reason": label["reason"],
                                        "evidence": canonical(label["evidence"])})
                exclusions.extend({"answer_id": aid, **x} for x in atoms["excluded"])
            except (CallError, ValueError, OSError) as exc:
                row.update(status="failed", error=redact(str(exc))[:2000])
        responses.append(row)
        print(f"{aid}: {row['status']}", flush=True)
    return export(out, manifest, responses, claims_rows, exclusions)


def export(out, manifest, responses, claims, exclusions):
    groups = []
    roles = sorted({r["model_role"] for r in responses})
    for role in roles:
        expected = [r for r in responses if r["model_role"] == role]
        scored = [r for r in expected if r["status"] == "scored"]
        total = sum(r["claims"] for r in scored)
        counts = {k: sum(r[k] for r in scored) for k in ("S", "C", "U")}
        group = {"model_role": role, "model": expected[0]["model"], "expected": len(expected),
                 "scored": len(scored), "failed": sum(r["status"] == "failed" for r in expected),
                 "missing": sum(r["status"] == "missing" for r in expected),
                 "zero_claim_responses": sum(r["claims"] == 0 for r in scored),
                 "claims": total if scored else None, **{k: counts[k] if scored else None for k in counts},
                 "support_rate": ratio(counts["S"], total), "contradiction_rate": ratio(counts["C"], total),
                 "unverified_rate": ratio(counts["U"], total),
                 "mean_supported": mean(r["S"] for r in scored) if scored else None,
                 "mean_claims": mean(r["claims"] for r in scored) if scored else None,
                 "mean_words_scored": mean(r["words"] for r in scored) if scored else None}
        for name in ("support_rate", "contradiction_rate", "unverified_rate"):
            values = [r[name] for r in scored if r[name] is not None]
            group["mean_response_" + name] = mean(values) if values else None
        groups.append(group)
    total_c = sum(r["C"] for r in responses if r["status"] == "scored")
    total_claims = sum(r["claims"] for r in responses if r["status"] == "scored")
    compare_c = total_c >= 10 and (ratio(total_c, total_claims) or 0) >= .05
    pairs = []
    for tid in manifest["selected_topics"]:
        pair = {r["model_role"]: r for r in responses if r["topic_id"] == tid}
        matched = all(role in pair and pair[role]["status"] == "scored" for role in ("weak", "strong"))
        diff = {"topic_id": tid, "both_scored": matched}
        for name in ("support_rate", "contradiction_rate", "unverified_rate", "S", "claims", "words"):
            valid = matched and all(pair[role][name] is not None for role in ("weak", "strong"))
            if name == "contradiction_rate" and not compare_c:
                valid = False
            diff["strong_minus_weak_" + name] = pair["strong"][name] - pair["weak"][name] if valid else None
        pairs.append(diff)
    report = {"scope": manifest["scope"], "judge": manifest["judge"], "groups": groups, "paired_topics": pairs,
              "C_quantitative_comparison": compare_c,
              "responses": responses, "exclusions": exclusions,
              "notes": ["S/C/U evidence quotes are validated substrings, not semantic proof; human review remains necessary.",
                        "Rates pool claims within model; mean_response rates separately average non-null response rates.",
                        "Missing/failed responses have null counts and rates; zero-claim scored answers have zero counts and null rates.",
                        "C rate differences are null unless at least 10 C claims and 5% C overall; raw C counts/rates remain descriptive.",
                        "Pair differences only use same-topic scored partners; rates require nonzero claims on both sides."]}
    out = Path(out)
    save_json(out / "report.json", report)
    save_json(out / "claims.json", claims)
    write_csv(out / "claims.csv", claims)
    write_csv(out / "responses.csv", responses)
    write_csv(out / "model_summary.csv", groups)
    write_csv(out / "paired_topics.csv", pairs)
    def display(value):
        return "N/A" if value is None else str(round(value, 4) if isinstance(value, float) else value)
    lines = ["# Existing-answer S/C/U evaluation", "", manifest["scope"], "",
             "Judge: gpt-6.1-sol / medium. Automated labels; these trial outputs are not formal experiment results.", "",
             "| Model | Scored / expected | Failed | Missing | Zero claims | S | C | U | S rate | Mean S | Mean claims | Mean words (scored) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in groups:
        values = [g["model"], f"{g['scored']}/{g['expected']}", *[display(g[k]) for k in
                  ("failed", "missing", "zero_claim_responses", "S", "C", "U", "support_rate", "mean_supported", "mean_claims", "mean_words_scored")]]
        lines.append("| " + " | ".join(values) + " |")
    lines += ["", "C quantitative comparison threshold met: " + str(report["C_quantitative_comparison"]), "", *report["notes"],
              "", "See claims.json/claims.csv for original quotes, judgments and exact source evidence; manifest.json contains the separate author mapping."]
    (out / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--topics", nargs="+")
    parser.add_argument("--reuse-from", type=Path, help="Reuse only exact-input, revalidated successful stages from another evaluation")
    args = parser.parse_args()
    with run_lock(args.out):
        report = evaluate(args.run, args.out, topic_ids=args.topics, judge=Judge(reuse_from=args.reuse_from))
    if any(g["failed"] or g["missing"] for g in report["groups"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
