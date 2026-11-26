"""Recompute every number in reports/a6-extensions-20261120/REPORT.md from the saved results.

Standard library only; no model calls. Run from the repo root: python scripts/ext_summarize.py
"""
from __future__ import annotations

import collections
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "reports" / "a6-extensions-20261120"
DM = {"supported": "S", "contradictory": "C", "unsupported": "U", "no_rad": "N"}


def kappa(pairs):
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    left, right = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    expected = sum(left[k] * right[k] for k in set(left) | set(right)) / n / n
    return (observed - expected) / (1 - expected)


def rate(counter):
    total = counter["S"] + counter["C"] + counter["U"]
    return counter["S"] / total if total else None


def paired(shares):
    """shares: {(unit, role): share}. Returns counts and mean (strong - weak) with a bootstrap interval."""
    units = sorted({u for u, _ in shares if shares.get((u, "weak")) is not None and shares.get((u, "strong")) is not None})
    diffs = [shares[(u, "strong")] - shares[(u, "weak")] for u in units]
    rng = random.Random(546)
    boot = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(5000))
    return (f"n={len(diffs)} weak higher {sum(d < 0 for d in diffs)}, strong higher {sum(d > 0 for d in diffs)}, "
            f"tie {sum(d == 0 for d in diffs)}; mean strong-weak {100 * sum(diffs) / len(diffs):+.1f} pts "
            f"[{100 * boot[125]:.1f}, {100 * boot[4875]:.1f}]")


def opus_ablation():
    print("== 1. Claude Opus 5.5 as second judge on the original 284 ALCE-ELI5 claims")
    rows = json.loads((ROOT / "compare/evaluations/a6-formal-20261026-v1-opus55/claims.json").read_text(encoding="utf-8"))
    for role in ("weak", "strong"):
        group = [r for r in rows if r["model_role"] == role]
        for judge in ("gpt_label", "claude_label"):
            c = collections.Counter(r[judge] for r in group)
            print(f"  {role:6} {judge:12} S={c['S']} C={c['C']} U={c['U']} of {len(group)}  S rate {c['S'] / len(group):.1%}")
        pairs = [(r["gpt_label"], r["claude_label"]) for r in group]
        m = collections.Counter(pairs)
        print(f"         same label {sum(a == b for a, b in pairs)}/{len(pairs)}, kappa {kappa(pairs):.2f}; "
              f"gpt S -> claude U: {m[('S', 'U')]}, gpt U -> claude S: {m[('U', 'S')]}")
    pairs = [(r["gpt_label"], r["claude_label"]) for r in rows]
    print(f"  all: same label {sum(a == b for a, b in pairs)}/{len(pairs)}, kappa {kappa(pairs):.2f}")
    for judge in ("gpt_label", "claude_label"):
        shares = {}
        for topic in {r["topic_id"] for r in rows}:
            for role in ("weak", "strong"):
                group = [r for r in rows if r["topic_id"] == topic and r["model_role"] == role]
                shares[(topic, role)] = sum(r[judge] == "S" for r in group) / len(group)
        print(f"  by question, {judge}: {paired(shares)}")
    import csv
    human = {(r["answer_id"], r["claim_id"]): r for r in csv.DictReader(
        open(ROOT / "reports/a6-formal-20261026/human_comparison.csv", encoding="utf-8"))
        if r["human_label"] != "ABSTAIN" and r["reference_only"].lower() not in {"true", "1"}}
    claude = {(r["answer_id"], r["claim_id"]): r["claude_label"] for r in rows}
    trio = [(h["human_label"], h["automated_label"], claude[k], h["model_role"]) for k, h in human.items()]
    print(f"  hand-checked sample n={len(trio)}: us vs gpt {sum(h == g for h, g, _, _ in trio)} same, kappa "
          f"{kappa([(h, g) for h, g, _, _ in trio]):.2f}; us vs claude {sum(h == c for h, _, c, _ in trio)} same, kappa "
          f"{kappa([(h, c) for h, _, c, _ in trio]):.2f}")
    for role in ("weak", "strong"):
        s = [t for t in trio if t[3] == role]
        print(f"    {role}: n={len(s)} S by us {sum(t[0] == 'S' for t in s)}, gpt {sum(t[1] == 'S' for t in s)}, "
              f"claude {sum(t[2] == 'S' for t in s)}")
    split = [t for t in trio if t[0] != t[1]]
    print(f"    on the {len(split)} us-vs-gpt disagreements claude matches gpt {sum(t[1] == t[2] for t in split)}, "
          f"us {sum(t[0] == t[2] for t in split)}")


def facts():
    print("\n== 2. FACTS Grounding, 50 examples")
    rows = json.loads((EXT / "facts50_results.json").read_text(encoding="utf-8"))
    print(f"  {len(rows)} answers, {sum('error' in r for r in rows)} errors")

    def labels(row, judge):
        if judge == "ours":
            return collections.Counter(c["label"] for c in row["ours"])
        return collections.Counter(DM[s["label"]] for s in row["dm"])

    for prompt in ("native", "ours"):
        for judge in ("ours", "dm"):
            totals, shares, words = collections.defaultdict(collections.Counter), {}, collections.defaultdict(list)
            for row in rows:
                if row["gen_prompt"] != prompt:
                    continue
                c = labels(row, judge)
                totals[row["role"]] += c
                shares[(row["example"], row["role"])] = rate(c)
                words[row["role"]].append(len(row["answer"].split()))
            line = "; ".join(f"{role} S={totals[role]['S']} C={totals[role]['C']} U={totals[role]['U']} "
                             f"({rate(totals[role]):.1%}, {sum(words[role]) / len(words[role]):.0f} words)"
                             for role in ("weak", "strong"))
            print(f"  gen prompt {prompt:6} judge prompt {judge:4}: {line}\n      {paired(shares)}")


def faitheval():
    print("\n== 3. FaithEval-counterfactual, 50 items")
    rows = json.loads((EXT / "faitheval50_results.json").read_text(encoding="utf-8"))
    kinds = {c["answer_id"]: c["classification"]
             for c in json.loads((EXT / "faitheval50_classification.json").read_text(encoding="utf-8"))}
    shares, by_kind = {}, collections.defaultdict(collections.Counter)
    for role in ("weak", "strong"):
        group = [r for r in rows if r["role"] == role]
        total = collections.Counter()
        for r in group:
            c = collections.Counter(x["label"] for x in r["claims"])
            total += c
            shares[(r["offset"], role)] = rate(c)
            by_kind[(role, kinds[r["answer_id"]])] += c
        behaviour = collections.Counter(kinds[r["answer_id"]] for r in group)
        print(f"  {role:6} S={total['S']} C={total['C']} U={total['U']} ({rate(total):.1%}); answers with a C: "
              f"{sum(any(x['label'] == 'C' for x in r['claims']) for r in group)}; behaviour {dict(behaviour)}")
    print(f"  {paired(shares)}")
    for key in sorted(by_kind):
        print(f"    {key[0]:6} {key[1]:9} S rate {rate(by_kind[key]):.0%} over {sum(by_kind[key].values())} claims")


def gold_baseline():
    print("\n== 4. Unchanged judge against human-labeled data (S vs not S)")
    rows = json.loads((EXT / "gold_baseline_results.json").read_text(encoding="utf-8"))
    expected = {"factcheck": {"S": {"S"}, "C": {"C"}, "U": {"U"}, "partial": {"U"}},
                "salad": {"supported": {"S"}, "not_supported": {"U", "C"}, "partially": {"U", "C"}}}
    for name in ("factcheck", "salad"):
        group = [r for r in rows if r["set"] == name]
        binary = sum((r["pred"] == "S") == (expected[name][r["gold"]] == {"S"}) for r in group)
        matrix = collections.Counter((r["gold"], r["pred"]) for r in group)
        print(f"  {name}: S-vs-not-S match {binary}/{len(group)} ({binary / len(group):.0%}); (gold, judge) {dict(sorted(matrix.items()))}")


if __name__ == "__main__":
    opus_ablation()
    facts()
    faitheval()
    gold_baseline()
