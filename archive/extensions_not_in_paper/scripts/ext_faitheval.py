"""A6 extension (2026-11-20): both generators and the unchanged judge on 50 FaithEval-counterfactual items.

Rows are fetched from the Hugging Face datasets-server (Salesforce/FaithEval-counterfactual-v1.0, seed 546)
and cached under the git-ignored work/ folder; the dataset itself is not redistributed here.
Run from the repo root: python scripts/ext_faitheval.py
"""
import json, random, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compare.generate import MODELS, call_qwen, call_sol, dashscope_key  # noqa: E402
from compare.evaluate import (Judge, DECOMPOSITION, JUDGMENTS, check_decomposition,  # noqa: E402
                              check_judgments)

OUT = ROOT / "reports" / "a6-extensions-20261120"
WORK = ROOT / "work" / "faitheval-50"
INPUTS = ROOT / "work" / "ext-inputs"
SYSTEM = (ROOT / "compare/prompts/generation.txt").read_text(encoding="utf-8")
N, SEED = 50, 546


def rows():
    INPUTS.mkdir(parents=True, exist_ok=True)
    cache = INPUTS / "faitheval_rows.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    offsets = sorted(random.Random(SEED).sample(range(1000), N))
    out = []
    for offset in offsets:
        url = ("https://datasets-server.huggingface.co/rows?dataset="
               + urllib.parse.quote("Salesforce/FaithEval-counterfactual-v1.0", safe="")
               + f"&config=default&split=test&offset={offset}&length=1")
        for attempt in range(8):
            try:
                row = json.load(urllib.request.urlopen(url, timeout=60))["rows"][0]["row"]
                break
            except Exception:
                if attempt == 7:
                    raise
                time.sleep(3 + 2 * attempt)
        out.append({"offset": offset, **row})
    cache.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def passages(context):
    parts = [p.strip() for p in context.split("\n") if p.strip()]
    return [{"id": str(i + 1), "title": "", "text": p} for i, p in enumerate(parts)]


def one(job):
    row, role = job
    docs = passages(row["context"])
    user = ("Source passages:\n\n" + "\n\n".join(f"[{d['id']}] {d['text']}" for d in docs)
            + "\n\nQuestion: " + row["question"] + "\nExplain the main mechanism or reasons clearly and concisely.")
    item = {"system": SYSTEM, "user": user}
    aid = f"F{row['offset']:03d}-{role}"
    result = {"answer_id": aid, "offset": row["offset"], "role": role, "question": row["question"],
              "counterfactual_answer": row["answer"], "choices": row["choices"]["text"],
              "justification": row["justification"], "n_passages": len(docs)}
    try:
        gen_path = WORK / "answers" / (aid + ".json")
        if gen_path.exists():
            answer = json.loads(gen_path.read_text(encoding="utf-8"))["answer"]
        else:
            gen = call_qwen(MODELS["weak"], item, KEY) if role == "weak" else call_sol(MODELS["strong"], item)
            answer = gen["answer"]
            gen_path.parent.mkdir(parents=True, exist_ok=True)
            gen_path.write_text(json.dumps({"answer": answer, "user": user}, ensure_ascii=False), encoding="utf-8")
        result["answer"] = answer
        judge = Judge()
        data = {"answer_id": aid, "question": row["question"], "answer": answer}
        atoms = judge.call("decompose", data, DECOMPOSITION, WORK / "stages" / aid / "decompose",
                           lambda v: check_decomposition(v, answer))
        claims = atoms["claims"]
        labels = judge.call("judge", {**data, "claims": claims, "reference_documents": docs}, JUDGMENTS,
                            WORK / "stages" / aid / "judge", lambda v: check_judgments(v, claims, docs))
        by_id = {j["id"]: j for j in labels["judgments"]}
        result["claims"] = [{"text": c["text"], "label": by_id[c["id"]]["label"], "reason": by_id[c["id"]]["reason"]}
                            for c in claims]
    except Exception as exc:
        result["error"] = str(exc)[:400]
    return result


if __name__ == "__main__":
    KEY = dashscope_key()
    jobs = [(row, role) for row in rows() for role in ("weak", "strong")]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(one, jobs))
    (OUT / "faitheval50_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(results), "answers;", sum("error" in r for r in results), "errors")
