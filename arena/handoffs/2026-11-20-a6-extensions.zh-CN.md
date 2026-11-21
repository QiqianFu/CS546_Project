# 交接：A6 扩展实验（第二裁判、FACTS Grounding、FaithEval）

- 日期：2026-11-20
- 任务 ID / 本轮执行者：A6 / Qiqian（Claude Code）
- 基于的提交或输入版本：`ceb4d01`；正式评测 `compare/evaluations/a6-formal-20261026-v1`（未改动）
- 状态：待复核
- 对应进度项：[A6](../PROGRESS.md)

## 接棒核验

- 已读根目录 README、进度表、决策记录和[上轮交接](2026-11-18-a6-readable-claims.zh-CN.md)。正式实验的输入、回答、284 条自动标签和 65 条人工抽查均未改动。
- 起因：2026-11-20 与教授一对一讨论。教授认为人工与裁判的差距不小，建议尝试改进裁判提示词、换用更新且带参照的数据集；组内补充“不同模型当裁判”。

## 已完成

全部数字和解释见[扩展实验汇总](../../reports/a6-extensions-20261120/REPORT.md)，这里只列要点。

- **Opus 5.5 第二裁判（消融）**：`compare/judge_claude.py` 用 `claude-opus-5-5` 对原 284 条陈述重新打标，只换打标模型。两裁判 251/284 相同（κ=0.72）。Sol 的 S 不变（36 条），Qwen 的 S 从 52 降到 41，两模型差距从 10.9 降到 3.2 个百分点。没有发现 GPT 裁判偏袒 Sol。
- **FACTS Grounding 50 题**：`scripts/ext_facts.py`。两种生成提示词 × 两种裁判提示词下，Sol 的支持比例都高于 Qwen，逐题平均差 +10.0 到 +23.6 个百分点，bootstrap 95% 区间都不含 0。方向与 ALCE-ELI5 相反。
- **FaithEval-counterfactual 50 题**：`scripts/ext_faitheval.py`。Qwen 54.6% 对 Sol 50.4%；Sol 更常抛开材料按自己的知识回答（28 对 17 个回答）。该数据集的材料是故意写错的，只能说明行为差异。
- **现有裁判对照人工标注**：`scripts/ext_judge_gold_baseline.py`。在 Factcheck-GPT 和 SALAD 上“S 还是非 S”与人工一致 86% 和 88%。
- **复算脚本**：`scripts/ext_summarize.py`，标准库，不调用模型。
- **论文草稿**：`reports/final_acl/paper_restructured.tex` 与对应 PDF，是 2026-11-18 按课程五个问题重排的版本（含公式），尚未写入本轮新结果，也没有替换 `paper.md`。
- **纳入新结果的论文草稿**：`reports/final_acl/paper_extended.tex` 与对应 PDF（10 页，正文约 6 页半），由 Claude Opus 5.5 子代理在上一份草稿基础上改写，Qiqian（Claude Code）逐项核对数字并修改三处措辞。新标题为 “Does the Stronger Model Stay Closer to the Documents? A Small Paired Study of Qwen and GPT on ALCE-ELI5 and FACTS Grounding”，待组员确认。FACTS 50 题为主线之一，Opus 裁判、提示词、FaithEval、对照人工标注为四项消融；“材料是否充分”写成最可能的解释而非已证明的结论。改动了若干队友原句（显著性检验、主结果表述、单一裁判的局限、结论首段、三类标签的归属），原因见本轮会话。“SALAD” 这一数据集名称未在原论文中核实；CL-bench 因篇幅未写入；原 6.2 节移至附录 D。`paper.md` 与正式 PDF 仍是旧版。
- 项目虚拟环境新增依赖 `anthropic`（仅 `compare/judge_claude.py` 使用）。
- Git 忽略或跨电脑移交的文件：生成与裁判的原始调用记录在 `work/facts-50/`、`work/faitheval-50/`、`work/judge-baseline/`（约 22 MB），四个外部数据集的下载缓存在 `work/ext-inputs/`。这些只在 Qiqian 的电脑上，没有移交；仓库内的结果文件足以复算所有表格，但不足以审计每次调用的原始请求。Opus 裁判的请求与返回保存在仓库内的 `stages/`。

## 验证

- `python scripts/ext_summarize.py`：输出与汇总文件中的全部数字一致。
- `python compare/judge_claude.py --count`（免费的 token 计数）与单条冒烟测试（R010，11 条标签与原裁判全部相同）先行通过，再跑全量；16 个回答均一次成功，输出通过原有的 `check_judgments` 结构与引文校验。
- FACTS 与 FaithEval 的 50 题由 Sonnet 子代理运行，其报告的数字已用独立脚本复算一致。
- `python -m unittest discover -s tests`：95 项中 94 项通过。唯一报错的 `test_disagreements_match_saved_report_and_wait_for_all_reviews` 在本轮改动之前就已存在：`human_comparison.json` 里记录的三份人工提交哈希是在 Windows 上按 CRLF 换行算的，在 macOS 的 LF 检出下对不上（把换行换成 CRLF 后三份哈希全部吻合，Yuqing 那份按 LF 吻合）。人工标签内容没有变化，本轮未修改这个测试或对比文件。
- 未验证的部分：FACTS 与 FaithEval 没有人工抽查；FaithEval 的“跟着 / 抛开材料”分类和 FACTS 的 U 内容归类由子代理阅读得出；对两个数据集方向相反的解释未经直接验证。

## 交给下一位组员

- 必要输入与版本 / 哈希：`reports/a6-extensions-20261120/` 下四个结果文件与 `compare/evaluations/a6-formal-20261026-v1-opus55/claims.json`。
- 下一步第一个可执行动作：读扩展实验汇总，然后决定论文怎么改。已推送的 `paper.md` 标题和结论仍是“Qwen 的陈述更多被材料支持”，与本轮结果不符，**在改写之前不要把现有 PDF 当作终稿提交**。
- 下一项任务 ID 与验收条件：A6；论文纳入扩展实验并由组员确认后标为 `已完成`。
- 当前阻碍或待决定事项：是否以 `paper_extended.tex` 取代 `paper.md` 作为终稿底稿，以及新标题和篇幅是否符合课程要求；是否对 FACTS 结果做人工抽查；论文须引用 FACTS Grounding，并更正“三类标签是本项目新设计”的说法。
