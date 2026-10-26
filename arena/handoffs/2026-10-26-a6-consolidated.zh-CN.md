# 交接：A6 离线准备与八题正式自动运行（人工抽查待完成）

- 日期：2026-10-26（America/Chicago）。
- 任务 ID / 执行者：A6 离线准备 / Zhe（2026-10-26 13:53 CDT）；正式自动运行 / Yuqing (Codex)（2026-10-26）。
- 基于提交：两轮均从 `8f4aa30` 开始；合并后的历史保留离线准备提交 `d7230a4`，其上为正式运行提交 `d06f697`。冻结生成输入 LF 规范 SHA-256 `06688f7d292d5f73eaa3ccff8adc9b66ec2f6229081c0fb3fc4d221a618f4d0e`。
- **状态：待复核。** 正式生成、自动评测、结构核验、统计与阶段报告完成；人工抽查 0/65，按用户安排暂缓，A6 未通过最终验收。
- 对应进度项：[A6](../PROGRESS.md)。

## 接棒核验

读取了根目录 README、Arena 进度与决定及 [A5 合并交接](2026-10-26-a5-consolidated.zh-CN.md)。核对 A5 生成 manifest SHA-256 `4ff462789e929e79ae88983c8cd94c14c63a0a33bcaf0cfd88efbc74aa190a5b`、评测 manifest `8271e2c8c1dfa0bf893d850b30ebbdd03e04c0179e6e5a502cb20a1be39c5977`、`report.json` `6ff5a8f62b0f83c813565160e4859832b09ceec4d269203f94f051937d423d1c` 和 `live-checks.json` `6eec27c5fd78d79f325d9f88a57848ac91c35f73007cd9db3dab302f8c5077b4`，均与交接一致。八题 ID 与冻结生成输入一致。接棒时工作区干净。

## Zhe 的离线准备（历史阶段）

Zhe 接棒时先复核 A4、A5 及冻结八题；A5 的两条回答、四个成功裁判阶段、35 条自动陈述（S=30、C=0、U=5）与 33 处精确证据引文一致。用户当时限定该轮**只做离线准备，正式调用另行授权**，因此该轮没有模型调用、正式回答或人工判断。用户随后在本任务要求开始 A6，正式运行才继续进行。

- [`scripts/a6_prepare.py`](../../scripts/a6_prepare.py) 提供纯离线预检和读取完整正式缓存的人审准备入口；[`tests/test_a6_prepare.py`](../../tests/test_a6_prepare.py) 新增 7 项测试，涵盖来源核验、匿名抽样、零陈述回答与已编辑材料保护。离线阶段完整测试 83/83 通过，未调用模型。
- [预检计划](../reviews/a6-20261026/preflight.json)与[当时的说明](../reviews/a6-20261026/README.md)记录冻结题目、模型参数、预计 16 条回答与最多 32 个初始裁判阶段，以及**当时尚待授权**的命令。预检文件 LF SHA-256 `9ff05e1d923b930c9e30fc04f4e3018e64709ab50aadae46d7e10bb12c888a89`；当时协议 SHA-256 `a15bda736a8da959f421533d505fe95936d2871f80f0db87c24002ea5373de21`。这两份文件是运行前快照，不是本轮正式结果或当前调用指令。
- 抽查规则在离线阶段已确定：seed 546，对每条匿名回答抽取向上取整的 20% 陈述，不看自动标签；保留完整回答供检查漏拆，模型身份和自动标签放入协调者文件。正式阶段沿用此规则。离线准备还指出历史 Sol 原始生成日志含本机临时路径；这些路径不应作为可重放命令。

Zhe 原交接的完整文本可在 Git 提交 `d7230a4` 中追溯；其仍有用的产物与版本信息已并入本文件。原计划的 `a6-main-*` 目录没有用于正式实验，实际目录见下文。

## 已完成

1. 首次正式调用前修正 `compare/generate.py`：生成失败的三次上限跨中断累计；修正 `compare/evaluate.py` 报告对所有输出误写“试跑”的措辞。没有改变 A2 题目、提示词、模型、参数或 A5 原始结果。决定与影响已写入 [DECISIONS.md](../DECISIONS.md)。模拟三次已保存失败的重启检查确认模型不会被再次调用。
2. 首次命令运行在代理默认网络隔离沙箱中；生成脚本先尝试 Qwen 第一题，本机 DNS 解析连续三次失败，尚未调用 Sol，也未取得任何回答。首次目录 [`a6-formal-20261026-v1`](../../compare/outputs/a6-formal-20261026-v1/manifest.json) 仅保留这份执行环境记录。核验可访问外部网络的执行环境后，正式生成改用全新 [`a6-formal-20261026-v2`](../../compare/outputs/a6-formal-20261026-v2/manifest.json)。v1 不进入统计；v2 16 条回答均首次成功、无引用标记，所有请求与冻结输入一致。v2 manifest SHA-256 `6c1cbf2d71a01e9e9dff5eeeecf8c6f669c9544e4ee556d361e08e5a43b641a9`；生成脚本 LF 摘要 `e5941a8498ef2c183f3c7e2acd9c6d1d1913d625469abdbaf0017c01b8690859`。
3. 统一裁判完成 16 条匿名回答的拆分与判断：32 个成功阶段、33 次尝试。`R003/judge` 首次 300 秒超时，第二次成功；失败尝试保留在阶段日志。正式[评测 manifest](../../compare/evaluations/a6-formal-20261026-v1/manifest.json) SHA-256 `6f43ed92293d14b21a894213e592a3842e17c895defee38bc668ccaa7db94979`，协议摘要 `bb2aa7661ff883af40fb28f4aff453fd535fa0b0ca4fc392bc2512b98314a425`，[`report.json`](../../compare/evaluations/a6-formal-20261026-v1/report.json) SHA-256 `778822cfc31e0384f74e8c03a0560bb35cb562ac5f5134b660dba2d8ce7bc9e9`。
4. 自动结果：Qwen 143 条陈述（S=52、C=0、U=91），Sol 141 条（S=36、C=1、U=104）。Qwen 在 6/8 题 S 比例较高，Sol 在 2/8 题较高；C 总数 1，未到预定量化比较门槛。具体同题表、案例、解释边界与复现信息见[阶段报告](../../reports/a6-formal-20261026/REPORT.md)，SHA-256 `918ad7406b1301ad1a17c52ffad4bb351579c4cfab9333fad16fb6a319b0fed9`。所有主表数字均注明来自自动裁判。
5. 新增 [`scripts/a6_prepare_review.py`](../../scripts/a6_prepare_review.py) 和 [`scripts/a6_validate.py`](../../scripts/a6_validate.py)。[正式盲审包](../reviews/a6-formal-20261026-v1/README.md)按 seed 546、每条匿名回答 `ceil(20%)` 准备 65 行：Qwen 33/143，Sol 32/141；[空白表](../reviews/a6-formal-20261026-v1/human_review.csv) SHA-256 `b4df7877fc037d8398df37e8f017ceadd640402ce5041ce34fce54e5beed764c`。审查表与上下文不含模型身份和自动标签，协调者答案键分开保存；脚本拒绝覆盖已更改的表格。**没有填写人工标签、没有计算一致率。**

正式运行提交在 `d7230a4` 之上，保留 `arena/reviews/a6-20261026/` 的原始预检包和 `scripts/a6_prepare.py`；正式盲审包放在独立目录 `arena/reviews/a6-formal-20261026-v1/`。当前生成和评测代码已变化，因此对旧预检目录重跑默认命令会按其保护规则拒绝覆盖；这不改变已保存的正式结果。

## 验证

在项目根目录的 `.venv` Python 3.12.0 上：

```powershell
$env:TEMP = (Resolve-Path work/a6-temp).Path
$env:TMP = $env:TEMP
.venv/Scripts/python.exe -B -m unittest discover -s tests -q
.venv/Scripts/python.exe -B scripts/a6_prepare_review.py
.venv/Scripts/python.exe -B scripts/a6_validate.py
git diff --check
```

原始基线 76 项单元测试通过；整合 `d7230a4` 后 **83 项通过**。首次未设置 `TEMP/TMP` 时有 31 项因系统沙箱临时目录拒绝写入而失败；按 A5 已记录的可写临时目录设置后全部通过。A6 结构检查[结果](../reviews/a6-formal-20261026-v1/checks.json) SHA-256 `f4f474242b0b1d6d7ad71252ebfa2c58e561c71200e2c4b59b61b573c2f64a8e`：16 条回答、284 条陈述、32 个成功阶段、1 次失败尝试、106 处逐字证据引文、65 行盲审表、0 行人工审查。另用 Zhe 的 `scripts/a6_prepare.py` 中 `audit_saved` 独立读取正式目录，核对 16 条回答、284 条陈述（S=88、C=1、U=195）、1 次失败阶段尝试、新模型调用 0。`git diff --check` 通过。扫描 131 个新增非秘密产物，未发现本地 Qwen API key 值。

本轮尚未做人工语义复核；引文字符串、匿名化、计数和阶段完整性检查不能证明 S/C/U 标签正确。`qwen-flash` 为服务端别名，两个 Codex 模型也没有服务端快照 ID；结果只适用于这次已保存的调用与证据。

## 交给下一位组员

- **下一步第一件事（2026-10-26 更新）：**四人各自运行 `review/start_review.command`（macOS）或 `review\start_review.bat`（Windows），在[人工抽查界面](../../review/README.md)里完成分到的陈述，再用界面给出的提交指令推送 `review/submissions/<名字>.json`。分配：Yuqing 611/777、Qiqian 18/512、Chengwei 363/627、Zhe 750/909。人工判断只用段落 1–5（模型看到的原文），不用裁判专用的 `alce_reference`；可选「放弃」。填写完成前不要打开 `coordinator_key.json`。
- 当前待办：人工 S/C/U 与拆分审查 2/65（Yuqing 的 R001/C1、C2 已从旧 CSV 迁移到 `review/submissions/Yuqing.json`）；四份结果齐后需要写一个人机对比脚本（读 `review/submissions/*.json` 与 `coordinator_key.json`，算一致率与混淆表，「放弃」不计入分母；裁判仅凭 `alce_reference` 判出的 S/C 单独列出并分开统计，因为人工按规则看不到这份参考）。分歧记录和可靠性结论尚无；因此 A6 保持待复核，不标已完成。自动主表保持原始标签，不悄悄替换。
- 所需输入与哈希：见上文 v2 生成 manifest、评测 manifest、`report.json`、空白审查表；正式非秘密产物已纳入本轮 `main` 提交，组员从同步后的 `main` 获取。被忽略的 `work/a6-temp/` 只存测试与临时文件，无须跨电脑移交；`.env` 与 API key 未放入 Arena，也不移交。继续运行模型需由执行者自行配置授权访问。
- 下一项仍为 A6 的人工抽查与最终验收，条件是八题配对结果、抽查记录、S/C/U 表、复现信息与结论全部齐全。
