# 企业数据库表结构说明

## 📋 数据库概述

**数据库文件**: `data/spider-company.db`

**用途**: 存储临床试验相关企业的名称汇总数据与标准化企业信息

**ORM 模型位置**: `database/models/company.py`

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
| `trials_company_name` | 企业名称汇总表 | name, clean_name, category, source, third_party_id |
| `trials_company` | 标准企业表 | name, clean_name, category, license_number, match_status |

---

## 📊 trials_company_name 表结构

### 表概述

**表名**: `trials_company_name`

**用途**: 汇总来自多个数据源的企业名称原始记录，用于名称清洗与标准化匹配

**ORM 模型**: `TrialCompanyName`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 企业名称 |
| 3 | `clean_name` | String | - | NULL | 清洗后名称 |
| 4 | `category` | String | - | NULL | 语言分类（cn_pure/eng_pure/cn_eng_mixed） |
| 5 | `country` | String | - | NULL | 国家 |
| 6 | `province` | String | - | NULL | 省 |
| 7 | `city` | String | - | NULL | 市 |
| 8 | `district` | String | - | NULL | 区 |
| 9 | `address` | String | - | NULL | 地址 |
| 10 | `event_date` | String | - | NULL | 事件日期 |
| 11 | `event_summary` | String | - | NULL | 事件摘要 |
| 12 | `source` | String | - | NULL | 来源（cde/cde_trial/ctr_trial/cfdi） |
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
| `idx_trials_company_name_name` | name | 普通索引 | 按企业名称查询 |
| `idx_trials_company_name_clean_name` | clean_name | 普通索引 | 按清洗后名称查询 |
| `idx_trials_company_name_category` | category | 普通索引 | 按语言分类筛选 |
| `idx_trials_company_name_is_manual` | is_manual | 普通索引 | 按手动标记筛选 |
| `idx_trials_company_name_source` | source | 普通索引 | 按数据来源筛选 |
| `idx_trials_company_name_third_party_id` | third_party_id | 普通索引 | 按第三方ID查询 |
| `idx_trials_company_name_category_is_manual` | category, is_manual | 联合索引 | 按分类+手动标记组合筛选 |
| `idx_trials_company_name_category_manual_id` | category, is_manual, id | 联合索引 | 分类+手动标记+ID范围扫描 |
| `idx_trials_company_name_is_manual_id` | is_manual, id | 联合索引 | 手动标记+ID范围扫描 |
| `idx_trials_company_name_is_manual_clean_name` | is_manual, clean_name | 联合索引 | 手动标记+清洗名称组合查询 |
| `uq_trials_company_name_name_third_party_id_source` | name, third_party_id, source | 唯一索引 | 防止同一来源同一第三方ID重复录入 |

---

## 📊 trials_company 表结构

### 表概述

**表名**: `trials_company`

**用途**: 存储经过清洗与标准化后的企业主数据，包含许可证信息与 NMPA 匹配状态

**ORM 模型**: `TrialCompany`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 企业名称 |
| 3 | `clean_name` | String | - | NULL | 清洗后名称 |
| 4 | `category` | String | - | NULL | 语言分类（cn_pure/eng_pure/cn_eng_mixed） |
| 5 | `aliases` | Text | - | NULL | 别名列表 |
| 6 | `country` | String | - | NULL | 国家 |
| 7 | `province` | String | - | NULL | 省 |
| 8 | `city` | String | - | NULL | 市 |
| 9 | `district` | String | - | NULL | 区 |
| 10 | `address` | String | - | NULL | 地址 |
| 11 | `license_number` | String | - | NULL | 许可证编号 |
| 12 | `unified_social_credit_code` | String | - | NULL | 统一社会信用代码 |
| 13 | `classification_code` | String | - | NULL | 分类码 |
| 14 | `legal_representative` | String | - | NULL | 法定代表人 |
| 15 | `enterprise_principal` | String | - | NULL | 企业负责人 |
| 16 | `quality_principal` | String | - | NULL | 质量负责人 |
| 17 | `production_principal` | String | - | NULL | 生产负责人 |
| 18 | `quality_authorized_person` | String | - | NULL | 质量受权人 |
| 19 | `production_scope` | Text | - | NULL | 生产范围 |
| 20 | `issuing_authority` | String | - | NULL | 发证机关 |
| 21 | `valid_until` | String | - | NULL | 有效期至 |
| 22 | `issue_date` | String | - | NULL | 发证日期 |
| 23 | `remarks` | Text | - | NULL | 备注 |
| 24 | `license_status` | String | - | NULL | 许可证状态 |
| 25 | `match_status` | Integer | NOT NULL | 0 | NMPA匹配状态（0=未匹配，1=已匹配） |
| 26 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 27 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 28 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 29 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 30 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_company_name` | name | 普通索引 | 按企业名称查询 |
| `idx_trials_company_clean_name` | clean_name | 普通索引 | 按清洗后名称查询 |
| `idx_trials_company_category` | category | 普通索引 | 按语言分类筛选 |
| `idx_trials_company_is_manual` | is_manual | 普通索引 | 按手动标记筛选 |
| `idx_trials_company_match_status` | match_status | 普通索引 | 按NMPA匹配状态筛选 |
| `idx_trials_company_cn_match_pending` | category, is_manual, match_status | 联合索引 | 中文分类待匹配记录查询 |
| `idx_trials_company_cn_match_pending_id` | category, is_manual, match_status, id | 联合索引 | 中文分类待匹配记录范围扫描 |
| `idx_trials_company_region` | country, province, city, district | 联合索引 | 按区域组合查询 |
| `uq_trials_company_name_clean_name` | name, clean_name | 唯一索引 | 防止名称+清洗名称重复 |

---

## 📝 字段详细说明

### trials_company_name 关键字段

- **name**: 从各数据源采集的原始企业名称，NOT NULL 约束确保每条记录都有名称
- **clean_name**: 经名称清洗 Worker 处理后的标准化名称，用于后续匹配
- **category**: 语言分类，取值为 `cn_pure`（纯中文）、`eng_pure`（纯英文）、`cn_eng_mixed`（中英混合），决定清洗策略
- **source**: 数据来源标识，如 `cde`（CDE 公示）、`cde_trial`（CDE 试验）、`ctr_trial`（CTR 试验）、`cfdi`（CFDI 备案）
- **third_party_id**: 第三方系统中的唯一标识，与 source 配合用于去重
- **is_manual**: 标记是否为手动录入数据，手动数据在清洗流程中优先级更高

### trials_company 关键字段

- **aliases**: 企业别名列表，存储格式为 JSON 数组，如 `["XX制药", "XX药业集团"]`
- **license_number**: 药品生产许可证编号
- **unified_social_credit_code**: 统一社会信用代码，18位
- **match_status**: NMPA 匹配状态，0 表示尚未与 NMPA 数据库匹配，1 表示已匹配
- **production_scope**: 生产范围文本，可能包含多个生产许可项

---

## 🔄 数据流程

```
数据采集 → 写入 trials_company_name（原始名称记录）
    ↓
名称清洗 → 更新 clean_name、category 字段
    ↓
标准化匹配 → 写入 trials_company（标准企业主数据）
    ↓
NMPA 匹配 → 更新 match_status 及许可证相关字段
```

---

## ⚠️ 注意事项

1. **唯一约束**: `trials_company_name` 通过 `name + third_party_id + source` 组合去重，同一来源同一第三方ID不会重复录入
2. **唯一约束**: `trials_company` 通过 `name + clean_name` 组合去重
3. **软删除**: 使用 `is_deleted` 字段实现软删除，不物理删除记录
4. **同步标识**: `sync_guid` 为 UUID 格式，用于跨系统数据同步时的唯一标识
5. **许可证字段**: `license_number`、`unified_social_credit_code` 等字段来自 NMPA 匹配结果，匹配前为空
