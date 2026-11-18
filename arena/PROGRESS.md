# Arena 接力进度

Last updated: 2026-11-18. Team members take turns; task ownership is not fixed.

**当前接力棒：已释放；A6 论文待组员复核。** 四位组员的 65/65 条人工抽查已提交（16/17/16/16）；63 条证据范围可比且未放弃的样本中，49 条同标签、14 条分歧。ACL 风格 [Final Project Report](../reports/final_acl/Final_Project_Report.pdf) 已加入四人姓名与 instructor；2026-11-09 改写了第 4、5 节（加粗、κ/φ 一致性表、口语化用语）并把逐题结果和分歧例子移到附录，见[论文交接](handoffs/2026-11-09-a6-paper-sections-4-5.zh-CN.md)。[逐题阅读页](../reports/a6-formal-20261026/CLAIMS_BY_TOPIC.html)展示两个模型的完整回答、284 条自动原子陈述、理由与证据，见[最新 A6 交接](handoffs/2026-11-18-a6-readable-claims.zh-CN.md)。

| ID | 任务 | 状态 | 本轮执行者 / 开始时间 | 完成验收条件 | 最新交接 |
|---|---|---|---|---|---|
| A0 | 建立 Arena 接力规则 | 已完成 | Codex / 2026-10-19；Qiqian（Claude Code）2026-10-20 复核通过 | 入口、进度、决策和模板齐全；下一轮检查链接 | [本轮交接](handoffs/2026-10-19-arena-relay.md) |
| A1 | 确定 Qwen3 具体版本与三个模型的调用方式 | 已完成（Qiqian 确认免复核） | Qiqian（Claude Code）/ 2026-10-20 | 记录实际模型 ID、访问方式、可调用性及配置决定 | [本轮交接](handoffs/2026-10-20-a1-model-access.md) |
| A2 | 冻结 8 道题、证据和共用提示词 | 已完成（Qiqian 确认免复核） | Qiqian（Claude Code）/ 2026-10-20 | 题目 ID、材料、生成输入与哈希可复核 | [本轮交接](handoffs/2026-10-20-a2-freeze-inputs.md) |
| A3 | 实现两模型生成 | 已完成（Qiqian 2026-10-20 验收通过） | Qiqian（Claude Code）/ 2026-10-20 | Qwen3 与 GPT-5.6 Sol 读取同一输入，保存原始回答与调用信息 | [本轮交接](handoffs/2026-10-20-a3-generation.md) |
| A4 | 实现 GPT-6.1 Sol 统一评测与汇总 | Completed: independently reviewed | Zhe (Codex) / 2026-10-22; 71 offline tests passed, fingerprints and all 41 existing claims reviewed; agent review does not replace human spot checks | 逐条 S/C/U、证据和按题统计可复核 | [Independent review handoff](handoffs/2026-10-22-a4-independent-review.md) |
| A5 | 小规模试跑并核对流程 | 已完成（Yuqing (Codex) 2026-10-26 验收；额外单题盲审按决定跳过） | Chengwei (Codex) / 2026-10-22, Yuqing (Codex) / 2026-10-25 | 两模型和评测均跑通；检查匿名化、引文、失败记录与 C 数量 | [本轮交接](handoffs/2026-10-26-a5-consolidated.zh-CN.md) |
| A6 | 正式运行、抽查、统计和报告 | 待复核（论文；逐题阅读页已生成） | Zhe / 2026-10-26 离线准备；Yuqing (Codex) / 2026-10-26 正式自动运行；Codex / 2026-11-07 人机对比与界面；Codex / 2026-11-07 论文与署名；Qiqian（Claude Code）/ 2026-11-09 第 4、5 节与附录；Codex / 2026-11-18 逐题展示 | 八题配对结果、抽查记录、S/C/U 表、复现信息与结论齐全；论文由组员复核 | [最新交接](handoffs/2026-11-18-a6-readable-claims.zh-CN.md) |

状态：`未开始` → `进行中` → `待复核` → `已完成`；无法推进时用 `受阻` 并在交接中写明阻碍和可继续的部分。队列可按实际依赖调整，但必须在 [决策记录](DECISIONS.md) 解释影响实验协议的变动。
