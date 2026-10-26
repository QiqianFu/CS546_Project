"""Prepare the formal A6 blind human-review packet from saved evaluation outputs.

Run from the repository root after all 16 answers have been scored:
  python -B scripts/a6_prepare_review.py
No model is called. Existing reviewer files are never overwritten with different data.
"""
import csv
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compare.evaluate import INPUTS, load_plan, protocol_hash  # noqa: E402
from ragstudy.common import read_json, save_json  # noqa: E402

RUN = ROOT / "compare/outputs/a6-formal-20261026-v2"
EVALUATION = ROOT / "compare/evaluations/a6-formal-20261026-v1"
OUT = ROOT / "arena/reviews/a6-formal-20261026-v1"
SEED = 546
FIELDS = ("answer_id", "claim_id", "claim", "original_quote", "reviewer_name",
          "review_label", "evidence_document_ids", "evidence_quotes", "split_issue", "notes")


def preserve_json(path, value):
    if path.exists():
        if read_json(path) != value:
            raise ValueError(f"Existing review artifact changed: {path}")
        return
    save_json(path, value)


def prepare(run=RUN, evaluation=EVALUATION, out=OUT):
    run, evaluation, out = Path(run), Path(evaluation), Path(out)
    entries, provenance = load_plan(run, INPUTS, read_json(INPUTS / "manifest.json")["selected"])
    manifest = read_json(evaluation / "manifest.json")
    mapping = [{key: entry[key] for key in
                ("answer_id", "topic_id", "model_role", "model", "answer_sha256")}
               for entry in entries]
    if (manifest["source_manifest_sha256"] != provenance["source_manifest_sha256"]
            or manifest["mapping"] != mapping or manifest["protocol_sha256"] != protocol_hash()):
        raise ValueError("Evaluation and frozen source/protocol do not match")
    report = read_json(evaluation / "report.json")
    if len(entries) != 16 or any(r["status"] != "scored" for r in report["responses"]):
        raise ValueError("A6 review requires all 16 formal answers to be scored")
    claims = read_json(evaluation / "claims.json")
    if sum(r["claims"] for r in report["responses"]) != len(claims):
        raise ValueError("Claim count disagrees with response report")

    rng = random.Random(SEED)
    selected = []
    for aid in sorted({entry["answer_id"] for entry in entries}):
        pool = sorted((c for c in claims if c["answer_id"] == aid),
                      key=lambda c: int(c["claim_id"][1:]))
        selected.extend(rng.sample(pool, math.ceil(len(pool) * 0.2)))
    selected.sort(key=lambda c: (c["answer_id"], int(c["claim_id"][1:])))
    rows = [{**{field: claim[field] for field in FIELDS[:4]},
             **{field: "" for field in FIELDS[4:]}} for claim in selected]
    worksheet = out / "human_review.csv"
    if worksheet.exists():
        with worksheet.open(encoding="utf-8", newline="") as stream:
            existing = list(csv.DictReader(stream))
        if existing != rows:
            raise ValueError("Review worksheet has been edited; preserve the human judgments")

    context = {"scope": "A6 formal human spot check; no human judgments recorded yet",
               "answers": [{"answer_id": e["answer_id"], "question": e["question"],
                            "answer": e["record"]["answer"],
                            "reference_documents": e["references"]} for e in entries]}
    counts = Counter(c["model_role"] for c in claims)
    sample_counts = Counter(c["model_role"] for c in selected)
    key = {"visibility": "Coordinator only; open after independent review",
           "sampling": "seed 546; ceil(20% of claims per anonymous answer); labels ignored",
           "source_generation_manifest_sha256": provenance["source_manifest_sha256"],
           "evaluation_protocol_sha256": manifest["protocol_sha256"],
           "coverage": {role: {"sampled": sample_counts[role], "claims": counts[role]}
                        for role in ("weak", "strong")},
           "mapping": [{"answer_id": e["answer_id"], "topic_id": e["topic_id"],
                        "model_role": e["model_role"], "model": e["model"]} for e in entries],
           "sample": [{"answer_id": c["answer_id"], "claim_id": c["claim_id"],
                       "automated_label": c["label"], "automated_reason": c["reason"],
                       "automated_evidence": c["evidence"]} for c in selected]}
    instructions = """# A6 正式匿名人工抽查

`human_review.csv` 和 `human_review_context.json` 是交给审查者的材料，不含模型身份或自动标签。`coordinator_key.json` 仅供协调者使用；独立审查完成并保存前不要打开。回答风格仍可能暴露模型身份，因此盲审并不完全。

逐行查看 CSV 时，请在上下文文件中阅读该题的完整回答和全部参考材料。检查陈述是否可独立核查、是否保留原文的限定条件；另通读完整回答，检查遗漏或重叠的事实陈述。

填写 `reviewer_name`（审查者姓名）和 `review_label`（人工标签 S/C/U）：S 表示材料支持陈述完整含义，C 表示材料明确反驳，U 表示材料既不能充分支持也不能明确反驳。U 不等于事实错误。对 S/C，请在 `evidence_document_ids` 和 `evidence_quotes` 填写文档 ID 与可逐字定位的证据原文；拆分或遗漏问题写入 `split_issue`，其他说明写入 `notes`。CSV 字段名与题目、回答、证据原文保留英文，便于程序核对和逐字引用。

保存填写后的 CSV，再由协调者打开 `coordinator_key.json`，对照自动标签并另存分歧记录。自动评测的原始标签和主表保持不变。空白审查表不算已完成人工复核。

抽样规则：固定随机种子 546；不查看自动标签，对每条匿名回答抽取 `ceil(20%)` 的陈述。16 条回答都已评分，因此两个模型各自都达到至少 20% 的抽查比例。
"""
    out.mkdir(parents=True, exist_ok=True)
    preserve_json(out / "human_review_context.json", context)
    preserve_json(out / "coordinator_key.json", key)
    readme = out / "README.md"
    if readme.exists() and readme.read_text(encoding="utf-8") != instructions:
        raise ValueError("Existing reviewer instructions changed")
    if not readme.exists():
        readme.write_text(instructions, encoding="utf-8")
    if not worksheet.exists():
        with worksheet.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    return key["coverage"]


if __name__ == "__main__":
    print(json.dumps(prepare(), ensure_ascii=False, indent=2))
