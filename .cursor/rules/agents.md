<!-- AUTO-GENERATED FROM .agents. DO NOT EDIT DIRECTLY. -->

# Cursor Agent 规则入口

本项目统一以 `.agents/` 作为 AI/Agent 规则与 Skill 的唯一源头。
本文件仅用于让当前工具发现项目入口；请不要在这里维护独立规则正文。

## 必读入口

处理任务前先读取：

- `.agents/README.md`
- `.agents/rules/trials-monorepo-skills-read-policy.md`

然后按任务路径与类型读取对应规则或 Skill：

- Python 代码：`.agents/rules/trials-python-style.md`
- trials-spider Worker：`.agents/skills/trials-spider-workers-structure/SKILL.md`
- trials-spider 数据库：`.agents/skills/trials-spider-sqlite/SKILL.md`
- trials-web-api：按任务读取 `.agents/rules/trials-web-api-*.md` 与 `.agents/skills/trials-web-api-*/SKILL.md`
- trials-web-admin：按页面/弹窗/API 模型读取 `.agents/skills/trials-web-admin-*/SKILL.md`
- trials-cfdi-captcha Worker：`.agents/skills/trials-cfdi-captcha-worker-development/SKILL.md`

## 维护约定

- 修改规范时只改 `.agents/`。
- 不手改 `.cursor/` 或 `.trae/` 下由本脚本生成的适配文件。
- 生成适配层：`python scripts/utils/sync_agent_adapters.py`。
- 检查适配层是否过期：`python scripts/utils/sync_agent_adapters.py --check`。
