"""Render the frozen A6 answers and judge claims as a topic-by-topic reading copy."""

from __future__ import annotations

import csv
import html
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "compare/inputs/topics.json"
OUTPUTS = ROOT / "compare/outputs/a6-formal-20261026-v2/answers"
EVAL = ROOT / "compare/evaluations/a6-formal-20261026-v1"
DEST = ROOT / "reports/a6-formal-20261026/CLAIMS_BY_TOPIC.md"
HTML_DEST = ROOT / "reports/a6-formal-20261026/CLAIMS_BY_TOPIC.html"
ROLES = (("weak", "qwen-flash"), ("strong", "gpt-5.6-sol"))


def counts(items: list[dict[str, str]]) -> str:
    found = Counter(item["label"] for item in items)
    return f"S={found['S']} / C={found['C']} / U={found['U']} ({len(items)} claims)"


def markdown_text(value: str) -> str:
    value = " ".join(value.split())
    for char in ("\\", "*", "_", "[", "]", "`", "|"):
        value = value.replace(char, "\\" + char)
    return value


def evidence_items(item: dict[str, str]) -> list[dict[str, str]]:
    evidence = json.loads(item["evidence"])
    if not isinstance(evidence, list):
        raise ValueError(f"Invalid evidence: {item['answer_id']}/{item['claim_id']}")
    if item["label"] in {"S", "C"} and not evidence:
        raise ValueError(f"Missing evidence: {item['answer_id']}/{item['claim_id']}")
    if item["label"] == "U" and evidence:
        raise ValueError(f"Unexpected U evidence: {item['answer_id']}/{item['claim_id']}")
    for citation in evidence:
        if not isinstance(citation, dict) or not {"document_id", "quote"} <= citation.keys():
            raise ValueError(f"Invalid citation: {item['answer_id']}/{item['claim_id']}")
    return evidence


def render_html(topics: list[dict], by_pair: dict, response_by_pair: dict) -> None:
    parts = ["""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>A6 answers and S/C/U atomic claims by question</title>
<style>
:root{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#202a36;background:#f4f6f8}
*{box-sizing:border-box}body{margin:0}header{background:#17324d;color:white;padding:28px max(24px,calc((100vw - 1380px)/2))}
h1{font-size:1.7rem;margin:0 0 10px}header p{max-width:1000px;line-height:1.6;margin:8px 0}
main{max-width:1440px;margin:auto;padding:24px}.legend{display:flex;gap:12px;flex-wrap:wrap;margin:0 0 24px}
.legend span,.chip{border-radius:999px;padding:3px 9px;font-weight:700;font-size:.84rem}
.s{--accent:#147d51;--pale:#e4f5eb}.c{--accent:#b13b39;--pale:#fae9e8}.u{--accent:#866014;--pale:#fcf2d9}
.chip{background:var(--pale);color:var(--accent);display:inline-block;min-width:34px;text-align:center}
.topic{background:white;border:1px solid #dbe1e6;border-radius:14px;margin:0 0 18px;box-shadow:0 2px 10px #172b3d0d}
.topic>summary{cursor:pointer;padding:18px 22px;font-size:1.1rem;font-weight:700;line-height:1.4}
.topic>summary small{display:block;color:#536373;font-weight:400;margin-top:4px;font-size:.85rem}
.models{display:grid;grid-template-columns:1fr 1fr;gap:18px;padding:0 18px 18px}
.model{min-width:0;background:#fbfcfd;border:1px solid #e2e7eb;border-radius:10px;padding:18px}
.model h3{margin:0 0 4px}.counts{color:#4f5d6c;font-size:.9rem;margin:0 0 16px}
.answer{white-space:pre-wrap;line-height:1.65;background:white;border-left:3px solid #8095a8;padding:12px 14px;margin:8px 0 20px}
.claim{border:1px solid #e2e7eb;border-left:4px solid var(--accent);border-radius:7px;background:white;margin:8px 0}
.claim>summary{cursor:pointer;list-style:none;display:flex;gap:8px;align-items:baseline;padding:10px 12px;line-height:1.5}
.claim>summary::-webkit-details-marker{display:none}.claim>summary:after{content:"⌄";margin-left:auto;color:#687887}
.claim[open]>summary:after{content:"⌃"}.claim-id{color:#536373;white-space:nowrap;font-size:.85rem}
.claim-body{padding:0 14px 12px 54px;line-height:1.55;color:#364453}
.claim-body p{margin:8px 0}.claim-body strong{color:#1d2e3f}.evidence{background:#f4f6f8;border-radius:6px;padding:8px 10px;margin:8px 0}
.note{font-size:.84rem;color:#5d6a78}.topic>.models{border-top:1px solid #edf0f2}
@media(max-width:900px){.models{grid-template-columns:1fr}header{padding:24px}main{padding:14px}.claim-body{padding-left:14px}}
</style></head><body>
<header><h1>A6 answers and S/C/U atomic claims by question</h1>
<p>Open a question to compare the two models' full answers and atomic claims side by side. Click any claim to see its sentence in the answer, the judge's reason, and the quoted evidence.</p>
<p>Labels come from the gpt-6.1-sol judge: S = supported by the passages; C = contradicted; U = unsupported. U does not mean the claim is false. The judge could also use the ALCE reference, which the generators did not see; quotes from it are marked.</p></header>
<main><div class="legend"><span class="chip s">S supported</span><span class="chip c">C contradicted</span><span class="chip u">U unsupported</span><span>8 questions · 16 answers · 284 atomic claims</span></div>"""]
    for index, topic in enumerate(topics):
        topic_id = topic["id"]
        q = html.escape(topic["question"])
        parts.append(f'<details class="topic" {"open" if index == 0 else ""}><summary>{html.escape(topic_id)}: {q}<small>click to show / hide both answers</small></summary><div class="models">')
        for role, model in ROLES:
            pair = (topic_id, role)
            answer = json.loads((OUTPUTS / topic_id / f"{role}.json").read_text(encoding="utf-8"))["answer"]
            parts.append(f'<section class="model"><h3>{html.escape(model)} ({html.escape(response_by_pair[pair]["answer_id"])})</h3><p class="counts">{counts(by_pair[pair])}</p><strong>Full answer</strong><div class="answer">{html.escape(answer)}</div><strong>Atomic claims</strong>')
            for item in by_pair[pair]:
                label = item["label"]
                citations = evidence_items(item)
                parts.append(f'<details class="claim {label.lower()}"><summary><span class="chip {label.lower()}">{label}</span><span class="claim-id">{html.escape(item["claim_id"])}</span><span>{html.escape(item["claim"])}</span></summary><div class="claim-body">')
                parts.append(f'<p><strong>Sentence in the answer:</strong> {html.escape(item["original_quote"])}</p><p><strong>Judge&rsquo;s reason:</strong> {html.escape(item["reason"])}</p>')
                for citation in citations:
                    doc = citation["document_id"]
                    name = "ALCE reference (judge only)" if doc == "alce_reference" else f"passage {doc}"
                    parts.append(f'<div class="evidence"><strong>Evidence · {html.escape(name)}:</strong> {html.escape(citation["quote"])}</div>')
                parts.append('</div></details>')
            parts.append('</section>')
        parts.append('</div></details>')
    parts.append('</main></body></html>\n')
    HTML_DEST.write_text("".join(parts), encoding="utf-8", newline="\n")


def main() -> None:
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    claims = list(csv.DictReader((EVAL / "claims.csv").open(encoding="utf-8-sig", newline="")))
    responses = list(csv.DictReader((EVAL / "responses.csv").open(encoding="utf-8-sig", newline="")))
    by_pair: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    response_by_pair: dict[tuple[str, str], dict[str, str]] = {}

    for row in responses:
        pair = (row["topic_id"], row["model_role"])
        if pair in response_by_pair or row["status"] != "scored":
            raise ValueError(f"Unexpected or unscored response: {pair}")
        response_by_pair[pair] = row
    for row in claims:
        pair = (row["topic_id"], row["model_role"])
        if row["label"] not in {"S", "C", "U"} or pair not in response_by_pair:
            raise ValueError(f"Unexpected claim: {row}")
        if row["answer_id"] != response_by_pair[pair]["answer_id"]:
            raise ValueError(f"Answer ID mismatch: {pair}")
        by_pair[pair].append(row)

    expected_pairs = {(topic["id"], role) for topic in topics for role, _ in ROLES}
    if set(by_pair) != expected_pairs or set(response_by_pair) != expected_pairs:
        raise ValueError("Missing or extra topic/model pairs")
    for pair, response in response_by_pair.items():
        items = by_pair[pair]
        tallies = Counter(item["label"] for item in items)
        if any(int(response[key]) != value for key, value in (
            ("claims", len(items)), ("S", tallies["S"]),
            ("C", tallies["C"]), ("U", tallies["U"]),
        )):
            raise ValueError(f"Response tally mismatch: {pair}")

    lines = [
        "# A6 main run: answers and atomic claims by question",
        "",
        "Below are both models' **full original answers** to the 8 questions, and every atomic "
        "factual claim that `gpt-6.1-sol / medium` split out and labeled. S = supported by the "
        "passages, C = contradicted, U = unsupported; U does not mean the claim is false. These are "
        "the original automatic labels; the hand check did not change them.",
        "",
        "Under each claim are its sentence in the answer, the judge's reason, and, for S/C, the quoted "
        "evidence. `alce_reference` is reference material for the judge only; the generators did not "
        "see it. An [interactive version](CLAIMS_BY_TOPIC.html) shows one question at a time. "
        "The questions and frozen passages are in [topics.json](../../compare/inputs/topics.json).",
        "",
        "| Question | Qwen `qwen-flash` | GPT `gpt-5.6-sol` |",
        "|---|---:|---:|",
    ]
    for topic in topics:
        topic_id = topic["id"]
        weak = by_pair[(topic_id, "weak")]
        strong = by_pair[(topic_id, "strong")]
        lines.append(f"| {topic_id} | {counts(weak)} | {counts(strong)} |")
    lines.append("")

    for topic in topics:
        topic_id = topic["id"]
        lines.extend((f"## {topic_id}", "", f"**Question:** {topic['question']}", ""))
        for role, model in ROLES:
            pair = (topic_id, role)
            answer_path = OUTPUTS / topic_id / f"{role}.json"
            answer_record = json.loads(answer_path.read_text(encoding="utf-8"))
            response = response_by_pair[pair]
            if answer_record["model_role"] != role or answer_record["model"] != model:
                raise ValueError(f"Answer model mismatch: {pair}")
            lines.extend((
                f"### {model} ({response['answer_id']})",
                "",
                "**Original answer**",
                "",
                *(f"> {line}" if line else ">" for line in answer_record["answer"].splitlines()),
                "",
                f"**Atomic claims: {counts(by_pair[pair])}**",
                "",
            ))
            for item in by_pair[pair]:
                lines.append(f"- **{item['claim_id']} · {item['label']}** {markdown_text(item['claim'])}")
                lines.append(f"  - Sentence in the answer: {markdown_text(item['original_quote'])}")
                lines.append(f"  - Judge's reason: {markdown_text(item['reason'])}")
                for citation in evidence_items(item):
                    doc = citation["document_id"]
                    name = "ALCE reference (judge only)" if doc == "alce_reference" else f"passage {doc}"
                    lines.append(f"  - Evidence · {name}: {markdown_text(citation['quote'])}")
            lines.append("")

    DEST.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
    render_html(topics, by_pair, response_by_pair)
    print(f"Wrote {DEST.relative_to(ROOT)} and {HTML_DEST.relative_to(ROOT)}: {len(topics)} topics, {len(responses)} answers, {len(claims)} claims")


if __name__ == "__main__":
    main()
