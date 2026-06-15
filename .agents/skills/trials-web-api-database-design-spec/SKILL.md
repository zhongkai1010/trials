---
name: trials-web-api-database-design-spec
description: 表设计：id/时间审计、字段物理顺序、ORM 字段前中文注释、库层不建 ForeignKey、唯一/普通索引与软删除。配 database-mcp-codefirst-guard。 适用于 `trials-web-api/` 目录。
---

# 数据库设计规范（精简）

## 必选与软删

- 必有：`id`、`created_at`、`updated_at`；可选 `created_by`/`updated_by`；软删除与 `SoftDeleteMixin` 对齐（如 `is_deleted`、`deleted_at`）。
- **禁止**在 ORM/DDL 声明 `ForeignKey`；关联靠命名与 Service/CRUD 校验；外键型列可加普通索引。

## 字段顺序（黄金法则）

1. `id`  
2. 业务唯一键（如 `config_key`、`biz_uid`）  
3. 核心业务字段（基础属性 → 内容/存储 → 关联 → 状态）  
4. 审计组（固定顺序）：`created_by` → `updated_by` → `created_at` → `updated_at` →（可选）`deleted_at`  

- 每个 ORM 字段**上一行**中文注释：业务含义，不可省。

## 唯一索引

- 业务全局唯一或防重复；多环境用**组合唯一**（如 `(config_key, env_scope)`）。
- 软删除：唯一索引一般不包含 `deleted_at`/`is_deleted`，避免 NULL 语义坑；规则在评审写清。

## 普通索引

- 建：高频 WHERE、JOIN、ORDER BY+LIMIT、定时扫描条件组合（最左前缀）。
- 慎建：极低选择性单列、大 TEXT 全字段、纯写表盲目堆索引。

## Code First

- 先改 `app/database/models/`，索引写迁移说明；全流程遵守 [database-mcp-codefirst-guard](../trials-web-api-database-mcp-codefirst-guard/SKILL.md)。

## 自检

- [ ] id + 时间字段；字段前中文注释  
- [ ] 审计顺序；无 ForeignKey  
- [ ] 唯一/组合与租户、软删语义一致  
- [ ] 索引对应真实查询路径  
