---
name: trials-web-api-fastapi-structure-guard
description: FastAPI 分层与目录归位：routers/schemas/services/repositories/models/core；路由不写复杂业务。新模块、巡检、不确定文件放哪时用。HTTP 契约与 Swagger 见 trials-web-api-api-design-spec。适用于 `trials-web-api/`。
---

# FastAPI 结构规范（精简）

> **范围**：本 Skill 只管**代码放哪、层间职责**；URL/Query/响应/Swagger 见 [api-design-spec](../trials-web-api-api-design-spec/SKILL.md)，细则见 `.agents/rules/trials-web-api-api-design-spec.md`。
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

## Depends（结构层）

- **用**：`get_db`、当前用户、权限、租户；分页四参 `Depends(get_pagination_params)`（`app/routers/deps.py`）。
- **不用**：在路由里堆复杂业务、裸 SQL。
- **筛选 ListQuery / DetailQuery 的注入写法**（`Annotated[..., Query()]` 等）归 **api-design-spec** 管，本 Skill 不展开。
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
