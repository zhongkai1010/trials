# 机构数据库表结构说明

## 📋 数据库概述

**数据库文件**: `data/spider-institution.db`

**用途**: 存储临床试验机构的名称汇总数据、标准化机构信息及名称相似度匹配结果

**ORM 模型位置**: `database/models/institution.py`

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
| `trials_institution_name` | 机构名称汇总表 | name, clean_name, category, source, third_party_id |
| `trials_institution` | 标准机构表 | name, clean_name, country, province, city |
| `trials_institution_similarity` | 机构名称相似度表 | source_name, target_aliase_name, target_name, similarity |

---

## 📊 trials_institution_name 表结构

### 表概述

**表名**: `trials_institution_name`

**用途**: 汇总来自多个数据源的机构名称原始记录，用于名称清洗与标准化匹配

**ORM 模型**: `TrialInstitutionName`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 机构名称 |
| 3 | `clean_name` | String | - | NULL | 清洗后名称 |
| 4 | `category` | String | - | NULL | 语言分类（cn_pure/eng_pure/cn_eng_mixed） |
| 5 | `country` | String | - | NULL | 国家 |
| 6 | `province` | String | - | NULL | 省 |
| 7 | `city` | String | - | NULL | 市 |
| 8 | `district` | String | - | NULL | 区 |
| 9 | `address` | String | - | NULL | 地址 |
| 10 | `source` | String | - | NULL | 来源（cde_trial/ctr_trial） |
| 11 | `third_party_id` | String | - | NULL | 第三方ID |
| 12 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 13 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 14 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 15 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 16 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_institution_name_category` | category | 普通索引 | 按语言分类筛选 |
| `idx_trials_institution_name_category_manual_id` | category, is_manual, id | 联合索引 | 分类+手动标记+ID范围扫描 |
| `idx_trials_institution_name_category_manual_clean` | category, is_manual, clean_name | 联合索引 | 分类+手动标记+清洗名称组合查询 |
| `idx_trials_institution_name_source` | source | 普通索引 | 按数据来源筛选 |
| `idx_trials_institution_name_third_party_id` | third_party_id | 普通索引 | 按第三方ID查询 |
| `idx_trials_institution_name_unique` | name, third_party_id, source | 唯一索引 | 防止同一来源同一第三方ID重复录入 |

---

## 📊 trials_institution 表结构

### 表概述

**表名**: `trials_institution`

**用途**: 存储经过清洗与标准化后的机构主数据

**ORM 模型**: `TrialInstitution`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 机构名称 |
| 3 | `clean_name` | String | - | NULL | 清洗后名称 |
| 4 | `aliases` | Text | - | NULL | 别名列表 |
| 5 | `country` | String | - | NULL | 国家 |
| 6 | `province` | String | - | NULL | 省 |
| 7 | `city` | String | - | NULL | 市 |
| 8 | `district` | String | - | NULL | 区 |
| 9 | `address` | String | - | NULL | 地址 |
| 10 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 11 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 12 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 13 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 14 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_institution_clean_name` | clean_name | 普通索引 | 按清洗后名称查询 |
| `idx_trials_institution_name_clean_name_unique` | name, clean_name | 唯一索引 | 防止名称+清洗名称重复 |
| `idx_trials_institution_region` | country, province, city, district | 联合索引 | 按区域组合查询 |

---

## 📊 trials_institution_similarity 表结构

### 表概述

**表名**: `trials_institution_similarity`

**用途**: 存储机构名称之间的相似度计算结果，用于辅助名称匹配与去重决策

**ORM 模型**: `TrialInstitutionSimilarity`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `source_name` | String | NOT NULL | - | 源名称 |
| 3 | `source_name_len` | Integer | - | NULL | 源名称长度 |
| 4 | `source_province` | String | - | NULL | 源省份 |
| 5 | `source_city` | String | - | NULL | 源城市 |
| 6 | `source_district` | String | - | NULL | 源区县 |
| 7 | `target_aliase_name` | String | NOT NULL | - | 目标别名（匹配到的标准 clean_name/alias） |
| 8 | `target_aliase_name_len` | Integer | - | NULL | 目标别名长度 |
| 9 | `target_province` | String | - | NULL | 目标省份 |
| 10 | `target_city` | String | - | NULL | 目标城市 |
| 11 | `target_district` | String | - | NULL | 目标区县 |
| 12 | `similarity` | Float | - | NULL | 相似度 |
| 13 | `source` | String | - | NULL | 来源 |
| 14 | `third_party_id` | String | - | NULL | 第三方ID |
| 15 | `target_name` | String(512) | - | NULL | 目标标准机构名称（trials_institution.name） |
| 16 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 17 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 18 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 19 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_institution_similarity_source_name` | source_name | 普通索引 | 按源名称查询 |
| `idx_trials_institution_similarity_target_name` | target_name | 普通索引 | 按标准机构 name 查询 |
| `idx_trials_institution_similarity_target_aliase_name` | target_aliase_name | 普通索引 | 按目标别名查询 |
| `idx_trials_institution_similarity_third_party_id` | third_party_id | 普通索引 | 按第三方ID查询 |

---

## 📝 字段详细说明

### trials_institution_name 关键字段

- **name**: 从各数据源采集的原始机构名称，NOT NULL 约束确保每条记录都有名称
- **clean_name**: 经名称清洗 Worker 处理后的标准化名称，用于后续匹配
- **category**: 语言分类，取值为 `cn_pure`（纯中文）、`eng_pure`（纯英文）、`cn_eng_mixed`（中英混合），决定清洗策略
- **source**: 数据来源标识，如 `cde_trial`（CDE 试验）、`ctr_trial`（CTR 试验）

### trials_institution 关键字段

- **aliases**: 机构别名列表，存储格式为 JSON 数组，如 `["XX医院", "XX大学附属医院"]`
- **country/province/city/district**: 区域信息，用于地理分布统计与区域匹配

### trials_institution_similarity 关键字段

- **source_name / target_aliase_name**: 相似度比较的源名称与匹配 alias，target_aliase_name 为 NOT NULL
- **source_name_len / target_aliase_name_len**: 名称长度，用于快速过滤长度差异过大的名称对
- **source_province/city/district 与 target_province/city/district**: 源与目标的区域信息，用于区域一致性辅助判断
- **similarity**: 相似度分数，Float 类型，取值范围 0.0~1.0，值越大表示越相似
- **target_name**: 关联 `trials_institution.name`，表示匹配到的标准机构主名称

---

## 🔄 数据流程

```
数据采集 → 写入 trials_institution_name（原始名称记录）
    ↓
名称清洗 → 更新 clean_name、category 字段
    ↓
相似度计算 → 写入 trials_institution_similarity（名称相似度结果）
    ↓
标准化匹配 → 写入 trials_institution（标准机构主数据）
```

---

## ⚠️ 注意事项

1. **唯一约束**: `trials_institution_name` 通过 `name + third_party_id + source` 组合去重（索引名以 `idx_` 开头但标记为 unique）
2. **唯一约束**: `trials_institution` 通过 `name + clean_name` 组合去重
3. **软删除**: 使用 `is_deleted` 字段实现软删除，不物理删除记录
4. **同步标识**: `sync_guid` 为 UUID 格式，用于跨系统数据同步时的唯一标识
5. **相似度表无唯一约束**: `trials_institution_similarity` 表没有唯一约束，同一对名称可能存在多条相似度记录（来自不同来源或不同计算批次）
6. **target_name 关联**: `target_name` 为逻辑外键，指向 `trials_institution.name`；旧库在 `create_tables()` 时会自动重命名列并将历史 uid 回填为 name
