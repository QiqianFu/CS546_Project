# Handoff: A5 Windows runtime continuation

- Date: 2026-10-25 (America/Chicago).
- Task / executor: A5 / Codex.
- Base: GitHub `main` at `c750109` before this working-tree change.
- Status: **blocked for a fresh paired trial**; offline verification and Codex access checks complete. Baton released. A6 remains unstarted.
- Progress item: [A5](../PROGRESS.md).

## Baton verification

- Read the current root README, Arena progress/decisions, the 2026-10-22 A5 handoff, and the GitHub transfer handoff. The checkout was clean at `c750109` before work.
- Replayed the saved one-topic run using the project `.venv` (`jsonschema` 4.26.0). Both anonymous answers scored, all four saved stages were reused, the report exactly matched the frozen report, and no model subprocess ran.
- Confirmed the nine-row blind worksheet is still blank. No human validation is claimed.

## Completed artifacts and decisions

- [`compare/generate.py`](../../compare/generate.py) now passes only allowlisted Windows runtime, Codex routing, proxy, and CA environment variables to Codex. Provider API keys remain excluded. [`compare/evaluate.py`](../../compare/evaluate.py) uses the same allowlist. Models, prompts, decoding settings, and tool restrictions are unchanged.
- [`scripts/a5_offline_review.py`](../../scripts/a5_offline_review.py) normalizes line endings when hashing protected text and orders relative paths consistently across operating systems. The original stage caches, answers, labels, and reports were not edited.
- [`a5-cache-replay-20261025`](../../compare/evaluations/a5-cache-replay-20261025/report.json) is a separate cache-only replay under the new protocol hash `2012178e21ff5f4566905a0ae1335e1ee3fc807d133e8d41c95a60d3ddab2cbd`. Its `report.json` SHA-256 is `a1301f63f6586d4b15f607d626dda05c813613e0b51c82483487f693fb46e520`, identical to the frozen v2 report. Its `manifest.json` SHA-256 is `d52504818e6a1ed80223c6a8eadf3443e3ca02ed640e7781f9ba00859b630e09`.
- This first continuation temporarily regenerated `checks.json` in the 2026-10-22 review directory. The later [live A5 continuation](2026-10-25-a5-live-trial.md) moved new review outputs to a separate 2026-10-25 directory and restored the original 2026-10-22 review package. The first replay's own manifest and report hashes above remain available.
- [`runtime-access.json`](../reviews/a5-20261025/runtime-access.json) records credential-free access findings. The next live trial topic was fixed as `alce_eli5_750`, the first frozen topic after the existing `alce_eli5_611` trial, before viewing any new answer. See [decisions](../DECISIONS.md).
- Updated tests cover portable hashes, credential isolation with Codex runtime routing, and cache replay under a changed protocol hash. Updated the README and progress record.

No ignored file is required for handoff. The diagnostic script under `work/` was temporary and is not an experimental artifact. No credential or `.env` content was copied into Arena.

## Validation and access results

From the project root, with `.venv` active and a writable `TEMP`/`TMP` under ignored `work/`:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -q
.venv/Scripts/python.exe -B scripts/a5_offline_review.py --out compare/evaluations/a5-cache-replay-20261025
git diff --check
```

- All **76 tests passed**. The new replay matched the old report, with 41 claims across two answers: Qwen S=3, C=0, U=20; Sol S=1, C=0, U=17. These are saved trial results, not fresh A5 or formal results.
- `codex login status` showed a login. A tiny tool-disabled call with the previous minimal child environment failed with `workspace routing discovery failed`. With only the allowlisted runtime environment forwarded, `gpt-5.6-sol / low` and `gpt-6.1-sol / medium` each returned `OK` with a usage record. The fixed generator path independently returned `OK` for `gpt-5.6-sol`. These were non-experimental smoke calls, not answers to frozen topics.
- Runtime versions: Python 3.12.0 in `.venv`; `codex-cli 0.164.0-alpha.11.1`. The CLI does not expose a server-side model snapshot for these smoke calls.
- `compare.generate.dashscope_key()` still exits with `Set DASHSCOPE_API_KEY in the environment or project .env`. This checkout's ignored `.env` contains no Qwen binding. No Qwen call or fresh paired trial was attempted. A separate chat request asked the user to configure an existing local binding without sending the secret in chat; no binding was visible at the final check.
- No independent human review was completed. The nine-row form remains blank and separate from its coordinator key.

## Next relay action

1. Make an existing valid `DASHSCOPE_API_KEY` available to the generator through the local environment or ignored project `.env`. Confirm the binding without printing its value. Do not transfer authentication files through Arena.
2. Run one tiny `qwen-flash` smoke request with the configured route. If it succeeds, run the predetermined `alce_eli5_750` paired A5 trial once in `compare/outputs/a5-live-alce_eli5_750-v1/`, then evaluate in `compare/evaluations/a5-live-alce_eli5_750-v1/`. Preserve raw responses, failures, model IDs, usage, and request settings; do not select or rerun based on quality.
3. Inspect anonymity, exact quote validation, failure records, and C count. Have a human complete the blind review form independently, then compare with the coordinator key and record disagreements separately. The prepared old trial form does not satisfy A6 formal review.
4. Update A5 status only after the live paired run and review are accepted. A6 needs all eight paired results, formal human checks, statistics, and report.

Any new live run and any ignored data must be handed off by a secure shared location plus SHA-256. The old protocol hash `d2b70a4ae43581a8687553028ccd91258836cbb4094129df1357c1f21eb638e4` and its saved outputs remain historical; do not overwrite them.
