# trials-spider 数据库 Model 编写规范

适用于 `database/models/` 目录下所有 ORM 模型文件。

---

## 一、必须继承 BaseModel

所有 Model 类必须继承 `database.model.BaseModel`，自动获得 `sync_guid` / `is_deleted` / `created_at` / `updated_at` 审计字段，**不需要在子类中重复定义这些字段**。

```python
from database import BaseModel

class CDEAccept(BaseModel):
    ...
```

---

## 二、类与字段必须加中文注释

1. **类**必须有 `"""中文说明"""` 文档字符串，描述表的业务含义。
2. **每个 `Column`** 必须有 `comment="中文说明"`。

```python
class CDEAccept(BaseModel):
    """受理品种表"""  # <-- 类级中文注释

    __tablename__ = "cde_accept"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="自增主键")
    accept_id = Column(String, comment="受理号")
    drug_name = Column(String, comment="药品名称")
```

---

## 三、必须添加 `__table_args__` 索引

每个 Model 必须定义 `__table_args__`，包含必要的索引：

| 索引类型 | 命名规则 | 说明 |
|----------|----------|------|
| 普通索引 | `idx_{表名}_{字段名}` | 用于 WHERE / JOIN 查询字段 |
| 唯一索引 | `uq_{表名}_{字段名}` | 业务唯一键（如 `accept_id`、`registration_number`） |
| 复合索引 | `idx_{表名}_{字段1}_{字段2}` | 多字段联合查询 |
| 复合唯一索引 | `idx_{表名}_unique` | 多字段联合唯一约束 |

```python
__table_args__ = (
    Index("idx_cde_accept_accept_id", "accept_id"),
    Index("uq_cde_accept_acceptid_code", "acceptid_code", unique=True),
    Index("idx_cde_review_supplement_drug_name", "drug_name"),
)
```

**哪些字段必须加索引：**
- 业务唯一键字段 → 唯一索引
- 所有 WHERE 条件常用的查询字段 → 普通索引
- 关联查询的外键字段 → 普通索引

---

## 四、字段顺序规范

新建表的字段按以下顺序排列：

1. **主键** `id`
2. **业务唯一键**（如 `accept_id`、`registration_number`、`name`）
3. **核心业务字段**（名称、类型、分类等）
4. **关联/补充字段**（外键引用、备注等）
5. **状态/标志位**（如 `is_download`、`is_manual`、`is_parsed` 等）

> `sync_guid`、`is_deleted`、`created_at`、`updated_at` 由 BaseModel 自动继承，放在末尾。

---

## 五、完整示例

```python
class TrialStandardInstitution(BaseModel):
    """标准机构表"""

    __tablename__ = "trials_standard_institution"
    __table_args__ = (
        Index("idx_trials_standard_institution_clean_name", "clean_name"),
        Index(
            "idx_trials_standard_institution_name_clean_name_unique",
            "name",
            "clean_name",
            unique=True,
        ),
        Index("idx_trials_standard_institution_region", "country", "province", "city", "district"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment="自增主键")
    name = Column(String, nullable=False, comment="机构名称")
    clean_name = Column(String, comment="清洗后名称")
    aliases = Column(Text, comment="别名列表")
    country = Column(String, comment="国家")
    province = Column(String, comment="省")
    city = Column(String, comment="市")
    district = Column(String, comment="区")
    address = Column(String, comment="地址")
    is_manual = Column(Integer, nullable=False, default=0, comment="是否手动录入")
```
