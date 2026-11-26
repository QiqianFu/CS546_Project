# 交接：A6 论文第 4、5 节改写与附录

- 日期：2026-11-09
- 任务 ID / 本轮执行者：A6 / Qiqian（Claude Code）
- 基于的提交或输入版本：`495d96f`，rebase 到 Chengwei 的 `6def064`（第 6 节至 Reproducibility 的改写）；计数来自 `reports/a6-formal-20261026/human_comparison.csv`（SHA-256 `b7543a25…e173f8`，未改动）
- 状态：待复核
- 对应进度项：[A6](../PROGRESS.md)

## 接棒核验

- 已读根目录 README、进度表和[上轮交接](2026-11-07-a6-report-authors.zh-CN.md)。逐项核对了初稿表 1、表 2 的合计、10.83 个百分点差、人审 65/63/49/14 和分歧 4/8/2，全部与正式报告和对比文件一致。
- 发现的问题：`build_report.py` 写死了 Windows 字体路径，在 macOS 上无法运行；表格首列固定占 46%，五列表格会把单元格挤断行。两处已修。

## 已完成

- `reports/final_acl/paper.md` 第 4 节：表 1 中较好的 S、U 数值加粗（C 只有 0 对 1，按组内意见不加粗）；逐题表和具体题目讨论移到附录 A；正文只保留总体结论。
- 第 5 节：改名为 “Checking the Judge Ourselves”，去掉 human reviewer 等用语，改成 “one of us / we”；新增表 2（同标签数、Cohen's κ、S 与非 S 的 φ）；补充 κ 的 bootstrap 范围和按回答的 Spearman 相关；具体分歧例子移到附录 B。
- 新增附录 A（逐题 S/C/U 与 S 比例、题 512 / 909 / 363 的说明）和附录 B（题 611 / 18 / 750 / 363 的分歧例子）。合并 Chengwei 的第 6 节至 Reproducibility 改写时，6.1 节唯一冲突段保留 Chengwei 的文字，只加了 “(Appendix A)” 指向附录。之后经组内同意，把该段的 “often” 改为 “sometimes”，并补充题 909 方向相反，与附录 A 一致。其余章节未动。
- `build_report.py`：支持 `**加粗**`、`Appendix X:` 标题（LaTeX 输出 `\appendix`）、κ/φ 转数学符号、macOS 字体回退、按内容定表格列宽、附录从新的一栏开始。
- 新增 `reports/final_acl/agreement_stats.py`，只用标准库复算表 2 和文中的相关数字。
- 没有改动冻结输入、模型输出、自动标签或人工提交；没有新增实验协议决定。
- Git 忽略或跨电脑移交的文件：无。

## 验证

- `python reports/final_acl/agreement_stats.py`：全部 63 条 κ=0.53、φ=0.58；Qwen 33 条 κ=0.46、φ=0.51；Sol 30 条 κ=0.57、φ=0.64；κ 的 95% bootstrap 范围 0.31–0.72（seed 546，5000 次）；16 条回答的 Spearman=0.55。
- `python reports/final_acl/build_report.py`（需要 ReportLab）：生成 5 页 PDF（正文到第 4 页左栏，附录从右栏开始，第 5 页为附录 B 末尾），逐页渲染检查了表 1–3 和附录，无断行或孤立标题。
- 用 tectonic 试编译 `paper.tex`：通过，5 页，加粗与 κ/φ 正常。`acl.sty` 默认是带行号的 review 模式，这一点与上轮相同，未处理。
- 输出 SHA-256：`paper.md` = `097269c576a4dc78e9402c2abae9e6b77dd937571b2c92c818e30e275d9d0ebf`，`paper.tex` = `3039baaa6b4e41bd4d85b2a533234c5d9513c73b8628dbe9d8c57cd1bfe1b5d6`，PDF = `98ea0c512d3230848b7976c9f749bcb7e9f2335471868718c26f26f784e005fb`。
- 未验证的部分：没有重跑 `a6_compare_reviews.py` 和完整测试；附录 B 对题 750 三条分歧只描述双方标签，没有逐条回查段落判断谁对。

## 交给下一位组员

- 必要输入与版本 / 哈希：上列三个文件和 `human_comparison.csv`。
- 下一步第一个可执行动作：通读新 PDF 的第 4、5 节和两个附录；决定摘要、3.3 节和 Limitations 里剩下的 “human review / reviewers” 是否也统一改口语。
- 下一项任务 ID 与验收条件：A6；组员确认论文事实、用语、引用和版面后标为 `已完成`。
- 当前阻碍或待决定事项：是否用 Overleaf / tectonic 的正式 ACL 版式提交（需要把 `acl` 改成 final 模式去掉行号）。
