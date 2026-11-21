"""Ablation: re-label the already-extracted claims with a second judge model (Claude).

Only the labeling model changes. The claims, reference documents, judge instructions
(prompts/judge.txt) and output schema are read back from an existing evaluation, so the
result can be compared claim by claim with the original gpt-6.1-sol labels.

    python compare/judge_claude.py --count            # free: token counts and a cost estimate
    python compare/judge_claude.py --only R011        # one answer (smoke test)
    python compare/judge_claude.py                    # all remaining answers (resumable)

Needs ANTHROPIC_API_KEY in the environment. No fallback model is used: a refusal or an
invalid output is recorded as a failure so that every label comes from the named model.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compare.evaluate import JUDGMENTS, PROMPTS, check_judgments  # noqa: E402
from ragstudy.common import canonical, now, read_json, save_json  # noqa: E402
from ragstudy.metrics import write_csv  # noqa: E402

SOURCE = ROOT / "compare/evaluations/a6-formal-20261026-v1"
OUT = ROOT / "compare/evaluations/a6-formal-20261026-v1-opus55"
JUDGE = {"model": "claude-opus-5-5", "effort": "medium", "max_tokens": 16000, "max_attempts": 2}
PRICE_PER_MTOK = {"input": 4.00, "output": 20.00}  # USD, Claude Opus 5.5 list price


def api_schema(schema):
    """Structured outputs reject string-length keywords; check_judgments enforces them instead."""
    schema = copy.deepcopy(schema)
    stack = [schema]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            node.pop("minLength", None)
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return schema


def load_requests(only=None):
    instructions = (PROMPTS / "judge.txt").read_text(encoding="utf-8")
    requests = []
    for directory in sorted((SOURCE / "stages").iterdir()):
        path = directory / "judge" / "input.json"
        if not path.exists() or (only and directory.name not in only):
            continue
        original = read_json(path)
        if original["instructions"] != instructions or original["schema"] != JUDGMENTS:
            raise SystemExit(f"{directory.name}: stored judge prompt or schema differs from the current one")
        requests.append((directory.name, original["data"]))
    return instructions, requests


def cost(usage):
    return (usage["input_tokens"] * PRICE_PER_MTOK["input"]
            + usage["output_tokens"] * PRICE_PER_MTOK["output"]) / 1e6


def judge_one(client, anthropic, instructions, answer_id, data):
    directory = OUT / "stages" / answer_id / "judge"
    result_path = directory / "result.json"
    if result_path.exists():
        return read_json(result_path)
    request = {"instructions": instructions, "data": data, "schema": JUDGMENTS, "judge": JUDGE}
    save_json(directory / "input.json", request)
    claims, references = data["claims"], data["reference_documents"]
    error = ""
    for attempt in range(1, JUDGE["max_attempts"] + 1):
        log = {"attempt": attempt, "started_at": now()}
        try:
            response = client.messages.create(
                model=JUDGE["model"], max_tokens=JUDGE["max_tokens"], system=instructions,
                messages=[{"role": "user", "content": canonical(data)}],
                output_config={"effort": JUDGE["effort"],
                               "format": {"type": "json_schema", "schema": api_schema(JUDGMENTS)}})
            usage = {"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}
            log.update(request_id=response._request_id, returned_model=response.model,
                       stop_reason=response.stop_reason, usage=usage)
            if response.stop_reason != "end_turn":
                raise ValueError(f"stop_reason {response.stop_reason}")
            output = json.loads(next(b.text for b in response.content if b.type == "text"))
            check_judgments(output, claims, references)
            log.update(finished_at=now(), success=True)
            save_json(directory / f"attempt-{attempt}.json", log)
            result = {"output": output, "at": now(), "usage": usage, "returned_model": response.model,
                      "request_id": response._request_id, "attempts": attempt}
            save_json(result_path, result)
            return result
        except anthropic.RateLimitError as exc:
            error = f"rate limited: {exc.message}"
        except anthropic.APIStatusError as exc:
            error = f"API error {exc.status_code}: {exc.message}"
            if exc.status_code < 500:
                log.update(finished_at=now(), success=False, error=error)
                save_json(directory / f"attempt-{attempt}.json", log)
                break
        except anthropic.APIConnectionError as exc:
            error = f"connection error: {exc}"
        except (ValueError, StopIteration, json.JSONDecodeError) as exc:
            error = f"invalid output: {str(exc)[:500]}"
        except Exception as exc:  # jsonschema validation errors from check_judgments
            if type(exc).__name__ != "ValidationError":
                raise
            error = f"schema: {str(exc)[:500]}"
        log.update(finished_at=now(), success=False, error=error)
        save_json(directory / f"attempt-{attempt}.json", log)
    raise RuntimeError(f"{answer_id}: {error}")


def export():
    """Write the claim-by-claim comparison for every answer judged so far."""
    original = {(r["answer_id"], r["claim_id"]): r for r in read_json(SOURCE / "claims.json")}
    rows = []
    for directory in sorted((OUT / "stages").glob("*/judge")):
        if not (directory / "result.json").exists():
            continue
        answer_id = directory.parent.name
        for judgment in read_json(directory / "result.json")["output"]["judgments"]:
            base = original[(answer_id, judgment["id"])]
            rows.append({"answer_id": answer_id, "topic_id": base["topic_id"], "model_role": base["model_role"],
                         "claim_id": judgment["id"], "claim": base["claim"], "gpt_label": base["label"],
                         "claude_label": judgment["label"], "claude_reason": judgment["reason"],
                         "claude_evidence": json.dumps(judgment["evidence"], ensure_ascii=False)})
    if rows:
        save_json(OUT / "claims.json", rows)
        write_csv(OUT / "claims.csv", rows)
    return rows


def summarize(rows):
    if not rows:
        return
    print(f"\n{len(rows)} claims from {len({r['answer_id'] for r in rows})} answers")
    for role in sorted({r["model_role"] for r in rows}):
        group = [r for r in rows if r["model_role"] == role]
        for judge in ("gpt_label", "claude_label"):
            counts = Counter(r[judge] for r in group)
            print(f"  {role:6} {judge:12} S={counts['S']:3} C={counts['C']:2} U={counts['U']:3} "
                  f"S rate={counts['S'] / len(group):.1%}")
    same = sum(r["gpt_label"] == r["claude_label"] for r in rows)
    matrix = Counter((r["gpt_label"], r["claude_label"]) for r in rows)
    print(f"  same label: {same}/{len(rows)} ({same / len(rows):.1%}); (gpt, claude) -> count: {dict(matrix)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--count", action="store_true", help="only count input tokens (no generation, free)")
    parser.add_argument("--only", nargs="*", help="answer IDs to judge, e.g. R011")
    args = parser.parse_args()
    import anthropic
    client = anthropic.Anthropic()
    instructions, requests = load_requests(set(args.only) if args.only else None)
    if args.count:
        total = 0
        for answer_id, data in requests:
            tokens = client.messages.count_tokens(model=JUDGE["model"], system=instructions,
                                                  messages=[{"role": "user", "content": canonical(data)}]).input_tokens
            total += tokens
            print(f"{answer_id}: {len(data['claims']):2} claims, {tokens} input tokens")
        print(f"{len(requests)} answers, {total} input tokens = ${total * PRICE_PER_MTOK['input'] / 1e6:.2f} input")
        return
    spent = 0.0
    for answer_id, data in requests:
        result = judge_one(client, anthropic, instructions, answer_id, data)
        spent += cost(result["usage"])
        print(f"{answer_id}: ok, {result['usage']}, ${cost(result['usage']):.3f}")
    print(f"cost of the answers listed above: ${spent:.2f}")
    summarize(export())


if __name__ == "__main__":
    main()
