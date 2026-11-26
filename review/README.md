# A6 hand-check app

This is the small local app we used for the hand check in Section 4.6 of the paper. Each of us labeled the sampled claims of two ALCE-ELI5 questions against the five passages the models saw, without seeing the judge's labels.

## Viewing the 14 human-judge disagreements (all four reviews submitted)

Start the app as described below and click **"View the 14 disagreements"** at the top of the page, or open the app's address followed by `/disagreements` (by default `http://127.0.0.1:8546/disagreements`). Pick a claim on the left; the middle shows the human and automatic labels, the quoted evidence for each, and the full answer; the right shows passages 1–5, which the human label was based on. This page is read-only and does not change the four submissions or the automatic evaluation. Automatic labels are shown only once all four reviews are complete.

Each of us reviewed two questions (with both models' answers), 65 claims in total:

| Reviewer | Questions | Claims |
|---|---|---:|
| Yuqing | `alce_eli5_611`, `alce_eli5_777` | 16 (2 claims of R001 carried over from the earlier sheet) |
| Qiqian | `alce_eli5_18`, `alce_eli5_512` | 17 |
| Chengwei | `alce_eli5_363`, `alce_eli5_627` | 16 |
| Zhe | `alce_eli5_750`, `alce_eli5_909` | 16 |

The assignment rule is in [`assignments.json`](assignments.json).

## 1. Start

Run `git pull` first. Only Python 3.8 or newer is needed; no packages have to be installed.

- **macOS**: double-click `review/start_review.command` in Finder, or run `review/start_review.sh` in Terminal. If macOS blocks the first double-click, right-click it and choose Open.
- **Windows**: double-click `review\start_review.bat`.

The browser opens `http://127.0.0.1:8546/` (if the port is busy another one is used, and the window shows the address). The app runs only on your own computer and does not use the network.

## 2. Label

Choose your name and label the claims one by one:

- Judge **only against passages 1–5 on the right**, the text the models saw when answering. If any passage supports the full meaning of the claim, it is S. The models never saw the ALCE reference answer, the hand check does not use it either, and the app does not show it.
- **S** supported / **C** contradicted / **U** unsupported (U does not mean wrong) / **Abstain** (you are not sure).
- S and C need a **passage ID** and an **evidence quote** (an exact sentence from that passage): select the sentence in the passage on the right and click "Use selection" on that passage to fill both in. The quote must appear word for word in the chosen passage, otherwise it cannot be saved. U and Abstain need neither field.
- Shortcuts: `1` S, `2` C, `3` U, `4` Abstain, `Ctrl/⌘ + Enter` save.

Every save writes to `review/submissions/<your name>.json`, so you can close the app at any time and continue later. While reviewing, **do not open** `arena/reviews/a6-formal-20261026-v1/coordinator_key.json`, and do not look at the automatic labels in `compare/evaluations/` or the A6 reports; also ignore `alce_reference` in `human_review_context.json` and `compare/inputs/topics.json`.

## 3. Submit

When everything is done, the app shows the submit command:

- **macOS**: `review/submit_review.sh <your name>`, or double-click `review/submit_review.command` and type your name.
- **Windows**: `review\submit_review.bat <your name>`, or double-click it and type your name.

The script checks again that every claim is done and every quote is valid, then commits only your own results file and pushes it to GitHub. Each of us writes a separate file, so submissions do not conflict. If the push fails (for example, without write access to the repository), send `review/submissions/<your name>.json` to the coordinator.
