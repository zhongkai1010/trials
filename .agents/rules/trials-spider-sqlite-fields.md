# trials-spider 数据库 Model 与 Repository 编写规范（字段与物理结构）

适用于 `database/models/` 与 `database/repositories/` 下所有 ORM 相关文件。

> 详细的 Model 编写规范见 `.trae/rules/trials-spider/database-models.md`
> 详细的 Repository 编写规范见 `.trae/rules/trials-spider/database-repositories.md`

## Model 要求

- 继承 `database.model.BaseModel`，自动获得审计字段。
- 类与每个 `Column` 必须加中文注释。
- 必须定义 `__table_args__` 索引。
- 字段顺序：主键 → 业务唯一键 → 核心业务 → 关联/补充 → 状态/标志位。

## Repository 要求

- 继承 `database.repositories.base.BaseRepository`。
- 每个 public 方法必须加完整 docstring（含 Args / Returns）。
- 批量写入优先使用分组或批量写入，避免逐条 commit。