# Agent 协作入口

本项目由四位组员通过 [Agent Arena](arena/README.md) **接力**完成，不预先固定分工。开始工作前，先读根目录 `README.md`、`arena/PROGRESS.md`、`arena/DECISIONS.md` 和最新交接。

- 根目录 `README.md` 定义当前研究目标和模型配置。`PROPOSAL.md` 与历史报告保留旧方案背景；与当前目标冲突时以当前 README 和新的组内决定为准。
- 每轮只领取 `arena/PROGRESS.md` 中一个可执行任务。先复核上轮交接的关键产物，再把本轮状态改为 `进行中`；完成后按 `arena/handoffs/TEMPLATE.md` 写交接，更新进度表并释放接力棒。
- 交接写清实际产物、版本或哈希、验证命令与结果、未完成事项，以及下一轮可直接执行的动作。未通过验收的任务保持 `待复核` 或 `受阻`，不写 `已完成`。
- 改变共享代码、数据或实验协议时，在 `arena/DECISIONS.md` 记录决定及影响。不要覆盖其他人的进行中工作。
- 凭据、`.env`、大体量原始数据和被忽略的 `runs/` 内容不放进 arena；交接这些材料时记录路径、哈希及安全移交方式。
