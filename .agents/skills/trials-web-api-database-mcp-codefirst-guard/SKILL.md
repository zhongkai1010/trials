---
name: trials-web-api-database-mcp-codefirst-guard
description: 查库优先 MCP（app.db）；改表 Code First：database/models→database/base 导入→autogenerate→迁移说明→upgrade→MCP 校验。 适用于 `trials-web-api/` 目录。
---

# 数据库 MCP + Code First（精简）

## MCP

- 优先用当前客户端已加载的数据库 MCP；本项目 Agent 示例配置见 `.agents/mcp.json`。
- 若当前会话没有暴露对应 MCP 工具，先确认客户端实际读取的 MCP 配置位置，再决定是否补配置。

## 改 `app.db` 表结构（强制顺序）

1. 改 `app/database/models/`（新表含 `id`、`created_at`、`updated_at`；文件头+类+关键字段注释）  
2. `app/database/base.py` 导入新模型  
3. `alembic revision --autogenerate -m "..."`  
4. 写**迁移说明**（背景、表、字段、兼容、回滚）  
5. `alembic upgrade head`  
6. MCP 查表结构/抽样验证  

## 任务输出应含

变更摘要、迁移文件名与核心 DDL、迁移说明片段、MCP 验证要点。

## 迁移说明骨架

```markdown
## 数据库迁移说明
- 变更目标：
- 影响表：
- 变更内容（字段/索引）：
- 兼容与回滚：
- 验证：
```

## autogenerate 前检查

- [ ] 模型已保存；新表含公共三字段  
- [ ] `app/database/base.py` 已导入  
- [ ] 与 [trials-web-api-database-design-spec](../trials-web-api-database-design-spec/SKILL.md) 一致  

表结构设计细则见 **database-design-spec**。
