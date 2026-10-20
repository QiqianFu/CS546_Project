# 交接：两模型生成脚本

- 日期：2026-10-20
- 任务 ID / 本轮执行者：A3 / Qiqian（Claude Code）
- 基于的提交或输入版本：`f2d4ac4`（main）；输入 `compare/inputs/generation_inputs.json` SHA-256 `06688f7d…f4d0e`
- 状态：待复核
- 对应进度项：[A3](../PROGRESS.md)

## 接棒核验

- A2 由 Qiqian 确认免复核，已改为 `已完成`。

## 已完成

- [`compare/generate.py`](../../compare/generate.py)：读取冻结输入，按题交替调用两模型，每题每模型一条回答。
  - **weak**：`qwen-flash`，百炼 OpenAI 兼容接口，`system` + `user` 两条消息；`enable_thinking=false`、`temperature=0`、`seed=546`、`max_tokens=400`。key 读 `DASHSCOPE_API_KEY`（环境变量或本地 `.env`）。
  - **strong**：`gpt-5.6-sol`，`codex exec`，reasoning `low`。`system` 写入临时文件，经 `model_instructions_file` **替换 Codex 自带的代理指令**；`user` 走 stdin。同时关闭权限、环境、应用和协作模式等注入上下文。沿用旧裁判的隔离方式：`--ignore-user-config`、`--strict-config`、只读沙箱、禁用搜索和全部工具类 feature、空临时目录、子进程只继承 Codex 登录相关环境变量；事件中出现任何工具操作即判失败（复用 `ragstudy.clients.inspect_events`）。
  - 只对调用失败重试，最多 3 次，失败记录在 `failures/`；遇到 429 限流按 60 秒递增等待。不因回答质量重跑。已保存的回答再次运行时跳过；输入、脚本或模型配置变化时拒绝写入旧 run。
  - 每条回答保存：回答正文、字数、`[数字]` 引用标记个数、请求参数、返回模型字段、用量、开始/结束时间、尝试次数、原始响应（Codex 为事件流），Sol 另存版本记录（见下）。
- 试跑产物：[`compare/outputs/trial-20261020-v2/`](../../compare/outputs/trial-20261020-v2/manifest.json)，只含 `alce_eli5_611` 一题两条回答，**仅用于检查流程，不进入正式结果**。旧提示词下的第一次试跑已删除。
- Git 忽略或跨电脑移交的文件：无。`compare/outputs/` 随仓库提交，不含密钥。

## 试跑中发现并已解决的问题

| 问题 | 处理 | 结果 |
|---|---|---|
| Sol 自发写 `[2]`、`[3][5]` 段落编号，Qwen 不写，裁判可借此认出模型 | 共用提示词加入“不写引用标记、段落编号或提及 the passages”，重新冻结输入（A2 交接已注明） | 重新试跑：两模型引用标记均为 0 |
| Codex 自带约 7.5k token 代理指令，Sol 实际看到的提示与 Qwen 差别很大 | 用 `model_instructions_file` 以共用 system 文本替换基础指令，并关闭注入上下文 | 同一题 Sol 输入从 8245 降到 4484 tokens；代理指令已不在提示中 |
| Codex 不返回服务端模型版本 | 每次生成时记录 Codex CLI 版本、本机模型目录 etag 与抓取时间、该模型条目的显示名和 `comp_hash` | 已写入每条 Sol 回答的 `provenance` 字段 |
| 连续调用触发 Codex 429 限流 | 429 时按 60 秒递增等待后重试 | 试跑中前两次 429、第三次成功，失败记录保留在 `failures/` |

**无法通过配置消除的部分**（已实测，写进最终报告局限即可，后续不需要再处理）：替换指令后，Sol 每次调用仍有约 3.7k tokens 的固定开销。额外关闭 14 个 Codex 工具类开关后数值不变，说明这是 Codex 必带的工具定义；模型没有调用任何工具（事件检查通过）。彻底消除需要直接用 OpenAI API 调用，本组没有 API key，不做。

## 试跑结果（trial-20261020-v2）

| 模型 | 字数 | 引用标记 | 结束 | 输入 / 输出 tokens |
|---|---:|---:|---|---|
| qwen-flash | 109 | 0 | stop | 838 / — |
| gpt-5.6-sol | 132 | 0 | turn.completed | 4484 / — |

## 验证

- `.venv/bin/python compare/generate.py --run compare/outputs/trial-20261020-v2 --topics alce_eli5_611`：两模型均成功。
- 重跑同一命令：已保存的回答显示 `skip`，未重复计费（第一次试跑验证过，逻辑未改）。
- `grep -rl "sk-" compare/outputs`：无匹配。
- 未验证：全部 8 题的批量运行（留到 A6）。

## 交给下一位组员

- 必要输入：本机 `.env` 中的 `DASHSCOPE_API_KEY`、已登录的 Codex CLI。
- 下一步第一个可执行动作：复核 A3，然后领取 A4，实现 `gpt-6.1-sol`（reasoning `medium`）统一评测：读取 `compare/outputs/<run>/answers/`，匿名化并打乱顺序，拆分事实陈述，对照 `compare/inputs/topics.json` 中的 5 段和 `judge_reference.evaluation_only` 判 S/C/U，保存逐条证据，汇总按题与按模型统计。可先用 `trial-20261020-v2` 开发；Codex 调用方式可直接复用 `compare/generate.py` 的 `codex_command`。
- 下一项任务 ID 与验收条件：A4；逐条 S/C/U、证据和按题统计可复核。
- 正式生成命令（留到 A6）：`.venv/bin/python compare/generate.py --run compare/outputs/main-<日期>`。连续调用可能触发 429，脚本会自动等待重试。
- 当前阻碍或待决定事项：无。
