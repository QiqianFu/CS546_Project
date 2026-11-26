# A6 blind hand check

> **Update 2026-10-26: use the [hand-check app](../../../review/README.md) instead of editing the CSV in this folder.** The 65 claims were split among the four of us by question; results go to `review/submissions/<name>.json`. The rules below still apply.
>
> **Judge only against passages 1–5 (the text the models saw when answering); `alce_reference` is for the judge only and is not used in the hand check.** The app does not show it; `human_review_context.json` in this folder still contains that document, so ignore it while reviewing. If you are not sure, choose Abstain (ABSTAIN); it is left out of the agreement denominator.

`human_review.csv` and `human_review_context.json` are the materials for the reviewers; they contain neither model identities nor automatic labels. `coordinator_key.json` is for the coordinator only; do not open it before your independent review is finished and saved. Answer style may still reveal which model wrote an answer, so the review is not fully blind.

While going through the CSV row by row, read the question's full answer and all reference material in the context file. Check whether each claim can be verified on its own and keeps the qualifications of the original sentence; also read the full answer to look for factual statements that were missed or split twice.

Fill in `reviewer_name` and `review_label` (S/C/U): S means the material supports the full claim, C means the material clearly contradicts it, and U means the material neither fully supports nor clearly contradicts it. U does not mean the claim is false. For S/C, put the document ID and an evidence quote that can be found word for word in `evidence_document_ids` and `evidence_quotes`; write problems with the claim split in `split_issue` and anything else in `notes`.

After the CSV is saved, the coordinator opens `coordinator_key.json`, compares it with the automatic labels, and saves the disagreements separately. The original automatic labels and the main tables do not change. An empty review sheet does not count as a completed hand check.

Sampling rule: fixed random seed 546; without looking at the automatic labels, take `ceil(20%)` of the claims of each anonymous answer. All 16 answers were scored, so each model's sample is at least 20% of its claims.
