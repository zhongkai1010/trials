---
name: trials-web-api-fastapi-structure-guard
description: FastAPI 分层：routers、schemas、database/repositories、services、database/models、core、utils；新代码归位；路由不写复杂业务。新模块/巡检时用。 适用于 `trials-web-api/` 目录。
---

# FastAPI 结构规范（精简）

## 仓库目录要点（以当前 `app/` 为准）

- `main.py`：建应用、挂载路由、中间件；不写业务。  
- `routers/`：业务路由按域分子目录（如 `routers/admin/system/`）；`routers/deps.py` 为公共依赖（分页等）。  
- `schemas/`：Pydantic DTO（含 `schemas/admin/` 等）。  
- `services/`：业务编排，模块名 `*_service.py`。  
- `database/models/`：ORM；`database/repositories/`：单表数据访问（继承 `BaseRepository`）；`database/base.py` 聚合模型供 Alembic。  
- `core/`：配置、安全、中间件、种子数据等全局基础；**不**依赖 routers/services/repositories。  
- `utils/`：与业务弱耦合工具。  
- `alembic/`、`tests/`：迁移与测试独立。

## 命名习惯

- **models**：文件名与表名一致（小写蛇形），类大驼峰单数。  
- **repositories**：文件名与表名一致；类名 `XxxRepository`（见 repositories-style Rule）。  
- **schemas**：`UserCreate` / `UserUpdate` / `UserRead` 等。  
- **services**：`*_service.py`，函数动词开头。

## 强制规则

1. `routers/`：路由、校验、依赖、调用下层；**无**复杂业务与裸 SQL。  
2. `services/`：跨表、事务边界、业务校验；路由**优先**调 Service；极薄透传可直调 Repository（存量保留，新功能优先 Service）。  
3. `models` / `schemas` / `repositories` 职责不混放；`database/base.py` 须导入 ORM 供迁移。  
4. 测试代码只在 `tests/`。  
5. Service/Repository 细则：[trials-web-api-service-layer-spec](../trials-web-api-service-layer-spec/SKILL.md)；接口 URL：[trials-web-api-api-design-spec](../trials-web-api-api-design-spec/SKILL.md)。

## Depends

- **用**：会话、当前用户、权限、租户；**复用**分页四参或统一清洗（`app/routers/deps.py`）。  
- **不用**：单简单 Query、一次性逻辑、纯 Body 模型、基础类型自动转换。

## 新功能落地顺序

models（若改表）→ schemas → repositories → services → `routers` → Alembic（若改表）。

## 按任务读取其它 Skill（索引）

| 任务 | 建议再读 |
|------|----------|
| HTTP 契约、分页、Swagger | [api-design-spec](../trials-web-api-api-design-spec/SKILL.md) |
| Service / Repository 边界 | [service-layer-spec](../trials-web-api-service-layer-spec/SKILL.md) |
| 表结构、索引 | [database-design-spec](../trials-web-api-database-design-spec/SKILL.md) |
| 迁移与 MCP 校验 | [database-mcp-codefirst-guard](../trials-web-api-database-mcp-codefirst-guard/SKILL.md) |
| 日志 | [logging-observability-spec](../trials-web-api-logging-observability-spec/SKILL.md) |

硬约束 Rule：`services-style`、`repositories-style`、`api-design-spec`（`.agents/rules/`）。

## 巡检输出骨架

```markdown
## 结构巡检结果
### 严重问题
### 建议优化
### 建议移动/新增路径
### 下一步
```
