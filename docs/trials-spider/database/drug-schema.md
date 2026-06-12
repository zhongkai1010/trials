# 药品数据库表结构说明

## 📋 数据库概述

**数据库文件**: `data/spider-drug.db`

**用途**: 存储临床试验相关药品的名称汇总数据与标准化药品信息

**ORM 模型位置**: `database/models/drug.py`

**BaseModel 继承字段**（所有表均包含）:

| 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识（UUID） |
| `is_deleted` | Integer | NOT NULL | 0 | 是否删除（0=未删除，1=已删除） |
| `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间（自动更新） |

---

## 📁 表结构总览

| 表名 | 用途 | 主要字段 |
| --- | --- | --- |
| `trials_drug_name` | 药品名称汇总表 | name, clean_name, drug_type, source, third_party_id |
| `trials_drug` | 标准药品表 | name, clean_name, drug_type, dosage_form, specification |

---

## 📊 trials_drug_name 表结构

### 表概述

**表名**: `trials_drug_name`

**用途**: 汇总来自多个数据源的药品名称原始记录，用于名称清洗与标准化匹配

**ORM 模型**: `TrialDrugName`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 药品名称 |
| 3 | `clean_name` | String | - | NULL | 清洗后名称 |
| 4 | `drug_type` | String | - | NULL | 药品类型（中药/化药/生物制品） |
| 5 | `dosage_form` | String | - | NULL | 剂型 |
| 6 | `specification` | String | - | NULL | 规格 |
| 7 | `registration_class` | String | - | NULL | 注册分类 |
| 8 | `company_name` | String | - | NULL | 企业名称（申请单位/注册申请人/上市许可持有人等） |
| 9 | `category` | String | - | NULL | 语言分类（cn_pure/eng_pure/cn_eng_mixed） |
| 10 | `event_date` | String | - | NULL | 事件日期 |
| 11 | `event_summary` | Text | - | NULL | 事件摘要 |
| 12 | `source` | String | - | NULL | 来源（cde/cde_trial） |
| 13 | `third_party_id` | String | - | NULL | 第三方ID |
| 14 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 15 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 16 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 17 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 18 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_drug_name_name` | name | 普通索引 | 按药品名称查询 |
| `uq_trials_drug_name_name_third_party_id_source` | name, third_party_id, source | 唯一索引 | 防止同一来源同一第三方ID重复录入 |

---

## 📊 trials_drug 表结构

### 表概述

**表名**: `trials_drug`

**用途**: 存储经过清洗与标准化后的药品主数据

**ORM 模型**: `TrialDrug`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 药品名称 |
| 3 | `clean_name` | String | - | NULL | 清洗后名称 |
| 4 | `aliases` | Text | - | NULL | 别名列表 |
| 5 | `drug_type` | String | - | NULL | 药品类型（中药/化药/生物制品） |
| 6 | `dosage_form` | String | - | NULL | 剂型 |
| 7 | `specification` | String | - | NULL | 规格 |
| 8 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 9 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 10 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 11 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 12 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_drug_clean_name` | clean_name | 普通索引 | 按清洗后名称查询 |
| `uq_trials_drug_name_clean_name` | name, clean_name | 唯一索引 | 防止名称+清洗名称重复 |

---

## 📝 字段详细说明

### trials_drug_name 关键字段

- **name**: 从各数据源采集的原始药品名称，NOT NULL 约束确保每条记录都有名称
- **clean_name**: 经名称清洗 Worker 处理后的标准化名称，用于后续匹配
- **drug_type**: 药品类型分类，取值为 `中药`、`化药`、`生物制品`
- **company_name**: 关联企业名称，可能为申请单位、注册申请人或上市许可持有人等不同角色
- **category**: 语言分类，取值为 `cn_pure`（纯中文）、`eng_pure`（纯英文）、`cn_eng_mixed`（中英混合），决定清洗策略
- **source**: 数据来源标识，如 `cde`（CDE 公示）、`cde_trial`（CDE 试验）
- **event_summary**: 事件摘要，使用 Text 类型存储较长的摘要信息

### trials_drug 关键字段

- **aliases**: 药品别名列表，存储格式为 JSON 数组，如 `["阿司匹林", "乙酰水杨酸"]`
- **drug_type**: 与 trials_drug_name 中含义一致，标准化后的药品类型
- **dosage_form**: 剂型信息，如 `片剂`、`胶囊剂`、`注射液` 等
- **specification**: 药品规格，如 `100mg`、`0.5g*24片/盒` 等

---

## 🔄 数据流程

```
数据采集 → 写入 trials_drug_name（原始名称记录）
    ↓
名称清洗 → 更新 clean_name、category 字段
    ↓
标准化匹配 → 写入 trials_drug（标准药品主数据）
```

---

## ⚠️ 注意事项

1. **唯一约束**: `trials_drug_name` 通过 `name + third_party_id + source` 组合去重
2. **唯一约束**: `trials_drug` 通过 `name + clean_name` 组合去重
3. **软删除**: 使用 `is_deleted` 字段实现软删除，不物理删除记录
4. **同步标识**: `sync_guid` 为 UUID 格式，用于跨系统数据同步时的唯一标识
5. **索引较少**: trials_drug_name 仅在 name 和唯一约束上建索引，查询时注意利用索引覆盖
