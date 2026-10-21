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
| 2026-10-21 | A4 使用独立 `compare/evaluate.py`，仅评测现有 A3 一题两回答；不生成新回答、不启动八题正式运行。以 seed 546 对稳定排序的待评答案打乱，分配 `R001` 等匿名 ID；作者映射仅用于本地汇总，不进入裁判输入。 | 用户授权范围；A3 产物保持不变，新的评测结果单独存放在 `compare/evaluations/`。后续新增/缺失答案会改变冻结映射，必须用新输出目录 |
| 2026-10-21 | 统一裁判固定 `gpt-6.1-sol / medium`，先无参考拆分事实，再给同题五段材料及 ALCE 专用参考判 S/C/U。S/C 必须含可逐字定位的文档 ID 与引文，U 不等于错误；引文校验只证明原文存在，语义支持程度仍需人工抽查。 | A4 落实 README 的证据范围与匿名化要求；保存两阶段输入、schema、原始事件、输出、重试与独立缓存，禁用工具和搜索。每阶段最多三次尝试，续跑不重置额度 |
| 2026-10-21 | A4 同时导出逐陈述、逐回答、逐模型及同题配对统计。比例区分按陈述汇总和逐回答平均；零陈述为已评测、数量为 0、比例为 null；评测失败/回答缺失保留分母、数量和比例为 null，不计为零错误。 | `claims.json/csv`、`responses.csv`、`model_summary.csv`、`paired_topics.csv`、`report.json` 与 `REPORT.md`；C 门槛沿用 README，不把 C 并入 U |
| 2026-10-21 | 复核跨平台 A2/A3 文件哈希时，按 UTF-8 文本统一 CRLF/CR 为 LF 后计算 SHA-256，同时保留原始文件不变；答案记录和运行 manifest 用规范 JSON 摘要冻结。 | 本机 Windows Git 检出为 CRLF，统一 LF 后的 topics、generation_inputs 与生成脚本哈希均与 A2/A3 交接一致；避免把换行转换误判为实验输入变化 |
| 2026-10-21 | A4 复核修复：manifest 的复用目录、result 的来源文件均序列化为仓库相对路径，分隔符固定 `/`。attempt 中临时目录及三个临时文件映射为同阶段 `runtime/` 虚拟路径；实际子进程仍使用临时绝对路径，只有持久化日志被规范化。拒绝将仓库外路径写为来源；日志路径不作为可直接执行的命令。 | 只读审计发现绝对本地路径影响移交；影响 `compare/evaluate.py` 与 v1/v2 的 9 份元数据文件。没有修改 A3、模型输出、标签、理由、引文或汇总；A4 仍待复核 |
| 2026-10-21 | A4 协议摘要改为规范相对标识（拒绝绝对路径、父级逃逸和规范化后重复 ID）与 UTF-8/LF 内容摘要的 canonical JSON 哈希，不再使用平台相关路径字符串。原位迁移 v2 当前协议摘要；v1 的旧协议摘要保留为历史，不以当前代码续写 v1。 | 仅本次获授权的元数据迁移例外；旧摘要保留于历史交接。阶段请求/提示/schema/配置未变，全部阶段 fingerprint 原样保留；离线重放验证没有模型调用 |
