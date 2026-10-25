# Arena 接力进度

Last updated: 2026-10-25. Team members take turns; task ownership is not fixed.

**Current baton: released; A5 awaits independent review and team acceptance.** A locally configured Qwen credential and both Codex routes worked. The preselected `alce_eli5_750` one-topic paired trial completed: two answers, four judge stages, no failures, and 35 automatic claims (S=30, C=0, U=5). Structural checks and 76 tests passed; eight blind review rows are prepared but no human review is complete. The work is committed on local branch `codex/a5-live-trial-20261025`; GitHub publication was rejected by automatic approval review and has not occurred. See the [live A5 handoff](handoffs/2026-10-25-a5-live-trial.md). A6 remains unstarted.

| ID | 任务 | 状态 | 本轮执行者 / 开始时间 | 完成验收条件 | 最新交接 |
|---|---|---|---|---|---|
| A0 | 建立 Arena 接力规则 | 已完成 | Codex / 2026-10-19；Qiqian（Claude Code）2026-10-20 复核通过 | 入口、进度、决策和模板齐全；下一轮检查链接 | [本轮交接](handoffs/2026-10-19-arena-relay.md) |
| A1 | 确定 Qwen3 具体版本与三个模型的调用方式 | 已完成（Qiqian 确认免复核） | Qiqian（Claude Code）/ 2026-10-20 | 记录实际模型 ID、访问方式、可调用性及配置决定 | [本轮交接](handoffs/2026-10-20-a1-model-access.md) |
| A2 | 冻结 8 道题、证据和共用提示词 | 已完成（Qiqian 确认免复核） | Qiqian（Claude Code）/ 2026-10-20 | 题目 ID、材料、生成输入与哈希可复核 | [本轮交接](handoffs/2026-10-20-a2-freeze-inputs.md) |
| A3 | 实现两模型生成 | 已完成（Qiqian 2026-10-20 验收通过） | Qiqian（Claude Code）/ 2026-10-20 | Qwen3 与 GPT-5.6 Sol 读取同一输入，保存原始回答与调用信息 | [本轮交接](handoffs/2026-10-20-a3-generation.md) |
| A4 | 实现 GPT-6.1 Sol 统一评测与汇总 | Completed: independently reviewed | Codex / 2026-10-22; 71 offline tests passed, fingerprints and all 41 existing claims reviewed; agent review does not replace human spot checks | 逐条 S/C/U、证据和按题统计可复核 | [Independent review handoff](handoffs/2026-10-22-a4-independent-review.md) |
| A5 | 小规模试跑并核对流程 | 待复核：真实试跑与自动流程检查完成，人工盲审未完成 | Codex / 2026-10-25; one paired topic, four judge stages, 35 claims, C=0; eight blank blind-review rows; 76 tests passed | 两模型和评测均跑通；检查匿名化、引文、失败记录与 C 数量 | [Live trial handoff](handoffs/2026-10-25-a5-live-trial.md), [runtime continuation](handoffs/2026-10-25-a5-runtime-continuation.md) |
| A6 | 正式运行、抽查、统计和报告 | 未开始 | — | 八题配对结果、抽查记录、S/C/U 表、复现信息与结论齐全 | — |

状态：`未开始` → `进行中` → `待复核` → `已完成`；无法推进时用 `受阻` 并在交接中写明阻碍和可继续的部分。队列可按实际依赖调整，但必须在 [决策记录](DECISIONS.md) 解释影响实验协议的变动。
