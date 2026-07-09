# Agents 使用指南

`.agents` 存放本项目给 AI/Agent 使用的本地开发规范、任务技能和 MCP 示例配置。
它不是业务文档，而是 Agent 在修改代码前快速判断“该读什么、该怎么做”的工作手册。

## 目录职责

- `rules/`：通用约束。适合放按路径自动生效的硬规则、风格要求和少量检查清单（含全局 `git-commit-message`：提交消息前缀与多行编号格式）。
- `skills/`：任务流程。适合放某类工作开始前需要阅读的步骤、示例、脚本和落地约定。
- `mcp.json`：当前 workspace 的 MCP 服务配置，可能包含本机路径或本地环境变量。
- `mcp.example.json`：脱敏后的 MCP 配置模板，用于共享或重建 MCP 设置。
- `setting.json`：Agent 或兼容 IDE 工具使用的默认设置。

## Rules 与 Skills 的区别

| 项目 | Rules | Skills |
|------|-------|--------|
| 触发方式 | 通常按路径或 glob 自动匹配 | 按任务意图、目录或用户明确要求触发 |
| 内容粒度 | 短、硬、稳定的约束 | 完整工作流、示例、脚本、检查步骤 |
| 典型用途 | 命名、分层、禁止项、字段顺序、读取策略 | 新建 Worker、改 API、做迁移、查库、组件改造 |
| 维护原则 | 只放必须一直提醒的规则 | 放需要按步骤执行或带上下文判断的内容 |

简单判断：

- “任何时候都不能违反”的内容放 `rules/`。
- “做某类任务时先按这个流程来”的内容放 `skills/`。
- 如果同一段规范需要写很多示例或步骤，应优先放进 Skill，Rule 里只保留摘要和链接。

## 使用顺序

具体读取策略以 `.agents/rules/trials-monorepo-skills-read-policy.md` 为唯一维护入口。

执行时遵循：

1. 先按当前修改路径匹配 `rules/` 中的通用约束。
2. 再按任务类型选择最贴近的 `skills/*/SKILL.md`。
3. 只读取当前任务相关的 Skill，不一次性展开全部内容。
4. 当 Rule 与 Skill 有重叠时，优先遵循更具体、更贴近业务的 Skill；Rule 作为底线约束。

## 选择 Skill 的原则

- 修改 `trials-spider/apps/*/workers/*`：读取 `trials-spider-workers-structure`。
- 涉及 `trials-spider` 数据库、MCP SQLite、Model/Repository：读取 `trials-spider-sqlite`。
- 修改 `trials-cfdi-captcha/src/workers`：读取 `trials-cfdi-captcha-worker-development`。
- 新增或修改 `trials-web-api` 接口、模型、迁移、Service、日志：按任务读取对应的 `trials-web-api-*` Skill。
- 修改 `trials-web-admin` 的接口模型、弹框或列表页：按组件类型读取对应的 `trials-web-admin-*` Skill；使用 ele-admin / ele-admin-plus 组件时，可参考 `trials-web-template`。
- 查看 `trials-web-template`：默认作为前端模板与组件示例来源，不作为业务功能目录修改，除非任务明确要求。

完整 Skill 名称以 `skills/` 目录为准，README 不重复维护每个 Skill 的详细规则。

## MCP 配置说明

`mcp.json` 面向本地 workspace，不建议直接复制到共享文档。
需要共享或重建 MCP 配置时，从 `mcp.example.json` 开始，并通过环境变量提供敏感信息。

MySQL MCP 服务建议使用环境变量：
`MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、`MYSQL_PASS`、`MYSQL_DB`。

不同 Agent 客户端可能读取不同位置的 MCP 配置：

- Cursor 通常读取 `.cursor/mcp.json`。
- 本项目的 Agent 规范配置放在 `.agents/mcp.json`。
- Codex 会话只暴露当前运行环境已经加载的 MCP 工具。

如果某个工具写在 `mcp.json` 里，但当前会话不可用，应先确认当前客户端实际读取的配置位置。

## 多工具适配

`.agents/` 是本项目 Agent 规范的唯一源头。Cursor、Trae 等只识别固定目录的工具，通过薄适配文件指向 `.agents/`：

- Cursor：`.cursor/rules/agents.md`
- Trae：`.trae/rules/agents.md`

适配文件由脚本生成，不手动维护正文：

```bash
python scripts/utils/sync_agent_adapters.py
python scripts/utils/sync_agent_adapters.py --check
```

修改规则或 Skill 时，只改 `.agents/`，再运行同步脚本更新工具入口。

## 维护原则

- 避免在 Rule 和 Skill 中维护两份完整正文。
- Rule 只保留“必须自动提醒”的摘要；完整流程放 Skill。
- Skill 内的相互引用必须使用 `.agents/skills` 下真实存在的目录名。
- 示例配置必须脱敏，统一放到 `mcp.example.json`。
- Cursor / Trae 等工具目录只放适配入口或工具私有配置，不复制 `.agents` 正文。
- 新增 Skill 后，只在本 README 补充选择原则；详细规则写在对应 `SKILL.md`。
