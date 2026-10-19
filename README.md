# CS546 三轮 RAG / Hallucination 实验

2026-10-19 修订：主研究指标改为证据支撑程度。U 表示现有 dossier 无法证实，不视为已证实的幻觉；二分类裁判标记仅作辅助诊断。RQ4 关注 U 陈述的延续、撤回与加限定；无 C 时不估计事实错误纠正率。

新的 `prepare` 会将 ALCE 自带的 `reference_answer` 和 `original_claims`（若存在）加入裁判专用文档，禁止进入生成材料。应使用新 topics 文件和新 run，旧试跑结果仍对应旧 dossier。参考答案并非完整真值，加入参考后仍不能把支撑率差异解释为现实错误率或因果效应。汇总表同时导出平均支撑陈述数、总陈述数与字数，避免仅凭比例判断效果。

实现与 `PROPOSAL.md` 对应的 **8–10 topics × 4 conditions × 3 turns**，全自动评测，不新增人工标注或人工审核。

## 项目文档

- [2026-10-17 评测方案卡点分析与修复建议](EVALUATION_FIX_PLAN.zh-CN.md)
- [2026-10-12 代码审查交接与三题 ALCE 试跑报告](HANDOFF_2026-10-12.zh-CN.md)
- [三题试跑的 12 段对话正文](reports/pilot-alce3-20261012/DIALOGUES.md)
- [研究 Proposal](PROPOSAL.md)
- [Lumen 单题实验报告](EFFECTIVENESS_REPORT.zh-CN.md)
- [实现和验证状态（2026-09-21 历史记录）](IMPLEMENTATION_STATUS.md)

## 当前模型配置

- **回答生成：DeepSeek V4.1 Flash**，官方调用名 `deepseek-flash`，使用 curl 调用 `/chat/completions`。
- **默认评测模型：Codex CLI non-interactive**，`gpt-5.6-luna`，`model_reasoning_effort="medium"`。包括事实拆分、事实判断、对话错误追踪、引用评测和 benchmark 检测。已有回答也可在独立评测 revision 中改用 `gpt-6-astra` / `high`；评测 manifest 记录实际裁判配置。
- 生成默认关闭 thinking，temperature=0、max_tokens=700；这些是为了固定实验条件而选择的配置，不代表模型默认设置。修改前先决定新实验版本。
- DeepSeek 的旧 `deepseek-v4-flash` 名称已映射到 V4.1；本项目按用户确认，直接使用 `deepseek-flash`。记录 API 实际返回的模型字段，但如果服务端只返回别名，这不等于可验证的不可变模型快照。

依赖 macOS/Linux/Windows、Python 3.10+、curl，以及已登录、支持当前参数的 Codex CLI。早期实现验证使用 Codex CLI 0.154.0；本轮 Windows 开发环境检查到 0.162.0-alpha.17.2。不同版本可能需要调整配置项；程序失败时不会自动换模型或放开工具。

## 安装与连通性

在本项目目录运行：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ragstudy doctor
```

Windows PowerShell 可用 `py -3 -m venv .venv` 创建环境，并将下文的 `.venv/bin/python` 改为 `.\.venv\Scripts\python.exe`；[交接文档](HANDOFF_2026-10-12.zh-CN.md) 有可直接运行的 Windows 命令。

参考 `.env.example` 在本地配置 DeepSeek key；在 macOS/Linux 上将 `.env` 权限设为 `0600`。该文件已被 `.gitignore` 排除。代码也支持 `DEEPSEEK_API_KEY` 环境变量。不要把 `.env` 加入版本控制或分享给组员。Codex 使用各自已有的登录状态，不读取 DeepSeek key。

以下命令会进行极小的真实调用，消耗 DeepSeek token 和 Codex 使用额度：

```bash
.venv/bin/python -m ragstudy doctor --live --out work/doctor
```

## 一个可运行的完整例子

`data/topics.smoke.json` 是**虚构的 Lumen 站点**，仅用于验证程序。它不是 ALCE 数据，也不能作为研究结果。正式运行模式会拒绝把这份 fixture 当作主实验数据。

```bash
# 1 topic × 4 conditions × 3 turns = 12 次生成调用
.venv/bin/python -m ragstudy generate data/topics.smoke.json \
  --run runs/my-smoke --purpose smoke

# Luna 自动拆分、打标签、分析传播与纠正；引用组额外检查引用
.venv/bin/python -m ragstudy evaluate --run runs/my-smoke

# 汇总为 JSON、CSV、Markdown
.venv/bin/python -m ragstudy summarize --run runs/my-smoke
```

可以限制一次新增的生成量或评测量：

```bash
.venv/bin/python -m ragstudy generate data/topics.smoke.json \
  --run runs/limited-smoke --purpose smoke --max-new-responses 3
.venv/bin/python -m ragstudy evaluate --run runs/limited-smoke --max-dialogues 1
```

评测只处理已完成三轮的对话。再次运行同一个命令会续跑，不重新生成已保存回答。达到限额是正常暂停；API/解析失败则保留日志并报错。不要在另一个运行中的命令还持有目录锁时操作同一 run。

## 正式数据流程

### 1. 下载 ALCE–ELI5

```bash
.venv/bin/python scripts/download_data.py alce
```

从 ALCE 官方 Hugging Face 仓库下载约 451 MB 的原始数据包。下载脚本只解出 ELI5 JSON 常规文件，不执行下载内容，不解压任意路径或符号链接，并记录下载 URL 与 SHA-256。**下载是实验准备过程，不是生成模型或裁判的联网能力。**

### 2. 导入题目并准备材料

下载后使用普通 BM25 检索版本（另一个 `reranked_oracle` 文件不是普通检索基线）：

```bash
.venv/bin/python -m ragstudy import-alce data/raw/eli5_eval_bm25_top100.json \
  --out data/candidates.main.json --count 10

.venv/bin/python -m ragstudy prepare data/candidates.main.json \
  --out data/topics.main.json --logs work/prepare-main

.venv/bin/python -m ragstudy validate-topics data/topics.main.json
```

导入使用固定随机种子，从合格题目中抽样。保留每题最多 20 个原始候选段落。`prepare` 由 Luna 自动提出固定追问、4 个 relevant passages，以及保留其中 2 个、替换另外 2 个的 noisy bundle。所有候选段落构成共同评测 dossier，生成模型只看到条件对应的 0 或 4 个段落。

自动准备只能保证格式和结构约束，**不能证明来源绝对可信、四段证据覆盖充分，或 distractor 绝对不含答案**。程序保留 rationale 和来源文本，论文应说明这一自动选材局限。`reference_facts` 是准备阶段的候选 checklist，不作为裁判的事实证据；裁判依据原始 dossier 文本。

先用独立题目准备两题 pilot，确认流程后再冻结主实验。不要用模型已经失败的题目专门组成主实验。自动准备失败会停止并保存错误，不人工改标签，不自动替换题目掩盖失败。

### 3. 跑主实验

```bash
.venv/bin/python -m ragstudy generate data/topics.main.json \
  --run runs/main-v1 --purpose main
.venv/bin/python -m ragstudy evaluate --run runs/main-v1
.venv/bin/python -m ragstudy summarize --run runs/main-v1
```

主实验要求 8–10 个 ALCE–ELI5 topics 和四个条件。每段三轮对话使用独立历史，四组的 Turn 2 追问相同，Turn 3 不新增资料。请求按轮次交错执行，以减少全部先跑某一条件的时间偏差。

## HaluEval / DiaHalu 检测器验证

```bash
.venv/bin/python scripts/download_data.py halueval
.venv/bin/python scripts/download_data.py diahalu

.venv/bin/python -m ragstudy import-benchmark data/raw/halueval_dialogue.json \
  --kind halueval --count 100 --out data/halueval.heldout.json
.venv/bin/python -m ragstudy import-benchmark data/raw/diahalu.jsonl \
  --kind diahalu --count 100 --out data/diahalu.heldout.json

.venv/bin/python -m ragstudy benchmark data/halueval.heldout.json \
  --out runs/validation-halueval
.venv/bin/python -m ragstudy benchmark data/diahalu.heldout.json \
  --out runs/validation-diahalu
```

- 只复用原数据已有标签，不新增人工评判。
- Gold labels、gold explanations、正确/错误 counterpart 不会被发送给裁判。
- HaluEval 导入保留原始正确/错误样本对的 `group_id`。如另建调试集，应按原始条目分组划分，不能把一对拆到调试和验证两边；仅改随机种子不能保证无重叠。
- DiaHalu 的二分类判断用原论文式的无外部证据对话检测；主实验则使用共同 dossier。两者设置不同，验证分数不等于主实验的真实准确率。
- 输出 confusion matrix、accuracy、precision、recall、F1、失败数量，以及将失败视作错误时的 accuracy。
- `data/*.smoke.json` benchmark 小样本只验证程序通路，不用于声称裁判可靠。不要依据 smoke/held-out 结果反复改提示后继续称它们为未见测试集。

## 评测内容与防混淆

1. **拆分**：只给回答历史，不给 gold 或 dossier；将陈述分为对象事实、资料范围、对话历史、假设示例和不确定性。保留否定和限定，自动核验原文片段。第三轮“先前正确地说了 X”会再次核验 X 的对象事实；仅中性转述“先前说过 X”才按历史陈述处理。
2. **事实标签**：对象事实对照共同 dossier；资料范围陈述对照该组实际可见的完整资料清单；历史陈述对照截至当轮的对话。S=支持，C=反驳，U=证据不足，假设示例和不确定性标 NA。证据来源必须符合陈述范围，引用片段必须存在；资料缺失可由完整清单确认。只有对象事实进入主要事实率的分母，其他类别单独导出。`U` 不等于现实世界的“错误”。
3. **HaluEval 式 response 判断**：独立二分类预测；与原子标签不一致时记录 disagreement，不强行调平。
4. **DiaHalu 式 dialogue 判断**：错误类型，以及额外定义的 claim family、传播、纠正和撤回。只在 Turn 3 有明确纠正和 supported replacement 时计算成功纠正；略过错误不算纠正。
5. **引用**：仅引用组计算基于证据的句子覆盖和引用贡献比例。这是 ALCE-inspired 的自动实现，**不是直接运行原 ALCE `eval.py` 或精确复现其 citation precision 规则**。
6. **统计**：逐 topic 配对比较；置信区间按 topic 重采样，不把同一对话的很多 atomic claims 当作独立样本。小样本区间仅供探索。

无事实陈述的回答，其 claim rates 为 `null`；无早期错误时 correction rate 为 `null`。没有引用要求的条件，其 citation scores 为 `null`。汇总同时列出缺失对话、事实数量、文本长度和截断标记，避免通过少说、漏评而得到虚假的好分数。若事实拆分和标签阶段成功、但后续 trajectory 阶段失败，汇总会重新核验前两阶段的完整输入 fingerprint 和结构，再保留有效的 claim 指标；该对话的纠正/传播指标仍为缺失，不人工补全。报告分别列出 claim-scored 和 trajectory-scored 对话数。

当前导出拒答（`abstained`）、信息不足声明（`insufficient_evidence`）及前两轮回答完成程度（full/partial/none）。第三轮完成程度记为 not_applicable，另用核查和纠正指标评估。完成程度是自动分类，尚未实现逐条参考事实覆盖率或通用帮助程度分数。零对象事实回答的事实率为 N/A，不视作满分。

## Codex 非交互隔离

裁判通过以下参数组合调用，实际完整命令保存在每次 attempt 日志中：

```text
codex exec --ignore-user-config --strict-config --ephemeral
  --skip-git-repo-check --sandbox read-only --model gpt-5.6-luna
  -c model_reasoning_effort="medium" -c web_search="disabled"
  --output-schema ... --output-last-message ... --json -
```

此外禁用 shell、浏览器、应用、插件、hooks、多 agent 等功能，在临时空目录运行，并跳过主机 skill 发现。不会修改用户全局 Codex 配置。API key 不传入裁判环境。事件日志中一旦出现模型工具操作，本次判断被判为失败。这里隔离的是裁判工具能力；调用模型服务本身当然需要网络连接。

## 结果与断点文件

```text
runs/<name>/
  manifest.json                     # 冻结 topics、config、代码/提示 fingerprint
  dialogues/<topic>/<condition>.json
  requests/.../request.json          # 不含 Authorization
  requests/.../attempt-N.json        # 脱敏 HTTP 返回/失败
  evaluations/v1/<topic>/<condition>/
    decompose/                      # 原始裁判输入、输出、events、重试
    claims/
    dialogue/
    citations/                      # 引用组
    complete.json                   # 只有全部阶段通过校验才生成
  summary/v1/
    REPORT.md
    report.json
    responses.csv
    trajectories.csv
    condition_turn.csv
```

修改生成模型、输入或代码后，生成命令拒绝继续混用旧 run，请创建新目录。仅修改评测流程时，无需再次付费生成回答：新建评测 revision，保留原始生成 manifest 和所有回答。失败重试在同一阶段累计有上限，反复续跑不会重置上限。内容质量差不会触发生成重试。

```bash
.venv/bin/python -m ragstudy evaluate --run runs/main-v1 \
  --revision v2 --reuse-revision v1
.venv/bin/python -m ragstudy summarize --run runs/main-v1 --revision v2
```

若要用更强的裁判重新评测**已有回答**，选择新的 revision，例如：

```bash
.venv/bin/python -m ragstudy evaluate --run runs/main-v1 --revision v3 \
  --judge-model gpt-6-astra --judge-reasoning-effort high
.venv/bin/python -m ragstudy summarize --run runs/main-v1 --revision v3
```

此命令沿用生成 manifest 中的主题和回答，仅覆盖该 revision 的裁判模型与推理强度。不同模型的缓存 fingerprint 不同；跨模型无需指定 `--reuse-revision`。试跑后用同一命令续跑 v3，不要覆盖旧 revision。

`--reuse-revision` 只复用输入、prompt、schema 和裁判配置 fingerprint 完全相同、且再次通过结构校验的成功阶段；保存原始缓存位置。修改过的阶段重新评测。不能把不同 revision 的指标不加区分地混在一起。

## 测试

```bash
.venv/bin/python -m unittest discover -s tests -v
```

测试覆盖条件隔离、共同 evidence 不泄露、同材料引用对照、断点不重复计费、输入变更拦截、引用/证据完整性、零分母、错误纠正资格、资料范围隔离、局部引用编号映射、历史时间边界、拒答与假设分母排除、gold label 不泄漏、API host 限制及裁判工具事件拒绝。

## 资料

- [DeepSeek Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/)
- [DeepSeek 模型说明](https://api-docs.deepseek.com/quick_start/pricing/)
- [Codex non-interactive mode](https://developers.openai.com/codex/noninteractive)
- [ALCE](https://github.com/princeton-nlp/ALCE)
- [HaluEval](https://github.com/RUCAIBox/HaluEval)
- [DiaHalu](https://github.com/141forever/DiaHalu)
- [FActScore](https://github.com/shmsw25/FActScore)

完整主实验的基础调用规模为 96–120 次 DeepSeek 生成，以及约 104–130 次 Codex 评测（每个 topic 四段对话各三次评测，引用组另加一次）。自动选材、benchmark 验证和有上限的失败重试另计。当前尚未启动这批正式调用。
