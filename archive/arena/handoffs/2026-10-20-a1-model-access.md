# 交接：确定三个模型的版本与调用方式

- 日期：2026-10-20
- 任务 ID / 本轮执行者：A1 / Qiqian（Claude Code）
- 基于的提交或输入版本：`689ca89`（main）
- 状态：待复核
- 对应进度项：[A1](../PROGRESS.md)

## 接棒核验

- 复核 [A0 交接](2026-10-19-arena-relay.md)：`AGENTS.md`、`arena/` 入口、进度表、决策记录和模板齐全，内部链接可用；A0 已改为 `已完成`。
- 发现 README 中 `runs/pilot-alce3-20261012/PILOT_RESULTS.zh-CN.md` 链接指向 Git 忽略目录，在 GitHub 上不可打开；已改为指向 [三题试跑交接](../../HANDOFF_2026-10-12.zh-CN.md)（提交 `689ca89`）。

## 已完成：模型与调用配置

| 角色 | 模型 ID（请求 / 返回） | 访问方式 | 生成设置 | 可调用性 |
|---|---|---|---|---|
| 较弱生成模型 | `qwen-flash` / `qwen-flash` | 阿里云百炼 OpenAI 兼容接口 `https://maas.qianwenaiapi.com/compatible-mode/v1/chat/completions`，key 读环境变量 `DASHSCOPE_API_KEY` | `enable_thinking=false`、`temperature=0`、`seed=546`；输出上限由 A2/A3 冻结 | 2026-10-20 测试通过，`finish_reason=stop`，无 reasoning 内容 |
| 较强生成模型 | `gpt-5.6-sol` | Codex CLI 0.160.0 非交互 `codex exec`，使用 Qiqian 的 Codex 登录 | `model_reasoning_effort="low"`，禁用搜索，只读沙箱，`--ignore-user-config --ephemeral` | 2026-10-20 测试通过 |
| 统一评测模型 | `gpt-6.1-sol` | 同上 | `model_reasoning_effort="medium"`（沿用旧裁判强度） | 2026-10-20 测试通过 |

测试命令（不含密钥）：

```bash
curl -sS https://maas.qianwenaiapi.com/compatible-mode/v1/chat/completions \
  -H "Authorization: Bearer $DASHSCOPE_API_KEY" -H 'Content-Type: application/json' \
  -d '{"model":"qwen-flash","messages":[{"role":"user","content":"In one sentence: why is the sky blue?"}],"enable_thinking":false,"temperature":0,"seed":546,"max_tokens":80}'

echo 'Reply with exactly: OK' | codex exec --ignore-user-config --ephemeral --skip-git-repo-check \
  --sandbox read-only --model gpt-6.1-sol -c model_reasoning_effort="low" -c web_search="disabled" -
```

- Git 忽略或跨电脑移交的文件：`DASHSCOPE_API_KEY` 只写入 Qiqian 本机 `.env`（已忽略、权限 0600），不进入 Git 或 arena。其他组员如需调用，各自申请 key，不传递该文件。

## 已知限制（写进最终报告）

1. `qwen-flash` 是服务端别名，返回字段也只有 `qwen-flash`，不能证明调用期间底层版本不变。该接口同时提供带日期的快照（如 `qwen3.7-flash-2026-07-15`）；本轮按组内选择使用 `qwen-flash`，正式运行时保存每次返回的模型字段与时间。
2. Sol 模型经 Codex CLI 调用，Codex 会附加自身的代理系统指令，且不能设 temperature；最低推理档为 `low`。两边生成条件不完全对等：Qwen 关闭思考，Sol 保留低档推理。
3. Codex 调用依赖 Qiqian 的登录与额度，正式生成和评测都应在 Qiqian 的电脑上运行，或由其他组员用自己的 Codex 登录、相同 CLI 参数复现。
4. 评测模型 `gpt-6.1-sol` 与强生成模型同属 GPT 系列，可能偏好同家输出；以人工抽查说明可靠程度。

## 验证

- 执行：上述三次在线最小调用；`git diff --check`。
- 结果：三个模型均返回预期内容，退出码 0。
- 未验证：批量调用的速率限制和费用；Codex 附加系统指令对长回答的影响。

## 交给下一位组员

- 必要输入：本交接中的模型表；[决策记录](../DECISIONS.md) 2026-10-20 条目。
- 下一步第一个可执行动作：复核 A1（读本文件，确认配置写入 README 与决策记录），然后领取 A2，从 `data/candidates.main-reserved10.json` 对应的保留题中冻结 8 道题、证据和共用提示词。若该文件缺失，按 [三题试跑交接](../../HANDOFF_2026-10-12.zh-CN.md) 的流程重建。
- 下一项任务 ID 与验收条件：A2；题目 ID、材料、生成输入与哈希可复核。
- 当前阻碍或待决定事项：输出上限（目标字数与 `max_tokens`）在 A2 冻结提示词时一并确定。
