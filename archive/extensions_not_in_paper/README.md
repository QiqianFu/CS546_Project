# Extension checks not used in the final paper

After the 2026-11-20 meeting with the instructor we ran several extension experiments. Three of them did not make it into the final paper, and their results and code are kept here:

- **FaithEval-counterfactual** (50 items): both generators and the unchanged judge on passages that contain one planted false statement each. Because following the passage means repeating the error, this measures whether a model obeys the material rather than how faithful it is.
- **DeepMind's sentence-level judge prompt (`dm`)** on the FACTS Grounding answers: the judge prompt published with FACTS Grounding, which labels whole sentences instead of atomic claims.
- **SALAD** (50 sentences): the unchanged judge against human labels on sentences of ELI5 answers.

| Path | Contents |
|---|---|
| [`REPORT_full.md`](REPORT_full.md) | The full extension report, including these three checks. The version in `reports/a6-extensions-20261120/REPORT.md` covers only what the paper uses. |
| `results/faitheval50_results.json`, `results/faitheval50_classification.json` | FaithEval answers, claims and labels, and the follows / sets-aside classification of each answer. |
| `results/facts50_results.json` | The full FACTS Grounding results, including the `dm` labels of every answer. |
| `results/gold_baseline_results.json` | The full human-label check, including the 50 SALAD sentences (items B070–B119). |
| `scripts/ext_faitheval.py` | The FaithEval run. |
| `scripts/ext_facts.py`, `scripts/ext_judge_gold_baseline.py`, `scripts/ext_summarize.py` | The original versions of the scripts, which also ran or summarized `dm` and SALAD. The versions in `scripts/` were trimmed to the parts the paper uses. |

The scripts here still use the paths they had in `scripts/` and `reports/a6-extensions-20261120/`, so run them from those places if needed.
