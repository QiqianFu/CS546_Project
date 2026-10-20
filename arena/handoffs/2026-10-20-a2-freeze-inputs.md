# 交接：冻结 8 道题、证据和共用提示词

- 日期：2026-10-20
- 任务 ID / 本轮执行者：A2 / Qiqian（Claude Code）
- 基于的提交或输入版本：`cc27cd1`（main）；ALCE 包 SHA-256 `eda837bf…a98f0`
- 状态：待复核
- 对应进度项：[A2](../PROGRESS.md)

## 接棒核验

- A1 由 Qiqian 确认免复核，已改为 `已完成`。
- 按 [三题试跑交接](../../HANDOFF_2026-10-12.zh-CN.md) 的流程用 seed 546 重建前 13 个候选，ID 与交接记录完全一致（pilot 57、40、536；保留 611、750、777、174、909、512、483、692、273、473）。

## 发现的问题及处理

原保留 10 题中，BM25 前 5 段多处明显无关（例如汽油题检出巴基斯坦天然气，灯光题检出中微子）。改用 ALCE 官方 `reranked_oracle` 前 5 段后，仍有 5 题的段落**一条 ALCE 参考 claim 都不覆盖**（`answers_found` 全为 0），给这些题材料等于没给证据。

因此不再沿用“前 10 题保留清单”，改为机械规则，**只看 ALCE 自带标注、不看任何模型输出**：

> 按 seed 546 抽样顺序，跳过三道 pilot 题，取前 8 道 oracle 前 5 段至少覆盖 1 条 ALCE 参考 claim 的题。

决定已记入 [决策记录](../DECISIONS.md)。

## 已完成

| 产物 | 说明 | SHA-256 |
|---|---|---|
| [`compare/freeze_inputs.py`](../../compare/freeze_inputs.py) | 可重复运行的冻结脚本，读 `data/raw/` 两个 ALCE 文件 | — |
| [`compare/prompts/generation.txt`](../../compare/prompts/generation.txt) | 两模型共用的 system 指令（2026-10-20 A3 收尾时加入“不写引用标记”） | 见 manifest |
| [`compare/inputs/topics.json`](../../compare/inputs/topics.json) | 8 题：问题、来源、5 段生成材料、裁判专用 ALCE 参考 | `4a59cf57…7d88d24` |
| [`compare/inputs/generation_inputs.json`](../../compare/inputs/generation_inputs.json) | 每题渲染好的 `system`、`user` | `06688f7d…f4d0e`（更新后） |
| [`compare/inputs/manifest.json`](../../compare/inputs/manifest.json) | 规则、入选与被跳过题目、源文件与产物哈希 | — |

入选题目及 oracle 段落覆盖的参考 claim 数：

| ID | 问题 | 覆盖 |
|---|---|---|
| alce_eli5_611 | How do companies like dollar shave club actually profit? | 1/3 |
| alce_eli5_750 | If defacing currency is illegal, how are penny elongating machines legal? | 2/3 |
| alce_eli5_777 | …faster through a VPN connection? | 2/3 |
| alce_eli5_909 | How do Windows Registry Cleaners decide what to remove? | 1/3 |
| alce_eli5_512 | Why is it that some lights appear to oscillate when viewed from a distance? | 1/3 |
| alce_eli5_18 | The rise and fall of Napoleon and his subsequent impact… | 1/3 |
| alce_eli5_627 | why do mushy blueberries taste sweeter? | 1/3 |
| alce_eli5_363 | 4k vs 1080p comparisons… | 3/3 |

被跳过的 10 道零覆盖题列在 manifest 的 `skipped_zero_coverage`。

**输入约定（供 A3 / A4）：**

- 两个生成模型看到的内容逐字相同：Qwen 用 `system` + `user` 两条消息；Sol 的 `system` 替换 Codex 基础指令，`user` 走 stdin（见 [A3 交接](2026-10-20-a3-generation.md)）。
- `qwen-flash`：`max_tokens=400`、`enable_thinking=false`、`temperature=0`、`seed=546`。`gpt-5.6-sol`：Codex 无法设输出上限，只靠提示中的字数要求，记录实际字数。
- 裁判参考 = 同样 5 段 + `judge_reference.evaluation_only`（ALCE 参考答案与 claims）。生成模型永远看不到后者。

- Git 忽略或跨电脑移交的文件：无。原始 ALCE 文件在 `data/raw/`（被忽略），可用 `scripts/download_data.py alce` 重新下载并核对 manifest 中的源文件哈希。

## 验证

- 连续运行两次 `.venv/bin/python compare/freeze_inputs.py`，产物哈希不变，与 manifest 一致。
- 人工查看渲染后的输入，每题约 590–650 词。
- 未验证：各段落是否真实可靠（ALCE 网页原文，未逐条核实）；512 题的段落覆盖仍偏弱（多为物理学中的 “oscillation”）。这些作为证据局限写进报告，不再换题。

## 交给下一位组员

- 必要输入：`compare/inputs/generation_inputs.json`（当前 SHA-256 以 `compare/inputs/manifest.json` 为准）；模型配置见 [A1 交接](2026-10-20-a1-model-access.md)。
- 下一步第一个可执行动作：复核 A2，然后领取 A3，写一个两模型生成脚本：读 `generation_inputs.json`，Qwen 走百炼兼容接口，Sol 走 `codex exec`；保存原始回答、请求参数、返回模型字段、用量、时间和失败重试。
- 下一项任务 ID 与验收条件：A3；两模型读取同一输入，保存原始回答与调用信息。
- 当前阻碍或待决定事项：无。

## 后续更新（2026-10-20）

A3 试跑发现 Sol 会自发写 `[n]` 段落编号，暴露模型身份。已在共用提示词中禁止引用标记，并删掉不再使用的 `single_prompt` 字段，重新冻结：`topics.json` 不变，`generation_inputs.json` 新 SHA-256 为 `06688f7d292d5f73eaa3ccff8adc9b66ec2f6229081c0fb3fc4d221a618f4d0e`。
