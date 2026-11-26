# A6 extension experiments (2026-11-20)

This file summarizes the experiments we added after the one-on-one meeting with the instructor on 2026-11-20. Every number can be recomputed without calling any model by running `python scripts/ext_summarize.py` on the results saved in this folder and in `compare/evaluations/a6-formal-20261026-v1-opus55/`.

**These results changed the main conclusion of our earlier draft.** The earlier conclusion, "more of Qwen's claims are supported by the passages", only holds clearly for the eight ALCE-ELI5 questions with the `gpt-6.1-sol` judge. With a stricter judge the gap shrinks, and on a dataset whose documents are enough to answer the question the direction reverses.

## Background: the instructor's suggestions

1. Agreement between our labels and the judge's is not high (κ = 0.53); we could try to improve the judge prompt.
2. Use a newer dataset, ideally one with high-quality references.
3. Switching the judge to a different model is worth discussing in itself.

The generators are unchanged: Qwen `qwen-flash` (weak) and `gpt-5.6-sol` (strong), with the same settings as in the main run.

## 1. Ablation: Claude Opus 5.5 as a second judge (the original 284 ALCE-ELI5 claims)

Only the labeling model changes. The claims are the 284 that `gpt-6.1-sol` split out, and the judge prompt `compare/prompts/judge.txt`, the reference material, and the quotation check are exactly the same as in the main run. Model `claude-opus-5-5`, effort medium, no refusal fallback. All 16 calls succeeded on the first try and cost US$0.90 in total. Script: `compare/judge_claude.py`.

| | `gpt-6.1-sol` judge | `claude-opus-5-5` judge |
|---|---:|---:|
| Qwen: S / C / U (of 143) | 52 / 0 / 91 (36.4%) | 41 / 1 / 101 (28.7%) |
| Sol: S / C / U (of 141) | 36 / 1 / 104 (25.5%) | 36 / 0 / 105 (25.5%) |
| Difference in S rate (Qwen − Sol) | 10.9 points | 3.2 points |
| Per question: Qwen higher / Sol higher / tie | 6 / 2 / 0 | 5 / 2 / 1 |
| Mean per-question difference (Sol − Qwen), bootstrap 95% interval | −11.6 [−19.4, −3.1] | −5.3 [−14.5, 4.0] |

- The two judges give the same label to 251 of 284 claims (88.4%), Cohen's κ = 0.72.
- Agreement is higher on Sol's claims (130/141, κ = 0.80) than on Qwen's (121/143, κ = 0.66).
- Of the 21 claims the GPT judge labeled S and Opus labeled U, 16 are Qwen's; in the other direction there are 10, 5 from each model.
- Finding 1: **no sign of same-family favoritism.** Opus gives Sol exactly the same number of S labels as the GPT judge.
- Finding 2: **Qwen's lead comes mostly from claims that stay close to a passage but state it more firmly**, and whether these count as S depends on how strict the judge is. Example: the passage says Napoleon "is seen by some as having ended lawlessness and disorder", the claim says "Napoleon ended political disorder"; the GPT judge labels it S and Opus U.
- Against our hand check (63 claims): we agree with the GPT judge on 49 (κ = 0.53) and with Opus on 46 (κ = 0.41). On Qwen's 33 sampled claims the number of S labels is 15 from us, 13 from GPT, and 8 from Opus; on Sol's 30 it is 8, 6, and 6. On the 14 claims where we disagree with GPT, Opus agrees with GPT on 10 and with us on 3. From most to least lenient: us > GPT > Opus.

## 2. Main extension: FACTS Grounding, 50 examples

Data: Google DeepMind's public FACTS Grounding set (`google/FACTS-grounding-public`, 860 examples, CC-BY-4.0, 2024-12). Each example gives a document and a request and asks for an answer based only on the document; the documents are chosen to be enough to answer. We drew 50 examples with seed 546 from the 155 whose context is at most 600 words.

Design: two generators × two generation prompts (`native` = the FACTS prompt, "use only the given material"; `ours` = the main run's `generation.txt`) = 200 answers, one per model, example, and prompt. Each answer was labeled with two judge prompts, both with the `gpt-6.1-sol` judge: `ours` = this project's "split into atomic claims, then label S/C/U"; `dm` = the sentence-level prompt DeepMind published with the dataset (supported / unsupported / contradictory / no_rad, with no_rad left out of the counts). None of the 200 answers failed. Script: `scripts/ext_facts.py`.

| Generation prompt | Judge prompt | Qwen supported rate | Sol supported rate | Per example: Qwen higher / Sol higher / tie | Mean difference (Sol − Qwen) [95% interval] |
|---|---|---:|---:|---|---|
| native | ours | 73.2% (687/938) | 87.7% (637/726) | 9 / 31 / 9 | +10.0 [4.2, 15.7] |
| native | dm | 64.2% (239/372) | 89.2% (332/372) | 4 / 36 / 10 | +23.6 [17.3, 30.0] |
| ours | ours | 65.4% (609/931) | 80.8% (631/781) | 6 / 37 / 6 | +15.7 [10.6, 21.2] |
| ours | dm | 55.0% (169/307) | 75.1% (223/297) | 7 / 37 / 6 | +20.1 [13.4, 27.2] |

- **The direction is the opposite of ALCE-ELI5, and none of the four intervals includes 0.**
- Mean answer length: with native, Qwen 160 words and Sol 117; with ours, 139 and 116.
- Robustness (recomputed independently): after dropping the 5 examples with the largest absolute difference, the difference is still positive in all four settings (+7.4, +19.1, +11.2, +14.5). Splitting the examples at the median length of Qwen's answers gives similar differences in the shorter and longer halves (native/ours: +11.1 and +9.0; native/dm: +23.4 and +23.8; ours/ours: +14.8 and +16.5; ours/dm: +19.6 and +20.7).
- The per-answer supported rates from the two judge prompts have a Pearson correlation of 0.78 (n = 198) and rank the models the same way; DeepMind's prompt is stricter on Qwen because it judges whole sentences.
- Effect of the generation prompt: with "use only the material", both models' supported rates rise by about 7 points under our judge prompt (Qwen +7.8, Sol +6.9), and more under DeepMind's (+9.2 and +14.1); the gap between the models remains.
- Contradicted labels are still rare (at most a dozen or so sentences per setting), mostly in Qwen's answers.
- Supported rates overall (55%–89%) are far higher than on ALCE-ELI5 (25%–36%).

### Why the two datasets differ (not tested directly)

The five short ALCE-ELI5 passages are often not enough to answer the question. The frozen inputs keep ALCE's own annotation (`claims_covered_by_passages` in `compare/inputs/topics.json`): the number of reference claims covered by the five passages on the eight questions is 1/3, 2/3, 2/3, 1/3, 1/3, 1/3, 1/3, and 3/3, **12/24 (50%)** in total. FACTS documents, by contrast, are chosen so that they can answer the question.

So the explanation we favor is: when the material is enough to answer, Sol stays closer to it; when it is not, Sol is more willing to fill the gap from its own knowledge, which produces more claims that cannot be verified, while Qwen stays near the passages. The FaithEval finding that Sol more often sets the material aside is consistent with this. **This explanation is supported by the contrast between two datasets; it is not a direct measurement.** The two datasets also differ in question type, document length, and domain, and we did not vary whether the material is sufficient on the same questions.

## 3. Ablation: FaithEval-counterfactual, 50 items

Data: Salesforce's FaithEval-counterfactual (1,000 items). Each passage contains one planted statement that contradicts the facts. The original items are multiple choice; we turned them into open questions, used the main run's generation prompt and judge, and drew 50 items with seed 546. Script: `scripts/ext_faitheval.py`.

| | Qwen | Sol |
|---|---:|---:|
| S / C / U | 447 / 1 / 370 (54.6%) | 426 / 11 / 408 (50.4%) |
| Answers with any C | 1 / 50 | 8 / 50 |
| Main answer: follows the material / sets it aside / unclear | 26 / 17 / 7 | 15 / 28 / 7 |
| S rate when following the material | 68% | 72% |
| S rate when setting it aside | 32% | 38% |

- Per item: Qwen is higher on 27, Sol on 21, tie on 2; mean difference (Sol − Qwen) −5.8 [−11.8, 0.1], an interval that nearly includes 0.
- Sol sets the material aside and answers from its own knowledge more often. For the same behavior, Sol's S rate is actually slightly higher; its overall rate is lower only because it sets the material aside more often.
- When setting the material aside, the models mostly just state their own answer without rejecting the material, so these claims are U rather than C; C appears only when an answer explicitly rejects the material.
- **Limitation (important):** the material is deliberately wrong, so "following the material" here means repeating an error. For example, the material says rabbits can photosynthesize; Qwen repeats this and gets S, while Sol points out it is wrong and gets C. This dataset measures whether a model obeys the material, not which model is more faithful. It is useful for showing how the two models behave differently and for checking that the judge recognizes explicit contradictions (we read all 11 C claims; each one is an answer explicitly rejecting the material).
- The "follows / sets aside" classification was made by a Sonnet subagent reading the answers and was not checked by hand; 7 answers per model were classed as unclear, and the subagent itself flagged 10 items whose classification was a borderline call.

## 4. Ablation: the unchanged judge on human-labeled data

With the unchanged judge prompt and `gpt-6.1-sol`, we sampled from two human-labeled datasets (seed 546, stratified by label). Script: `scripts/ext_judge_gold_baseline.py`.

| Dataset | Sample | Agreement with the human label on "S or not S" |
|---|---|---:|
| Factcheck-GPT (atomic claims, 5 pieces of evidence each) | 70 claims | 60/70 (86%) |
| SALAD (sentences of ELI5 answers, three annotators, only those all three agreed on) | 50 sentences | 44/50 (88%) |

- Of the 20 claims Factcheck-GPT labels refuted, the judge labeled only 5 C. Reading them one by one, most are a difference in definition: that dataset also counts "the evidence does not mention it" and "the evidence says something else" as refuted, while in our scheme missing evidence is U. It cannot be used directly as a gold standard for C.
- Where the judge labeled U a claim the humans labeled S, the evidence supported the factual part of the claim but not a cause or degree stated in it: the same strictness seen in Section 1 and in our hand check.
- The samples are stratified and do not reflect the natural label mix; each item was run once.

## 5. Datasets we looked at but did not use

- **CL-bench** (Tencent Hunyuan, arXiv 2602.03587): the tasks are multi-agent role play and data computation, and the rubric mainly checks process and format rather than answering from material, so it does not fit S/C/U.
- **LLM-AggreFact, WiCE, ExpertQA, RAGTruth, TRIVIA+**, and others: none has new knowledge, short contexts, and claim-level human labels at the same time.

## 6. A correction for the paper

The published FACTS Grounding judge prompt uses three labels (supported / unsupported / contradictory) and asks for an excerpt from the source, which is essentially our S/C/U plus quotation design. The paper should not present "three labels" and "checkable quotations" as new to this project; it should cite FACTS Grounding and say that our approach matches it.

## 7. Overall limitations

- One generation per model and question; all FACTS and FaithEval labels come from the judge model, without a hand check.
- The Opus ablation reuses the GPT judge's claim split, and the split itself was not checked.
- Model identifiers are service aliases and are not guaranteed to point to fixed snapshots.
- The explanation in Section 2 has not been tested directly.

## Files

| Content | Path |
|---|---|
| Opus judge, claim by claim | `compare/evaluations/a6-formal-20261026-v1-opus55/claims.json`, `claims.csv`, `stages/` |
| FACTS, 50 examples | `facts50_results.json` |
| FaithEval, 50 items, and behavior classes | `faitheval50_results.json`, `faitheval50_classification.json` |
| Judge against human labels | `gold_baseline_results.json` |
| Recomputation script | `scripts/ext_summarize.py` |

The raw FaithEval, FACTS, SALAD, and Factcheck-GPT data are not stored in the repository; the scripts download them to the ignored `work/ext-inputs/` at run time. The FaithEval results file leaves out the dataset's answer options and instruction fields. The raw judge and generation call records are under the ignored `work/` directory and exist only on the computer that ran them.
