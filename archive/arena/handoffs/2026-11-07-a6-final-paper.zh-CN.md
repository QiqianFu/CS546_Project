# 交接：A6 Final Project Report 初稿

- 日期：2026-11-07
- 任务 ID / 本轮执行者：A6 / Codex
- 基于的提交或输入版本：起点 `57e2f780e8660c72f930c8725b6a311eb718da62`；正式阶段报告 `reports/a6-formal-20261026/REPORT.md` SHA-256 `688640EA7BBC08B964A27286BE66AB94065F32A21B897281ACC548C557AC441D`
- 状态：待复核
- 对应进度项：[A6](../PROGRESS.md)

## 接棒核验

- 已读根目录 README、进度表、决策记录和[上轮交接](2026-11-07-a6-disagreement-view.zh-CN.md)。接棒时工作树干净；上轮 65/65 人工提交、63 条可比、49 条同标签、14 条分歧与阶段报告一致。
- 发现 Uber 不在正式 8 道题中，因此仅把 Uber 作为时间变化的额外例子，不加入任何实验计数。Spotify 的较新 CDN 工程文章不足以证明所有现有客户端都完全不使用 P2P；论文只指出旧材料具有时效性，没有把这一观察当作重新判分依据。

## 已完成

- 英文 ACL 风格论文初稿：`reports/final_acl/Final_Project_Report.pdf`（3 页，SHA-256 `9F2551A0055558FC979A05CA4C15C57B036A4379554019BC2824B527CCE8ABC2`）。
- 可编辑正文：`reports/final_acl/paper.md`（SHA-256 `16808CBDCDEA9A15790D6E15F966679DC1B8D4AD990ABF0EA4AFC8A21DD949F8`）。
- ACL LaTeX 源：`reports/final_acl/paper.tex`（SHA-256 `4652BE7B9CA18679307CCAAF786E7736C9EE72109CDB38E715F1999A1D9E4A03`），附官方 `acl.sty`（SHA-256 `19DFEDDC2C0E448F3926A0BEF048A9DB3F3611B46265B760CAABD7ADA4F361DE`）、`acl_natbib.bst`、生成脚本和使用说明。
- 论文纳入八题配对表、人工抽查一致率、14 条分歧的类型及例子、Qwen 可能更贴近证据的假设、旧证据与当前事实的区分和局限。没有更改冻结输入、模型输出、自动标签或人工结果。
- Git 忽略或跨电脑移交的文件：无。PDF、源文件与样式文件均在仓库中。

## 验证

- 执行 `python reports/final_acl/build_report.py`（本机使用 bundled Python + ReportLab）：成功生成 LaTeX 与 PDF。
- 执行 `python -m py_compile reports/final_acl/build_report.py`：通过。
- `pdfinfo` 显示 3 页、US Letter；Poppler 渲染三页 PNG 后逐页检查了标题、双栏、表格与参考文献，无截断或孤立末页。`pypdf` 可提取三页文字和 7 个参考链接。
- 将论文数值与正式阶段报告及人机对比文件核对：Qwen 52/143 S，Sol 36/141 S；人工 65 条，63 条可比，49 条一致、14 条分歧。
- 未验证的部分：本机无 TeX 编译器，`paper.tex` 尚未用官方 ACL 模板实际编译；交付 PDF 是 ReportLab 制作的 ACL 风格阅读版，并非 LaTeX 的精确排版。外部当前资料只用于讨论，没有对 Spotify 所有当前客户端做独立审计。

## 交给下一位组员

- 必要输入与版本 / 哈希：上列 `paper.md`、`paper.tex` 和 PDF；计数以正式阶段报告与 `reports/a6-formal-20261026/human_comparison.json` 为准。
- 下一步第一个可执行动作：四位组员通读 PDF，补上四人全名，按课程 rubric 检查内容；若需精确 ACL 版式，在 Overleaf 编译 `paper.tex` 与 `acl.sty` 并检查表格分页。
- 下一项任务 ID 与验收条件：A6；组员确认论文事实、作者信息、引用和版面后，更新状态为 `已完成`。
- 当前阻碍或待决定事项：论文作者姓名和最终提交版式需组员决定；实验本身无阻碍。
