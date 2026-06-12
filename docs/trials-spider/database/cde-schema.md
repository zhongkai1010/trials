# CDE 药品审评数据库表结构说明

## 📋 数据库概述

**数据库文件**: `data/spider-cde.db`

**用途**: 存储 CDE（国家药品监督管理局药品审评中心）的受理、审评、公示、登记等业务数据

**ORM 模型位置**: `database/models/cde.py`

**基类**: 所有表继承 `BaseModel`，自动包含审计字段（`sync_guid`、`is_deleted`、`created_at`、`updated_at`）

---

## 📁 表结构总览

| 序号 | 表名 | 用途 | 业务唯一键 |
| ---- | ---- | ---- | ---------- |
| 1 | `cde_accept` | 受理品种表 | `acceptid_code` |
| 2 | `cde_accept_review` | 审评进度表 | `acceptid_code` |
| 3 | `cde_review_new` | 新报品种公示表 | `accept_id` |
| 4 | `cde_review_supplement` | 补充申请公示表 | `accept_id` |
| 5 | `cde_review_direct` | 直接审批公示表 | `accept_id` |
| 6 | `cde_communication` | 沟通交流表 | `application_number` |
| 7 | `cde_priority` | 优先审评表 | `prid_code` |
| 8 | `cde_breakthrough` | 突破性治疗表 | `bcnid_code` |
| 9 | `cde_problem` | 共性问题公示表 | `id_code` |
| 10 | `cde_default` | 临床试验默示许可表 | `nid_code` |
| 11 | `cde_market_drug` | 上市药品目录表 | `acceptid_code` |
| 12 | `cde_consultation` | 附条件批准公示表 | `variety_name + indication` |
| 13 | `cde_material_api` | 原料药登记列表表 | `registration_number` |
| 14 | `cde_material_certificate` | 药用辅料登记列表表 | `registration_number` |
| 15 | `cde_material_package` | 药包材登记列表表 | `registration_number` |
| 16 | `cde_chemical_drug` | 中国上市化学药品目录表 | `id_code` |
| 17 | `cde_timeline_accept` | 受理号时间线表 | — |
| 18 | `cde_timeline_company` | 企业时间线表 | — |

---

## 🔧 审计字段（所有表共有）

所有表继承 `BaseModel`，自动包含以下字段：

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| — | `sync_guid` | VARCHAR(36) | NOT NULL, UNIQUE | uuid4() | 同步唯一标识（UUID） |
| — | `is_deleted` | INTEGER | NOT NULL | 0 | 是否删除（0=否，1=是） |
| — | `created_at` | DATETIME | — | CURRENT_TIMESTAMP | 创建时间 |
| — | `updated_at` | DATETIME | — | CURRENT_TIMESTAMP | 更新时间（自动维护） |

---

## 📊 cde_accept — 受理品种表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `acceptid_code` | VARCHAR | UNIQUE | NULL | CDE 受理侧编码 |
| 3 | `accept_id` | VARCHAR | — | NULL | 受理号 |
| 4 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 5 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 6 | `application_type` | VARCHAR | — | NULL | 申请类型 |
| 7 | `registration_class` | VARCHAR | — | NULL | 注册分类 |
| 8 | `company_name` | VARCHAR | — | NULL | 企业名称 |
| 9 | `acceptance_date` | VARCHAR | — | NULL | 承办日期 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_accept_accept_id` | 普通 | `accept_id` |
| `uq_cde_accept_acceptid_code` | 唯一 | `acceptid_code` |

---

## 📊 cde_accept_review — 审评进度表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `acceptid_code` | VARCHAR | UNIQUE | NULL | CDE 受理侧编码 |
| 3 | `accept_id` | VARCHAR | — | NULL | 受理号 |
| 4 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 5 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 6 | `application_type` | VARCHAR | — | NULL | 申请类型 |
| 7 | `registration_class` | VARCHAR | — | NULL | 注册分类 |
| 8 | `company_name` | VARCHAR | — | NULL | 企业名称 |
| 9 | `acceptance_date` | VARCHAR | — | NULL | 承办日期 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_accept_review_accept_id` | 普通 | `accept_id` |
| `idx_cde_accept_review_acceptance_date` | 普通 | `acceptance_date` |
| `idx_cde_accept_review_application_type` | 普通 | `application_type` |
| `idx_cde_accept_review_company_name` | 普通 | `company_name` |
| `idx_cde_accept_review_created_at` | 普通 | `created_at` |
| `idx_cde_accept_review_drug_name` | 普通 | `drug_name` |
| `idx_cde_accept_review_drug_type` | 普通 | `drug_type` |
| `idx_cde_accept_review_registration_class` | 普通 | `registration_class` |
| `idx_cde_accept_review_updated_at` | 普通 | `updated_at` |
| `uq_cde_accept_review_acceptid_code` | 唯一 | `acceptid_code` |

---

## 📊 cde_review_new — 新报品种公示表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `accept_id` | VARCHAR | UNIQUE | NULL | 受理号 |
| 3 | `acceptid_code` | VARCHAR | — | NULL | CDE 受理侧编码 |
| 4 | `company_name` | VARCHAR | — | NULL | 企业名称 |
| 5 | `acceptance_date` | VARCHAR | — | NULL | 承办日期 |
| 6 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 7 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 8 | `center_entry_time` | VARCHAR | — | NULL | 进入中心时间 |
| 9 | `review_status` | VARCHAR | — | NULL | 审评状态 |
| 10 | `pharmacology_toxicology` | VARCHAR | — | NULL | 药理毒理 |
| 11 | `clinical` | VARCHAR | — | NULL | 临床 |
| 12 | `pharmacy` | VARCHAR | — | NULL | 药学 |
| 13 | `statistics` | VARCHAR | — | NULL | 统计 |
| 14 | `clinical_pharmacology` | VARCHAR | — | NULL | 临床药理 |
| 15 | `compliance` | VARCHAR | — | NULL | 合规 |
| 16 | `remark` | VARCHAR | — | NULL | 备注 |
| 17 | `publicity_type` | VARCHAR | — | NULL | 公示类型 |
| 18 | `review_task_class` | VARCHAR | — | NULL | 审评任务分类 |
| 19 | `category` | VARCHAR | — | NULL | 类别 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_review_new_category` | 普通 | `category` |
| `idx_cde_review_new_center_entry_time` | 普通 | `center_entry_time` |
| `idx_cde_review_new_drug_name` | 普通 | `drug_name` |
| `idx_cde_review_new_publicity_type` | 普通 | `publicity_type` |
| `idx_cde_review_new_review_status` | 普通 | `review_status` |
| `idx_cde_review_new_review_task_class` | 普通 | `review_task_class` |
| `uq_cde_review_new_accept_id` | 唯一 | `accept_id` |

---

## 📊 cde_review_supplement — 补充申请公示表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `accept_id` | VARCHAR | UNIQUE | NULL | 受理号 |
| 3 | `acceptid_code` | VARCHAR | — | NULL | CDE 受理侧编码 |
| 4 | `company_name` | VARCHAR | — | NULL | 企业名称 |
| 5 | `acceptance_date` | VARCHAR | — | NULL | 承办日期 |
| 6 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 7 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 8 | `task_start_time` | VARCHAR | — | NULL | 任务启动时间 |
| 9 | `review_status` | VARCHAR | — | NULL | 审评状态 |
| 10 | `pharmacology_toxicology` | VARCHAR | — | NULL | 药理毒理 |
| 11 | `clinical` | VARCHAR | — | NULL | 临床 |
| 12 | `pharmacy` | VARCHAR | — | NULL | 药学 |
| 13 | `statistics` | VARCHAR | — | NULL | 统计 |
| 14 | `clinical_pharmacology` | VARCHAR | — | NULL | 临床药理 |
| 15 | `compliance` | VARCHAR | — | NULL | 合规 |
| 16 | `remark` | VARCHAR | — | NULL | 备注 |
| 17 | `publicity_type` | VARCHAR | — | NULL | 公示类型 |
| 18 | `review_department` | VARCHAR | — | NULL | 审评部 |
| 19 | `review_branch` | VARCHAR | — | NULL | 综合/专业 |
| 20 | `type` | VARCHAR | — | NULL | 类型 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_review_supplement_clinical` | 普通 | `clinical` |
| `idx_cde_review_supplement_clinical_pharmacology` | 普通 | `clinical_pharmacology` |
| `idx_cde_review_supplement_compliance` | 普通 | `compliance` |
| `idx_cde_review_supplement_created_at` | 普通 | `created_at` |
| `idx_cde_review_supplement_drug_name` | 普通 | `drug_name` |
| `idx_cde_review_supplement_pharmacology_toxicology` | 普通 | `pharmacology_toxicology` |
| `idx_cde_review_supplement_pharmacy` | 普通 | `pharmacy` |
| `idx_cde_review_supplement_publicity_type` | 普通 | `publicity_type` |
| `idx_cde_review_supplement_remark` | 普通 | `remark` |
| `idx_cde_review_supplement_review_branch` | 普通 | `review_branch` |
| `idx_cde_review_supplement_review_department` | 普通 | `review_department` |
| `idx_cde_review_supplement_review_status` | 普通 | `review_status` |
| `idx_cde_review_supplement_statistics` | 普通 | `statistics` |
| `idx_cde_review_supplement_task_start_time` | 普通 | `task_start_time` |
| `idx_cde_review_supplement_type` | 普通 | `type` |
| `idx_cde_review_supplement_updated_at` | 普通 | `updated_at` |
| `uq_cde_review_supplement_accept_id` | 唯一 | `accept_id` |

---

## 📊 cde_review_direct — 直接审批公示表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `accept_id` | VARCHAR | UNIQUE | NULL | 受理号 |
| 3 | `acceptid_code` | VARCHAR | — | NULL | CDE 受理侧编码 |
| 4 | `company_name` | VARCHAR | — | NULL | 企业名称 |
| 5 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 6 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 7 | `acceptance_date` | VARCHAR | — | NULL | 承办日期 |
| 8 | `publicity_type` | VARCHAR | — | NULL | 公示类型 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_review_direct_acceptance_date` | 普通 | `acceptance_date` |
| `idx_cde_review_direct_created_at` | 普通 | `created_at` |
| `idx_cde_review_direct_drug_name` | 普通 | `drug_name` |
| `idx_cde_review_direct_drug_type` | 普通 | `drug_type` |
| `idx_cde_review_direct_publicity_type` | 普通 | `publicity_type` |
| `idx_cde_review_direct_updated_at` | 普通 | `updated_at` |
| `uq_cde_review_direct_accept_id` | 唯一 | `accept_id` |

---

## 📊 cde_communication — 沟通交流表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `application_number` | VARCHAR | UNIQUE | NULL | 申请编号 |
| 3 | `applicant_unit` | VARCHAR | — | NULL | 申请单位 |
| 4 | `meeting_type` | VARCHAR | — | NULL | 会议类型 |
| 5 | `received_time` | VARCHAR | — | NULL | 收到时间 |
| 6 | `current_status` | VARCHAR | — | NULL | 当前状态 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_communication_applicant_unit` | 普通 | `applicant_unit` |
| `idx_cde_communication_created_at` | 普通 | `created_at` |
| `idx_cde_communication_current_status` | 普通 | `current_status` |
| `idx_cde_communication_meeting_type` | 普通 | `meeting_type` |
| `idx_cde_communication_received_time` | 普通 | `received_time` |
| `idx_cde_communication_updated_at` | 普通 | `updated_at` |
| `uq_cde_communication_application_number` | 唯一 | `application_number` |

---

## 📊 cde_priority — 优先审评表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `accept_id` | VARCHAR | — | NULL | 受理号 |
| 3 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 4 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 5 | `registrant` | VARCHAR | — | NULL | 注册申请人 |
| 6 | `acceptance_date` | VARCHAR | — | NULL | 承办日期 |
| 7 | `application_date` | VARCHAR | — | NULL | 申请日期 |
| 8 | `publicity_date` | VARCHAR | — | NULL | 公示日期 |
| 9 | `status` | VARCHAR | — | NULL | 状态 |
| 10 | `is_rare_disease` | VARCHAR | — | NULL | 是否罕见病药物 |
| 11 | `dosage_form` | VARCHAR | — | NULL | 剂型 |
| 12 | `specification` | VARCHAR | — | NULL | 规格 |
| 13 | `indication` | TEXT | — | NULL | 适应症 |
| 14 | `reason` | TEXT | — | NULL | 优先审评理由 |
| 15 | `paid_code` | VARCHAR | — | NULL | PAID 编码 |
| 16 | `prid_code` | VARCHAR | UNIQUE | NULL | PRID 编码 |
| 17 | `acceptid_code` | VARCHAR | — | NULL | 受理侧编码 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_priority_accept_id` | 普通 | `accept_id` |
| `idx_cde_priority_acceptance_date` | 普通 | `acceptance_date` |
| `idx_cde_priority_acceptid_code` | 普通 | `acceptid_code` |
| `idx_cde_priority_application_date` | 普通 | `application_date` |
| `idx_cde_priority_created_at` | 普通 | `created_at` |
| `idx_cde_priority_dosage_form` | 普通 | `dosage_form` |
| `idx_cde_priority_drug_name` | 普通 | `drug_name` |
| `idx_cde_priority_indication` | 普通 | `indication` |
| `idx_cde_priority_is_rare_disease` | 普通 | `is_rare_disease` |
| `idx_cde_priority_paid_code` | 普通 | `paid_code` |
| `idx_cde_priority_publicity_date` | 普通 | `publicity_date` |
| `idx_cde_priority_reason` | 普通 | `reason` |
| `idx_cde_priority_registrant` | 普通 | `registrant` |
| `idx_cde_priority_specification` | 普通 | `specification` |
| `idx_cde_priority_status` | 普通 | `status` |
| `idx_cde_priority_updated_at` | 普通 | `updated_at` |
| `uq_cde_priority_prid_code` | 唯一 | `prid_code` |

---

## 📊 cde_breakthrough — 突破性治疗表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `accept_id` | VARCHAR | — | NULL | 受理号 |
| 3 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 4 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 5 | `registrant` | VARCHAR | — | NULL | 注册申请人 |
| 6 | `application_date` | VARCHAR | — | NULL | 申请日期 |
| 7 | `publicity_date` | VARCHAR | — | NULL | 公示日期 |
| 8 | `publicity_deadline` | VARCHAR | — | NULL | 公示截止日期 |
| 9 | `is_rare_disease` | VARCHAR | — | NULL | 是否罕见病药物 |
| 10 | `indication` | TEXT | — | NULL | 适应症 |
| 11 | `reason` | TEXT | — | NULL | 拟纳入理由 |
| 12 | `acceptid_code` | VARCHAR | — | NULL | 受理侧编码 |
| 13 | `bcaid_code` | VARCHAR | — | NULL | BCAID 编码 |
| 14 | `bcnid_code` | VARCHAR | UNIQUE | NULL | BCNID 编码 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_breakthrough_accept_id` | 普通 | `accept_id` |
| `idx_cde_breakthrough_acceptid_code` | 普通 | `acceptid_code` |
| `idx_cde_breakthrough_application_date` | 普通 | `application_date` |
| `idx_cde_breakthrough_bcaid_code` | 普通 | `bcaid_code` |
| `idx_cde_breakthrough_created_at` | 普通 | `created_at` |
| `idx_cde_breakthrough_drug_name` | 普通 | `drug_name` |
| `idx_cde_breakthrough_indication` | 普通 | `indication` |
| `idx_cde_breakthrough_is_rare_disease` | 普通 | `is_rare_disease` |
| `idx_cde_breakthrough_publicity_date` | 普通 | `publicity_date` |
| `idx_cde_breakthrough_publicity_deadline` | 普通 | `publicity_deadline` |
| `idx_cde_breakthrough_reason` | 普通 | `reason` |
| `idx_cde_breakthrough_registrant` | 普通 | `registrant` |
| `idx_cde_breakthrough_updated_at` | 普通 | `updated_at` |
| `uq_cde_breakthrough_bcnid_code` | 唯一 | `bcnid_code` |

---

## 📊 cde_problem — 共性问题公示表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `id_code` | VARCHAR | UNIQUE | NULL | 条目编码 |
| 3 | `problem_type` | VARCHAR | — | NULL | 类型 |
| 4 | `answer_content` | TEXT | — | NULL | 回答内容 |
| 5 | `problem_content` | TEXT | — | NULL | 问题内容 |
| 6 | `publish_time` | VARCHAR | — | NULL | 公示时间 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_problem_problem_type` | 普通 | `problem_type` |
| `idx_cde_problem_publish_time` | 普通 | `publish_time` |
| `uq_cde_problem_id_code` | 唯一 | `id_code` |

---

## 📊 cde_default — 临床试验默示许可表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `accept_id` | VARCHAR | — | NULL | 受理号 |
| 3 | `acceptid_code` | VARCHAR | — | NULL | CDE 受理侧编码 |
| 4 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 5 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 6 | `applicant_name` | VARCHAR | — | NULL | 申请人名称 |
| 7 | `indication` | VARCHAR | — | NULL | 适应症 |
| 8 | `registration_class` | VARCHAR | — | NULL | 注册分类 |
| 9 | `nid_code` | VARCHAR | UNIQUE | NULL | NID 编码 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_default_accept_id` | 普通 | `accept_id` |
| `idx_cde_default_applicant_name` | 普通 | `applicant_name` |
| `idx_cde_default_drug_name` | 普通 | `drug_name` |
| `idx_cde_default_indication` | 普通 | `indication` |
| `idx_cde_default_registration_class` | 普通 | `registration_class` |
| `uq_cde_default_nid_code` | 唯一 | `nid_code` |

---

## 📊 cde_market_drug — 上市药品目录表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `accept_id` | VARCHAR | — | NULL | 受理侧 ID |
| 3 | `acceptid_code` | VARCHAR | UNIQUE | NULL | 受理侧编码 |
| 4 | `createddate` | VARCHAR | — | NULL | 创建日期 |
| 5 | `companys` | VARCHAR | — | NULL | 企业名称 |
| 6 | `drgnamecn` | VARCHAR | — | NULL | 药品中文名称 |
| 7 | `drug_type` | VARCHAR | — | NULL | 药品类型 |
| 8 | `registerkind` | VARCHAR | — | NULL | 注册分类 |
| 9 | `attachment` | TEXT | — | NULL | 附件 |
| 10 | `is_downloaded` | INTEGER | NOT NULL | 0 | 是否下载（0=否，1=是） |
| 11 | `public_notice_date` | VARCHAR | — | NULL | 公示日期 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_market_drug_accept_id` | 普通 | `accept_id` |
| `idx_cde_market_drug_createddate` | 普通 | `createddate` |
| `idx_cde_market_drug_drgnamecn` | 普通 | `drgnamecn` |
| `idx_cde_market_drug_is_downloaded` | 普通 | `is_downloaded` |
| `idx_cde_market_drug_public_notice_date` | 普通 | `public_notice_date` |
| `idx_cde_market_drug_registerkind` | 普通 | `registerkind` |
| `uq_cde_market_drug_acceptid_code` | 唯一 | `acceptid_code` |

---

## 📊 cde_consultation — 附条件批准公示表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `variety_name` | VARCHAR | — | NULL | 品种名称 |
| 3 | `marketing_authorization_holder` | VARCHAR | — | NULL | 上市许可持有人 |
| 4 | `indication` | VARCHAR | — | NULL | 适应症 |
| 5 | `conditional_approval_date` | VARCHAR | — | NULL | 附条件批准时间 |
| 6 | `conditional_study_years` | VARCHAR | — | NULL | 研究时限 |
| 7 | `certificate_validity` | VARCHAR | — | NULL | 注册证书有效期 |
| 8 | `variety_status` | VARCHAR | — | NULL | 品种状态 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_consultation_certificate_validity` | 普通 | `certificate_validity` |
| `idx_cde_consultation_conditional_approval_date` | 普通 | `conditional_approval_date` |
| `idx_cde_consultation_conditional_study_years` | 普通 | `conditional_study_years` |
| `idx_cde_consultation_indication` | 普通 | `indication` |
| `idx_cde_consultation_marketing_authorization_holder` | 普通 | `marketing_authorization_holder` |
| `idx_cde_consultation_variety_status` | 普通 | `variety_status` |
| `uq_cde_consultation_variety_name_indication` | 唯一 | `variety_name, indication` |

---

## 📊 cde_material_api — 原料药登记列表表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `registration_number` | VARCHAR | UNIQUE | NULL | 登记号 |
| 3 | `variety_name` | VARCHAR | — | NULL | 品种名称 |
| 4 | `company_name` | VARCHAR | — | NULL | 企业名称 |
| 5 | `company_address` | VARCHAR | — | NULL | 企业地址 |
| 6 | `product_source` | VARCHAR | — | NULL | 产品来源 |
| 7 | `package_spec` | VARCHAR | — | NULL | 包装规格 |
| 8 | `specification` | VARCHAR | — | NULL | 规格 |
| 9 | `update_date` | VARCHAR | — | NULL | 更新日期 |
| 10 | `co_review_with_preparation_result` | VARCHAR | — | NULL | 与制剂共同审评审批结果 |
| 11 | `validity_period` | VARCHAR | — | NULL | 有效期 |
| 12 | `remarks` | TEXT | — | NULL | 备注 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_material_api_company_name` | 普通 | `company_name` |
| `idx_cde_material_api_update_date` | 普通 | `update_date` |
| `idx_cde_material_api_validity_period` | 普通 | `validity_period` |
| `uq_cde_material_api_registration_number` | 唯一 | `registration_number` |

---

## 📊 cde_material_certificate — 药用辅料登记列表表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `registration_number` | VARCHAR | UNIQUE | NULL | 登记号 |
| 3 | `variety_name` | VARCHAR | — | NULL | 品种名称 |
| 4 | `company_name` | VARCHAR | — | NULL | 企业名称 |
| 5 | `company_address` | VARCHAR | — | NULL | 企业地址 |
| 6 | `product_source` | VARCHAR | — | NULL | 产品来源 |
| 7 | `package_spec` | VARCHAR | — | NULL | 包装规格 |
| 8 | `specification` | VARCHAR | — | NULL | 规格 |
| 9 | `update_date` | VARCHAR | — | NULL | 更新日期 |
| 10 | `co_review_with_preparation_result` | VARCHAR | — | NULL | 与制剂共同审评审批结果 |
| 11 | `province` | VARCHAR | — | NULL | 省份 |
| 12 | `remarks` | TEXT | — | NULL | 备注 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_material_certificate_company_name` | 普通 | `company_name` |
| `idx_cde_material_certificate_province` | 普通 | `province` |
| `idx_cde_material_certificate_update_date` | 普通 | `update_date` |
| `uq_cde_material_certificate_registration_number` | 唯一 | `registration_number` |

---

## 📊 cde_material_package — 药包材登记列表表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `registration_number` | VARCHAR | UNIQUE | NULL | 登记号 |
| 3 | `variety_name` | VARCHAR | — | NULL | 品种名称 |
| 4 | `company_name` | VARCHAR | — | NULL | 企业名称 |
| 5 | `company_address` | VARCHAR | — | NULL | 企业地址 |
| 6 | `product_source` | VARCHAR | — | NULL | 产品来源 |
| 7 | `package_spec` | VARCHAR | — | NULL | 包装规格 |
| 8 | `specification` | VARCHAR | — | NULL | 规格 |
| 9 | `update_date` | VARCHAR | — | NULL | 更新日期 |
| 10 | `co_review_with_preparation_result` | VARCHAR | — | NULL | 与制剂共同审评审批结果 |
| 11 | `province` | VARCHAR | — | NULL | 省份 |
| 12 | `remarks` | TEXT | — | NULL | 备注 |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_material_package_company_name` | 普通 | `company_name` |
| `idx_cde_material_package_province` | 普通 | `province` |
| `idx_cde_material_package_update_date` | 普通 | `update_date` |
| `uq_cde_material_package_registration_number` | 唯一 | `registration_number` |

---

## 📊 cde_chemical_drug — 中国上市化学药品目录表

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `id_code` | VARCHAR | UNIQUE | NULL | 目录记录编码（业务唯一） |
| 3 | `approval_number` | VARCHAR | — | NULL | 批准文号 |
| 4 | `active_ingredient` | VARCHAR | — | NULL | 活性成分（中文） |
| 5 | `active_ingredient_en` | VARCHAR | — | NULL | 活性成分（英文） |
| 6 | `drug_name` | VARCHAR | — | NULL | 药品通用名称（中文） |
| 7 | `drug_name_en` | VARCHAR | — | NULL | 药品通用名称（英文） |
| 8 | `product_name` | VARCHAR | — | NULL | 商品名（中文） |
| 9 | `product_name_en` | VARCHAR | — | NULL | 商品名（英文） |
| 10 | `dosage_form` | VARCHAR | — | NULL | 剂型 |
| 11 | `route_of_administration` | VARCHAR | — | NULL | 给药途径 |
| 12 | `strength` | VARCHAR | — | NULL | 规格 |
| 13 | `is_reference_listed` | VARCHAR | — | NULL | 是否参比制剂目录收载 |
| 14 | `atc_code` | VARCHAR | — | NULL | ATC 代码 |
| 15 | `approval_date` | VARCHAR | — | NULL | 批准日期 |
| 16 | `marketing_authorization_holder` | VARCHAR | — | NULL | 上市许可持有人 |
| 17 | `manufacturer` | VARCHAR | — | NULL | 生产企业 |
| 18 | `marketing_status` | VARCHAR | — | NULL | 上市状态 |
| 19 | `inclusion_category` | VARCHAR | — | NULL | 收录类别 |
| 20 | `package_insert` | VARCHAR | — | NULL | 说明书链接或路径 |
| 21 | `review_report` | VARCHAR | — | NULL | 审评报告链接或路径 |
| 22 | `is_downloaded` | INTEGER | NOT NULL | 0 | 详情 HTML 是否已下载（0=否，1=是） |

**索引**:

| 索引名 | 类型 | 字段 |
| ------ | ---- | ---- |
| `idx_cde_chemical_drug_approval_number` | 普通 | `approval_number` |
| `idx_cde_chemical_drug_drug_name` | 普通 | `drug_name` |
| `idx_cde_chemical_drug_id_code` | 唯一 | `id_code` |
| `idx_cde_chemical_drug_inclusion_category` | 普通 | `inclusion_category` |
| `idx_cde_chemical_drug_marketing_authorization_holder` | 普通 | `marketing_authorization_holder` |
| `idx_cde_chemical_drug_marketing_status` | 普通 | `marketing_status` |

---

## 📊 cde_timeline_accept — 受理号时间线表

基于 `accept_id` / `acceptid_code` 聚合 CDE 各业务表的事件，按时间排序形成单一受理号的完整审评审批时间线。

**数据来源覆盖**: `cde_accept`、`cde_accept_review`、`cde_review_new`、`cde_review_supplement`、`cde_review_direct`、`cde_priority`、`cde_breakthrough`、`cde_default`、`cde_market_drug`

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `accept_id` | VARCHAR | — | NULL | 受理号 |
| 3 | `acceptid_code` | VARCHAR | — | NULL | CDE 受理侧编码 |
| 4 | `drug_name` | VARCHAR | — | NULL | 药品名称 |
| 5 | `drug_type` | VARCHAR | — | NULL | 药品类型（中药/化药/生物制品） |
| 6 | `company_name` | VARCHAR | — | NULL | 企业名称（申请单位/注册申请人） |
| 7 | `event_type` | VARCHAR | — | NULL | 事件类型 |
| 8 | `event_date` | VARCHAR | — | NULL | 事件日期 |
| 9 | `event_status` | VARCHAR | — | NULL | 事件状态/结论 |
| 10 | `source_table` | VARCHAR | — | NULL | 数据来源表名 |
| 11 | `remark` | TEXT | — | NULL | 备注/补充信息 |
| 12 | `sort_order` | INTEGER | — | 0 | 排序序号 |

**event_type 取值**: 受理 / 审评进度 / 新报公示 / 补充申请 / 直接审批 / 优先审评 / 突破性治疗 / 默示许可 / 上市药品

**索引**: 无显式索引定义（依赖 BaseModel 审计字段索引）

---

## 📊 cde_timeline_company — 企业时间线表

跨 CDE 各业务表，按企业维度汇总所有业务事件的时间线。一条源记录若包含多个企业（以 `;` 分隔），会拆分为多条时间线记录。

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| ---- | ------ | -------- | ---- | ------ | ---- |
| 1 | `id` | INTEGER | PK, AUTOINCREMENT | — | 自增主键 |
| 2 | `company_name` | VARCHAR | — | NULL | 企业名称（已拆分，单条记录只含一个企业） |
| 3 | `raw_company_name` | VARCHAR | — | NULL | 原始企业名称（来源表中的原始字段值） |
| 4 | `company_role` | VARCHAR | — | NULL | 企业角色 |
| 5 | `event_type` | VARCHAR | — | NULL | 事件类型 |
| 6 | `event_date` | VARCHAR | — | NULL | 事件日期 |
| 7 | `drug_name` | VARCHAR | — | NULL | 关联品种名称 |
| 8 | `accept_id` | VARCHAR | — | NULL | 关联受理号 |
| 9 | `source_table` | VARCHAR | — | NULL | 数据来源表名 |
| 10 | `source_id` | INTEGER | — | NULL | 来源表主键 ID |

**company_role 取值**: 申请企业 / 注册申请人 / 申请单位 / 申请人 / 上市许可持有人 / 生产企业 / 企业

**event_type 取值**: 受理 / 审评进度 / 沟通交流 / 优先审评 / 突破性治疗 / 附条件批准 / 默示许可 / 上市药品 / 原料药登记 / 药用辅料登记 / 药包材登记 / 上市化学药品

**索引**: 无显式索引定义（依赖 BaseModel 审计字段索引）

---

## 💻 SQL 创建语句

### cde_accept

```sql
CREATE TABLE IF NOT EXISTS cde_accept (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    acceptid_code VARCHAR,
    accept_id VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    application_type VARCHAR,
    registration_class VARCHAR,
    company_name VARCHAR,
    acceptance_date VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_accept_acceptid_code ON cde_accept(acceptid_code);
CREATE INDEX idx_cde_accept_accept_id ON cde_accept(accept_id);
```

### cde_accept_review

```sql
CREATE TABLE IF NOT EXISTS cde_accept_review (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    acceptid_code VARCHAR,
    accept_id VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    application_type VARCHAR,
    registration_class VARCHAR,
    company_name VARCHAR,
    acceptance_date VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_accept_review_acceptid_code ON cde_accept_review(acceptid_code);
CREATE INDEX idx_cde_accept_review_accept_id ON cde_accept_review(accept_id);
CREATE INDEX idx_cde_accept_review_acceptance_date ON cde_accept_review(acceptance_date);
CREATE INDEX idx_cde_accept_review_application_type ON cde_accept_review(application_type);
CREATE INDEX idx_cde_accept_review_company_name ON cde_accept_review(company_name);
CREATE INDEX idx_cde_accept_review_created_at ON cde_accept_review(created_at);
CREATE INDEX idx_cde_accept_review_drug_name ON cde_accept_review(drug_name);
CREATE INDEX idx_cde_accept_review_drug_type ON cde_accept_review(drug_type);
CREATE INDEX idx_cde_accept_review_registration_class ON cde_accept_review(registration_class);
CREATE INDEX idx_cde_accept_review_updated_at ON cde_accept_review(updated_at);
```

### cde_review_new

```sql
CREATE TABLE IF NOT EXISTS cde_review_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accept_id VARCHAR,
    acceptid_code VARCHAR,
    company_name VARCHAR,
    acceptance_date VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    center_entry_time VARCHAR,
    review_status VARCHAR,
    pharmacology_toxicology VARCHAR,
    clinical VARCHAR,
    pharmacy VARCHAR,
    statistics VARCHAR,
    clinical_pharmacology VARCHAR,
    compliance VARCHAR,
    remark VARCHAR,
    publicity_type VARCHAR,
    review_task_class VARCHAR,
    category VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_review_new_accept_id ON cde_review_new(accept_id);
CREATE INDEX idx_cde_review_new_category ON cde_review_new(category);
CREATE INDEX idx_cde_review_new_center_entry_time ON cde_review_new(center_entry_time);
CREATE INDEX idx_cde_review_new_drug_name ON cde_review_new(drug_name);
CREATE INDEX idx_cde_review_new_publicity_type ON cde_review_new(publicity_type);
CREATE INDEX idx_cde_review_new_review_status ON cde_review_new(review_status);
CREATE INDEX idx_cde_review_new_review_task_class ON cde_review_new(review_task_class);
```

### cde_review_supplement

```sql
CREATE TABLE IF NOT EXISTS cde_review_supplement (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accept_id VARCHAR,
    acceptid_code VARCHAR,
    company_name VARCHAR,
    acceptance_date VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    task_start_time VARCHAR,
    review_status VARCHAR,
    pharmacology_toxicology VARCHAR,
    clinical VARCHAR,
    pharmacy VARCHAR,
    statistics VARCHAR,
    clinical_pharmacology VARCHAR,
    compliance VARCHAR,
    remark VARCHAR,
    publicity_type VARCHAR,
    review_department VARCHAR,
    review_branch VARCHAR,
    type VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_review_supplement_accept_id ON cde_review_supplement(accept_id);
CREATE INDEX idx_cde_review_supplement_clinical ON cde_review_supplement(clinical);
CREATE INDEX idx_cde_review_supplement_clinical_pharmacology ON cde_review_supplement(clinical_pharmacology);
CREATE INDEX idx_cde_review_supplement_compliance ON cde_review_supplement(compliance);
CREATE INDEX idx_cde_review_supplement_created_at ON cde_review_supplement(created_at);
CREATE INDEX idx_cde_review_supplement_drug_name ON cde_review_supplement(drug_name);
CREATE INDEX idx_cde_review_supplement_pharmacology_toxicology ON cde_review_supplement(pharmacology_toxicology);
CREATE INDEX idx_cde_review_supplement_pharmacy ON cde_review_supplement(pharmacy);
CREATE INDEX idx_cde_review_supplement_publicity_type ON cde_review_supplement(publicity_type);
CREATE INDEX idx_cde_review_supplement_remark ON cde_review_supplement(remark);
CREATE INDEX idx_cde_review_supplement_review_branch ON cde_review_supplement(review_branch);
CREATE INDEX idx_cde_review_supplement_review_department ON cde_review_supplement(review_department);
CREATE INDEX idx_cde_review_supplement_review_status ON cde_review_supplement(review_status);
CREATE INDEX idx_cde_review_supplement_statistics ON cde_review_supplement(statistics);
CREATE INDEX idx_cde_review_supplement_task_start_time ON cde_review_supplement(task_start_time);
CREATE INDEX idx_cde_review_supplement_type ON cde_review_supplement(type);
CREATE INDEX idx_cde_review_supplement_updated_at ON cde_review_supplement(updated_at);
```

### cde_review_direct

```sql
CREATE TABLE IF NOT EXISTS cde_review_direct (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accept_id VARCHAR,
    acceptid_code VARCHAR,
    company_name VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    acceptance_date VARCHAR,
    publicity_type VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_review_direct_accept_id ON cde_review_direct(accept_id);
CREATE INDEX idx_cde_review_direct_acceptance_date ON cde_review_direct(acceptance_date);
CREATE INDEX idx_cde_review_direct_created_at ON cde_review_direct(created_at);
CREATE INDEX idx_cde_review_direct_drug_name ON cde_review_direct(drug_name);
CREATE INDEX idx_cde_review_direct_drug_type ON cde_review_direct(drug_type);
CREATE INDEX idx_cde_review_direct_publicity_type ON cde_review_direct(publicity_type);
CREATE INDEX idx_cde_review_direct_updated_at ON cde_review_direct(updated_at);
```

### cde_communication

```sql
CREATE TABLE IF NOT EXISTS cde_communication (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_number VARCHAR,
    applicant_unit VARCHAR,
    meeting_type VARCHAR,
    received_time VARCHAR,
    current_status VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_communication_application_number ON cde_communication(application_number);
CREATE INDEX idx_cde_communication_applicant_unit ON cde_communication(applicant_unit);
CREATE INDEX idx_cde_communication_created_at ON cde_communication(created_at);
CREATE INDEX idx_cde_communication_current_status ON cde_communication(current_status);
CREATE INDEX idx_cde_communication_meeting_type ON cde_communication(meeting_type);
CREATE INDEX idx_cde_communication_received_time ON cde_communication(received_time);
CREATE INDEX idx_cde_communication_updated_at ON cde_communication(updated_at);
```

### cde_priority

```sql
CREATE TABLE IF NOT EXISTS cde_priority (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accept_id VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    registrant VARCHAR,
    acceptance_date VARCHAR,
    application_date VARCHAR,
    publicity_date VARCHAR,
    status VARCHAR,
    is_rare_disease VARCHAR,
    dosage_form VARCHAR,
    specification VARCHAR,
    indication TEXT,
    reason TEXT,
    paid_code VARCHAR,
    prid_code VARCHAR,
    acceptid_code VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_priority_prid_code ON cde_priority(prid_code);
CREATE INDEX idx_cde_priority_accept_id ON cde_priority(accept_id);
CREATE INDEX idx_cde_priority_acceptance_date ON cde_priority(acceptance_date);
CREATE INDEX idx_cde_priority_acceptid_code ON cde_priority(acceptid_code);
CREATE INDEX idx_cde_priority_application_date ON cde_priority(application_date);
CREATE INDEX idx_cde_priority_created_at ON cde_priority(created_at);
CREATE INDEX idx_cde_priority_dosage_form ON cde_priority(dosage_form);
CREATE INDEX idx_cde_priority_drug_name ON cde_priority(drug_name);
CREATE INDEX idx_cde_priority_indication ON cde_priority(indication);
CREATE INDEX idx_cde_priority_is_rare_disease ON cde_priority(is_rare_disease);
CREATE INDEX idx_cde_priority_paid_code ON cde_priority(paid_code);
CREATE INDEX idx_cde_priority_publicity_date ON cde_priority(publicity_date);
CREATE INDEX idx_cde_priority_reason ON cde_priority(reason);
CREATE INDEX idx_cde_priority_registrant ON cde_priority(registrant);
CREATE INDEX idx_cde_priority_specification ON cde_priority(specification);
CREATE INDEX idx_cde_priority_status ON cde_priority(status);
CREATE INDEX idx_cde_priority_updated_at ON cde_priority(updated_at);
```

### cde_breakthrough

```sql
CREATE TABLE IF NOT EXISTS cde_breakthrough (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accept_id VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    registrant VARCHAR,
    application_date VARCHAR,
    publicity_date VARCHAR,
    publicity_deadline VARCHAR,
    is_rare_disease VARCHAR,
    indication TEXT,
    reason TEXT,
    acceptid_code VARCHAR,
    bcaid_code VARCHAR,
    bcnid_code VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_breakthrough_bcnid_code ON cde_breakthrough(bcnid_code);
CREATE INDEX idx_cde_breakthrough_accept_id ON cde_breakthrough(accept_id);
CREATE INDEX idx_cde_breakthrough_acceptid_code ON cde_breakthrough(acceptid_code);
CREATE INDEX idx_cde_breakthrough_application_date ON cde_breakthrough(application_date);
CREATE INDEX idx_cde_breakthrough_bcaid_code ON cde_breakthrough(bcaid_code);
CREATE INDEX idx_cde_breakthrough_created_at ON cde_breakthrough(created_at);
CREATE INDEX idx_cde_breakthrough_drug_name ON cde_breakthrough(drug_name);
CREATE INDEX idx_cde_breakthrough_indication ON cde_breakthrough(indication);
CREATE INDEX idx_cde_breakthrough_is_rare_disease ON cde_breakthrough(is_rare_disease);
CREATE INDEX idx_cde_breakthrough_publicity_date ON cde_breakthrough(publicity_date);
CREATE INDEX idx_cde_breakthrough_publicity_deadline ON cde_breakthrough(publicity_deadline);
CREATE INDEX idx_cde_breakthrough_reason ON cde_breakthrough(reason);
CREATE INDEX idx_cde_breakthrough_registrant ON cde_breakthrough(registrant);
CREATE INDEX idx_cde_breakthrough_updated_at ON cde_breakthrough(updated_at);
```

### cde_problem

```sql
CREATE TABLE IF NOT EXISTS cde_problem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_code VARCHAR,
    problem_type VARCHAR,
    answer_content TEXT,
    problem_content TEXT,
    publish_time VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_problem_id_code ON cde_problem(id_code);
CREATE INDEX idx_cde_problem_problem_type ON cde_problem(problem_type);
CREATE INDEX idx_cde_problem_publish_time ON cde_problem(publish_time);
```

### cde_default

```sql
CREATE TABLE IF NOT EXISTS cde_default (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accept_id VARCHAR,
    acceptid_code VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    applicant_name VARCHAR,
    indication VARCHAR,
    registration_class VARCHAR,
    nid_code VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_default_nid_code ON cde_default(nid_code);
CREATE INDEX idx_cde_default_accept_id ON cde_default(accept_id);
CREATE INDEX idx_cde_default_applicant_name ON cde_default(applicant_name);
CREATE INDEX idx_cde_default_drug_name ON cde_default(drug_name);
CREATE INDEX idx_cde_default_indication ON cde_default(indication);
CREATE INDEX idx_cde_default_registration_class ON cde_default(registration_class);
```

### cde_market_drug

```sql
CREATE TABLE IF NOT EXISTS cde_market_drug (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accept_id VARCHAR,
    acceptid_code VARCHAR,
    createddate VARCHAR,
    companys VARCHAR,
    drgnamecn VARCHAR,
    drug_type VARCHAR,
    registerkind VARCHAR,
    attachment TEXT,
    is_downloaded INTEGER NOT NULL DEFAULT 0,
    public_notice_date VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_market_drug_acceptid_code ON cde_market_drug(acceptid_code);
CREATE INDEX idx_cde_market_drug_accept_id ON cde_market_drug(accept_id);
CREATE INDEX idx_cde_market_drug_createddate ON cde_market_drug(createddate);
CREATE INDEX idx_cde_market_drug_drgnamecn ON cde_market_drug(drgnamecn);
CREATE INDEX idx_cde_market_drug_is_downloaded ON cde_market_drug(is_downloaded);
CREATE INDEX idx_cde_market_drug_public_notice_date ON cde_market_drug(public_notice_date);
CREATE INDEX idx_cde_market_drug_registerkind ON cde_market_drug(registerkind);
```

### cde_consultation

```sql
CREATE TABLE IF NOT EXISTS cde_consultation (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    variety_name VARCHAR,
    marketing_authorization_holder VARCHAR,
    indication VARCHAR,
    conditional_approval_date VARCHAR,
    conditional_study_years VARCHAR,
    certificate_validity VARCHAR,
    variety_status VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_consultation_variety_name_indication ON cde_consultation(variety_name, indication);
CREATE INDEX idx_cde_consultation_certificate_validity ON cde_consultation(certificate_validity);
CREATE INDEX idx_cde_consultation_conditional_approval_date ON cde_consultation(conditional_approval_date);
CREATE INDEX idx_cde_consultation_conditional_study_years ON cde_consultation(conditional_study_years);
CREATE INDEX idx_cde_consultation_indication ON cde_consultation(indication);
CREATE INDEX idx_cde_consultation_marketing_authorization_holder ON cde_consultation(marketing_authorization_holder);
CREATE INDEX idx_cde_consultation_variety_status ON cde_consultation(variety_status);
```

### cde_material_api

```sql
CREATE TABLE IF NOT EXISTS cde_material_api (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR,
    variety_name VARCHAR,
    company_name VARCHAR,
    company_address VARCHAR,
    product_source VARCHAR,
    package_spec VARCHAR,
    specification VARCHAR,
    update_date VARCHAR,
    co_review_with_preparation_result VARCHAR,
    validity_period VARCHAR,
    remarks TEXT,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_material_api_registration_number ON cde_material_api(registration_number);
CREATE INDEX idx_cde_material_api_company_name ON cde_material_api(company_name);
CREATE INDEX idx_cde_material_api_update_date ON cde_material_api(update_date);
CREATE INDEX idx_cde_material_api_validity_period ON cde_material_api(validity_period);
```

### cde_material_certificate

```sql
CREATE TABLE IF NOT EXISTS cde_material_certificate (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR,
    variety_name VARCHAR,
    company_name VARCHAR,
    company_address VARCHAR,
    product_source VARCHAR,
    package_spec VARCHAR,
    specification VARCHAR,
    update_date VARCHAR,
    co_review_with_preparation_result VARCHAR,
    province VARCHAR,
    remarks TEXT,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_material_certificate_registration_number ON cde_material_certificate(registration_number);
CREATE INDEX idx_cde_material_certificate_company_name ON cde_material_certificate(company_name);
CREATE INDEX idx_cde_material_certificate_province ON cde_material_certificate(province);
CREATE INDEX idx_cde_material_certificate_update_date ON cde_material_certificate(update_date);
```

### cde_material_package

```sql
CREATE TABLE IF NOT EXISTS cde_material_package (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR,
    variety_name VARCHAR,
    company_name VARCHAR,
    company_address VARCHAR,
    product_source VARCHAR,
    package_spec VARCHAR,
    specification VARCHAR,
    update_date VARCHAR,
    co_review_with_preparation_result VARCHAR,
    province VARCHAR,
    remarks TEXT,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_cde_material_package_registration_number ON cde_material_package(registration_number);
CREATE INDEX idx_cde_material_package_company_name ON cde_material_package(company_name);
CREATE INDEX idx_cde_material_package_province ON cde_material_package(province);
CREATE INDEX idx_cde_material_package_update_date ON cde_material_package(update_date);
```

### cde_chemical_drug

```sql
CREATE TABLE IF NOT EXISTS cde_chemical_drug (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_code VARCHAR,
    approval_number VARCHAR,
    active_ingredient VARCHAR,
    active_ingredient_en VARCHAR,
    drug_name VARCHAR,
    drug_name_en VARCHAR,
    product_name VARCHAR,
    product_name_en VARCHAR,
    dosage_form VARCHAR,
    route_of_administration VARCHAR,
    strength VARCHAR,
    is_reference_listed VARCHAR,
    atc_code VARCHAR,
    approval_date VARCHAR,
    marketing_authorization_holder VARCHAR,
    manufacturer VARCHAR,
    marketing_status VARCHAR,
    inclusion_category VARCHAR,
    package_insert VARCHAR,
    review_report VARCHAR,
    is_downloaded INTEGER NOT NULL DEFAULT 0,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_cde_chemical_drug_id_code ON cde_chemical_drug(id_code);
CREATE INDEX idx_cde_chemical_drug_approval_number ON cde_chemical_drug(approval_number);
CREATE INDEX idx_cde_chemical_drug_drug_name ON cde_chemical_drug(drug_name);
CREATE INDEX idx_cde_chemical_drug_inclusion_category ON cde_chemical_drug(inclusion_category);
CREATE INDEX idx_cde_chemical_drug_marketing_authorization_holder ON cde_chemical_drug(marketing_authorization_holder);
CREATE INDEX idx_cde_chemical_drug_marketing_status ON cde_chemical_drug(marketing_status);
```

### cde_timeline_accept

```sql
CREATE TABLE IF NOT EXISTS cde_timeline_accept (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    accept_id VARCHAR,
    acceptid_code VARCHAR,
    drug_name VARCHAR,
    drug_type VARCHAR,
    company_name VARCHAR,
    event_type VARCHAR,
    event_date VARCHAR,
    event_status VARCHAR,
    source_table VARCHAR,
    remark TEXT,
    sort_order INTEGER DEFAULT 0,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### cde_timeline_company

```sql
CREATE TABLE IF NOT EXISTS cde_timeline_company (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name VARCHAR,
    raw_company_name VARCHAR,
    company_role VARCHAR,
    event_type VARCHAR,
    event_date VARCHAR,
    drug_name VARCHAR,
    accept_id VARCHAR,
    source_table VARCHAR,
    source_id INTEGER,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## ⚠️ 注意事项

1. **业务唯一键**: 每张表通过唯一索引保证业务数据不重复（如 `acceptid_code`、`accept_id`、`prid_code` 等），数据写入采用 upsert 策略
2. **审计字段**: 所有表继承 `BaseModel`，自动包含 `sync_guid`（UUID 唯一）、`is_deleted`（软删除）、`created_at`、`updated_at`
3. **日期字段**: 业务日期字段（如 `acceptance_date`、`application_date`）使用 VARCHAR 存储而非 DATE，兼容不同日期格式
4. **时间线表**: `cde_timeline_accept` 和 `cde_timeline_company` 是聚合表，数据来源于其他 CDE 业务表，无独立业务唯一键
5. **下载标记**: `cde_market_drug.is_downloaded` 和 `cde_chemical_drug.is_downloaded` 用于追踪附件/详情的下载进度
6. **企业拆分**: `cde_timeline_company` 中一条源记录若含多个企业（`;` 分隔），会拆分为多条记录，`company_name` 存单个企业名，`raw_company_name` 保留原始值

---

## 📚 相关资源

- **CDE 官网**: 国家药品监督管理局药品审评中心
- **数据库文件**: `data/spider-cde.db`
- **ORM 模型**: `database/models/cde.py`
- **Repository 层**: `database/repositories/cde_*.py`
- **数据库注册**: `database/setup/registry.py`（`spider-cde.db` → `cde` 模块）
