---
name: trials-web-api-fastapi-structure-guard
description: FastAPI 分层：app/api、schemas、crud、services、models、core、db、utils；新代码归位；api 不写复杂业务。新模块/巡检时用。 适用于 `trials-web-api/` 目录。
---

# FastAPI 结构规范（精简）

## 仓库目录要点（以当前 `app/` 为准）

- `main.py`：建应用、中间件、挂载路由；不写业务。  
- `api/`：`deps`、版本聚合（如 `api/v1/api.py`）、`endpoints/` 业务路由。  
- `core/`：配置、安全、响应码等全局基础；**不**依赖 api/crud/services。  
- `models/`：ORM；`schemas/`：Pydantic DTO；`crud/`：单表数据访问；`services/`：跨表编排。  
- `db/`：`session`、`base.py` 聚合模型供 Alembic。  
- `utils/`：与业务弱耦合工具。  
- `alembic/`、`tests/`：迁移与测试独立。

## 命名习惯

- **models**：文件小写下划线单数 `user.py`，类大驼峰单数。  
- **schemas**：`UserCreate` / `UserUpdate` / `UserOut` 等。  
- **crud**：`crud_*.py` 或本仓库现有 `crud_sys_*` 风格，**全仓统一**。  
- **services**：`*_service.py`，函数动词开头。

## 强制规则

1. `api/`：路由、校验、依赖、调用下层；**无**复杂业务与 SQL。  
2. `services/`：跨表、事务边界、第三方；路由**优先**调 Service；与项目约定一致的薄 CRUD 直调可保留。  
3. `models` / `schemas` / `crud` 职责不混放；`base.py` 须导入 ORM 供迁移。  
4. 测试代码只在 `tests/`。  
5. Service/CRUD 细则：[trials-web-api-service-layer-spec](../trials-web-api-service-layer-spec/SKILL.md)；接口 URL：[trials-web-api-api-design-spec](../trials-web-api-api-design-spec/SKILL.md)。

## Depends

- **用**：会话、当前用户、权限、租户；**复用**分页四参或统一清洗。  
- **不用**：单简单 Query、一次性逻辑、纯 Body 模型、基础类型自动转换。

## 新功能落地顺序

models（若改表）→ schemas → crud → services（可选）→ `endpoints` → `api.py` 聚合 → `main` 挂载 → Alembic（若改表）。

## 巡检输出骨架

```markdown
## 结构巡检结果
### 严重问题
### 建议优化
### 建议移动/新增路径
### 下一步
```
