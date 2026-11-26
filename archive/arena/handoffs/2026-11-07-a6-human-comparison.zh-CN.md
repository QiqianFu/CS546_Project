# 交接：A6 四人人审汇总与人机对比

- 日期：2026-11-07（America/Chicago）。
- 任务 ID / 本轮执行者：A6 / Codex。
- 基于提交：`ddf3055`（四份人工审查均已提交）；前轮产物见[合并交接](2026-10-26-a6-consolidated.zh-CN.md)。
- 状态：**待复核**。A6 验收材料已齐，下一位组员应独立核对汇总与解释，然后决定是否标记已完成。
- 对应进度项：[A6](../PROGRESS.md)。

## 接棒核验

读取根目录 README、Arena 进度与决定、上轮合并交接。工作区开始时干净。`ReviewStore` 核对四份提交的分配版本一致、结果键覆盖各自全部任务：Yuqing 16/16、Qiqian 17/17、Chengwei 16/16、Zhe 16/16。自动评测仍有 16 条回答、284 条陈述；本轮没有模型调用或修改原始标签、生成输入、审查者提交。

## 已完成

- 新增 [`scripts/a6_compare_reviews.py`](../../scripts/a6_compare_reviews.py)：逐条核对 65 条人工标签及 S/C 原文引文，关联协调者映射与原自动结果，输出[逐条对照 CSV](../../reports/a6-formal-20261026/human_comparison.csv)和[统计 JSON](../../reports/a6-formal-20261026/human_comparison.json)。源提交哈希、样本键及标签映射均有检查。新增两项[比较逻辑测试](../../tests/test_a6_compare_reviews.py)。
- 65 条中 1 条自动 S 只引 `alce_reference`（全体 284 条中有 6 条），按既定决定单列；1 条人工 `ABSTAIN`。可比且有人工打分的 63 条中，49 条一致、14 条不同，一致率 77.78%。Qwen 为 24/33（72.73%），Sol 为 25/30（83.33%）。混淆表、分歧案例与限制见[正式报告](../../reports/a6-formal-20261026/REPORT.md)。样本未抽到唯一的自动 C，不能评价 C 的识别能力。
- 更新根目录 README、正式报告和 Arena 进度。自动主表继续使用原始 `gpt-6.1-sol` 标签。人工界面按组内决定已移除拆分问题栏，因此没有独立漏拆/重叠审查记录；报告明确此限制。不改变实验协议，DECISIONS 无新增决定。
- Git 忽略或跨电脑移交的文件：无。`.env`、凭据和被忽略的 `work/` 未入 Arena；所有本轮审查结果与汇总在仓库内。

## 验证

```powershell
.venv/Scripts/python.exe -B scripts/a6_compare_reviews.py
$env:TEMP = (Resolve-Path work/a6-temp).Path
$env:TMP = $env:TEMP
.venv/Scripts/python.exe -B -m unittest discover -s tests -q
git diff --check
```

比较程序成功并复算 65/63/49/14；完整测试 **94/94 通过**（本机受限沙箱的本地 HTTP 测试须有 loopback 访问；使用允许本地访问的执行环境后通过），`git diff --check` 通过。输出 SHA-256：`human_comparison.json` = `0542518d755abb2fe3837b5182fe4a1fec8a9a7b944add5e72edc8b5be1817cc`，`human_comparison.csv` = `b7543a251ee83edfd6b01601329dbf0138a4c26d8e51278e5770eefb29e173f8`，正式报告 = `688640ea7bbc08b964a27286be66ab94065f32a21b897281acc548c557ac441d`。四份提交的 SHA-256 见 `human_comparison.json`，原始自动产物版本见前轮交接。

验证只确认输入、证据字符串、映射和统计；没有第二名人工复审者逐条仲裁 14 个分歧。两条人工 C 的引文未直接表明“4K 降采样/细节损失”的相反命题，不能直接将两条算作裁判错。单人审查、证据范围差异及可能的模型身份猜测限制了一致率的解释。

## 交给下一位组员

- 必要输入：四份 [`review/submissions`](../../review/submissions/) JSON、[协调者键](../reviews/a6-formal-20261026-v1/coordinator_key.json)、自动[`claims.json`](../../compare/evaluations/a6-formal-20261026-v1/claims.json)；哈希见对比 JSON 与前轮交接。
- 下一步第一个可执行动作：独立运行上述比较命令，抽核 `human_comparison.csv` 中 14 条分歧与 `R005/C5` 的参考专用情况，阅读报告的混淆表和结论边界；若通过，在进度表将 A6 标为已完成。组内随后可用正式报告制作最终提交材料。
- 当前阻碍：无。人工分歧无需按少量样本改写自动主表；若决定对关键分歧做第二人仲裁，须另存新记录并注明它不属于预定的 65 条原始盲审。
