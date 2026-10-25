# Handoff: A5 live paired trial and workflow checks

- Date: 2026-10-25 (America/Chicago).
- Task / executor: A5 / Codex.
- Base: GitHub `main` at `c750109`, plus the uncommitted 2026-10-25 A5 runtime continuation in this checkout.
- Status: **pending independent review and team acceptance**. Baton released; A6 remains unstarted.
- Progress item: [A5](../PROGRESS.md).
- Publication: locally committed on `codex/a5-live-trial-20261025` (initial commit `b17a305`). A GitHub push was rejected by automatic approval review because it would publish nonpublic code and experiment artifacts without explicit destination authorization. No push or pull request is claimed; the branch is available only in this local checkout until an approved transfer.

## Baton verification and frozen choice

- Rechecked the previous [A5 continuation](2026-10-25-a5-runtime-continuation.md), Arena progress and decisions. The user configured a local ignored `.env` with a `DASHSCOPE_API_KEY` binding. Its value was not printed or copied.
- A tiny non-experimental request through the exact configured Qwen route returned `qwen-flash`, `OK`, `finish_reason=stop`, and a usage record. The two specified Codex model routes were already verified in the preceding handoff.
- Used `alce_eli5_750`, the first frozen topic after the older `alce_eli5_611` trial, as decided before seeing any new answer. No model, prompt, topic, or answer was selected using a trial score.
- Found and fixed a Windows line-ending mismatch between the generator's raw-byte input hash and the evaluator's canonical LF hash. Both now produce `06688f7d292d5f73eaa3ccff8adc9b66ec2f6229081c0fb3fc4d221a618f4d0e` for the frozen generation input. This only changes hashing and source version; the input text and model request settings remain unchanged. The new evaluation protocol hash is `a15bda736a8da959f421533d505fe95936d2871f80f0db87c24002ea5373de21`.

## Actual outputs

- [Generation run](../../compare/outputs/a5-live-alce_eli5_750-v1/manifest.json): one `qwen-flash` and one `gpt-5.6-sol` answer, each completed on attempt 1, with raw request/response, returned model, usage, and timestamps. No generation failure. Manifest SHA-256: `4ff462789e929e79ae88983c8cd94c14c63a0a33bcaf0cfd88efbc74aa190a5b`.
- [Evaluation report](../../compare/evaluations/a5-live-alce_eli5_750-v1/REPORT.md): `gpt-6.1-sol / medium` completed decompose and judge stages for both anonymous answers on first attempts. Its [report JSON](../../compare/evaluations/a5-live-alce_eli5_750-v1/report.json) SHA-256 is `6ff5a8f62b0f83c813565160e4859832b09ceec4d269203f94f051937d423d1c`; manifest SHA-256 is `8271e2c8c1dfa0bf893d850b30ebbdd03e04c0179e6e5a502cb20a1be39c5977`.
- Automatic trial labels: Qwen 17 claims (S=16, C=0, U=1); Sol 18 claims (S=14, C=0, U=4). Across both, S=30, C=0, U=5. The predeclared C threshold is not met. **These one-topic automatic labels are not formal results or human validation.**
- [Live checks](../reviews/a5-20261025/live-checks.json) verify two answers, four successful judge stages, zero failed attempts, author IDs absent from judge inputs, 33 exact evidence substrings, and no missing/failure records. Checks SHA-256: `6eec27c5fd78d79f325d9f88a57848ac91c35f73007cd9db3dab302f8c5077b4`.
- [Blind review package](../reviews/a5-20261025/live-trial/README.md) has eight seeded rows, four per anonymous answer, in [`human_review.csv`](../reviews/a5-20261025/live-trial/human_review.csv). The worksheet SHA-256 is `823ae72b5a5da140c36c3ca4c896daa2404ad4b44b277a86c445605358250286`. Its full reference context is separate from [`coordinator_key.json`](../reviews/a5-20261025/live-trial/coordinator_key.json). **Human reviews completed: zero.**
- A separate [cache-only replay](../../compare/evaluations/a5-cache-replay-20261025-v2/report.json) of the older trial exactly matches its frozen v2 report under the current protocol, with zero new model subprocesses. Its [checks](../reviews/a5-20261025/cache-replay-v2/checks.json) SHA-256 is `10e865ceb9c863415e2775e8d7579441f434fd1c2ed5ba7b727e262c7d55f839`. The original 2026-10-22 review package was restored unchanged; the old trial and new live trial remain separate.

The `.env` is ignored and was not included in any artifact. A credential-value scan across the new run, evaluation, and Arena review files found zero matches. No ignored data file is required for transfer; all required non-secret run artifacts are committed locally in the project paths above. The local branch is not yet a cross-member transfer. Do not transfer the local key through Arena.

## Validation commands and results

From the project root with Python 3.12.0 in `.venv` and a writable `TEMP`/`TMP` under ignored `work/`:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -q
.venv/Scripts/python.exe -B scripts/a5_live_checks.py
.venv/Scripts/python.exe -B scripts/a5_offline_review.py
git diff --check
```

- All **76 tests passed**. The live checks passed. The older-trial cache replay matched exactly, reported four reused stages and zero model subprocess calls.
- Re-evaluating the new saved run with `compare.evaluate.subprocess.run` patched to raise on any call produced the identical report with **zero new model calls**. The real judge stages had already completed successfully.
- The checks validate exact quote presence and structural blinding. They do not prove that every S/C/U label is semantically correct. The eight blind rows await an independent human reviewer.

## Next relay action

1. Give an independent reviewer only `human_review.csv` and `human_review_context.json` from the live review package. Have them label all eight sampled claims and inspect the complete answers for missed or merged facts. Do not show `coordinator_key.json` before independent labeling.
2. Arrange an approved transfer of the local branch to the team's GitHub repository or another secure shared location before a remote teammate takes the baton. The attempted GitHub push was automatically rejected; obtain explicit user approval for that publication before retrying.
3. Compare the completed review with the coordinator key and record disagreements separately. Preserve the automatic labels, original answers, and stage logs. A5 can be accepted after the team checks these results; the prepared blank form is not acceptance.
4. Keep A6 unstarted until A5 is accepted. A6 requires the frozen eight-topic paired run, formal review, statistics, and report. Use new run/evaluation directories; do not promote this one-topic trial to formal results.

`qwen-flash` is a server-side alias and the saved returned model field does not identify a backend snapshot. Codex records its CLI version and configured model ID, not a server-side snapshot. Report this limitation when interpreting results.
