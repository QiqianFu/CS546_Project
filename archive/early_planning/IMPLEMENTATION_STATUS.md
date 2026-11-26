# Implementation and verification status

Updated: 2026-09-21.

## Implemented

- Direct curl generation with DeepSeek V4.1 Flash (`deepseek-flash`), fixed non-thinking configuration and no search tools.
- All automatic judging through Codex non-interactive `gpt-5.6-luna` / medium, with tools disabled and structured output.
- Four independent conditions and exactly three turns, frozen evidence bundles, no extra evidence at verification.
- FActScore-inspired decomposition with explicit scopes: object facts, visible-source context, dialogue context, hypothetical examples, and uncertainty.
- Scope-conditioned evidence checks: common references for object facts, actual visible inventory for source claims, and temporally bounded history for dialogue claims.
- S/C/U object-fact scores; separately exported context judgments and NA examples/uncertainty; zero-object-fact rates stay N/A.
- Automatic abstention, insufficient-evidence, and answer-completeness classification.
- HaluEval-inspired response judgments, DiaHalu-inspired dialogue types, object-fact propagation/correction families, and ALCE-inspired citation assessment.
- Versioned evaluation checkpoints, bounded retries, evidence and quote checks, partial-stage reporting, JSON/CSV/Markdown exports.
- ALCE candidate preparation and HaluEval/DiaHalu detector validation using existing labels.

## Verification performed

| Check | Result |
|---|---|
| Unit/regression tests | 35 passed |
| Saved source passages, request hashes, and actual dialogue histories | 12/12 verified |
| Synthetic generation | 12/12 responses saved; all stop normally |
| Current atomic/response evaluation | 4/4 dialogues complete |
| Current dialogue/trajectory evaluation | 4/4 dialogues complete |
| Sentence-level citation evaluation | Complete |
| HaluEval detector smoke validation | 4 cases; accuracy 0.75, F1 0.667 |
| DiaHalu detector smoke validation | 4 cases; accuracy 0.75, F1 0.800 |
| ALCE import/preparation | Two pilot candidate bundles prepared |

The current results are under `runs/integration-smoke/evaluations/v4/` and `summary/v4/`. `EFFECTIVENESS_REPORT.zh-CN.md` presents this single synthetic topic. Generation outputs are retained unchanged. Evaluation is fully automatic, with no manual label replacement. Benchmark smoke scores are from separate earlier detector checks; they are not a reliability estimate for the current task-specific evaluator.

## Remaining research work

- Freeze the final 8–10 ALCE topics and run the main experiment.
- Run a suitably sized held-out detector validation.
- Item-level reference-fact coverage and general helpfulness remain unimplemented; answer completeness is an automatic categorical judgment.
- The synthetic topic and automatic labels do not establish general performance across topics or independent factual ground truth.

See README.md for reproducible commands. Private credentials, raw datasets, runtime logs and virtual environments are excluded from the shareable code archive.
