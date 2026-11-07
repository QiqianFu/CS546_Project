# CS546 Final Project：较弱与较强模型的 S/C/U 表现比较

## 项目目标

让两个**生成模型**回答相同的问题、阅读相同的证据，再比较它们的回答中有多少事实陈述属于 S、C、U。我们要研究的是**两个模型生成的内容**，不是裁判模型之间谁更会打分。

| 实验角色 | 模型 | 工作 |
|---|---|---|
| 较弱模型 | Qwen `qwen-flash`（阿里云百炼，关闭思考） | 生成一组回答 |
| 较强模型 | `gpt-5.6-sol`（Codex CLI，reasoning low） | 对同一组问题生成回答 |
| 统一评测模型 | `gpt-6.1-sol`（Codex CLI，reasoning medium） | 用同一套证据和规则给两组回答判 S/C/U |

“较弱”和“较强”是实验前确定的模型档位；哪个模型在这批题上表现更好，由结果决定。模型与调用方式已于 2026-10-20 确定（见 [A1 交接](arena/handoffs/2026-10-20-a1-model-access.md)）；正式运行前再冻结输出上限等生成设置，不根据试跑分数更换模型。`gpt-6.1-sol` 只负责评测，不参与回答质量的两模型比较。

## S、C、U 的定义

把每条回答拆成可独立核查的事实陈述，再对照该题事先冻结的参考材料：

| 标签 | 含义 | 例子式判法 |
|---|---|---|
| **S — Supported** | 材料支持陈述的完整含义 | 能指出支持该陈述的原文 |
| **C — Contradicted** | 材料明确反驳陈述 | 能指出与陈述直接冲突的原文 |
| **U — Unverified** | 材料既不能支持，也不能明确反驳 | 找不到充分证据时记 U |

**U 不是“事实错误”。** 它只说明这批材料无法验证该陈述。纯假设、问题复述、明确表达不知道的句子不计入 S/C/U。每条 S/C 都记录证据出处；资料不足时不凭常识把 U 改成 S 或 C。

对每个模型同时报告 S、C、U 的**数量和比例**：

```text
事实陈述总数 N = S + C + U
S 比例 = S / N；C 比例 = C / N；U 比例 = U / N
```

比例用于比较证据支持情况，数量用于看模型是否靠“少说”得到更高比例。还要报告每条回答平均有多少 S、多少事实陈述，以及平均回答长度。若没有事实陈述，该回答的比例记为 N/A，不当作满分。

### C 接近零时

现有三题试跑里，旧流水线的自动评测给 336 条陈述标出 **S=181、C=0、U=155**。这是旧模型和旧评测器的结果，**不是本项目的两模型结果**；它提示当前材料和问题很可能产生极少的 C。

新实验先照常标 S/C/U。如果 `gpt-6.1-sol` 对全部陈述给出的 **C 少于 10 条或占比低于 5%**，主分析就只比较 S 和 U：报告两模型的 S/U 数量、比例和典型案例；C 只列实际数量与案例，不计算没有解释价值的 C 差异或纠错率。**C 不并入 U。** 如果 C 足够多，再加入 C 的量化比较。

## 实验设计

### 1. 题目与证据

从项目已保存的 ALCE–ELI5 候选题中选 **8 个问题**，在看两个模型的新回答之前确定题目。每题人工核对并冻结同一组参考段落；两模型收到**完全相同**的题目、段落和任务说明。参考材料也供之后的 S/C/U 标注使用，记录文档 ID 和文本哈希。

**已冻结（2026-10-20，A2）：**[`compare/inputs/`](compare/inputs/manifest.json) 由 [`compare/freeze_inputs.py`](compare/freeze_inputs.py) 生成。规则：按 seed 546 的抽样顺序，跳过三道 pilot 题，取前 8 道“ALCE oracle 重排前 5 段至少覆盖 1 条 ALCE 参考 claim”的题；两模型看到这 5 段，裁判另加 ALCE 参考答案与 claims（`evaluation_only`）。共用提示词见 [`compare/prompts/generation.txt`](compare/prompts/generation.txt)。

主实验采用**单轮回答、每题每模型一次**，预计得到 16 条回答。这一规模适合课程小组逐条核查。现有项目的四种 RAG 条件和三轮对话不进入主比较，以免同时改变模型、检索条件和对话历史。

旧流水线的 `prepare` 已增加裁判专用参考：将 ALCE 自带的 `reference_answer` 和 `original_claims`（若存在）加入共同 dossier，禁止进入 `relevant_ids` / `noisy_ids` 生成材料。新实验接入时也应区分生成可见材料与裁判专用参考，并在生成前冻结记录；参考答案并非完整真值，新增参考也不能把支撑率差异解释成现实错误率或因果效应。`reference_facts` 仅为准备阶段 checklist，不作为裁判事实证据。

### 2. 生成回答

固定问题顺序、提示词、目标长度与可用证据；关闭检索和浏览工具。尽量使用相近的输出上限与低随机性设置，并记录各模型实际支持的参数、返回的模型 ID、请求和响应。两模型独立作答，互相看不到对方的答案。若调用失败或回答被截断，按预定重试次数处理并记录，不挑选最好的一次。

### 3. 用同一个模型评测

将 16 条回答匿名化、打乱顺序，交给同一个 `gpt-6.1-sol` 评测器。它按固定提示词把回答拆成可独立核查的事实陈述，再对照同一题的参考材料判 S/C/U；保存原句、陈述 ID、标签、理由和 S/C 的证据片段。程序检查输出结构与引文是否来自给定材料，失败时按固定次数重试，并记录缺失结果。

组员从两模型的结果中各抽查至少 20% 的陈述，核对拆分和标签，记录与评测器的分歧。抽查用于说明自动评测的可靠程度；主表使用 `gpt-6.1-sol` 的原始标签，不悄悄替换个别结果。

### 4. 统计与回答研究问题

按题目配对比较两个模型，而不是把不同题目的结果任意混在一起。最终表格至少包含：

| 指标 | 较弱模型 | 较强模型 |
|---|---:|---:|
| 回答数、事实陈述总数、平均回答长度 | 待实验 | 待实验 |
| S 数量与比例 | 待实验 | 待实验 |
| U 数量与比例 | 待实验 | 待实验 |
| 每条回答平均 S 数量 | 待实验 | 待实验 |
| C 数量与比例（达到上述门槛时） | 待实验 | 待实验 |

最终直接回答：**在相同题目与证据下，哪个模型给出了更多被证据支持的内容？哪个模型留下了更多无法验证的陈述？** 用逐题结果和具体原句解释总体差异。若模型给出的陈述数不同，同时看比例和数量；若结果接近，就如实报告没有明显差异。所有主表数字均注明“由 `gpt-6.1-sol` 自动评测”。

## 当前仓库能做什么、还缺什么

现有代码是之前的研究方案：`config.json` 只把 DeepSeek `deepseek-flash` 接为**生成器**，[评测命令](ragstudy/cli.py) 目前只接受 `gpt-5.6-luna` 和 `gpt-6-astra` 作为裁判。旧 [流水线](ragstudy/pipeline.py) 默认每题四种证据条件、三轮对话，不能直接运行本项目的 Qwen3 / `gpt-5.6-sol` 生成与 `gpt-6.1-sol` 评测。已有 [三题试跑](HANDOFF_2026-10-12.zh-CN.md) 只用于检查流程和判断 C 是否稀少，不当作新的对比结果。

新实验已增加 [`compare/generate.py`](compare/generate.py)（A3 已验收）和 [`compare/evaluate.py`](compare/evaluate.py)（A4 已独立复核）。前者读取冻结输入生成回答；后者只读取已有回答，匿名打乱后由 `gpt-6.1-sol / medium` 分两阶段拆分与判 S/C/U，校验原句和证据引文，导出逐陈述、逐回答、逐模型和同题配对统计。A5 一题两模型的真实生成与自动流程检查已按原条件由用户于 2026-10-26 验收；额外单题人工盲审依决定跳过。A6 八题正式生成、自动评测及四人 65 条人工抽查已完成；[正式报告](reports/a6-formal-20261026/REPORT.md)包含人机分歧与结论边界。[ACL 风格 Final Project Report 初稿](reports/final_acl/Final_Project_Report.pdf)也已生成，A6 待组员最终复核。

仅复核 A3 已有一题两回答的 A4 命令：

```powershell
# 新输出目录执行评测会产生 Codex 用量；不会调用生成器
python compare/evaluate.py --run compare/outputs/trial-20261020-v2 --out compare/evaluations/trial-20261020-v2-a4-v2 --reuse-from compare/evaluations/trial-20261020-v2-a4-v1
python -m unittest discover -s tests -q
```

本仓库的上述 v2 已保存结果，原样续跑会重新校验并复用缓存。`--reuse-from` 只复用输入、提示、schema 和裁判配置完全一致且再次通过引文校验的成功阶段，并记录来源。改变代码或输入时用新 `--out`，不要覆盖旧评测。输出的作者映射在 `manifest.json`，不进入裁判输入；逐条证据见 `claims.json/csv`，汇总见 `model_summary.csv`、`paired_topics.csv` 和 `REPORT.md`。缺失/失败不记为零错误，零陈述的比例为 N/A；C 未达门槛时不计算 C 比例差。此试跑只检查流程，不作为正式结果。

2026-10-21 A4 路径修复：所有保存的来源与运行路径使用仓库相对标识和 `/`；临时命令路径记录为该阶段下的 `runtime/` 虚拟标识，不代表仓库内存在临时文件，不能将日志命令直接执行。协议哈希使用固定的相对文件标识与 LF 内容摘要，不依赖检出目录或系统分隔符。既有 v1/v2 仅迁移路径元数据及 v2 当前协议摘要，未改变任何语义输出或统计；阶段请求 fingerprint 不变，可跨电脑复用。详见 A4 handoff 的路径修复补充。

当前已有的环境检查命令：

```powershell
python -m pip install -e .
python -m ragstudy doctor
```

`doctor` 检查的是**旧流水线**依赖；新实验使用上文 `compare/` 入口。运行模型前需准备相应服务的访问方式和额度。旧 [Proposal](PROPOSAL.md) 与其他历史报告记录了先前方案，本 README 定义当前目标。

### 旧流水线的 evaluation 运行与复核

以下命令用于复核已有三轮 RAG 运行，不会运行上文的两模型单轮主实验。Python 需为 3.10+；生成还依赖 curl、DeepSeek key，评测依赖已登录且支持相应参数的 Codex CLI。参考 `.env.example` 在本地配置 `DEEPSEEK_API_KEY`，不要提交或分享 `.env`。Codex 使用各自的登录状态，DeepSeek key 不传入裁判环境。

```powershell
# 可选：进行极小的真实调用，会消耗 DeepSeek 和 Codex 额度
python -m ragstudy doctor --live --out work/doctor

# 示例路径须替换为已有的三轮 run；新建评测 revision，保留原始回答
python -m ragstudy evaluate --run runs/main-v1 --revision v2 --reuse-revision v1
python -m ragstudy summarize --run runs/main-v1 --revision v2

# 旧代码支持在独立 revision 中切换裁判；不改变新实验的统一裁判选择
python -m ragstudy evaluate --run runs/main-v1 --revision v3 --judge-model gpt-6-astra --judge-reasoning-effort high
python -m ragstudy summarize --run runs/main-v1 --revision v3

python -m unittest discover -s tests -v
```

旧评测只处理已完成三轮的对话；可用 `--max-dialogues 1` 限制一次尝试量。重复同一命令会续跑，失败重试累计有上限。`--reuse-revision` 仅复用输入、提示词、schema 和裁判配置 fingerprint 完全一致且重新通过结构校验的阶段。修改生成输入、代码或 dossier 后应使用新 topics 文件和新 run；仅重评已有回答时使用新 revision，不混合不同 revision 的指标。不要并发写入同一 run。

汇总保存在 `runs/<name>/summary/<revision>/`，包含 `REPORT.md`、`report.json`、`responses.csv`、`trajectories.csv` 和 `condition_turn.csv`。表格同时导出支撑率、平均支撑陈述数、总陈述数和字数。后续轨迹阶段失败时，只保留通过 fingerprint 和结构复核的事实指标，传播或纠正指标仍记缺失；报告分别列出事实评测和轨迹评测完成数，不用缺失值代替零。旧流程的 response/dialogue 二分类标记仅作证据范围内的辅助诊断，不作为现实幻觉率；旧 RQ4 的 U 延续、撤回和加限定也不纳入新的单轮主比较。

旧评测区分对象事实、资料范围、对话历史、假设和不确定性。对象事实只对照共同 dossier；资料范围只对照生成模型实际可见的材料；历史陈述只对照截至当轮的对话。拆分阶段不提供 dossier，裁判不得补充外部知识。引用评测是 ALCE-inspired 的句子覆盖和引用贡献分析，并非原 ALCE `eval.py` 的精确复现。非交互裁判禁用工具与搜索，保留输入、输出和事件日志，检测到工具操作即判本次调用失败。

HaluEval / DiaHalu 的已有标签可用于单独验证旧裁判的二分类能力：

```powershell
python scripts/download_data.py halueval
python scripts/download_data.py diahalu
python -m ragstudy import-benchmark data/raw/halueval_dialogue.json --kind halueval --count 100 --out data/halueval.heldout.json
python -m ragstudy import-benchmark data/raw/diahalu.jsonl --kind diahalu --count 100 --out data/diahalu.heldout.json
python -m ragstudy benchmark data/halueval.heldout.json --out runs/validation-halueval
python -m ragstudy benchmark data/diahalu.heldout.json --out runs/validation-diahalu
```

Gold labels、解释及正确/错误 counterpart 不发送给裁判；HaluEval 的配对样本按原始条目分组划分，避免调试集与 held-out 重叠。报告 confusion matrix、accuracy、precision、recall、F1 和失败数，另报将失败视作错误的 accuracy。DiaHalu 的无外部证据检测与本项目的 dossier 评测设置不同；这些验证不能证明原子拆分、S/C/U 或轨迹标签准确，也不能替代新实验的人工抽查。Smoke 样本只检查通路，不作为可靠性结论，不根据 held-out 分数反复调提示。

历史设计与复核材料见 [评测修复计划](EVALUATION_FIX_PLAN.zh-CN.md)、[三题试跑交接](HANDOFF_2026-10-12.zh-CN.md)、[12 段对话正文](reports/pilot-alce3-20261012/DIALOGUES.md)和[历史实现状态](IMPLEMENTATION_STATUS.md)。

## A6 人工抽查

四位组员已用本地界面提交 65 条人工抽查；方法见 [review/README.md](review/README.md)，结果与可复算的人机对比见 [A6 报告](reports/a6-formal-20261026/REPORT.md)。

## Arena 接力协作

四位组员通过 [Agent Arena](arena/README.md) 轮流接力，不预先固定分工。每轮从 [进度表](arena/PROGRESS.md) 领取一个可执行任务，先核验上轮产物，完成后按 [交接模板](arena/handoffs/TEMPLATE.md) 留下文件、检查结果和下一步；影响实验协议的决定记入 [决策记录](arena/DECISIONS.md)。

## 交付内容与结论边界

小组最终提交：固定的 8 道题与证据、两个模型的原始回答、`gpt-6.1-sol` 的匿名化逐条评测结果、人工抽查记录、S/C/U 对比表和有证据的案例分析。报告要写清楚实际使用的模型版本、评测分歧和缺失结果。

本实验可以比较两个模型在**这批问题和证据下**生成内容的证据支持情况。U 不能直接解释成现实世界错误；`gpt-6.1-sol` 也可能误判，且与较强生成模型同属 GPT 系列，因此报告会列出抽查发现的错误。结论以实际数字和案例为准。

## A5 offline replay and review preparation

The uploaded one-topic trial can be reproduced without model access:

```bash
python -B scripts/a5_offline_review.py
python -B -m unittest discover -s tests -q
```

The helper revalidates saved stages, prohibits new model subprocess calls, and writes a separate replay under `compare/evaluations/a5-cache-replay-20261022/`. It checks exact report equality and preservation of original artifacts. These are reused trial results, not fresh generation or formal results.

Historical blind review forms and full reference context are under `arena/reviews/a5-20261022/`. Nine rows were prepared and zero human reviews are claimed; the user later decided to skip the additional A5 trial review. The helper still preserves changed reviewer forms by refusing an overwrite.

At the time of the [2026-10-22 A5 handoff](arena/handoffs/2026-10-22-a5-offline-and-access.md), both service hosts were reachable, but the configured Qwen route required an API key and the nested Codex CLI returned an authentication-refresh 401. Those access findings were later superseded by the 2026-10-25 working-environment checks below.

On 2026-10-25, the Windows checkout verified both specified Codex models with tiny tool-disabled calls after forwarding the required runtime environment through an allowlist. The refreshed cache-only replay under `compare/evaluations/a5-cache-replay-20261025-v2/` exactly matches the saved one-topic report with zero model subprocess calls. A local `DASHSCOPE_API_KEY` binding was then configured and a fresh paired A5 trial ran on the preselected `alce_eli5_750` topic. Its [automated report](compare/evaluations/a5-live-alce_eli5_750-v1/REPORT.md) covers two completed answers and 35 claims (S=30, C=0, U=5), with no failed stages. These are one-topic trial labels, not formal findings or human validation. On 2026-10-26 the user waived the extra A5 blind review and accepted A5 against its original workflow criteria; the A6 formal human spot check remains required. See the [consolidated A5 handoff](arena/handoffs/2026-10-26-a5-consolidated.zh-CN.md).
