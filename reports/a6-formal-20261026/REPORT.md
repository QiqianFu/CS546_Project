# A6 八题正式运行：自动评测阶段报告

日期：2026-10-26。**状态：自动生成、评测与结构核验完成；人工抽查尚未进行。** 以下所有 S/C/U 数字均由 `gpt-6.1-sol / medium` 自动评测，不能当作人工确认或现实世界错误率。

## 方法与范围

按 A2 冻结的八道 ALCE–ELI5 题与每题五段共同材料，`qwen-flash`（关闭思考、temperature 0、seed 546、`max_tokens=400`）和 `gpt-5.6-sol / low` 各独立生成一次，得到 16 条回答。两模型收到相同的题目、材料和共用指令。强模型的 Codex CLI 没有可比的输出上限，因此共用提示词要求约 100–150 词，实际长度另行报告。统一裁判在固定 seed 546 的匿名顺序中先拆分陈述，再用同题五段材料和裁判专用 ALCE 参考判 S/C/U；U 只表示提供的材料不足以验证。

正式生成目录为 [`compare/outputs/a6-formal-20261026-v2`](../../compare/outputs/a6-formal-20261026-v2/manifest.json)，评测目录为 [`compare/evaluations/a6-formal-20261026-v1`](../../compare/evaluations/a6-formal-20261026-v1/manifest.json)。先前的生成目录 `a6-formal-20261026-v1` 在代理默认网络隔离沙箱中因本机 DNS 解析失败而未获得回答（脚本先试 Qwen，Sol 尚未调用）；该目录仅留作执行环境记录，不进入统计。v2 在可访问外部网络的执行环境下按同一冻结协议运行，没有依据回答或标签挑选结果。生成输入 LF 规范 SHA-256 为 `06688f7d292d5f73eaa3ccff8adc9b66ec2f6229081c0fb3fc4d221a618f4d0e`；生成脚本摘要为 `e5941a8498ef2c183f3c7e2acd9c6d1d1913d625469abdbaf0017c01b8690859`；评测协议摘要为 `bb2aa7661ff883af40fb28f4aff453fd535fa0b0ca4fc392bc2512b98314a425`。返回模型字段分别是 `qwen-flash` 和 `gpt-5.6-sol`；Codex CLI 为 `0.164.0-alpha.11.1`。这些标识不提供服务端模型快照，Qwen 尤其是服务端别名。

## 自动评测结果

两模型各 8/8 条回答完成评分，零生成失败、零评测缺失、零空陈述回答。答案总计 284 条陈述。评测有 32 个成功阶段、33 次调用尝试；`R003` 的判定阶段首次达到 300 秒超时，第二次成功，失败尝试保留。结构核验找到 106 处可在给定材料中逐字定位的 S/C 引文；这只验证引文存在，不验证语义判断。

| 指标 | Qwen `qwen-flash` | Sol `gpt-5.6-sol` |
|---|---:|---:|
| 已评分回答 / 预期 | 8/8 | 8/8 |
| 陈述总数 | 143 | 141 |
| 平均每条回答陈述数 | 17.875 | 17.625 |
| 平均回答词数 | 127.375 | 131.625 |
| S 数量 / 比例 | 52 / 36.36% | 36 / 25.53% |
| 每条回答平均 S | 6.5 | 4.5 |
| U 数量 / 比例 | 91 / 63.64% | 104 / 73.76% |
| C 实际数量 | 0 | 1 |

比例按各模型的陈述总数汇总。Qwen 的 S 数量多 16 条，S 比例高 10.83 个百分点；Sol 的 U 数量多 13 条，U 比例高 10.12 个百分点。每个模型的总陈述数相近，但单题拆分数不完全相同，因此同时列数量和比例。全体只有 1 条 C，占 284 条的 0.35%；不满足预定的“至少 10 条且至少 5%”门槛，主分析只比较 S 与 U，C 不并入 U，也不解释两模型 C 的比例差。

### 同题配对

| 题目 ID | Qwen S/C/U（N） | Sol S/C/U（N） | S 比例：Qwen / Sol |
|---|---:|---:|---:|
| `alce_eli5_611` | 8/0/18（26） | 2/0/16（18） | 30.77% / 11.11% |
| `alce_eli5_750` | 13/0/4（17） | 8/0/8（16） | 76.47% / 50.00% |
| `alce_eli5_777` | 6/0/7（13） | 4/0/7（11） | 46.15% / 36.36% |
| `alce_eli5_909` | 8/0/8（16） | 10/0/8（18） | 50.00% / 55.56% |
| `alce_eli5_512` | 2/0/10（12） | 0/0/14（14） | 16.67% / 0.00% |
| `alce_eli5_18` | 6/0/20（26） | 8/0/17（25） | 23.08% / 32.00% |
| `alce_eli5_627` | 4/0/14（18） | 2/0/19（21） | 22.22% / 9.52% |
| `alce_eli5_363` | 5/0/10（15） | 2/1/15（18） | 33.33% / 11.11% |

Qwen 在 6/8 道配对题上的 S 比例较高；Sol 在 `18` 和 `909` 上较高。八题的“Sol 减 Qwen”逐题 S 比例差平均为 −11.63 个百分点，这是本八题的描述统计，不作总体显著性或因果推断。完整的逐题差值见 [`paired_topics.csv`](../../compare/evaluations/a6-formal-20261026-v1/paired_topics.csv)，逐条判断与证据见 [`claims.json`](../../compare/evaluations/a6-formal-20261026-v1/claims.json)。

### 可复核案例

- `alce_eli5_750`：自动裁判给 Qwen 的 `R003/C1` 判 S，称纪念币压制不以将改造硬币作为法定货币使用为目的；材料 `5` 的原文明确以这种意图界定禁止行为。Sol 的 `R008/C9` 判 U，称顾客知道压币机器会对硬币做什么；所给材料没有说明顾客的认知。该题 Qwen 的 S 为 13/17，Sol 为 8/16。
- `alce_eli5_909`：Sol 的 `R004/C1` 判 S，称清理器扫描注册表；材料 `2` 有 “They scan the registry database”。本题 Sol 的 S 为 10/18，高于 Qwen 的 8/16，说明总体方向并非每题一致。
- `alce_eli5_363`：唯一的 C 是 Sol 的 `R009/C2`，称必须使用 4K 显示器才能一次逐像素显示整张 4K 图像；材料 `2` 明确描述在 8K 屏幕上逐像素显示 4K 图像。这是自动裁判的判定，尚待人审。
- `alce_eli5_512`：Qwen 的两条 S（`R011/C2`、`R011/C4`）是“摆动灯往返移动”和“旋转灯绕轴旋转”的定义，有材料 `3` 支持，但与题目所问“远处灯光看起来摆动的原因”并不完全等同。Sol 的物理机制陈述多被判 U，因为材料未覆盖具体气层、湍流或地平线条件。这个例子提示 **S 比例不等于回答切题程度**，而对重叠陈述的拆分也可能影响计数；人工抽查应检查这两点。

## 人工抽查与结论边界

正式[盲审包](../../arena/reviews/a6-formal-20261026-v1/README.md)按 seed 546 对每条匿名回答抽取 `ceil(20%)` 的陈述，不看自动标签。已准备 65 行：Qwen 33/143（23.08%），Sol 32/141（22.70%）。供审查者填写的 [`human_review.csv`](../../arena/reviews/a6-formal-20261026-v1/human_review.csv) 与[完整回答和证据](../../arena/reviews/a6-formal-20261026-v1/human_review_context.json)不含模型身份和自动标签；协调者文件单独保存映射。**目前人工填写 0/65。** A6 因此未满足最终验收条件。

就当前自动标签而言，在相同八题和冻结材料下，Qwen 产生更多被材料支持的陈述、更高的 S 比例；Sol 留下更多材料无法验证的陈述。这个结论只针对本批材料和统一裁判输出。ALCE 参考并非完整真值，U 不能当作事实错误；引用逐字存在不等于标签语义正确；自动拆分可能重复计数，S 可能对应偏题但可证实的内容。统一裁判与 Sol 同属 GPT 系列，服务端模型快照不可得。待人工抽查记录拆分与标签分歧后，应在本报告补充可靠性结果，再决定是否保持或修订解释；原始自动标签与主表不改写。

## 复现与产物

在仓库根目录、服务访问可用且本地凭据已配置时运行；模型调用会消耗额度。`TEMP/TMP` 需指向可写的本地临时目录。以下路径用于说明本次运行，已存在的生成回答会跳过，已成功的评测阶段会复用；不要删除或覆盖原始输出。

```powershell
$env:TEMP = (Resolve-Path work/a6-temp).Path
$env:TMP = $env:TEMP
.venv/Scripts/python.exe -B compare/generate.py --run compare/outputs/a6-formal-20261026-v2
.venv/Scripts/python.exe -B compare/evaluate.py --run compare/outputs/a6-formal-20261026-v2 --out compare/evaluations/a6-formal-20261026-v1 --topics alce_eli5_611 alce_eli5_750 alce_eli5_777 alce_eli5_909 alce_eli5_512 alce_eli5_18 alce_eli5_627 alce_eli5_363
.venv/Scripts/python.exe -B scripts/a6_prepare_review.py
.venv/Scripts/python.exe -B scripts/a6_validate.py
.venv/Scripts/python.exe -B -m unittest discover -s tests -q
```

本次结构核验记录在 [`checks.json`](../../arena/reviews/a6-formal-20261026-v1/checks.json)。正式生成 manifest SHA-256 为 `6c1cbf2d71a01e9e9dff5eeeecf8c6f669c9544e4ee556d361e08e5a43b641a9`，评测 manifest 为 `6f43ed92293d14b21a894213e592a3842e17c895defee38bc668ccaa7db94979`，`report.json` 为 `778822cfc31e0384f74e8c03a0560bb35cb562ac5f5134b660dba2d8ce7bc9e9`。原始请求、响应、用量、匿名映射、阶段输入、事件和失败重试均保存在上述目录；本地 `.env`、密钥及被忽略的 `work/` 不进入交接。
