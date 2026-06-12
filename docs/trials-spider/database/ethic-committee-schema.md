# 伦理委员会数据库表结构说明

## 📋 数据库概述

**数据库文件**: `data/spider-ethic.db`

**用途**: 存储临床试验伦理委员会的审批汇总数据与标准化伦理委员会信息

**ORM 模型位置**: `database/models/ethic_committee.py`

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
| `trials_ethic_committee_approval` | 伦理委员会审批汇总表 | name, clean_name, approval_date, approval_number, source |
| `trials_ethic_committee` | 标准伦理委员会表 | name, clean_name, province, city, contacts |

---

## 📊 trials_ethic_committee_approval 表结构

### 表概述

**表名**: `trials_ethic_committee_approval`

**用途**: 汇总来自多个数据源的伦理委员会审批记录，包含批件号、审查结论等信息

**ORM 模型**: `TrialEthicCommitteeApproval`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 伦理委员会名称 |
| 3 | `clean_name` | String | - | NULL | 清洗后名称 |
| 4 | `approval_date` | String | - | NULL | 批准日期 |
| 5 | `review_conclusion` | String | - | NULL | 审查结论 |
| 6 | `approval_number` | String | - | NULL | 批件号 |
| 7 | `contact_name` | String | - | NULL | 联系人 |
| 8 | `contact_phone` | String | - | NULL | 联系电话 |
| 9 | `contact_email` | String | - | NULL | 联系邮箱 |
| 10 | `contact_address` | String | - | NULL | 联系地址 |
| 11 | `category` | String | - | NULL | 语言分类（cn_pure/eng_pure/cn_eng_mixed） |
| 12 | `source` | String | - | NULL | 来源（cde_trial/ctr_trial） |
| 13 | `third_party_id` | String | - | NULL | 第三方ID（关联试验登记号） |
| 14 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 15 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 16 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 17 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 18 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_ethic_committee_approval_name` | name | 普通索引 | 按伦理委员会名称查询 |
| `idx_trials_ethic_committee_approval_category_manual_id` | category, is_manual, id | 联合索引 | 分类+手动标记+ID范围扫描 |
| `idx_trials_ethic_committee_approval_manual_id` | is_manual, id | 联合索引 | 手动标记+ID范围扫描 |
| `idx_trials_ethic_committee_approval_manual_clean_name` | is_manual, clean_name | 联合索引 | 手动标记+清洗名称组合查询 |
| `uq_trials_ethic_committee_approval_name_third_party_id_source` | name, third_party_id, source | 唯一索引 | 防止同一来源同一第三方ID重复录入 |

---

## 📊 trials_ethic_committee 表结构

### 表概述

**表名**: `trials_ethic_committee`

**用途**: 存储经过清洗与标准化后的伦理委员会主数据

**ORM 模型**: `TrialEthicCommittee`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name` | String | NOT NULL | - | 伦理委员会名称 |
| 3 | `clean_name` | String | - | NULL | 清洗后名称 |
| 4 | `aliases` | Text | - | NULL | 别名列表 |
| 5 | `province` | String | - | NULL | 省 |
| 6 | `city` | String | - | NULL | 市 |
| 7 | `district` | String | - | NULL | 区 |
| 8 | `address` | String | - | NULL | 地址 |
| 9 | `contacts` | Text | - | NULL | 联系人JSON数组 |
| 10 | `is_manual` | Integer | NOT NULL | 0 | 是否手动录入（0=自动，1=手动） |
| 11 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 12 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 13 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 14 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_trials_ethic_committee_clean_name` | clean_name | 普通索引 | 按清洗后名称查询 |
| `idx_trials_ethic_committee_manual_id` | is_manual, id | 联合索引 | 手动标记+ID范围扫描 |
| `uq_trials_ethic_committee_name_clean_name` | name, clean_name | 唯一索引 | 防止名称+清洗名称重复 |

---

## 📝 字段详细说明

### trials_ethic_committee_approval 关键字段

- **name**: 从各数据源采集的原始伦理委员会名称，NOT NULL 约束确保每条记录都有名称
- **clean_name**: 经名称清洗 Worker 处理后的标准化名称
- **approval_date**: 伦理委员会批准日期，字符串格式存储
- **review_conclusion**: 审查结论，如 `同意`、`修改后同意`、`不同意` 等
- **approval_number**: 伦理批件号，为伦理审批的唯一编号
- **contact_name/phone/email/address**: 伦理委员会联系方式，从审批记录中提取
- **third_party_id**: 关联试验登记号，用于与具体试验建立关联
- **category**: 语言分类，取值为 `cn_pure`（纯中文）、`eng_pure`（纯英文）、`cn_eng_mixed`（中英混合）

### trials_ethic_committee 关键字段

- **aliases**: 伦理委员会别名列表，存储格式为 JSON 数组
- **contacts**: 联系人信息，存储格式为 JSON 数组，每个元素包含姓名、电话、邮箱等字段
- **province/city/district**: 区域信息，用于地理分布统计与区域匹配

---

## 🔄 数据流程

```
数据采集 → 写入 trials_ethic_committee_approval（审批记录）
    ↓
名称清洗 → 更新 clean_name、category 字段
    ↓
标准化匹配 → 写入 trials_ethic_committee（标准伦理委员会主数据）
```

---

## ⚠️ 注意事项

1. **唯一约束**: `trials_ethic_committee_approval` 通过 `name + third_party_id + source` 组合去重
2. **唯一约束**: `trials_ethic_committee` 通过 `name + clean_name` 组合去重
3. **软删除**: 使用 `is_deleted` 字段实现软删除，不物理删除记录
4. **同步标识**: `sync_guid` 为 UUID 格式，用于跨系统数据同步时的唯一标识
5. **contacts 字段**: 为 JSON 数组格式，解析时需处理可能的 JSON 解析错误
6. **审批与标准表关系**: 审批汇总表记录每次审批事件，标准表为去重后的伦理委员会主数据
