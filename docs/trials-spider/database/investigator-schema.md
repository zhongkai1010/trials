# 研究者数据库表结构说明

## 📋 数据库概述

**数据库文件**: `data/spider-investigator.db`

**用途**: 存储临床试验研究者的名称汇总数据与标准化研究者信息

**ORM 模型位置**: `database/models/investigator.py`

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
| `trials_investigator_project` | 研究者名称汇总表 | name, clean_name, institution_name, specialty_name, source |
| `trials_investigator` | 标准研究者表 | name, clean_name, institution_name, degree, title |

---

## 📊 trials_investigator_project 表结构

### 表概述

**表名**: `trials_investigator_project`

**用途**: 汇总来自多个数据源的研究者名称原始记录，包含机构关联与专业信息

**ORM 模型**: `TrialInvestigatorName`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 研究者姓名 |
| 3 | `clean_name` | String | - | NULL | 清洗后姓名 |
| 4 | `institution_name` | String | - | NULL | 机构名称 |
| 5 | `institution_clean_name` | String | - | NULL | 清洗后机构名称 |
| 6 | `degree` | String | - | NULL | 学位 |
| 7 | `title` | String | - | NULL | 职称 |
| 8 | `phone` | String | - | NULL | 电话 |
| 9 | `email` | String | - | NULL | 邮箱 |
| 10 | `specialty_name` | String | - | NULL | 专业名称 |
| 11 | `category` | String | - | NULL | 语言分类（cn_pure/eng_pure/cn_eng_mixed） |
| 12 | `source` | String | - | NULL | 来源（cde_trial/ctr_trial） |
| 13 | `third_party_id` | String | - | NULL | 第三方ID |
| 14 | `country` | String | - | NULL | 国家 |
| 15 | `province` | String | - | NULL | 省 |
| 16 | `city` | String | - | NULL | 市 |
| 17 | `district` | String | - | NULL | 区 |
| 18 | `address` | String | - | NULL | 详细地址 |
| 19 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 20 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 21 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 22 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 23 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_investigator_project_clean_name` | clean_name | 普通索引 | 按清洗后姓名查询 |
| `idx_trials_investigator_project_manual_clean_inst` | is_manual, clean_name, institution_clean_name | 联合索引 | 手动标记+清洗姓名+清洗机构组合查询 |
| `idx_trials_investigator_project_institution_clean_name` | institution_clean_name | 普通索引 | 按清洗后机构名称查询 |
| `idx_trials_investigator_project_institution_name` | institution_name | 普通索引 | 按机构名称查询 |
| `idx_trials_investigator_project_manual_id` | is_manual, id | 联合索引 | 手动标记+ID范围扫描 |
| `idx_trials_investigator_project_is_manual` | is_manual | 普通索引 | 按手动标记筛选 |
| `idx_trials_investigator_project_category_manual_id` | category, is_manual, id | 联合索引 | 分类+手动标记+ID范围扫描 |
| `idx_trials_investigator_project_category_id` | category, id | 联合索引 | 分类+ID范围扫描 |
| `idx_trials_investigator_project_name` | name | 普通索引 | 按研究者姓名查询 |
| `uq_trials_investigator_project_name_institution_source_third_party_id` | name, institution_name, source, third_party_id | 唯一索引 | 防止同一来源同一机构同一第三方ID重复录入 |

---

## 📊 trials_investigator 表结构

### 表概述

**表名**: `trials_investigator`

**用途**: 存储经过清洗与标准化后的研究者主数据

**ORM 模型**: `TrialInvestigator`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 研究者姓名 |
| 3 | `clean_name` | String | - | NULL | 清洗后姓名 |
| 4 | `institution_name` | String | - | NULL | 机构名称 |
| 5 | `institution_clean_name` | String | - | NULL | 清洗后机构名称 |
| 6 | `degree` | String | - | NULL | 学位 |
| 7 | `title` | String | - | NULL | 职称 |
| 8 | `phone` | String | - | NULL | 电话 |
| 9 | `email` | String | - | NULL | 邮箱 |
| 10 | `specialty_name` | String | - | NULL | 专业名称 |
| 11 | `aliases` | Text | - | NULL | 别名列表 |
| 12 | `country` | String | - | NULL | 国家 |
| 13 | `province` | String | - | NULL | 省 |
| 14 | `city` | String | - | NULL | 市 |
| 15 | `district` | String | - | NULL | 区 |
| 16 | `address` | String | - | NULL | 详细地址 |
| 17 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 18 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 19 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 20 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 21 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_investigator_institution_clean_name` | institution_clean_name | 普通索引 | 按清洗后机构名称查询 |
| `idx_trials_investigator_institution_name` | institution_name | 普通索引 | 按机构名称查询 |
| `idx_trials_investigator_clean_name` | clean_name | 普通索引 | 按清洗后姓名查询 |
| `idx_trials_investigator_clean_inst` | clean_name, institution_clean_name | 联合索引 | 清洗姓名+清洗机构组合查询 |
| `idx_trials_investigator_is_manual` | is_manual | 普通索引 | 按手动标记筛选 |
| `idx_trials_investigator_name` | name | 普通索引 | 按研究者姓名查询 |
| `uq_trials_investigator_name_institution_name` | name, institution_name | 唯一索引 | 防止同一机构下同名研究者重复 |

---

## 📝 字段详细说明

### trials_investigator_project 关键字段

- **name**: 从各数据源采集的原始研究者姓名，NOT NULL 约束确保每条记录都有姓名
- **clean_name**: 经名称清洗 Worker 处理后的标准化姓名
- **institution_name**: 研究者所属机构名称，与机构表关联的关键字段
- **institution_clean_name**: 清洗后的机构名称，用于与标准机构表匹配
- **degree**: 学位信息，如 `博士`、`硕士`、`学士` 等
- **title**: 职称信息，如 `主任医师`、`副主任医师`、`教授` 等
- **specialty_name**: 专业名称，如 `心血管内科`、`肿瘤科` 等
- **category**: 语言分类，取值为 `cn_pure`（纯中文）、`eng_pure`（纯英文）、`cn_eng_mixed`（中英混合）
- **唯一约束**: 通过 `name + institution_name + source + third_party_id` 四字段组合去重，确保同一研究者在同一来源同一试验中不重复

### trials_investigator 关键字段

- **aliases**: 研究者别名列表，存储格式为 JSON 数组，如 `["张三", "张san"]`
- **institution_name / institution_clean_name**: 研究者所属机构，用于与机构表建立关联
- **唯一约束**: 通过 `name + institution_name` 组合去重，同一机构下同一研究者只保留一条标准记录
- **phone / email**: 联系方式，注意隐私保护

---

## 🔄 数据流程

```
数据采集 → 写入 trials_investigator_project（原始名称记录）
    ↓
名称清洗 → 更新 clean_name、institution_clean_name、category 字段
    ↓
标准化匹配 → 写入 trials_investigator（标准研究者主数据）
```

---

## ⚠️ 注意事项

1. **唯一约束**: `trials_investigator_project` 通过 `name + institution_name + source + third_party_id` 四字段组合去重
2. **唯一约束**: `trials_investigator` 通过 `name + institution_name` 组合去重
3. **软删除**: 使用 `is_deleted` 字段实现软删除，不物理删除记录
4. **同步标识**: `sync_guid` 为 UUID 格式，用于跨系统数据同步时的唯一标识
5. **机构关联**: `institution_name` 和 `institution_clean_name` 为逻辑外键，指向机构表，但未建立物理外键约束
6. **隐私字段**: `phone`、`email` 为敏感信息，查询和导出时需注意脱敏处理
7. **索引丰富**: trials_investigator_project 拥有 10 个索引，是所有名称汇总表中索引最多的，因为研究者匹配涉及姓名+机构双重维度
