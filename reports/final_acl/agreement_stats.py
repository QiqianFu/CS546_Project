"""Recompute the agreement numbers in Section 4.6 (Table 3) of the final paper.

Reads reports/a6-formal-20261026/human_comparison.csv; standard library only.
Run: python reports/final_acl/agreement_stats.py
"""

from __future__ import annotations

import collections
import csv
import math
import random
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "a6-formal-20261026" / "human_comparison.csv"


def kappa(pairs):
    n = len(pairs)
    observed = sum(a == h for a, h in pairs) / n
    auto = collections.Counter(a for a, _ in pairs)
    human = collections.Counter(h for _, h in pairs)
    expected = sum(auto[k] * human[k] for k in set(auto) | set(human)) / n / n
    return (observed - expected) / (1 - expected)


def pearson(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sx = sum((a - mx) ** 2 for a in x)
    sy = sum((b - my) ** 2 for b in y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(sx * sy)


def ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    result = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            result[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return result


def main():
    with SOURCE.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle)
                if row["human_label"] != "ABSTAIN"
                and row["reference_only"].lower() not in {"true", "1"}]
    groups = [("Both models", rows),
              ("Qwen", [r for r in rows if r["model_role"] == "weak"]),
              ("Sol", [r for r in rows if r["model_role"] == "strong"])]
    for name, group in groups:
        pairs = [(r["automated_label"], r["human_label"]) for r in group]
        same = sum(a == h for a, h in pairs)
        phi = pearson([int(a == "S") for a, _ in pairs], [int(h == "S") for _, h in pairs])
        print(f"{name}: compared={len(pairs)} same={same} ({same / len(pairs):.1%}) "
              f"kappa={kappa(pairs):.2f} phi={phi:.2f}")

    # Bootstrap range for the overall kappa (seed 546, 5000 resamples of claims).
    pairs = [(r["automated_label"], r["human_label"]) for r in rows]
    rng = random.Random(546)
    samples = sorted(kappa([rng.choice(pairs) for _ in pairs]) for _ in range(5000))
    print(f"kappa 95% bootstrap range: {samples[125]:.2f} to {samples[4875]:.2f}")

    # Answer level: share of sampled claims labeled S by the judge and by us.
    by_answer = collections.defaultdict(list)
    for row in rows:
        by_answer[row["answer_id"]].append(row)
    judge = [sum(r["automated_label"] == "S" for r in v) / len(v) for v in by_answer.values()]
    ours = [sum(r["human_label"] == "S" for r in v) / len(v) for v in by_answer.values()]
    sizes = [len(v) for v in by_answer.values()]
    print(f"answers={len(by_answer)} claims per answer={min(sizes)}-{max(sizes)} "
          f"spearman={pearson(ranks(judge), ranks(ours)):.2f}")


if __name__ == "__main__":
    main()
