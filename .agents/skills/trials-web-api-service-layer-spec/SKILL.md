---
name: trials-web-api-service-layer-spec
description: Service 用例校验与编排；多步骤用 # region；Repository 单表与可复用查询；批量外键 ID 用 Repository 的 count_not_deleted_*_by_ids；避免双重复校验与双提交。 适用于 `trials-web-api/` 目录。
---

# Service 与 Repository（精简）

Service 文件命名、docstring、函数体内单行注释等硬约束见
[`.agents/rules/trials-web-api-services-style.md`](../../rules/trials-web-api-services-style.md)。

Repository 文件命名、继承 `BaseRepository`、方法排序与注释等硬约束见
[`.agents/rules/trials-web-api-repositories-style.md`](../../rules/trials-web-api-repositories-style.md)。

## 核心目标

- **高内聚低耦合**：Repository 只关心数据访问，Service 只关心业务用例编排。  
- **能复用尽量复用**：重复 SQL、重复 where 条件、重复批量逻辑优先沉淀 Repository 公共方法。  
- **流程可读**：Service 函数内部必须能一眼看出完整应用操作步骤（校验 -> 查询 -> 写库 -> 汇总）。

## Repository（`app/database/repositories/`）

- **做**：单表增删改查、过滤/排序/分页、可复用统计；可提供“无提交版本”供 Service 统一事务。  
- **慎做**：跨聚合编排、长业务规则链；`raise ValueError` 多为存量或防御，新代码优先上移到 Service。  
- **查无**：倾向返回 `None`/空列表。  
- **禁止新增**：在 Repository 写业务语义文案（如“XX不存在/XX非法”）并直接决定接口语义。

## Service（`app/services/`）

- **做**：存在性/唯一性/状态机、跨表顺序、多 Repository 组合、稳定 `ValueError` 文案。  
- **事务**：与 Repository 已有 `commit` 策略**单一路径**，避免 Service 再提交同一批。  
- **批量外键 ID**：主实体在 Service `get_*` 校验；从表 ID **去重**后，用从表所属 Repository 的 **`count_not_deleted_*_by_ids`** 与 `len(ids)` 比对，不等则 `ValueError`；禁止 Service N 次点查（除非特殊性能需求）。写库再调纯 Repository 方法。  
- **flush**：关联写入前若有 pending ORM 行，Repository 在重算计数前需 `flush()`（见角色分配用户等实现）。  
- **多步骤编排**：单函数内存在**明确先后步骤**（多表 `update`、软删后再汇总、校验→写库→`commit` 等）时，用 **`# region 步骤n: 简述`** … **`# endregion`** 分块，步骤编号与执行顺序一致，简述写清「做什么」不写实现细节。简单透传或十余行内的单路径逻辑不必强行分块。  
- **文档字符串**：对外或编排用 Service 函数使用三引号 docstring，与 `dictionary_item_service` 对齐：**「功能说明：」** 下用 `-` 列表写业务规则、数据前提、写库/事务副作用；需要时补 **Args / Returns / Raises**（类型与参数名与签名一致）。模块级私有辅助 `_foo` 可只写一行或省略。  
- **禁止新增**：在 Service 直接写 `select/update/delete`（除特殊临时兜底并附 `# TODO(service-layer-spec)`）。  
- **推荐模式**：Service 做 `ids` 归一化、业务校验、步骤编排、结果组装；Repository 做 SQL 与 `rowcount` 返回。

## Router

- HTTP、DTO、依赖；调 Service（推荐）或约定的薄 Repository 透传（存量）。

## 决策速查

- 资源是否存在：`Service` 前置校验。  
- 唯一/内置/状态：`Service`。  
- 单表按主键更新：`Repository`。  
- 中间表批量写入：`Repository` 实现，`Service` 编排。  
- 批量 ID 全有效：`Service` 比对 + `Repository count`。

## 存量概要（迁移时搜 `TODO(service-layer-spec)`）

- **已对齐主链**：`role_service` + `sys_role` / `sys_menu` Repository；`user_service` + `sys_user` Repository。  
- **待收敛**：`menu_service`/`sys_menu` Repository 重复「不存在」；`sys_config`、`dictionary_*`、`captcha` 等与对应 Repository 的校验归属；`trials_*_service` 视复杂度再拆。

## Agent 约定

1. 新功能：先定 Service 用例与校验，再补 Repository。  
2. 改存量：不确定是否删 Repository 校验时加 `# TODO(service-layer-spec): ...`，不擅自大范围删行为。  
3. 评审：标出「仅 Repository 抛错、Service 未校验」的对外入口。  
4. 改 Service 时优先做“SQL 下沉”：先补 Repository 方法，再把 Service 中直写 SQL 替换为 Repository 调用，最后保持步骤注释完整。

相关：[trials-web-api-fastapi-structure-guard](../trials-web-api-fastapi-structure-guard/SKILL.md)、[trials-web-api-api-design-spec](../trials-web-api-api-design-spec/SKILL.md)、[trials-web-api-logging-observability-spec](../trials-web-api-logging-observability-spec/SKILL.md)。
