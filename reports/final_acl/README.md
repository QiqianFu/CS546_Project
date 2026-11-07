# Final project paper

`Final_Project_Report.pdf` is the three-page reading copy. `paper.md` is the editable prose and `paper.tex` is an ACL LaTeX source using the included official `acl.sty`. The PDF was typeset locally in an ACL-like two-column layout because this machine has no TeX compiler; compile `paper.tex` in Overleaf or another TeX environment for exact ACL template output. The author line currently says “CS 546 Project Team” and should be replaced with the four full names before submission.

To rebuild the local PDF and LaTeX source after editing `paper.md`:

```powershell
python reports/final_acl/build_report.py
```

The paper uses the frozen A6 evaluation files for all scored results. Later Spotify engineering posts and Uber's 2025 Form 10-K are used only to discuss time-sensitive evidence; they did not change any S/C/U label.
