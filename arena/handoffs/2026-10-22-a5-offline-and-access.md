# Handoff: A5 cache replay, independent-review preparation, and access diagnosis

- Date: 2026-10-22 (America/New_York).
- Task / executor: A5 / Codex.
- Source: the uploaded ZIP plus the preceding [A4 independent review](2026-10-22-a4-independent-review.md). This directory is not a GitHub checkout; no remote synchronization or commit is claimed.
- Status: **blocked for live execution; offline work complete**. Baton released for continuation of A5. A6 remains unstarted.

## Baton verification and user direction

Re-read AGENTS, Arena progress/decisions, and the latest handoff. A4 was accepted, the baton was free, and A5 was unclaimed. Claimed only A5. The user reported that teammates can run all models and authorized the most useful work possible with current access. Treat that report as a reason to verify available routes, not as evidence of a new local credential or permission to change experimental models.

The user wants Chinese conversation, English task artifacts, and a handoff before exhausting chat context. No new eight-topic experiment was started. All prior answers and labels were retained.

## Completed artifacts

- [`scripts/a5_offline_review.py`](../../scripts/a5_offline_review.py): a reproducible cache-only pipeline replay and blind review-material generator. It prohibits model subprocess calls and aborts rather than fabricate an uncached result. It refuses to overwrite a changed human-review form.
- [`compare/evaluations/a5-cache-replay-20261022/`](../../compare/evaluations/a5-cache-replay-20261022/REPORT.md): a new evaluation directory generated from the original one-topic answers and four revalidated stage caches. It includes manifest, source pointers, stage inputs/results, claim tables, model summaries, paired statistics, and a report. It is **reused trial data**, not fresh model output or formal results.
- [`arena/reviews/a5-20261022/checks.json`](../reviews/a5-20261022/checks.json): exact report equality, protected artifact hashes, zero model subprocess calls during replay, and 9 review rows prepared.
- [`human_review.csv`](../reviews/a5-20261022/human_review.csv) and [`human_review_context.json`](../reviews/a5-20261022/human_review_context.json): blind human-review materials with full answers and all six references, but no explicit model role or original automatic label.
- [`coordinator_key.json`](../reviews/a5-20261022/coordinator_key.json): separate author/automatic-label key; show only after independent review. Seed 546 selects ceil(20%) of each answer's claims without label-dependent filtering: 5/23 R001 claims and 4/18 R002 claims.
- [`runtime-access.json`](../reviews/a5-20261022/runtime-access.json): credential-free live-access diagnostics.
- [`tests/test_a5_offline_review.py`](../../tests/test_a5_offline_review.py): three tests of sample coverage/blinding, deterministic regeneration, and preservation of a completed reviewer form.

**Human reviews completed: zero.** Preparing a blank form is not human validation. The 9-row trial sample does not satisfy A6's eventual formal-run review requirement.

## Validation

Run from the extracted project root, using Python 3.10+ with `jsonschema` installed:

```bash
python -B scripts/a5_offline_review.py
python -B -m unittest discover -s tests -q
```

- Executed the helper twice successfully; output was identical and original source artifacts stayed unchanged.
- All **74 tests passed**: original 71 plus the three reviewer-material tests. New tests use temporary files and no model calls.
- New replay report exactly equals the original v2 report, including both expected/scored partners and all statistics. Four stages were reused and validated. No model subprocess was started by the helper.
- R001/qwen-flash: 23 claims, S=3, C=0, U=20. R002/gpt-5.6-sol: 18 claims, S=1, C=0, U=17. C paired-rate difference remains null under the predeclared threshold.
- Frozen protocol hash remains `d2b70a4ae43581a8687553028ccd91258836cbb4094129df1357c1f21eb638e4`. Generator, evaluator, original prompts, frozen inputs, original answers, original evaluation labels and reports were not modified.
- Existing schema, quote checks, failure/missing cases, cache validation, and portability tests remain green. These are workflow checks and do not prove semantic label correctness or live service access.

## Actual model-access results: supersedes the prior egress diagnosis

The prior custom-domain settings now take effect: the hosts are reachable. A HEAD request to the Codex responses endpoint returned HTTP 405 with POST allowed, rather than a proxy CONNECT denial. The configured Qwen models path returned 404; that is not a model availability result.

After this meaningful state change, performed one tiny `gpt-6.1-sol / medium` request with the repository's tool-disabled command, the current proxy/CA variables forwarded, and approved normal Codex runtime access. It reached the service and returned HTTP 401. The CLI reported:

> Your access token could not be refreshed because you have since logged out or signed in to another account. Please sign in again.

The CLI can report a stored ChatGPT login while the credential is unusable for an actual model request. This concerns the nested experiment CLI; it does not establish that the current chat's model access is broken. No successful model response or usage record was obtained, and no credential was copied, replaced, or printed. Do not repeat unchanged requests against the same invalid login.

Checked the installed CLI's bundled catalog without inference: it lists the two requested GPT model IDs but no Qwen entry. This is static metadata, not a live availability check. No connected tool exposed a separate Qwen inference route, and the uploaded generator still uses its configured HTTP API for Qwen.

To test the possibility of keyless Qwen access, sent a tiny, non-experimental request to the repository's exact Qwen endpoint with **no Authorization header**. It returned HTTP 401:

> No API-key provided.

The actual process has no `DASHSCOPE_API_KEY`, the project has no `.env`, and the saved draft requirement reports `has_saved_binding=false`. Teammates may have automatically loaded credentials or a different environment/command; their ability to run does not show a usable keyless route in this instance. No new key was requested or invented.

Current live blockers are therefore usable nested Codex CLI authentication and Qwen authentication. The earlier cloud storage limitation was handled for the diagnostic by approved runtime access; proxy/CA forwarding is also needed here. No TLS verification was disabled. The two failed smoke requests are not scientific trial results.

## Next person's first action

1. Continue A5, not A6. Read the [review-package instructions](../reviews/a5-20261022/README.md), fill independent review forms, and record disagreements separately. Preserve original automatic labels.
2. Use a teammate's already working experiment environment or the user's own valid Codex CLI login. Confirm the precise non-secret command and model IDs if their actual route differs from the uploaded code. Do not extract or transfer authentication files.
3. For the unchanged Qwen API route, use a valid existing local binding or secure environment setting. If the team has a different working route, verify it and document the protocol effect before changing code; never substitute a different model under the Qwen name.
4. After an actual credential/runtime change, retry a bounded smoke check. In this cloud runtime, propagate required proxy and CA variables without forwarding unrelated API keys to Codex. Keep tools/search disabled for experimental model calls.
5. Only after access works, run a bounded new one-topic A5 trial, with inputs chosen in advance, a new run/output directory, explicit saved requests and usage, and no quality-based reruns. Existing successful answers are not regenerated merely to improve scores.

Any real provider/source change requires a new run and evaluation revision. This round added a helper and review artifacts; it did not change the scientific protocol. All updates remain in the uploaded project copy until a team member applies them to the shared repository.

## Transfer and stopping point

The final response provides a new ZIP containing the helper, replay output, review materials, progress, and handoff. Ignored runtime diagnostics stay under `work/2026-10-22-a5/`; the credential-free summary is in Arena and is sufficient for transfer. The archive excludes `.env`, authentication files, Python environments, and ignored runtime directories.

Stop here to leave chat-context room. A5 remains blocked, not completed; A6 remains unstarted. No quota estimate, fresh experiment result, commit, or push is claimed.
