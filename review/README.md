# A6 人工抽查界面

## 查看 14 条人机分歧（四份审查已提交）

按下文方式启动同一个本地程序，然后点页面顶部的 **“查看 14 条分歧”**；也可以直接打开程序显示地址后加 `/disagreements`（默认是 `http://127.0.0.1:8546/disagreements`）。左侧选陈述，中央对照人工与自动标签、各自引文和完整回答，右侧看人工判断用的段落 1–5。此页只读，不会修改四人的提交或自动评测。只有四份审查均完成时才显示自动标签。

每人审 2 道题（两个模型的回答都有），一共 65 条陈述：

| 审查者 | 题目 | 条数 |
|---|---|---:|
| Yuqing | `alce_eli5_611`、`alce_eli5_777` | 16（R001 的 2 条已从旧表迁移） |
| Qiqian | `alce_eli5_18`、`alce_eli5_512` | 17 |
| Chengwei | `alce_eli5_363`、`alce_eli5_627` | 16 |
| Zhe | `alce_eli5_750`、`alce_eli5_909` | 16 |

分配规则见 [`assignments.json`](assignments.json)。

## 1. 启动

先 `git pull` 拿到最新代码。只需要 Python 3.8 以上，不用装任何包。

- **macOS**：在 Finder 里双击 `review/start_review.command`，或在终端运行 `review/start_review.sh`。第一次双击如果被系统拦住，右键 → 打开。
- **Windows**：双击 `review\start_review.bat`。

浏览器会自动打开 `http://127.0.0.1:8546/`（端口被占用时会换一个，窗口里会显示地址）。界面只在你自己的电脑上运行，不联网。

## 2. 打分

选自己的名字，逐条判断：

- 判断依据**只有右侧的段落 1–5**，也就是模型回答时看到的原文。任意一段能支持陈述的完整含义就是 S。ALCE 参考答案模型没看过，人工抽查也不用，界面里不显示。
- **S** 支持 / **C** 反驳 / **U** 无法验证（U 不代表错误）/ **放弃**（自己拿不准）。
- 选 S 或 C 时必须填写**段落 ID** 和 **evidence quote**（该段落中的原句）：在右侧段落里选中原句，点该段落上的「用选中文字」会自动填好。原句必须能在所选段落中逐字找到，否则保存不了。选 U 或放弃时这两栏不用填。
- 快捷键：`1` S、`2` C、`3` U、`4` 放弃，`Ctrl/⌘ + Enter` 保存。

每次保存都会写入 `review/submissions/<你的名字>.json`，可以随时关掉，下次接着做。审查时**不要打开** `arena/reviews/a6-formal-20261026-v1/coordinator_key.json`，也不要看 `compare/evaluations/` 和 A6 阶段报告里的自动标签；`human_review_context.json` 和 `compare/inputs/topics.json` 里的 `alce_reference` 也不要参考。

## 3. 提交

全部完成后界面会显示提交指令：

- **macOS**：`review/submit_review.sh <你的名字>`，或双击 `review/submit_review.command` 后输入名字。
- **Windows**：`review\submit_review.bat <你的名字>`，或双击后输入名字。

脚本会再检查一遍是否全部完成、证据是否有效，然后只提交你自己的结果文件并推送到 GitHub。四个人各写各的文件，不会互相冲突。推送失败（比如没有仓库权限）时，把 `review/submissions/<你的名字>.json` 发给协调者即可。
