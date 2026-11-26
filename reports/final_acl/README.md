# Final paper

- [`final_paper.pdf`](final_paper.pdf): "Does the Stronger Model Stay Closer to the Documents? A Small Paired Study of Qwen and GPT on ALCE-ELI5 and FACTS Grounding", 8 pages in ACL final mode, compiled on Overleaf.
- [`final_paper.tex`](final_paper.tex): its LaTeX source. It compiles in this folder with the ACL style files [`acl.sty`](acl.sty) and [`acl_natbib.bst`](acl_natbib.bst), for example `tectonic -X compile final_paper.tex`. To use it on Overleaf, upload it as `main.tex` together with the two style files.
- [`agreement_stats.py`](agreement_stats.py): recomputes the hand-check agreement numbers in Section 4.6 and Table 3 (agreement, Cohen's κ, φ, the bootstrap range for κ, and the answer-level Spearman correlation) from [`../a6-formal-20261026/human_comparison.csv`](../a6-formal-20261026/human_comparison.csv). Standard library only: `python reports/final_acl/agreement_stats.py`.

All scored results in the paper come from the saved evaluation files listed in its Reproducibility section; nothing in this folder calls a model. Earlier drafts of the report are kept in [`../../archive/final_acl_drafts/`](../../archive/final_acl_drafts/).
