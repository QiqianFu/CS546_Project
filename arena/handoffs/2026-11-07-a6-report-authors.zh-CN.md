# 交接：A6 论文署名修订

- 日期：2026-11-07
- 任务 ID / 本轮执行者：A6 / Codex
- 基于的提交或输入版本：`4139528bc021afbfed703c66619badbaea1d149d`；[上一轮论文交接](2026-11-07-a6-final-paper.zh-CN.md)
- 状态：待复核
- 对应进度项：[A6](../PROGRESS.md)

## 接棒核验

- 已读 README、PROGRESS、DECISIONS 和上一轮交接；接棒时工作树干净。上一轮论文 PDF 为 3 页，四人姓名尚未填写。
- 本轮用户提供准确署名顺序：Yuqing Zhang、Qiqian Fu、Zhe Tan、Chengwei Shen；另加 `Instructor: Dr. Dilek Hakkani-Tür`。

## 已完成

- 在 `reports/final_acl/paper.md`、生成后的 `paper.tex` 和 `Final_Project_Report.pdf` 标题区加入上述署名与 instructor。同步更新 `build_report.py` 和目录 README。
- 新 PDF SHA-256：`E0CE8FA738EB2F55A154E996B45AFFB377F0C800F48C53A6B5D84AD681834E1C`。
- 新 `paper.md` SHA-256：`B39A45387B81588AD0F381A5E4B2BEE7C1CEEA68B1626D4039249C32B0F41FFF`；新 `paper.tex` SHA-256：`F4A98C3FBB9E7D282098AA250C328CC784A42D887AEBAFFAF0CC197D9DBBB064`。
- Git 忽略或跨电脑移交的文件：无。

## 验证

- 运行 `python reports/final_acl/build_report.py`：生成成功；`python -m py_compile reports/final_acl/build_report.py`：通过。
- `pdfinfo`：仍为 3 页、US Letter。渲染并目视检查首页，姓名、院校、instructor 均清楚显示，没有与标题或摘要重叠。
- `pypdf`：可从 PDF 首页提取四人姓名和 instructor 信息。`paper.tex` 的 `\author{}` 内容亦人工检查。
- 未验证的部分：与上一轮相同，本机没有 TeX 编译器，尚未用官方 ACL 样式实际编译 LaTeX 源。

## 交给下一位组员

- 必要输入与版本 / 哈希：以上新 PDF 与源文件哈希；正文数据和结论未修改。
- 下一步第一个可执行动作：组员通读 PDF 并按课程 rubric 复核；若要精确 ACL 版式，在 Overleaf 编译 `paper.tex` 与 `acl.sty`。
- 下一项任务 ID 与验收条件：A6；组员确认内容、署名、引用和版面后标 `已完成`。
- 当前阻碍或待决定事项：无技术阻碍；最终提交版仍待组员复核。
