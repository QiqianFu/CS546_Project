# Handoff: A4 independent review and model-access preflight

- Date: 2026-10-22 (America/New_York).
- Task / executor: A4 independent acceptance review / Codex.
- Source: user-uploaded `CS546_Project-main (1).zip`, SHA-256 recorded in the model-access record. The ZIP has no Git metadata; its exact source commit cannot be independently established.
- Status: A4 implementation accepted after independent agent review. Baton released. A5 not claimed; runtime prerequisites remain unresolved.
- Progress: [A4 and next task](../PROGRESS.md).

## Baton verification

Read `AGENTS.md`, the current root README, Arena rules/progress/decisions, and the latest A4 implementation/portability handoff. A4 was pending review and no task was in progress. Claimed only the A4 review. The user's current authorization was to continue the relay and model workflow, then stop with a handoff before consuming the chat context.

This work uses an extracted upload at `/workspace/CS546-upload/CS546_Project-main`; it is not a GitHub checkout and does not synchronize changes to the team's remote repository. The user wants chat in Chinese and all new task artifacts in English. Existing Chinese historical files were preserved apart from necessary progress updates and an appended decision.

## Completed

- [A4 independent review](../reviews/2026-10-22-a4-review.md): reproduction, anonymity/reference isolation, all 41 existing claims, the four S decisions, conservative U boundaries, decomposition overlap, and residual style cues.
- [Integrity record](../reviews/2026-10-22-a4-integrity.json): fingerprints, schema/quote checks, counts, and exact hashes.
- [Model-access record](../reviews/2026-10-22-model-access.json): environment diagnostics and unresolved prerequisites, without credential values.
- Updated Arena progress and appended an operational decision. No experiment source, prompts, frozen inputs, original generated answers, labels, evidence, or existing reports were changed.

## Validation and actual results

```bash
cd /workspace/CS546-upload/CS546_Project-main
python3 -B -m unittest discover -s tests -q
python3 -B -c 'from compare.evaluate import protocol_hash; print(protocol_hash())'
codex --version
codex login status
```

- Existing offline suite: **71 passed**, zero failures. The cache replay test prohibits model subprocesses and disk mutation and reproduced the saved v2 report.
- Protocol SHA-256: `d2b70a4ae43581a8687553028ccd91258836cbb4094129df1357c1f21eb638e4`.
- Existing trial: two scored answers to topic `alce_eli5_611`, 41 claims, S=4, C=0, U=37. These remain trial outputs, not formal model-comparison results.
- All four stage request fingerprints, schema checks, original-quote checks, and S/C evidence-substring checks passed. Explicit author metadata is absent from judge payloads; style cues remain possible.
- Codex CLI: `0.163.0`; existing injected login reports logged in using ChatGPT. No credential values were read or copied.
- `DASHSCOPE_API_KEY` is absent from the process and no project `.env` exists. The draft initially had no secret binding for it.
- Two tiny `gpt-6.1-sol / medium` smoke attempts failed before producing events because the Codex runtime was read-only. Explicit writable SQLite/log directory settings did not resolve initialization. An approved runtime-access attempt passed that immediate failure but timed out after 45 seconds; it returned no recorded final answer. This is **not** a successful model or experiment run. The timeout diagnostic did not preserve partial output, so its request/usage state is unknown.
- The experiment's child environment also omits this cloud machine's proxy and CA variables. This is a cloud compatibility issue to investigate before live runs; it is not evidence that the existing login is invalid.
- A read-only HTTPS check of `https://chatgpt.com/backend-api/codex/responses` failed at proxy CONNECT with HTTP 403. This establishes an egress restriction, not invalid credentials or an exhausted account quota.
- No new scientific generation or evaluation results were produced. No successful new model response or token-usage record was obtained. Do not infer zero billed usage from the failed/timeout diagnostics.

## Saved configuration versus current runtime

The cloud environment draft successfully saved:

1. A `DASHSCOPE_API_KEY` secret requirement, targeting only `maas.qianwenaiapi.com`, the endpoint already configured in the repository. No value was supplied.
2. Custom network domain `chatgpt.com`, while preserving `maas.qianwenaiapi.com` and the existing package-manager preset. The secret save added the model endpoint automatically.

Existing CS511 install/start instructions and repository membership were left unchanged. The uploaded CS546 directory was not falsely declared as a Git checkout. Draft saves do not apply runtime settings, fill secrets, or publish an environment. The user needs to enter the key securely in environment settings, review/save changes, then publish. After any runtime update, verify the actual request again; do not assume the draft fixed connectivity.

Do not ask for API keys in chat, dump process environments/credential files, copy authentication into the project, or disable TLS/signature/checksum checks. Check presence and operation only.

## Next person's first action

1. Keep A6 unstarted. Read the review and its caveats; agent inspection does not satisfy the required human spot check.
2. After the user saves relevant configuration, check only presence of `DASHSCOPE_API_KEY`, retry the read-only HTTPS connectivity check, and validate the existing Codex login. Do not repeat unchanged model calls while egress is blocked.
3. Resolve supported Codex runtime storage access and proxy/CA propagation. Use local runtime configuration/helpers or record a separately reviewed code change. Do not silently change frozen source hashes or reuse a run after protocol changes. An existing properly configured local Codex installation is an alternative runtime; no credential copying is needed.
4. When both model routes work, claim A5 and use one explicitly selected topic. Reuse the saved trial where appropriate; do not regenerate successful answers to improve their scores. Record exact requests, attempts, usage, failures, and any new output directory. Use a fresh evaluation directory if code/input/protocol changes.
5. Finish A5's generation/evaluation, blinding and semantic checks before starting the eight-topic formal experiment. Record human disagreements separately and preserve original automatic labels.

The user clarified that the stopping condition concerns **chat context capacity**, not account token quota. Continue in bounded work units and leave a new handoff before stopping. No account quota estimate was obtained or promised.

## Transfer

All new review/handoff files are under `arena/` and will be included in the updated project ZIP. Runtime-only diagnostic files are under ignored `work/2026-10-22-model-access/`; their credential-free summary is committed to the handoff artifacts, so the ignored directory is not needed for transfer. No ignored datasets or credentials are needed to reproduce the offline review. The final chat response links the updated ZIP. No commit or push was attempted.
