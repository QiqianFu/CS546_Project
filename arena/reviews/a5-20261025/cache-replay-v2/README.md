# A5 trial review materials

This package prepares independent human review; it does not contain completed human judgments.
The sample covers 5 of 23 R001 claims, 4 of 18 R002 claims. It was selected
with seed 546 using ceil(20%) per answer, without filtering on the automatic labels.
This is a one-topic trial, not the formal experiment's human-review requirement.

Give the reviewer `human_review.csv` and `human_review_context.json` first. Keep
`coordinator_key.json` separate until independent labels are recorded. The worksheet
and context omit model roles and original automatic labels. Answer style may still
reveal identity, so blinding is incomplete.

For each sampled claim, read its original answer and all supplied references. Record
reviewer name, S/C/U, and exact document IDs and quotes for S/C. Use U when the full
claim is neither established nor explicitly contradicted; U does not mean false.
Also inspect the complete answers for omitted facts, altered qualifications, combined
claims, and overlapping causal assertions; record disagreements in notes.

After independent review, compare with the coordinator key and log discrepancies in
a separate file. Preserve the automatic labels and original reports. A rerun of the
helper refuses to overwrite a changed review form.

Regenerate an untouched package from the repository root with:

```bash
python -B scripts/a5_offline_review.py --out compare/evaluations/a5-cache-replay-20261025-v2
```

The helper prohibits model subprocess calls and aborts if an exact validated stage
cache is unavailable. It uses real saved outputs, not synthetic model responses.
