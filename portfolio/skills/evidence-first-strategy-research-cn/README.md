# 证据驱动的产业研究

这套 Agent Skill 用于产业应用、企业战略与技术机会研究。先绘制行业场景图，再选几类代表性流程深入分析。企业机会落实到客户任务、数据接口、专业模型、交付物和验收条件。

将本目录完整放进 Codex 的个人技能目录 `.agents/skills/`，用 `$evidence-first-strategy-research-cn` 调用。[技能入口](SKILL.md)

- [研究协议](references/research-protocol.md)与[场景分析](references/industry-scenario-depth.md)
- [来源台账](templates/source-register-template.md)与[结论核验](templates/claim-source-audit-template.md)
- [Markdown 审计脚本](scripts/audit_research_markdown.py)，适用于数字编号引用稿件，运行 `python scripts/audit_research_markdown.py draft.md`

示例请求

> 用这个 Skill 研究冷链仓配里的温度异常预警。先覆盖仓储、运输、交接和追溯，再用两个代表流程解释数据从哪里来、谁收到预警、采取什么动作，以及怎样验收成效。
