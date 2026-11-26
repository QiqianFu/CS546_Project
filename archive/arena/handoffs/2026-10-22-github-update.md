# Handoff: validated update patch and GitHub publication instructions

- Date: 2026-10-22 (America/New_York).
- Scope: finish A5 offline safeguards and prepare the local work for team review on GitHub.
- Model status: A5 remains blocked; A6 remains unstarted. No fresh experiment result is claimed.

## Final local changes

The offline helper now rejects outputs equal to the evaluations root, inside either original evaluation, or outside `compare/evaluations`. This prevents a custom output path from adding files to an immutable source cache. A new regression test covers the invalid paths. New replay/review CSV files use LF record separators for a portable Git patch, preserving parsed records and all original source files. The full suite now has **75 passing tests**.

All original experimental source, prompts, frozen inputs, model answers, labels, and reports remain unchanged. README, Arena progress, and Arena decisions contain the documented updates. Added files provide the cache replay, blind review materials, review safeguards/tests, and handoffs.

The original uploaded archive has no `.git` directory. Current read-only access to the team's repository still returns HTTP 403, so its latest remote state and push permission are unverified. `DASHSCOPE_API_KEY` is still absent and its draft requirement has no saved binding. No unchanged model request was repeated after the preceding confirmed authentication failures.

## Transfer package

The final chat response provides `CS546_GitHub_Update-2026-10-22.zip`, containing:

- `changes.patch`: only changes relative to the original uploaded snapshot, generated with Git.
- `UPDATE_GUIDE.md`: Windows PowerShell instructions for cloning the actual shared repository, creating a branch, applying/staging the patch, testing, committing, pushing, and opening a pull request.
- `changes_manifest.json`: exact file list, added/modified status, and content hashes.
- `SHA256SUMS.txt`: transfer-file checksums.

Patch validation uses a temporary Git-index fixture reconstructed from the original ZIP. This is not a new project history or a claim that current remote main is identical to the ZIP. The patch must also pass `git apply --index --check` in the user's actual clone before use. If teammate changes overlap, stop and reconcile them rather than replace their files.

The incremental package excludes ignored runtime files, `.env`, authentication, Python environments, and lock files. It contains no account credentials. A full updated project ZIP is also provided as a convenience; the incremental patch is the reviewed GitHub transfer method.

## Publication

Suggested branch: `a5-offline-review-20261022`.

Suggested commit message: `Add A5 cache replay, blind review materials, and relay handoffs`.

Suggested PR title: `Prepare A5 offline replay and independent review`.

Suggested PR description:

> Adds a cache-only replay of the saved one-topic trial and anonymous human-review forms, with safeguards for original evaluation directories and completed review forms. Preserves the frozen experiment protocol and all original answers/labels. The complete offline suite passes 75 tests. Live A5 execution remains blocked by Qwen and nested Codex CLI authentication; A6 has not started.

The user or an authorized teammate publishes the branch and opens the PR. This session has not committed, pushed, or merged anything into the shared repository. GitHub visibility alone does not establish write access. A push denied with 403 needs repository collaboration permission or an authorized teammate applying this same patch; a new API token in chat is not a solution.

## Next relay action

Apply and review the package on the team's actual repository, preserve any newer shared work, and continue the [A5 handoff](2026-10-22-a5-offline-and-access.md) in an environment with working model authentication. Record human judgments in the prepared forms and retain original automatic labels. Stop with another handoff before chat context is exhausted.
