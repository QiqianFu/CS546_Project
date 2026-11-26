# A6 eight-question main run and hand-check report

Main run: 2026-10-26; hand-check summary: 2026-11-07. **Status: generation for all eight questions, automatic evaluation, the four-person hand check, and the human-judge comparison are complete.** Except for the "Hand check" section, every S/C/U number in the main tables below comes from the `gpt-6.1-sol / medium` judge. They are not human-confirmed and are not real-world error rates.

## Method and scope

On the eight ALCE-ELI5 questions frozen in A2, each with the same five passages, `qwen-flash` (thinking off, temperature 0, seed 546, `max_tokens=400`) and `gpt-5.6-sol / low` each generated one answer, giving 16 answers. Both models received the same question, passages, and shared instruction. The Codex CLI used for the stronger model has no comparable output cap, so the shared prompt asks for about 100–150 words, and actual lengths are reported separately. In an anonymous order fixed by seed 546, the judge first split each answer into claims and then labeled each claim S/C/U against the question's five passages and a judge-only ALCE reference; U only means that the supplied material is not enough to verify the claim.

The generation directory is [`compare/outputs/a6-formal-20261026-v2`](../../compare/outputs/a6-formal-20261026-v2/manifest.json) and the evaluation directory is [`compare/evaluations/a6-formal-20261026-v1`](../../compare/evaluations/a6-formal-20261026-v1/manifest.json). An earlier generation directory, `a6-formal-20261026-v1`, got no answers because local DNS resolution failed inside the agent's default network-isolated sandbox (the script tried Qwen first; Sol was never called). That directory is kept only as a record of the execution environment and is not used in any statistic. v2 was run with the same frozen protocol in an environment with network access; no result was selected based on answers or labels. The LF-normalized SHA-256 of the generation input is `06688f7d292d5f73eaa3ccff8adc9b66ec2f6229081c0fb3fc4d221a618f4d0e`; the generation script digest is `e5941a8498ef2c183f3c7e2acd9c6d1d1913d625469abdbaf0017c01b8690859`; the evaluation protocol digest is `bb2aa7661ff883af40fb28f4aff453fd535fa0b0ca4fc392bc2512b98314a425`. The returned model fields are `qwen-flash` and `gpt-5.6-sol`; the Codex CLI version is `0.164.0-alpha.11.1`. These identifiers do not give a server-side model snapshot; `qwen-flash` in particular is a service alias.

## Automatic evaluation results

All 8/8 answers of each model were scored, with no generation failures, no missing evaluations, and no answers without claims. The answers contain 284 claims in total. The evaluation had 32 successful stages and 33 call attempts: the judging stage of `R003` hit the 300-second timeout the first time and succeeded on the second try, and the failed attempt is kept. The structural check found 106 S/C quotations that occur word for word in the supplied material; this verifies only that the quotations exist, not the semantic judgment.

| Measure | Qwen `qwen-flash` | Sol `gpt-5.6-sol` |
|---|---:|---:|
| Scored answers / expected | 8/8 | 8/8 |
| Claims | 143 | 141 |
| Mean claims per answer | 17.875 | 17.625 |
| Mean words per answer | 127.375 | 131.625 |
| S count / rate | 52 / 36.36% | 36 / 25.53% |
| Mean S per answer | 6.5 | 4.5 |
| U count / rate | 91 / 63.64% | 104 / 73.76% |
| C count | 0 | 1 |

Rates are pooled over each model's claims. Qwen has 16 more S claims and an S rate 10.83 points higher; Sol has 13 more U claims and a U rate 10.12 points higher. The two models have similar total claim counts, but the number of claims per question differs, so both counts and rates are shown. There is only 1 C claim, 0.35% of the 284; this is below the pre-registered threshold of "at least 10 and at least 5%", so the main analysis compares only S and U, does not merge C into U, and does not interpret the C-rate difference between the models.

### Paired by question

| Question ID | Qwen S/C/U (N) | Sol S/C/U (N) | S rate: Qwen / Sol |
|---|---:|---:|---:|
| `alce_eli5_611` | 8/0/18 (26) | 2/0/16 (18) | 30.77% / 11.11% |
| `alce_eli5_750` | 13/0/4 (17) | 8/0/8 (16) | 76.47% / 50.00% |
| `alce_eli5_777` | 6/0/7 (13) | 4/0/7 (11) | 46.15% / 36.36% |
| `alce_eli5_909` | 8/0/8 (16) | 10/0/8 (18) | 50.00% / 55.56% |
| `alce_eli5_512` | 2/0/10 (12) | 0/0/14 (14) | 16.67% / 0.00% |
| `alce_eli5_18` | 6/0/20 (26) | 8/0/17 (25) | 23.08% / 32.00% |
| `alce_eli5_627` | 4/0/14 (18) | 2/0/19 (21) | 22.22% / 9.52% |
| `alce_eli5_363` | 5/0/10 (15) | 2/1/15 (18) | 33.33% / 11.11% |

Qwen has the higher S rate on 6 of the 8 paired questions; Sol is higher on `18` and `909`. The mean per-question "Sol minus Qwen" difference in S rate over the eight questions is −11.63 points. This describes these eight questions only; we make no claim of significance or causation for a wider population. Per-question differences are in [`paired_topics.csv`](../../compare/evaluations/a6-formal-20261026-v1/paired_topics.csv), and every judgment with its evidence is in [`claims.json`](../../compare/evaluations/a6-formal-20261026-v1/claims.json).

### Examples to check

- `alce_eli5_750`: the judge labeled Qwen's `R003/C1` S. The claim says pressed-penny souvenirs are not made with the intent of using the altered coins as legal tender, and passage `5` defines the prohibited act by exactly this intent. Sol's `R008/C9` is U: it says customers know what the penny machine will do to the coin, and the passages say nothing about what customers know. On this question Qwen has 13/17 S and Sol 8/16.
- `alce_eli5_909`: Sol's `R004/C1` is S. It says registry cleaners scan the registry, and passage `2` has "They scan the registry database". Sol has 10/18 S here, more than Qwen's 8/16, so the overall direction does not hold on every question.
- `alce_eli5_363`: the only C is Sol's `R009/C2`, which says a 4K monitor is needed to show a whole 4K image pixel for pixel at once; passage `2` explicitly describes showing a 4K image pixel for pixel on an 8K screen. This automatic C was not sampled, so the hand check cannot verify it.
- `alce_eli5_512`: Qwen's two S claims (`R011/C2`, `R011/C4`) are the definitions "oscillating lights move back and forth" and "revolving lights rotate around an axis", supported by passage `3`, but they do not really answer the question of why distant lights appear to oscillate. Most of Sol's claims about physical mechanisms are U because the passages do not cover air layers, turbulence, or conditions near the horizon. This example shows that **the S rate is not the same as how well an answer addresses the question**, and that how overlapping claims are split can affect the counts; the hand check should look at both.

## Hand check and human-judge disagreements

The [blind review pack](../../arena/reviews/a6-formal-20261026-v1/README.md) sampled `ceil(20%)` of the claims of each anonymous answer with seed 546, without looking at the automatic labels. The four of us submitted 65/65 claims: Qwen 33/143 (23.08%), Sol 32/141 (22.70%). The per-person files are in [`review/submissions/`](../../review/submissions/); the comparison script re-checks each assignment, label, and S/C quotation, and that each quotation occurs word for word in the chosen passage. The human reviewers saw only passages 1–5, which the generators saw; the judge could also use `alce_reference`, so automatic S/C labels that cite **only** that reference are listed separately. Of all 284 automatic claims, 6 meet this condition, and 1 of them (`R005/C5`) is in the sample; it is not counted in the table below, even though both the human and the judge labeled it S. One more claim was abstained (`R016/C4`) and is also left out of the agreement rate.

| Sample | Sampled | Cites only ALCE reference | Abstained | Comparable and labeled | Same label | Agreement |
|---|---:|---:|---:|---:|---:|---:|
| Qwen | 33 | 0 | 0 | 33 | 24 | 72.73% |
| Sol | 32 | 1 | 1 | 30 | 25 | 83.33% |
| Total | 65 | 1 | 1 | 63 | 49 | 77.78% |

Below is the confusion table for the 63 comparable claims, **rows are automatic labels and columns are human labels**; the other 14 are disagreements.

| Automatic / human | S | C | U | Total |
|---|---:|---:|---:|---:|
| S | 15 | 0 | 4 | 19 |
| C | 0 | 0 | 0 | 0 |
| U | 8 | 2 | 34 | 44 |

The disagreements are 4 automatic S / human U, 8 automatic U / human S, and 2 automatic U / human C. Examples: for `R001/C2` (Qwen) the human cited "disrupting the supply chain" and "monthly shipments" and chose S, while the judge chose U because the passages do not establish that this is the **primary** source of profit; for `R007/C14` (Qwen) the human chose S based on "may have precipitated unification", and the judge chose U because the claim uses the stronger word "inspired"; `R003/C5` (Qwen) and `R008/C14` (Sol) are automatic S and human U. Both human C labels (`R002/C7`, `R009/C3`) cite the passage saying a 1080p monitor can also show 4K video; that sentence does not directly discuss downsampling or lost detail, so these should be read as **human-judge disagreements**, not as judge errors. The full claim-by-claim comparison, with both sides' quotations and reasons, is in [`human_comparison.csv`](human_comparison.csv), and the recomputable counts are in [`human_comparison.json`](human_comparison.json).

The sample contains no automatic C, so this agreement rate says nothing about how well the judge finds C claims. By a team decision the app dropped the "split issue" field, and `split_issue` is empty in all four submissions; this hand check produced only per-claim labels and evidence checks, and **cannot claim to have verified missing or duplicated claims**. Each claim was labeled by one team member; Yuqing had run the main run and written the stage report, and reviewers might guess the model from the answer style; the human labels are not ground truth. The agreement rate only describes how well the two sets of labels match in this sample and should not be read as the judge's accuracy.

## What the results do and do not say

According to the pre-registered automatic main tables, on the same eight questions and evidence Qwen has 16 more S claims than Sol and an S rate 10.83 points higher, while Sol has 13 more U claims and a U rate 10.12 points higher. The hand check found different labels on 14 of the 63 comparable claims, so the exact rates depend on the labeling rule and on how the evidence is read; the conclusion applies only to this material and this judge. The ALCE reference is not complete ground truth, U does not mean false, and an S claim can still be off topic. Automatic claim splitting may count overlapping content twice, the judge is from the same GPT family as Sol, and server-side model snapshots are not available. The original automatic labels and main tables are kept; a small hand-checked sample is not used to rewrite the full results.

## Reproduction and files

Run from the repository root with service access and local credentials configured; model calls use API quota. `TEMP/TMP` must point to a writable local temporary directory. The paths below describe this run; answers that already exist are skipped and evaluation stages that already succeeded are reused, so do not delete or overwrite the original outputs.

```powershell
$env:TEMP = (Resolve-Path work/a6-temp).Path
$env:TMP = $env:TEMP
.venv/Scripts/python.exe -B compare/generate.py --run compare/outputs/a6-formal-20261026-v2
.venv/Scripts/python.exe -B compare/evaluate.py --run compare/outputs/a6-formal-20261026-v2 --out compare/evaluations/a6-formal-20261026-v1 --topics alce_eli5_611 alce_eli5_750 alce_eli5_777 alce_eli5_909 alce_eli5_512 alce_eli5_18 alce_eli5_627 alce_eli5_363
.venv/Scripts/python.exe -B scripts/a6_prepare_review.py
.venv/Scripts/python.exe -B scripts/a6_validate.py
.venv/Scripts/python.exe -B scripts/a6_compare_reviews.py
.venv/Scripts/python.exe -B -m unittest discover -s tests -q
```

The original automatic structural check is recorded in [`checks.json`](../../arena/reviews/a6-formal-20261026-v1/checks.json); its `human_reviews_completed: 0` refers only to the old empty CSV and does not read the JSON submissions made later, so the comparison script in this report is the authority on completed hand checks. The SHA-256 of the generation manifest is `6c1cbf2d71a01e9e9dff5eeeecf8c6f669c9544e4ee556d361e08e5a43b641a9`, of the evaluation manifest `6f43ed92293d14b21a894213e592a3842e17c895defee38bc668ccaa7db94979`, and of `report.json` `778822cfc31e0384f74e8c03a0560bb35cb562ac5f5134b660dba2d8ce7bc9e9`. The hashes of the human files are recorded in `human_comparison.json`. Raw requests, responses, usage, the anonymous mapping, stage inputs, events, and failed retries are all saved in the directories above; the local `.env`, keys, and the ignored `work/` directory are not part of the repository.
