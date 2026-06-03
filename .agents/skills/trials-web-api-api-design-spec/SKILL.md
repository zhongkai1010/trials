---
name: trials-web-api-api-design-spec
description: HTTP 契约：业务参数不放 Path；GET 四参；响应 Read 字段须 description 以便 Swagger；ApiResult/驼峰。新改 API 时用。 适用于 `trials-web-api/` 目录。
---

# 接口设计规范（精简）

## 1. 路径与参数

- 前缀由配置（如 `settings.api_prefix`）；路径片段小写 **kebab-case**。
- **资源+动作**：如 `/users/list`、`/users/detail`；**不在 Path 放 id/业务主键**（历史 Path 接口勿再扩展）。
- **Query**：GET 筛选、分页、排序、详情主键（`?id=`）。
- **Body**：POST/PATCH/PUT 的写入、删除、批量、导出条件（默认 JSON）。
- **Header**：鉴权等横切；不放业务主键。

## 2. HTTP 方法

- **GET**：只读列表/详情/字典；尽量 Query。
- **POST**：创建、导出、批量写、删除（若 DELETE 不便可用 POST `/delete`）。
- **DELETE**：物理删除（幂等）；或团队统一 POST Body 删除。
- **PATCH/PUT**：更新二选一做主风格，避免并存。

## 3. 分页四参（GET 列表强制）

`page`（从 1）、`limit`（设上限如 100）、`order`（`asc`/`desc`）、`sort`（**后端白名单**列名）。业务筛选另加 Query，不替换这四项命名。

## 4. 列表项与库表

- `data.list` 中单条默认与 **ORM/表列** 一致；用 `ReadDto` + `model_validate(orm)`，避免路由手写拼字段。
- 例外须在需求/OpenAPI 写明；密码等敏感列不出现在读 DTO。

## 5. 常见操作形态（示例前缀 `/users`）

| 操作     | 方法   | URL 示例           | 参数        |
|----------|--------|--------------------|-------------|
| 分页列表 | GET    | `/users/list`      | Query+四参 |
| 详情     | GET    | `/users/detail`    | Query `id` |
| 全量字典 | GET    | `/users/all`       | Query       |
| 增删改   | POST等 | `/users/create` 等 | Body        |

## 6. 响应

- `ApiResult`：`code`（0 成功）、`message`、`data`；分页 `PageResult`：`list`、`count`。
- 字段名默认 **驼峰** 输出；Schema `alias_generator` + `populate_by_name` 与项目一致。
- **Read/详情 DTO**：Swagger 对嵌套属性主要展示 `description`；字段须带 **`Field(..., description="…")`**（可与 `title` 同文），勿仅写 `title`（详见 monorepo 根目录 `.cursor/rules/trials-web-api-api-design-spec.mdc`）。

## 7. FastAPI 提示

- 分页模型显式含四字段；避免 GET Body。
- **Depends**：仅复用参数组、横切注入、统一清洗；单参数直接写签名，勿为单个 `id`/`keyword` 包 `Depends`。
- 列表筛选参数建议定义到 `schemas`（如 `XxxListQuery(SchemaModel)`），路由中用 `filters: XxxListQuery = Depends()` 注入，避免在 endpoint 重复堆叠 `Query(...)`。
- 筛选 DTO 中统一使用 `Field(description=...)`；字段按 Python 蛇形命名，依托 `SchemaModel.alias_generator` 自动支持前端驼峰参数；仅 `id` 这类特例字段使用 `Field(alias="id")`。

## 8. 自检

- [ ] Path 无业务 `{id}`
- [ ] GET 列表含四参且 `sort` 白名单
- [ ] 列表项符合 §4
- [ ] 批量 `id_list` 有长度上限
- [ ] 响应 Read/详情字段带 `description`，Swagger 可见中文

分层目录见 [fastapi-structure-guard](../fastapi-structure-guard/SKILL.md)；Python/docstring 见 [python-coding-guard](../python-coding-guard/SKILL.md)。
