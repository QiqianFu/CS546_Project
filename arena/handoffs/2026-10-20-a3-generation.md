# 交接：两模型生成脚本

- 日期：2026-10-20
- 任务 ID / 本轮执行者：A3 / Qiqian（Claude Code）
- 基于的提交或输入版本：`f2d4ac4`（main）；输入 `compare/inputs/generation_inputs.json` SHA-256 `62f57444…f9655`
- 状态：待复核
- 对应进度项：[A3](../PROGRESS.md)

## 接棒核验

- A2 由 Qiqian 确认免复核，已改为 `已完成`。

## 已完成

- [`compare/generate.py`](../../compare/generate.py)：读取冻结输入，按题交替调用两模型，每题每模型一条回答。
  - **weak**：`qwen-flash`，百炼 OpenAI 兼容接口，`system` + `user` 两条消息；`enable_thinking=false`、`temperature=0`、`seed=546`、`max_tokens=400`。key 读 `DASHSCOPE_API_KEY`（环境变量或本地 `.env`）。
  - **strong**：`gpt-5.6-sol`，`codex exec`，reasoning `low`。`system` 作为 Codex 的 `developer_instructions`，`user` 走 stdin。沿用旧裁判的隔离方式：`--ignore-user-config`、只读沙箱、禁用搜索和全部工具类 feature、空临时目录、子进程只继承 Codex 登录相关环境变量；事件中出现任何工具操作即判失败（复用 `ragstudy.clients.inspect_events`）。
  - 只对调用失败重试，最多 3 次，失败记录在 `failures/`；不因回答质量重跑。已保存的回答再次运行时跳过；输入、脚本或模型配置变化时拒绝写入旧 run。
  - 每条回答保存：回答正文、字数、请求参数、返回模型字段、用量、开始/结束时间、尝试次数、原始响应（Codex 为事件流）。
- 试跑产物：[`compare/outputs/trial-20261020/`](../../compare/outputs/trial-20261020/manifest.json)，只含 `alce_eli5_611` 一题两条回答，**仅用于检查流程，不进入正式结果**。
- Git 忽略或跨电脑移交的文件：无。`compare/outputs/` 不在忽略列表中，回答随仓库提交，不含密钥。

## 试跑结果

| 模型 | 字数 | 结束 | 用量 |
|---|---:|---|---|
| qwen-flash | 138 | stop | 输入 814 / 输出 174 tokens |
| gpt-5.6-sol | 143 | turn.completed | 输入 8245 / 输出 186 tokens，推理 0 |

## 验证

- `.venv/bin/python compare/generate.py --run compare/outputs/trial-20261020 --topics alce_eli5_611`：两模型均成功。
- 同一命令重跑：两条都显示 `skip`，未重复计费。
- `grep -r "sk-" compare/outputs`：无匹配。
- 未验证：全部 8 题的批量运行、限流和失败重试路径（试跑中没有出现失败）。

## 交给 A4 的发现

1. **引用标记会暴露模型身份。** Sol 自发在句末写 `[2]`、`[3][5]` 这样的段落编号，Qwen 不写。A4 匿名化时应在送裁判前去掉 `[数字]` 标记，或在报告中说明裁判可能借此识别模型。
2. **Codex 自带系统指令。** Sol 的输入 8245 tokens，而同一题 Qwen 只有 814，差额基本是 Codex 自身的代理指令。这是已知的不对等，写进局限即可。
3. Codex 不返回服务端模型版本，`returned_model` 记录的是请求的 `gpt-5.6-sol`。

## 交给下一位组员

- 必要输入：本机 `.env` 中的 `DASHSCOPE_API_KEY`、已登录的 Codex CLI。
- 下一步第一个可执行动作：复核 A3，然后领取 A4，实现 `gpt-6.1-sol`（reasoning `medium`）统一评测：读取 `compare/outputs/<run>/answers/`，匿名化并打乱顺序，拆分事实陈述，对照 `compare/inputs/topics.json` 中的 5 段和 `judge_reference.evaluation_only` 判 S/C/U，保存逐条证据，汇总按题与按模型统计。可先用 `trial-20261020` 开发。
- 下一项任务 ID 与验收条件：A4；逐条 S/C/U、证据和按题统计可复核。
- 正式生成命令（留到 A6）：`.venv/bin/python compare/generate.py --run compare/outputs/main-<日期>`。
- 当前阻碍或待决定事项：是否在送裁判前去掉引用标记，由 A4 决定。
