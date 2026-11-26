# 组会汇报 · seminar-report

一套用于论文组会、课堂案例与研究汇报的 Agent Skill。先从原文和笔记把问题、证据及结论连起来，再安排每页讲什么。支持按任务制作或修订 PPT、HTML 演示和逐页口播稿。

## 安装到 Codex

1. 在 GitHub 仓库选择 **Code → Download ZIP** 并解压。若收到独立的技能 ZIP，可直接解压该文件。
2. 将里面完整的 `seminar-report` 文件夹放入个人目录下的 `.agents/skills/`。例如 Windows 的 `%USERPROFILE%\.agents\skills\seminar-report`，或 macOS、Linux 的 `~/.agents/skills/seminar-report`。确认该层目录直接包含 `SKILL.md`、`agents/` 和 `references/`。
3. 在 Codex 的技能选择器中选 **组会汇报**，或用 `$seminar-report` 点名。技能未显示时可重启 Codex。

本技能设置为显式调用。目录和调用方式参见 [Codex Skills 文档](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)。

## 示例请求

> 用 $seminar-report。根据这篇原文和我的笔记，做 20 分钟的组会 PPTX。我希望同学能讲清作者为什么研究、每项检验在回答什么、结果如何支持结论。另给一份匹配终稿页序的口播 PDF。

> 用 $seminar-report。基于当前 PPT，只把每页要说的话整理成一个 PDF。标题和页号与现稿一致，表格结果按原文表述。

## 内容

- [SKILL.md](seminar-report/SKILL.md) 是技能入口。
- [内容与逐页组织](seminar-report/references/story-and-evidence.md) 包含选材、叙事、论文表格解读和两个假设例子。
- [呈现与验收](seminar-report/references/presentation-and-delivery.md) 覆盖版式、原文定位、配套讲稿及成品试放。

仓库提供流程和原创的假设例子。制作时使用你自己的论文、笔记和可附带的原始材料。

## 个人作品

[查看个人作品索引](portfolio/README.md)，按技能、代码工具、研究案例和独立游戏查找。
