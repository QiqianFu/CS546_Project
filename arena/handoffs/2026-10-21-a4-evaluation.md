# 交接：统一 S/C/U 评测与汇总

- 日期：2026-10-21
- 任务 ID / 本轮执行者：A4 / Codex
- 基于的提交或输入版本：`228ac7d2dcf9286eca924be2c8129bf6f0408155`；A3 `trial-20261020-v2`，仅 `alce_eli5_611` 一题两条既有回答
- 状态：待复核
- 对应进度项：[A4](../PROGRESS.md)

## 接棒核验

- 开始时工作区干净，A4 为 `未开始`、接力棒待领取，没有其他进行中任务；2026-10-21 11:58 CDT 记录领取。
- 重新阅读根 README、AGENTS、Arena 规则、进度、决策及最新 [A3 交接](2026-10-20-a3-generation.md)。A3 handoff 头部保留旧的“待复核”，进度表已有 Qiqian 验收通过记录，本轮未覆写该历史文件。
- 核验 A3 的 weak/strong 保存请求使用逐字相同的 system/user，分别为 109/132 词、均无引用标记。未重新生成任何回答。
- 本机 Windows Git 检出为 CRLF；按 UTF-8 文本统一为 LF 后，topics、generation_inputs 和 A3 脚本哈希均与交接一致。没有重写冻结文件，详见新增决策。

## 已完成

- [`compare/evaluate.py`](../../compare/evaluate.py)：只读取既有答案。按稳定排序 + seed 546 打乱，分配匿名 ID；作者映射不进入裁判载荷。固定 `gpt-6.1-sol / medium`，复用 A3 的 Codex 指令替换、关闭注入上下文、无工具/无搜索配置；补足 Windows 子进程所需环境白名单，不继承 API key。
- 两阶段固定提示：[`decompose.txt`](../../compare/prompts/decompose.txt) 无 dossier 拆分对象事实，保留限定、否定和原句，另列排除项；[`judge.txt`](../../compare/prompts/judge.txt) 对照同题五段材料及裁判专用 ALCE 参考逐条判 S/C/U。
- 严格 schema 与本地校验：唯一 claim ID、原句逐字存在、判断 ID 完整且不重复，S/C 引文必须出自给定 ID 的正文或标题；U 证据为空。引文存在不代表语义一定支持，不能替代人工抽查。
- 每阶段保存输入、schema、请求配置、原始事件、输出、用量和失败记录；最多 3 次尝试，续跑不重置。输入/代码/配置变化时拒绝混入同一输出目录。跨版本仅复用完整输入 fingerprint 相同、且重新通过 schema 和引文校验的成功阶段。
- 导出逐陈述原句、标签、理由及证据（`claims.json/csv`），逐回答/题目（`responses.csv`）、逐模型（`model_summary.csv`）、同题配对（`paired_topics.csv`）、完整 `report.json` 和 `REPORT.md`。失败/缺失保留期望回答分母，其事实数和比例为 null；零陈述已评测回答的数量为 0、比例为 null。按陈述汇总比例与逐回答平均比例分别命名；C 未达 README 门槛时，C 比例差为 null。
- 新增 [`tests/test_compare_evaluation.py`](../../tests/test_compare_evaluation.py) 共 20 项测试。更新根 README 的新入口说明、Arena 进度与决策；`.gitignore` 仅增加评测锁文件忽略规则。

### 评测产物与版本

**验收以 [v2 报告](../../compare/evaluations/trial-20261020-v2-a4-v2/REPORT.md) 为准。**

- `compare/evaluations/trial-20261020-v2-a4-v1/`：本轮实际四次 Codex 调用的原始输入、事件、输出与缓存，每阶段首次尝试成功。v1 是中间版本，其配对表仍计算了 C 比例差，已被 v2 汇总规则取代；保留它仅供原始调用追溯，不用旧代码续写。
- `compare/evaluations/trial-20261020-v2-a4-v2/`：最终协议和汇总，四个阶段逐项校验后复用 v1。`result.json` 的 `reused_from` 指明来源，没有重复调用模型。原始调用日志在 v1 同匿名 ID、同阶段的 `attempt-1.json`。
- 两版本的作者映射均为 R001 → weak、R002 → strong；仅存于本地 manifest 和汇总，裁判输入不含生成模型名称、role 或请求元数据。写作风格仍可能造成非显式身份线索，需在 A5 检查。
- 所有交接所需试跑/评测产物都在 `compare/`，可随仓库移交，不含凭据。被忽略的 `.lock`、本机 Python 环境无需移交。未修改 A3 源文件/答案，未启动八题正式实验，未 commit 或 push。

哈希采用与脚本一致的 LF 文本 SHA-256；源答案采用 canonical JSON SHA-256：

| 对象 | SHA-256 |
|---|---|
| `compare/inputs/topics.json` | `4a59cf57488de93a05ef0c6ee8de2cc2166aa89741fa8b21e182cc95b7d88d24` |
| `compare/inputs/generation_inputs.json` | `06688f7d292d5f73eaa3ccff8adc9b66ec2f6229081c0fb3fc4d221a618f4d0e` |
| A3 weak 答案记录 | `d46be6b5cdd6b9ffb83672723d44266c4cd37690b187bcce2803f2ee0c3e0b86` |
| A3 strong 答案记录 | `4c587e8cc60f1b07fd7cedccb2063570c235d6b3c882c155b565907dca2b80d8` |
| v2 protocol（代码/提示及复用依赖） | `82624df559ba4062d5d03662423f16635f86655ca8a17209a617c01259df3ccd` |
| v2 `report.json` | `cb486c57879e67c5a4ccce7e57b50c8ccdc5510cb64ac585ab8eb23982cde1a4` |
| v2 `claims.json` | `8dcfc99d0cab4f0fb38503a0373293e5c0b48f4e25f4863a751ae1ba4e45d111` |

## 验证

当时使用 Python 3.12；以下历史命令统一展示为当前已激活环境的 `python`，仅规范环境路径，不改变历史结果。Codex CLI：`0.162.0-alpha.17.2`。

```powershell
# 首次真实评测，仅一题已有答案；已执行成功，不需要重复调用
python compare/evaluate.py --run compare/outputs/trial-20261020-v2 --out compare/evaluations/trial-20261020-v2-a4-v1

# 最终汇总版本，已执行成功；四个阶段复用已验证结果
python compare/evaluate.py --run compare/outputs/trial-20261020-v2 --out compare/evaluations/trial-20261020-v2-a4-v2 --reuse-from compare/evaluations/trial-20261020-v2-a4-v1

python -m unittest discover -s tests -q
git diff --check
git diff --exit-code -- compare/generate.py compare/inputs compare/outputs
```

- 完整测试集 **64/64 通过**（原 44 项 + 新增 20 项）；包含匿名载荷、确定性排序、参考隔离、虚构/空引文与重复 ID 拒绝、零陈述、单方/双方缺失、失败继续、分母、配对、C 门槛、跨版本缓存校验、续跑限额、工具操作拒绝和密钥隔离。
- 实际 4 次在线阶段调用全部通过；复核 v2 缓存续跑时用 mock 禁止 `subprocess.run`，仍两条完成，确认 **0 次新增调用**。
- v2 protocol 与当前代码匹配；A3 文件 `git diff --exit-code` 通过；新评测目录未检出 `sk-`、Authorization 或 Bearer 凭据内容；原始事件均通过无工具活动检查。

| 模型 | 已评/期望 | 事实数 | S | C | U | 词数 |
|---|---:|---:|---:|---:|---:|---:|
| qwen-flash | 1/1 | 23 | 3 | 0 | 20 | 109 |
| gpt-5.6-sol | 1/1 | 18 | 1 | 0 | 17 | 132 |

失败 0、缺失 0；C 门槛未达到，不计算 C 比例差。**这是一次流程试跑，不构成正式的模型优劣结论。**

未验证：八题批量生成/评测、正式结果、各模型至少 20% 的人工抽查。没有因标签结果更换题目、重写答案或修改个别自动标签。

## 交给下一位组员

- 下一步第一个动作：只读核验 v2 的 manifest、claims 和报告，对照 v1 原始阶段日志；运行完整离线测试。确认后将 A4 标记 `已完成`，再领取 A5。
- A5 验收：检查匿名化及风格线索、原子拆分完整性（过细/合并/重复）、S/C 证据的实际语义、U 的边界、失败/缺失统计和 C 数量。对人工分歧单独记录，不悄悄替换自动标签。
- 此机器原命令可零调用续跑。跨电脑的 `reused_from` 是来源记录，原始文件应按本交接中的仓库相对路径定位；若绝对来源路径导致 manifest 不匹配，使用**新 `--out`** 并 `--reuse-from compare/evaluations/trial-20261020-v2-a4-v2`，不要编辑旧 manifest。未改动输入/提示时可重新校验并复用结果。
- 默认评测范围为 A3 `answers/` 中已有的题目，并为每题保留两模型的期望位置；需要明确记录“整题两条都缺失”时，用 `--topics` 显式列出预期题目。本轮只有 611，不要在 A5 无授权地扩展为正式八题。
- 当前阻碍：无实现阻碍；需要下一位组员完成独立验收。维持 A4 `待复核`，本轮不自验收为完成。

## 2026-10-21 补充：A4 路径与跨平台哈希修复

本节取代上文关于绝对路径移交的临时绕行说明；其余历史过程、64 项测试记录和旧哈希保留。基于 `d154aaece3cff49934fe2b86b240fd11cae25f99`，修复前工作区干净，HEAD、本地 main 与只读查询的远端 main 一致。依据前一轮只读审计，本轮只修复 A4，状态继续为 `待复核`，不领取 A5。

### 变更与不变项

- `compare/evaluate.py` 新增规范相对标识、来源路径和 attempt 日志序列化。持久化路径统一相对于仓库根目录，使用 `/`；拒绝绝对来源、父级逃逸和重复协议标识。
- manifest 的 `reuse_from` 与 result 的 `reused_from` 现在直接指向仓库内来源。attempt 的四个临时命令路径映射为该阶段 `runtime/` 下的虚拟标识，目录和文件无需存在；实际执行仍使用原来的独立临时目录。日志用于追溯，不可直接复制执行。
- 修复 `protocol_hash()`：固定相对文件标识、UTF-8 文本的 LF 内容摘要和 canonical JSON 摘要；Windows/POSIX 分隔符、CRLF/CR/LF 与检出根目录不影响结果。协议内容变化仍改变摘要。
- 仅修改现有产物的 9 份元数据：v1 四份 `attempt-1.json`、v2 的 `manifest.json` 及四份 `result.json`。v1 旧协议摘要保留为历史；v2 的当前协议摘要迁移至新算法。两版所有阶段请求 fingerprint 均未改动。
- `claims.json/csv`、报告、逐回答、逐模型、配对统计均未重写；缓存输出、原始事件、`output_text`、用量、时间、成功状态全部保持不变。标签仍为 41 条：S=4、C=0、U=37。
- 新增 `tests/test_compare_paths.py` 的 7 项回归测试；旧测试仅补充测试目录根注入。README 增补新格式说明；历史命令展示统一为 `python`，未改变此前执行结果。

### 摘要与零调用复核

- 新 v2 当前协议 SHA-256：`d2b70a4ae43581a8687553028ccd91258836cbb4094129df1357c1f21eb638e4`。旧 `82624df5…3ccd` 仅作为上文历史记录，不再用来核验当前代码。
- v2 `report.json` 与 `claims.json` 的 SHA-256 仍分别为 `cb486c57…de1a4`、`8dcfc99d…5d111`，完整值见上方历史表。
- 修复前后语义快照摘要一致：v1 为 `0a0bac4491d2c561c6402b7bd67725d395367c67e396aa499ec937c404d89797`；v2 为 `ff27035e67941edd44166a879264a68ba1579c2e29d7e53d9aa627f51aaf624a`。快照只排除命令路径、来源路径与协议摘要，覆盖其他全部 JSON 字段及全部文本/CSV 报告。
- `test_existing_cache_resumes_without_calls_or_disk_mutation` 拦截模型子进程和评测写入，重放现有 v2 后逐字段等于保存的报告；子进程调用数为 0。此测试不会因缺失缓存而回退到付费调用，只会失败。

以下仅使用当前已激活环境的 `python`，不触发模型调用；单元测试仅使用临时测试文件：

```powershell
python -B -m unittest discover -s tests -q
python -B -c "from compare.evaluate import protocol_hash; print(protocol_hash())"
git diff --check
git diff --exit-code -- compare/generate.py compare/inputs compare/outputs
```

完整测试 **71/71 通过**。补充回归覆盖 Windows/POSIX 标识与临时路径、不同检出根目录与换行、产物绝对路径检查、修复前后语义快照和零调用缓存重放。无冲突标记及常见密钥模式命中；A3 输入、生成代码及生成结果均无差异。测试在本机执行，以合成路径和独立检出根目录验证可移植性；没有声称在三种操作系统上分别实机运行。

### 后续复核

下一位先核验本节路径迁移和摘要，再检查拆分完整性、S 的语义支持和 U 的边界。S=4、U=37 仍需人工判断是回答缺少证据还是裁判过严；不得以本轮元数据修复替代语义验收。通过独立复核后才可更新 Arena 验收状态并领取 A5。本轮无付费模型调用、无正式实验、无 commit 或 push；移交所需文件均在仓库内，无需共享本机环境或凭据。
