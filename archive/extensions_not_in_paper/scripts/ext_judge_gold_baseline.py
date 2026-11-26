"""A6 extension (2026-11-20): the unchanged judge against two human-labeled sets.

70 Factcheck-GPT claims and 50 SALAD sentences (seed 546, stratified by gold label); see REPORT.md.
Source data is downloaded to the git-ignored work/ folder and not redistributed here.
Run from the repo root: python scripts/ext_judge_gold_baseline.py
"""
import collections, json, random, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compare.evaluate import Judge, JUDGMENTS, check_judgments  # noqa: E402

OUT = ROOT / "reports" / "a6-extensions-20261120"
CACHE = ROOT / "work" / "ext-inputs"; CACHE.mkdir(parents=True, exist_ok=True)
SEED = 546


def fetch(url, name):
    path = CACHE / name
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(url).read())
    return path.read_text(encoding="utf-8")


def factcheck_items():
    raw = fetch("https://raw.githubusercontent.com/yuxiaw/Factcheck-GPT/main/subtasks/subtask3_claim_evidence_stance.jsonl", "fcgpt_stance.jsonl")
    groups = collections.OrderedDict()
    for line in raw.splitlines():
        if line.strip():
            row = json.loads(line)
            groups.setdefault(row["claim"], []).append(row)
    buckets = collections.defaultdict(list)
    for claim, rows in groups.items():
        stances = [r["stance"] for r in rows]
        full, refute, partial = "completely-support" in stances, "refute" in stances, "partially-support" in stances
        if full and refute:
            continue
        gold = "S" if full else "C" if refute else "partial" if partial else "U"
        buckets[gold].append((claim, rows))
    rng = random.Random(SEED)
    items = []
    for gold, n in (("S", 20), ("C", 20), ("U", 20), ("partial", 10)):
        for claim, rows in rng.sample(buckets[gold], n):
            docs = [{"id": str(i + 1), "title": "", "text": r["evidence"]} for i, r in enumerate(rows)]
            items.append({"set": "factcheck", "gold": gold, "claim": claim, "question": "(not provided)",
                          "answer": claim, "docs": docs, "stances": [r["stance"] for r in rows]})
    return items


def salad_items():
    base = "https://raw.githubusercontent.com/timchen0618/LFQA-Verification/main/data/"
    docs = {q["question_id"]: q["docs"] for q in json.loads(fetch(base + "docs/docs-webgpt.json", "salad_docs_webgpt.json"))}
    buckets = collections.defaultdict(list)
    for config in ("gpt3_wdoc", "alpaca_wdoc"):
        for q in json.loads(fetch(base + f"annotations/annotations-{config}.json", f"salad_{config}.json")):
            if q["question_id"] not in docs:
                continue
            answer = " ".join(a["answer"].strip() for a in q["annotations"])
            for a in q["annotations"]:
                labels = a["labels"]
                top, count = collections.Counter(labels).most_common(1)[0]
                if count == 3 and top in ("supported", "not_supported"):
                    gold = top
                elif count >= 2 and top == "partially":
                    gold = "partially"
                else:
                    continue
                buckets[gold].append((config, q, a, answer))
    rng = random.Random(SEED)
    items = []
    for gold, n in (("supported", 20), ("not_supported", 20), ("partially", 10)):
        for config, q, a, answer in rng.sample(buckets[gold], n):
            refs = [{"id": str(i + 1), "title": d.get("title", ""), "text": d["text"]} for i, d in enumerate(docs[q["question_id"]])]
            items.append({"set": "salad", "gold": gold, "claim": a["answer"].strip(), "question": q["question"],
                          "answer": answer, "docs": refs, "config": config, "labels": a["labels"]})
    return items


def run(index_item):
    index, item = index_item
    claims = [{"id": "C1", "text": item["claim"], "quote": item["claim"]}]
    data = {"answer_id": f"B{index:03d}", "question": item["question"], "answer": item["answer"],
            "claims": claims, "reference_documents": item["docs"]}
    try:
        out = Judge().call("judge", data, JUDGMENTS, ROOT / "work" / "judge-baseline" / "stages" / f"B{index:03d}" / "judge",
                           lambda value: check_judgments(value, claims, item["docs"]))
        j = out["judgments"][0]
        return {**{k: item[k] for k in item if k != "docs"}, "index": index, "pred": j["label"],
                "reason": j["reason"], "evidence": j["evidence"], "n_docs": len(item["docs"])}
    except Exception as exc:  # keep going; report failures
        return {**{k: item[k] for k in item if k != "docs"}, "index": index, "pred": None, "error": str(exc)[:300]}


if __name__ == "__main__":
    items = factcheck_items() + salad_items()
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(items)
    todo = list(enumerate(items))[:limit] if limit < len(items) else list(enumerate(items))
    if limit < len(items):  # smoke test: one from each set
        todo = [todo[0], (70, items[70])]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(run, todo))
    (OUT / ("gold_baseline_results.json" if limit >= len(items) else "gold_baseline_smoke.json")).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(results), "done;", sum(r["pred"] is None for r in results), "failed")
