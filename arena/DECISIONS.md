# 决策记录

只记录已经确定的事项。每次新增决定写日期、决定内容、依据或提出者，以及受影响的文件；改变旧决定时另起一条，不擦除历史。

| 日期 | 决定 | 依据 / 影响 |
|---|---|---|
| 2026-10-19 | 项目比较两个**生成模型**的 S/C/U 表现，统一评测模型不作为比较对象。 | 小组当前方向；见 [README](../README.md) |
| 2026-10-19 | 弱模型暂定 Qwen3，强模型为 GPT-5.6 Sol，评测模型为 GPT-6.1 Sol。Qwen3 具体版本待定。 | 组员给定的模型选择；正式运行前需锁定版本 |
| 2026-10-19 | 建立四人共用的 Agent Arena，记录进度、决定和任务交接。 | 小组协作规则；见 [arena 说明](README.md) |
| 2026-10-19 | Arena 改为逐轮接力：不固定四人分工，每轮领取一个任务、核验上轮产物并留下交接。 | 组员最新决定；取代先前的四个成员槽位，见 [进度表](PROGRESS.md) |
| 2026-10-19 | 删除根目录旧 `team_prompts/`。 | 组员确认不再固定分工；文件只包含旧方案的四份角色提示与压缩包，当前代码无依赖 |
| 2026-10-20 | 较弱生成模型定为阿里云百炼 `qwen-flash`（OpenAI 兼容接口，关闭思考，temperature 0）；较强生成模型 `gpt-5.6-sol` 经 Codex CLI 调用，reasoning `low`；评测模型 `gpt-6.1-sol` 经 Codex CLI 调用，reasoning `medium`。 | Qiqian 选定；三者 2026-10-20 测试可调用。`qwen-flash` 为服务端别名，限制见 [A1 交接](handoffs/2026-10-20-a1-model-access.md)；影响 README 模型表与后续 A3/A4 实现 |
| 2026-10-20 | 主实验题目改用机械规则选取：按 seed 546 顺序跳过 pilot，取前 8 道 ALCE oracle 重排前 5 段至少覆盖 1 条参考 claim 的题（611、750、777、909、512、18、627、363）；生成材料为该 5 段，裁判参考另加 ALCE 参考答案与 claims。以覆盖规则取代“人工核对段落”。 | Qiqian（Claude Code）A2：原保留 10 题中 5 道的 oracle 段落一条参考 claim 都不覆盖；规则只看 ALCE 自带标注、不看任何模型输出。受影响：`compare/inputs/`、README 实验设计第 1 节；原 `main-reserved10` 保留清单作废 |
| 2026-10-20 | 两模型共用同一提示词（约 100–150 词、不分点）。`qwen-flash` 设 `max_tokens=400`；`gpt-5.6-sol` 经 Codex 无法设输出上限，只靠字数要求，并记录实际字数。 | A2 冻结；见 `compare/prompts/generation.txt` 与 [A2 交接](handoffs/2026-10-20-a2-freeze-inputs.md) |
| 2026-10-20 | `gpt-5.6-sol` 生成时，共用 system 文本作为 Codex `developer_instructions` 传入，题目与段落经 stdin 传入；不使用 A2 产出的 `single_prompt` 拼接文本。 | Qiqian（Claude Code）A3：更接近 Qwen 的 system/user 结构，两模型看到的文本仍逐字相同；见 [A3 交接](handoffs/2026-10-20-a3-generation.md) |
| 2026-10-20 | 修订上一条：共用 system 文本改经 Codex `model_instructions_file` 替换其自带代理指令（不再用 `developer_instructions`），并关闭注入的权限/环境/应用/协作上下文；共用提示词加入“不写引用标记”，删除 `single_prompt`，重新冻结 `generation_inputs.json`（SHA-256 `06688f7d…f4d0e`）。 | Qiqian（Claude Code）A3 收尾：试跑中 Sol 写段落编号会暴露模型身份，Codex 代理指令使两模型提示差异过大；见 [A3 交接](handoffs/2026-10-20-a3-generation.md)。旧试跑已删除 |
