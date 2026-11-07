# 交接：A6 分歧查看界面

- 日期：2026-11-07（America/Chicago）。
- 任务 ID / 本轮执行者：A6 / Codex。
- 基于提交：`23f769e`；人机对比与源文件版本见[上一轮交接](2026-11-07-a6-human-comparison.zh-CN.md)。
- 状态：**待复核**。14 条分歧已能在本地界面逐条查看，等待组员对内容和最终报告验收。
- 对应进度项：[A6](../PROGRESS.md)。

## 接棒核验

读取当前 README、进度、决定、上轮交接；工作区起始干净。复核已有 `human_comparison.json` 的分歧 ID 为 14 条，四份人工结果齐全。用户要求“用 review 里面的程序”查看这些分歧。

## 已完成

- 在现有 [`review/`](../../review/README.md) 本地程序顶部加入“查看 14 条分歧”，新建只读 [`/disagreements`](../../review/disagreements.html) 页面。左侧逐条导航，中央显示题目、陈述、回答原句、完整回答、人机标签与证据，右侧显示人工所用段落 1–5。每条可用 URL hash 直接定位。
- [`review/server.py`](../../review/server.py) 新增 `/api/disagreements`，只在四份审查均完成且提交文件 SHA-256 与已保存对比一致时提供自动标签；拒绝过期或不匹配的对比。原 `/api/tasks` 仍只提供盲审材料。页面不写审查提交或自动结果。
- [`tests/test_review_app.py`](../../tests/test_review_app.py) 加入 14 条 ID 与报告一致、五段材料、未完成审查及过期提交拒绝的测试；[使用说明](../../review/README.md)已更新。
- 冻结题目、模型、自动标签、四份人工提交及 `human_comparison.*` 均未修改。此为展示界面，不改变实验协议，DECISIONS 无新增决定。Git 忽略或跨电脑移交的文件：无；本机启动的 127.0.0.1 服务只是便于当前用户查看，其他组员可按 README 自行启动。

## 验证

```powershell
$env:TEMP = (Resolve-Path work/a6-temp).Path
$env:TMP = $env:TEMP
.venv/Scripts/python.exe -B -m unittest discover -s tests -q
git diff --check
```

完整测试 **95/95 通过**（本地 HTTP 测试需要 loopback 访问）；`git diff --check` 通过。实际在浏览器打开 `http://127.0.0.1:8546/disagreements`，看到 14 条清单，并切换到 `R009/C3`，确认人机标签、引文和五段原文正确显示。当前用户浏览器中的页面已保留。

文件 SHA-256：`review/server.py` = `5bdd77195cf5692ca1a6c5975ff612ce6addaf3574df107f4dede9a9f1bbaa95`；`review/index.html` = `2387aed7160cce63a0b82a2e0f626e88ce58562c7c6fbb1494f2b739c86a47df`；`review/disagreements.html` = `4e0fda92adca74893bc00b323e71e794cf45c67fc4b8e9142dcb321f33683437`。四份审查与对比文件哈希仍见上轮交接。

## 交给下一位组员

- 必要输入：当前 [`human_comparison.csv`](../../reports/a6-formal-20261026/human_comparison.csv)、四份 [`review/submissions`](../../review/submissions/) 和现有 `review/` 程序。
- 下一步第一个可执行动作：启动 `review/start_review.bat`（Windows）或 `review/start_review.sh`（macOS），点“查看 14 条分歧”，逐条核对并决定是否验收 A6；通过后将进度表改为已完成。
- 当前阻碍：无。若审查者之后修改任一提交，需先重跑 `scripts/a6_compare_reviews.py`，界面才会显示更新后的人机对比。
