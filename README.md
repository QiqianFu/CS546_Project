# Does the Stronger Model Stay Closer to the Documents?

**A Small Paired Study of Qwen and GPT on ALCE-ELI5 and FACTS Grounding**

CS 546 final project, University of Illinois Urbana-Champaign. Yuqing Zhang, Qiqian Fu, Zhe Tan, Chengwei Shen. Instructor: Dr. Dilek Hakkani-Tür.

**Paper:** [`reports/final_acl/final_paper.pdf`](reports/final_acl/final_paper.pdf) (LaTeX source: [`final_paper.tex`](reports/final_acl/final_paper.tex)).

**Slides:** [`reports/final_acl/final_presentation.pptx`](reports/final_acl/final_presentation.pptx).

## Summary

When a model answers from documents we give it, its statements should stay within what those documents say. People often assume that a stronger model does this better. We test that assumption on a small scale with two generators that read the same evidence and the same instruction:

| Role | Model | How it was called |
|---|---|---|
| Generator (Qwen) | `qwen-flash` | DashScope OpenAI-compatible API, thinking off, temperature 0, seed 546, 400-token cap |
| Generator (Sol) | `gpt-5.6-sol` | Codex CLI, low reasoning effort |
| Judge | `gpt-6.1-sol` | Codex CLI, medium reasoning effort |
| Second judge (ablation) | Claude Opus 5.5 (`claude-opus-5-5`) | Anthropic API, medium effort |

The judge first splits each answer into atomic claims without seeing any evidence, then labels each claim against the evidence:

- **S (supported):** the evidence supports all of the claim.
- **C (contradicted):** the evidence directly conflicts with the claim.
- **U (unsupported):** otherwise. U means "the documents do not cover this", not "this is wrong".

For every S or C label the judge must quote the evidence, and our code checks that the quotation occurs word for word in the cited passage. We report S/C/U counts and rates per model, the mean paired difference Δ (Sol minus Qwen, per question) with a 95% bootstrap interval, and words and claims per answer.

## Main results

**ALCE-ELI5, eight questions, five retrieved passages each (GPT judge).** Qwen has more supported claims than Sol, the opposite of what we expected.

| | Qwen | Sol |
|---|---:|---:|
| Claims | 143 | 141 |
| S claims | 52 (36.4%) | 36 (25.5%) |
| U claims | 91 (63.6%) | 104 (73.8%) |
| C claims | 0 | 1 |

Qwen has the higher S rate on six of the eight questions; Δ = −11.6 points [−19.4, −3.1]. ALCE's own annotation shows that the five passages cover only 12 of the 24 reference claims.

**FACTS Grounding, 50 examples whose document is enough to answer.** The order reverses: Sol is ahead under both generation prompts.

| Generation prompt | Qwen S rate | Sol S rate | Δ [95% interval] |
|---|---:|---:|---:|
| ours (same general prompt as on ALCE-ELI5) | 65.4% (609/931) | 80.8% (631/781) | +15.7 [10.6, 21.2] |
| native (FACTS prompt written for each example) | 73.2% (687/938) | 87.7% (637/726) | +10.0 [4.2, 15.7] |

**Checks around the main comparison.**

- *Hand check:* we labeled a 20% sample of the ALCE-ELI5 claims ourselves (63 claims kept). We gave the same label as the judge on 49 of them, Cohen's κ = 0.53.
- *Second judge:* Claude Opus 5.5 relabeled the 284 ALCE-ELI5 claims. It gives Sol the same number of S labels, and Qwen's lead shrinks from 10.9 to 3.2 points, so the size of the lead depends on how strict the judge is.
- *Human-labeled data:* on 70 Factcheck-GPT claims, the unchanged judge matches the human labels on "S or not S" for 60 (86%).

We think evidence sufficiency is the most likely reason for the reversal, but we did not test it directly. S means supported by the documents, not true today and not a better answer. See the paper for the full discussion and limitations.

## Repository layout

| Path | What it contains |
|---|---|
| [`reports/final_acl/`](reports/final_acl/) | The final paper (`final_paper.tex` / `.pdf`), the presentation slides (`final_presentation.pptx`), the ACL style files, and `agreement_stats.py`, which recomputes the hand-check agreement numbers. |
| [`compare/inputs/`](compare/inputs/), [`compare/prompts/`](compare/prompts/) | The frozen ALCE-ELI5 questions and passages, and the generation, claim-splitting, and judge prompts (Appendix G of the paper shows the generation and judge prompts). |
| [`compare/generate.py`](compare/generate.py), [`compare/evaluate.py`](compare/evaluate.py), [`compare/judge_claude.py`](compare/judge_claude.py), [`compare/freeze_inputs.py`](compare/freeze_inputs.py) | Generation, the two-stage blind S/C/U evaluation, the Opus relabeling, and the rule that froze the eight questions. |
| [`compare/outputs/a6-formal-20261026-v2/`](compare/outputs/a6-formal-20261026-v2/) | The 16 saved ALCE-ELI5 answers, with raw requests and responses. |
| [`compare/evaluations/a6-formal-20261026-v1/`](compare/evaluations/a6-formal-20261026-v1/) | Claims, labels, evidence, and paired summaries from the GPT judge. |
| [`compare/evaluations/a6-formal-20261026-v1-opus55/`](compare/evaluations/a6-formal-20261026-v1-opus55/) | The same claims relabeled by Claude Opus 5.5. |
| [`reports/a6-formal-20261026/`](reports/a6-formal-20261026/) | Report of the main ALCE-ELI5 run, the human-judge comparison (`human_comparison.csv` / `.json`), and a readable copy of every answer and claim (`CLAIMS_BY_TOPIC.md`, `CLAIMS_BY_TOPIC.html`). |
| [`reports/a6-extensions-20261120/`](reports/a6-extensions-20261120/) | FACTS Grounding and Factcheck-GPT results, with the report of the extension experiments (including the Opus second judge). |
| [`review/`](review/) | The local app we used for the hand check, and our four submissions in `review/submissions/`. |
| [`arena/reviews/`](arena/reviews/) | The blind review packs (sampled claims, context, and the coordinator key) that the review app and validation scripts read. |
| [`scripts/`](scripts/) | Experiment and validation scripts (`ext_*` for the extensions, `a6_*` for the main run and hand check, `a5_*` for the pilot run). |
| [`ragstudy/`](ragstudy/) | Shared helpers (model clients, JSON and hashing utilities, ALCE import) and the pipeline from our original proposal, which `compare/` builds on. |
| [`tests/`](tests/) | Unit tests; none of them call a model. |
| [`archive/`](archive/) | Earlier materials kept for the record: the proposal, planning notes, team relay records, earlier paper drafts, and the October pilot. Much of it is in Chinese and none of it is needed to check the final results. |

## Checking the results without calling any model

All numbers in the paper can be recomputed from saved files. From the repository root, with Python 3.10+ and `jsonschema` installed (`pip install -e .`):

```powershell
python scripts/a6_compare_reviews.py          # re-checks our four hand-check submissions against the judge's labels
python reports/final_acl/agreement_stats.py   # agreement, Cohen's kappa, and phi for the hand check
python scripts/ext_summarize.py               # every FACTS Grounding, Opus, and Factcheck-GPT number
python -m unittest discover -s tests          # unit tests
```

## Re-running the experiments (calls models and uses API quota)

Generation needs `DASHSCOPE_API_KEY` (Qwen) in the environment or in a local `.env` (see `.env.example`); Sol and the judge run through a logged-in Codex CLI; the Opus ablation needs `ANTHROPIC_API_KEY`. Saved outputs are reused, so an interrupted run resumes; use a new output directory rather than overwriting the saved ones.

```powershell
python compare/generate.py --run compare/outputs/<new-run>
python compare/evaluate.py --run compare/outputs/<new-run> --out compare/evaluations/<new-evaluation>
python compare/judge_claude.py --count        # token counts and a cost estimate only
python scripts/ext_facts.py                   # FACTS Grounding, 50 examples
python scripts/ext_judge_gold_baseline.py     # judge against Factcheck-GPT human labels
```

The FACTS Grounding and Factcheck-GPT data are downloaded at run time into the ignored `work/` folder and are not stored in this repository. Model IDs are service aliases and may not point to fixed snapshots, so a new run may not reproduce the saved answers exactly.

## Team contributions

- **Yuqing Zhang** co-wrote the proposal; ran the ALCE-ELI5 pilot, the paired trial run, and the main eight-question run; hand-labeled questions 611 and 777 and compared our hand labels with the judge's; and wrote the first draft and the final revision of the paper.
- **Qiqian Fu** co-wrote the proposal; chose the models, froze the questions, passages, and prompt, and wrote the generation code and the hand-labeling tool; ran the Opus, FACTS Grounding, and Factcheck-GPT experiments; hand-labeled questions 18 and 512; and rewrote Sections 3 and 4.
- **Zhe Tan** improved the evaluation design and implemented the claim-splitting, labeling, and summary pipeline; prepared and tested the offline checks for the main run; hand-labeled questions 750 and 909; and rewrote the abstract and Sections 1 and 2.
- **Chengwei Shen** replayed the pipeline on saved outputs before the main run and checked access to the models; prepared the blind-review materials; hand-labeled questions 363 and 627; and rewrote the conclusions (Section 5) and the Limitations section.
