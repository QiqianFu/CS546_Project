"""Freeze the 8 topics, evidence, and shared generation inputs for the two-model comparison.

Rule (fixed before any comparison output exists): walk the ALCE-ELI5 candidates in the
seed-546 import order, skip the three pilot topics, and keep the first 8 whose ALCE
oracle-reranked top-5 passages cover at least one ALCE reference claim (answers_found).

Usage: python compare/freeze_inputs.py
"""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ragstudy.data import import_alce, records  # noqa: E402

BM25 = ROOT / "data/raw/eli5_eval_bm25_top100.json"
ORACLE = ROOT / "data/raw/eli5_eval_bm25_top100_reranked_oracle.json"
PROMPT = ROOT / "compare/prompts/generation.txt"
OUT = ROOT / "compare/inputs"
SEED, POOL, TOPICS, PASSAGES = 546, 60, 8, 5
PILOT = {"alce_eli5_57", "alce_eli5_40", "alce_eli5_536"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def coverage(doc_list, n_claims):
    found = [json.loads(d["answers_found"]) if isinstance(d["answers_found"], str) else d["answers_found"]
             for d in doc_list]
    return sum(any(f[j] for f in found) for j in range(n_claims))


def render_user(question, passages):
    blocks = [f"[{p['id']}] {p['title']}\n{p['text']}" for p in passages]
    return ("Source passages:\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {question}\n"
            "Explain the main mechanism or reasons clearly and concisely.")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        candidates = import_alce(BM25, Path(tmp) / "pool.json", POOL, SEED)
    oracle = records(ORACLE)
    system = PROMPT.read_text(encoding="utf-8").strip()
    topics, skipped = [], []
    for c in candidates:
        if c["id"] in PILOT:
            continue
        o = oracle[c["provenance"]["original_index"]]
        if o["question"] != c["question"]:
            raise ValueError(f"{c['id']}: oracle question mismatch")
        docs = o["docs"][:PASSAGES]
        covered = coverage(docs, len(o["claims"]))
        if covered == 0:
            skipped.append({"id": c["id"], "question": c["question"], "claims_covered": 0})
            continue
        passages = [{"id": str(i + 1), "title": d["title"], "text": d["text"], "url": d.get("url", "")}
                    for i, d in enumerate(docs)]
        reference = ("ALCE reference answer:\n" + o["answer"] + "\n\nALCE reference claims:\n"
                     + "\n".join(f"- {x}" for x in o["claims"]))
        topics.append({
            "id": c["id"], "question": c["question"],
            "provenance": {"dataset": "ALCE-ELI5", "original_index": c["provenance"]["original_index"],
                           "selection_seed": SEED, "passages": "ALCE oracle-reranked top-5"},
            "claims_covered_by_passages": f"{covered}/{len(o['claims'])}",
            "generation_passages": passages,
            "judge_reference": {"passages": "same as generation_passages",
                                "evaluation_only": {"id": "alce_reference", "text": reference}},
        })
        if len(topics) == TOPICS:
            break
    if len(topics) < TOPICS:
        raise ValueError(f"Only {len(topics)} eligible topics in the first {POOL} candidates")
    inputs = []
    for t in topics:
        user = render_user(t["question"], t["generation_passages"])
        inputs.append({"topic_id": t["id"], "system": system, "user": user,
                       "single_prompt": system + "\n\n" + user})
    OUT.mkdir(parents=True, exist_ok=True)
    dump = lambda obj: json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    (OUT / "topics.json").write_text(dump(topics), encoding="utf-8")
    (OUT / "generation_inputs.json").write_text(dump(inputs), encoding="utf-8")
    manifest = {
        "rule": __doc__.strip().splitlines()[2:5],
        "selected": [t["id"] for t in topics], "skipped_zero_coverage": skipped,
        "source_sha256": {"eli5_eval_bm25_top100.json": sha256_file(BM25),
                          "eli5_eval_bm25_top100_reranked_oracle.json": sha256_file(ORACLE)},
        "output_sha256": {name: sha256_file(OUT / name) for name in ("topics.json", "generation_inputs.json")},
        "prompt_sha256": sha256_file(PROMPT),
    }
    (OUT / "manifest.json").write_text(dump(manifest), encoding="utf-8")
    print(dump(manifest))


if __name__ == "__main__":
    main()
