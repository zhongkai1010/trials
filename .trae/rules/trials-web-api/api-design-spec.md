# API 设计规则（本仓库）

本 Rule 只保留自动匹配时需要提醒的硬约束；完整接口设计流程见
`.agents/skills/trials-web-api-api-design-spec/SKILL.md`。

## 路径与参数

- 路径片段小写 **kebab-case**；**业务主键不放 Path**（列表/筛选用 Query）。
- **GET**：筛选、分页、排序、详情主键用 Query；**写操作**用 Body（JSON）。

## 分页四参（GET 列表强制）

- 固定命名：`page`（从 1）、`limit`（有上限）、`order`（`asc` / `desc`）、`sort`（后端白名单列名，**蛇形**，与 ORM 列名一致）。
- 管理端分页列表默认排序建议：`sort=createdAt` + `order=desc`（即按 `created_at` 倒序），保证新建数据优先展示。
- **实现位置**：`app/routers/deps.py` 中 `get_pagination_params`。
- **`sort` 入参兼容**：允许客户端传与 JSON 一致的小驼峰列名（如 `createdAt`），依赖内用 `app.utils.str_utils.to_snake` 归一为蛇形后再参与排序白名单；仍可直接传蛇形（如 `created_at`）。

## GET 查询参数与响应字段命名一致

- 列表/详情响应体经 `SchemaModel`（`app.schemas.common`）序列化后字段为 **小驼峰**（`alias_generator` + `populate_by_name`）。
- **GET 的 Query 对外名称**须与上述 JSON 字段名一致：多段蛇形字段使用 **`Query(..., alias=to_camel("snake_name"))`**，`to_camel` 来自 `app.utils.str_utils`。
- **主键精确筛选**：对外 Query 名为 **`id`**（与响应主键字段一致），Python 形参可保留 `id_eq` 等内部名，避免与内置 `id` 冲突。
- **与 ORM 保留字同名的筛选**（如列名 `type`）：对外 Query 名为 **`type`**，Python 形参用 `type_eq` 等避免关键字冲突。
- 单词型字段（如 `province`、`code`）`to_camel` 后与蛇形相同，仍建议显式 `alias=to_camel(...)` 以保持风格统一、便于检索替换。
- **可选重构**：同类筛选较多时，可用「仅承载 Query 的 Pydantic 模型 + 与 `SchemaModel` 相同的 `alias_generator`」替代逐字段 `Query`，原则不变。

## GET 参数文档（Swagger）约定

- 为保证 Swagger/OpenAPI 正确展示 Query 参数 `description`，GET 筛选参数优先使用 `Query` 语义声明（逐字段 `Query(...)` 或 `Annotated[FilterDto, Query()]`）。
- 使用 `Annotated[..., Query()]` 时，不要再同时写 `= Query()` 默认值；可使用 `= ...` 或不写默认，避免 FastAPI 断言错误：`Cannot specify FastAPI annotations in Annotated and default value together`。
- 若当前接口仍为 `Depends(FilterDto)` 且 Swagger 未展示筛选参数描述，在本次改动范围内应顺手改为 `Query` 方案（不改变业务语义）。

## 响应与列表项

- 统一 `ApiResult` / `PageResult`；列表项用 `Read` DTO + `model_validate(orm)`，与 ORM 对齐。
- 敏感字段不得出现在读 DTO。
- **新增/修改接口禁止使用 `ApiResult[dict[str, ...]]` 或裸 `dict` 作为最终响应契约**；必须定义明确的响应 DTO（`*Read` / `*Out`），并在 `response_model` 中声明。
- 异步任务类接口（如"创建任务""查询进度"）同样必须有独立响应 DTO（例如 `TaskCreateRead`、`TaskProgressRead`），不得返回无结构字典。

## 响应体字段与 Swagger / OpenAPI

- **嵌套在 `data` 等对象里的响应字段**，Swagger UI 主要展示 JSON Schema 的 **`description`**；仅写 **`Field(..., title="…")`** 时，文档里往往**看不到**中文说明（`title` 映射到 Schema 的 `title`，与 Query 参数侧「靠 `description` 展示」同理）。
- **约定**：凡进入 OpenAPI 的 **Read / 详情等响应 DTO** 字段，须带 **`description="…"`**（与中文 `title` 可同文，或写更细的说明）；`title` 可保留作 Schema 标题或工具链用。
- **Query / Body 入参**：仍以 `description` 为主（见上文「GET 参数文档」）；**响应出参**按本条补齐，避免「外层 `ApiResult` 有说明、内层 `data` 字段无说明」。

## 异步实现约定（允许并推荐）

- 本仓库 API 允许并推荐使用异步实现：路由、依赖、Service、Repository 可使用 `async def`。
- 涉及数据库、文件、网络等 I/O 的流程，优先异步（如 `AsyncSession` + `await`）。
- 纯 CPU 且无 I/O 的小型工具函数可保留 `def`。
- 新增接口或重构时，在不改变 HTTP 契约（路径、Query、响应结构）的前提下，可将同步实现迁移为异步实现。

## 自检（改 API 前过一遍）

- [ ] Path 无业务 `{id}`。
- [ ] GET 列表含 `page` / `limit` / `order` / `sort`，且 `sort` 白名单在 Repository 层有定义。
- [ ] GET 筛选 Query 的 **OpenAPI/URL 参数名**与响应 JSON **小驼峰**一致（含 `id`、`type` 等特殊项按上文）。
- [ ] GET 筛选参数在 Swagger 中可见 `description`（必要时将 `Depends(FilterDto)` 调整为 `Query` 方案）。
- [ ] 列表项符合读 DTO 与 ORM 约定。
- [ ] 响应 `Read`/详情 DTO 字段在 Swagger 中可见中文（字段带 **`description`**，不仅 `title`）。
- [ ] 新增/修改接口返回体已使用明确响应 DTO（禁止 `ApiResult[dict]` 作为最终契约）。

更细的接口形态表见 `.agents/skills/trials-web-api-api-design-spec/SKILL.md`。
