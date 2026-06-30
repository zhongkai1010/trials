---
name: trials-web-api-api-design-spec
description: HTTP 契约与 Swagger：Path/Query/Body、分页四参、ApiResult/驼峰、Annotated Query 筛选 DTO。新改 routers/schemas 接口时用。目录分层见 trials-web-api-fastapi-structure-guard。适用于 `trials-web-api/`。
---

# 接口设计规范

本 Skill 只管 HTTP 契约与 OpenAPI 文档。硬约束和 FastAPI 写法示例见 `.agents/rules/trials-web-api-api-design-spec.md`；代码放哪、层间边界见 [fastapi-structure-guard](../trials-web-api-fastapi-structure-guard/SKILL.md)。

## 设计顺序

1. 先确定资源与动作：列表、详情、全量字典、创建、更新、删除、导入导出、异步任务等。
2. 再确定参数位置：GET 只读用 Query；写操作、批量、导出条件用 Body；业务主键不放 Path。
3. 定义 Schema：Query DTO、Body DTO、Read/Out DTO，字段补 `description`。
4. 确认分页四参：GET 分页列表必须包含 `page`、`limit`、`order`、`sort`。
5. 确认响应：统一 `ApiResult` / `PageResult`，禁止裸 `dict` 作为最终契约。
6. 最后检查 Swagger：筛选 Query 与响应 DTO 字段中文说明可见。

## 常见接口形态

| 操作 | 方法 | URL 示例 | 参数位置 |
| --- | --- | --- | --- |
| 分页列表 | GET | `/users/list` | Query + 分页四参 |
| 详情 | GET | `/users/detail` | Query `id` |
| 全量字典 | GET | `/users/all` | Query |
| 创建 | POST | `/users/create` | Body |
| 更新 | POST/PATCH/PUT | `/users/update` | Body |
| 删除 | POST/DELETE | `/users/delete` | Body 或 Query，按存量风格 |
| 导出 | POST | `/users/export` | Body |
| 异步任务创建 | POST | `/tasks/create` | Body |
| 异步任务进度 | GET | `/tasks/progress` | Query |

## 路径与参数

- 路径片段小写 kebab-case。
- 资源 + 动作风格：如 `/users/list`、`/users/detail`。
- 业务主键、筛选、排序、详情主键使用 Query，不放 Path。
- Header 只放鉴权、租户等横切信息，不放业务主键。

## Schema 与响应

- 列表项默认与 ORM/表列一致，使用 `Read` DTO + `model_validate(orm)`。
- 敏感字段不得出现在读 DTO。
- 响应字段默认小驼峰输出，与 `SchemaModel` 的 `alias_generator` / `populate_by_name` 保持一致。
- 异步任务类接口也必须定义独立响应 DTO，如 `TaskCreateRead`、`TaskProgressRead`。

## FastAPI 写法入口

具体硬约束在 rule 中维护，改接口前必须回看：

- 分页四参、`sort` 白名单与驼峰兼容。
- GET Query 对外名称与响应 JSON 小驼峰一致。
- 业务筛选 DTO 使用 `Annotated[XxxListQuery, Query()] = XxxListQuery()`；详情必填 DTO 使用 `Annotated[XxxDetailQuery, Query()]`。
- `Depends` 只用于分页、数据库会话、鉴权等横切依赖，不承载业务筛选 DTO。
- Query / Body / Read DTO 字段补 `description`。

## 自检

- [ ] Path 无业务 `{id}`。
- [ ] GET 列表含四参，且 `sort` 白名单在 Repository 层有定义。
- [ ] GET 筛选 Query 的 OpenAPI/URL 参数名与响应 JSON 小驼峰一致。
- [ ] 筛选 Query DTO 使用 `Annotated[..., Query()]`，不是裸 `Depends()`。
- [ ] 列表项符合 Read DTO 与 ORM 约定。
- [ ] 响应 Read/详情字段带 `description`，Swagger 可见中文。
- [ ] 新增/修改接口返回体使用明确响应 DTO，未使用 `ApiResult[dict]`。

分层与落地顺序见 [trials-web-api-fastapi-structure-guard](../trials-web-api-fastapi-structure-guard/SKILL.md)。
