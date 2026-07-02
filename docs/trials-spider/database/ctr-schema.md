# ChiCTR 数据库表结构说明

## 📋 概述

**数据库**: `spider-ctr.db`

**ORM 模型位置**: `database/models/chictr.py`

**表数量**: 8 张表

**基类**: 所有表均继承 `BaseModel`，自动获得审计字段（见下方）

---

## 🏗️ BaseModel 审计字段

以下 4 个字段由 `BaseModel` 自动提供，每张表均包含：


| 字段名          | 数据类型        | 约束               | 默认值               | 说明            |
| ------------ | ----------- | ---------------- | ----------------- | ------------- |
| `sync_guid`  | VARCHAR(36) | NOT NULL, UNIQUE | uuid4()           | 同步唯一标识（UUID）  |
| `is_deleted` | INTEGER     | NOT NULL         | 0                 | 是否删除（0=否，1=是） |
| `created_at` | DATETIME    |                  | CURRENT_TIMESTAMP | 创建时间          |
| `updated_at` | DATETIME    |                  | CURRENT_TIMESTAMP | 更新时间（自动更新）    |


---

## 📊 表一览


| 序号  | 表名                                 | ORM 类                | 说明             |
| --- | ---------------------------------- | -------------------- | -------------- |
| 1   | `ctr_trial`                        | CTRTrial             | ChiCTR 临床试验主表  |
| 2   | `ctr_trial_ethic`                  | CTRTrialEthic        | ChiCTR 伦理委员会表  |
| 3   | `ctr_trial_disease`                | CTRTrialDisease      | ChiCTR 目标疾病表   |
| 4   | `ctr_trial_detailctr_trial_detail` | CTRTrialDetail       | ChiCTR 临床试验详情表 |
| 5   | `ctr_trial_institution`            | CTRTrialInstitution  | ChiCTR 参与机构表   |
| 6   | `ctr_trial_investigator`           | CTRTrialInvestigator | ChiCTR 研究者表    |
| 7   | `ctr_trial_change_detail`          | CTRTrialChangeDetail | ChiCTR 变更详情表   |
| 8   | `ctr_trial_change`                 | CTRTrialChange       | ChiCTR 版本变更表   |


---



## 1. ctr_trial — ChiCTR 临床试验主表



### 字段


| 序号  | 字段名                   | 数据类型         | 约束                         | 默认值  | 说明    |
| --- | --------------------- | ------------ | -------------------------- | ---- | ----- |
| 1   | `id`                  | INTEGER      | PRIMARY KEY, AUTOINCREMENT | -    | 自增主键  |
| 2   | `registration_number` | VARCHAR      | NOT NULL                   | -    | 注册号   |
| 3   | `research_title`      | VARCHAR      |                            | NULL | 研究标题  |
| 4   | `institution`         | VARCHAR      |                            | NULL | 研究机构  |
| 5   | `trial_id`            | VARCHAR      |                            | NULL | 试验ID  |
| 6   | `research_type`       | VARCHAR      |                            | NULL | 研究类型  |
| 7   | `registration_time`   | FlexibleDate |                            | NULL | 注册时间  |
| 8   | `history_url`         | VARCHAR      |                            | NULL | 历史URL |
| 9   | `is_download`         | INTEGER      |                            | 0    | 是否已下载 |
| 10  | `is_update`           | INTEGER      |                            | 0    | 是否已更新 |
| 11  | `delete_status`       | INTEGER      |                            | 0    | 删除状态  |




### 索引


| 索引名                                        | 字段                    | 类型     |
| ------------------------------------------ | --------------------- | ------ |
| `idx_ctr_trial_delete_status`              | `delete_status`       | 普通     |
| `idx_ctr_trial_is_download`                | `is_download`         | 普通     |
| `idx_ctr_trial_registration_number_unique` | `registration_number` | UNIQUE |


---



## 2. ctr_trial_ethic — ChiCTR 伦理委员会表



### 字段


| 序号  | 字段名                                  | 数据类型    | 约束                         | 默认值  | 说明            |
| --- | ------------------------------------ | ------- | -------------------------- | ---- | ------------- |
| 1   | `id`                                 | INTEGER | PRIMARY KEY, AUTOINCREMENT | -    | 自增主键          |
| 2   | `registration_number`                | VARCHAR | NOT NULL                   | -    | 注册号           |
| 3   | `ethic_committee_name`               | VARCHAR |                            | NULL | 伦理委员会名称(中文)   |
| 4   | `ethic_committee_name_en`            | VARCHAR |                            | NULL | 伦理委员会名称(英文)   |
| 5   | `ethic_committee_approved`           | VARCHAR |                            | NULL | 伦理委员会批准(中文)   |
| 6   | `ethic_committee_approved_en`        | VARCHAR |                            | NULL | 伦理委员会批准(英文)   |
| 7   | `ethic_committee_no`                 | VARCHAR |                            | NULL | 伦理委员会批件号      |
| 8   | `ethic_committee_file`               | VARCHAR |                            | NULL | 伦理委员会批件文件     |
| 9   | `ethic_committee_approval_date`      | VARCHAR |                            | NULL | 伦理委员会批准日期     |
| 10  | `ethic_committee_contact_name`       | VARCHAR |                            | NULL | 伦理委员会联系人(中文)  |
| 11  | `ethic_committee_contact_name_en`    | VARCHAR |                            | NULL | 伦理委员会联系人(英文)  |
| 12  | `ethic_committee_contact_address`    | VARCHAR |                            | NULL | 伦理委员会联系地址(中文) |
| 13  | `ethic_committee_contact_address_en` | VARCHAR |                            | NULL | 伦理委员会联系地址(英文) |
| 14  | `ethic_committee_contact_phone`      | VARCHAR |                            | NULL | 伦理委员会联系电话     |
| 15  | `ethic_committee_contact_email`      | VARCHAR |                            | NULL | 伦理委员会联系邮箱     |




### 索引


| 索引名                                       | 字段                                            | 类型     |
| ----------------------------------------- | --------------------------------------------- | ------ |
| `idx_ctr_trial_ethic_registration_number` | `registration_number`                         | 普通     |
| `idx_ctr_trial_ethic_unique`              | `registration_number`, `ethic_committee_name` | UNIQUE |


---



## 3. ctr_trial_disease — ChiCTR 目标疾病表



### 字段


| 序号  | 字段名                      | 数据类型    | 约束                         | 默认值  | 说明         |
| --- | ------------------------ | ------- | -------------------------- | ---- | ---------- |
| 1   | `id`                     | INTEGER | PRIMARY KEY, AUTOINCREMENT | -    | 自增主键       |
| 2   | `registration_number`    | VARCHAR | NOT NULL                   | -    | 注册号        |
| 3   | `target_disease`         | VARCHAR |                            | NULL | 目标疾病(中文)   |
| 4   | `target_disease_en`      | VARCHAR |                            | NULL | 目标疾病(英文)   |
| 5   | `target_disease_code`    | VARCHAR |                            | NULL | 目标疾病代码(中文) |
| 6   | `target_disease_code_en` | VARCHAR |                            | NULL | 目标疾病代码(英文) |
| 7   | `is_update`              | INTEGER | NOT NULL                   | 0    | 是否已更新      |
| 8   | `delete_status`          | INTEGER | NOT NULL                   | 0    | 删除状态       |




### 索引


| 索引名                                         | 字段                                      | 类型     |
| ------------------------------------------- | --------------------------------------- | ------ |
| `idx_ctr_trial_disease_registration_number` | `registration_number`                   | 普通     |
| `idx_ctr_trial_disease_unique`              | `registration_number`, `target_disease` | UNIQUE |


---



## 4. ctr_trial_detail — ChiCTR 临床试验详情表



### 字段



#### 基本信息字段


| 序号  | 字段名                      | 数据类型    | 约束                         | 默认值  | 说明       |
| --- | ------------------------ | ------- | -------------------------- | ---- | -------- |
| 1   | `id`                     | INTEGER | PRIMARY KEY, AUTOINCREMENT | -    | 自增主键     |
| 2   | `registration_number`    | VARCHAR | NOT NULL                   | -    | 注册号      |
| 3   | `last_refreshed_date`    | VARCHAR |                            | NULL | 最后刷新日期   |
| 4   | `registration_date`      | VARCHAR |                            | NULL | 注册日期     |
| 5   | `registration_status`    | VARCHAR |                            | NULL | 注册状态(中文) |
| 6   | `registration_status_en` | VARCHAR |                            | NULL | 注册状态(英文) |




#### 标题相关字段


| 序号  | 字段名                   | 数据类型    | 约束  | 默认值  | 说明       |
| --- | --------------------- | ------- | --- | ---- | -------- |
| 7   | `public_title`        | VARCHAR |     | NULL | 公开标题(中文) |
| 8   | `public_title_en`     | VARCHAR |     | NULL | 公开标题(英文) |
| 9   | `english_acronym`     | VARCHAR |     | NULL | 英文缩写(中文) |
| 10  | `english_acronym_en`  | VARCHAR |     | NULL | 英文缩写(英文) |
| 11  | `scientific_title`    | VARCHAR |     | NULL | 科学标题(中文) |
| 12  | `scientific_title_en` | VARCHAR |     | NULL | 科学标题(英文) |
| 13  | `study_subject_id`    | VARCHAR |     | NULL | 研究受试者ID  |




#### 申请人信息字段


| 序号  | 字段名                        | 数据类型    | 约束  | 默认值  | 说明          |
| --- | -------------------------- | ------- | --- | ---- | ----------- |
| 14  | `applicant`                | VARCHAR |     | NULL | 申请人(中文)     |
| 15  | `applicant_en`             | VARCHAR |     | NULL | 申请人(英文)     |
| 16  | `study_leader`             | VARCHAR |     | NULL | 研究负责人(中文)   |
| 17  | `study_leader_en`          | VARCHAR |     | NULL | 研究负责人(英文)   |
| 18  | `applicant_phone`          | VARCHAR |     | NULL | 申请人电话       |
| 19  | `study_leader_phone`       | VARCHAR |     | NULL | 研究负责人电话     |
| 20  | `applicant_fax`            | VARCHAR |     | NULL | 申请人传真       |
| 21  | `study_leader_fax`         | VARCHAR |     | NULL | 研究负责人传真     |
| 22  | `applicant_email`          | VARCHAR |     | NULL | 申请人邮箱       |
| 23  | `study_leader_email`       | VARCHAR |     | NULL | 研究负责人邮箱     |
| 24  | `applicant_website`        | VARCHAR |     | NULL | 申请人网站       |
| 25  | `study_leader_website`     | VARCHAR |     | NULL | 研究负责人网站     |
| 26  | `applicant_address`        | VARCHAR |     | NULL | 申请人地址(中文)   |
| 27  | `applicant_address_en`     | VARCHAR |     | NULL | 申请人地址(英文)   |
| 28  | `study_leader_address`     | VARCHAR |     | NULL | 研究负责人地址(中文) |
| 29  | `study_leader_address_en`  | VARCHAR |     | NULL | 研究负责人地址(英文) |
| 30  | `applicant_postcode`       | VARCHAR |     | NULL | 申请人邮编       |
| 31  | `study_leader_postcode`    | VARCHAR |     | NULL | 研究负责人邮编     |
| 32  | `applicant_institution`    | VARCHAR |     | NULL | 申请人单位(中文)   |
| 33  | `applicant_institution_en` | VARCHAR |     | NULL | 申请人单位(英文)   |
| 34  | `leader_affiliation`       | VARCHAR |     | NULL | 负责人所属单位(中文) |
| 35  | `leader_affiliation_en`    | VARCHAR |     | NULL | 负责人所属单位(英文) |




#### 伦理委员会信息字段


| 序号  | 字段名                                  | 数据类型    | 约束  | 默认值  | 说明            |
| --- | ------------------------------------ | ------- | --- | ---- | ------------- |
| 36  | `ethic_committee_approved`           | VARCHAR |     | NULL | 伦理委员会批准(中文)   |
| 37  | `ethic_committee_approved_en`        | VARCHAR |     | NULL | 伦理委员会批准(英文)   |
| 38  | `ethic_committee_no`                 | VARCHAR |     | NULL | 伦理委员会批件号      |
| 39  | `ethic_committee_file`               | VARCHAR |     | NULL | 伦理委员会批件文件     |
| 40  | `ethic_committee_name`               | VARCHAR |     | NULL | 伦理委员会名称(中文)   |
| 41  | `ethic_committee_name_en`            | VARCHAR |     | NULL | 伦理委员会名称(英文)   |
| 42  | `ethic_committee_approval_date`      | VARCHAR |     | NULL | 伦理委员会批准日期     |
| 43  | `ethic_committee_contact_name`       | VARCHAR |     | NULL | 伦理委员会联系人(中文)  |
| 44  | `ethic_committee_contact_name_en`    | VARCHAR |     | NULL | 伦理委员会联系人(英文)  |
| 45  | `ethic_committee_contact_address`    | VARCHAR |     | NULL | 伦理委员会联系地址(中文) |
| 46  | `ethic_committee_contact_address_en` | VARCHAR |     | NULL | 伦理委员会联系地址(英文) |
| 47  | `ethic_committee_contact_phone`      | VARCHAR |     | NULL | 伦理委员会联系电话     |
| 48  | `ethic_committee_contact_email`      | VARCHAR |     | NULL | 伦理委员会联系邮箱     |




#### 赞助商和资金来源字段


| 序号  | 字段名                          | 数据类型    | 约束  | 默认值  | 说明          |
| --- | ---------------------------- | ------- | --- | ---- | ----------- |
| 49  | `primary_sponsor`            | VARCHAR |     | NULL | 主要申办方(中文)   |
| 50  | `primary_sponsor_en`         | VARCHAR |     | NULL | 主要申办方(英文)   |
| 51  | `primary_sponsor_address`    | VARCHAR |     | NULL | 主要申办方地址(中文) |
| 52  | `primary_sponsor_address_en` | VARCHAR |     | NULL | 主要申办方地址(英文) |
| 53  | `secondary_sponsor`          | VARCHAR |     | NULL | 副申办方        |
| 54  | `funding_source`             | VARCHAR |     | NULL | 资金来源(中文)    |
| 55  | `funding_source_en`          | VARCHAR |     | NULL | 资金来源(英文)    |




#### 研究相关信息字段


| 序号  | 字段名                        | 数据类型    | 约束  | 默认值  | 说明         |
| --- | -------------------------- | ------- | --- | ---- | ---------- |
| 56  | `target_disease`           | VARCHAR |     | NULL | 目标疾病(中文)   |
| 57  | `target_disease_en`        | VARCHAR |     | NULL | 目标疾病(英文)   |
| 58  | `target_disease_code`      | VARCHAR |     | NULL | 目标疾病代码(中文) |
| 59  | `target_disease_code_en`   | VARCHAR |     | NULL | 目标疾病代码(英文) |
| 60  | `study_type`               | VARCHAR |     | NULL | 研究类型(中文)   |
| 61  | `study_type_en`            | VARCHAR |     | NULL | 研究类型(英文)   |
| 62  | `study_phase`              | VARCHAR |     | NULL | 研究分期(中文)   |
| 63  | `study_phase_en`           | VARCHAR |     | NULL | 研究分期(英文)   |
| 64  | `study_design`             | TEXT    |     | NULL | 研究设计(中文)   |
| 65  | `study_design_en`          | TEXT    |     | NULL | 研究设计(英文)   |
| 66  | `study_objectives`         | TEXT    |     | NULL | 研究目标(中文)   |
| 67  | `study_objectives_en`      | TEXT    |     | NULL | 研究目标(英文)   |
| 68  | `treatment_description`    | TEXT    |     | NULL | 治疗说明(中文)   |
| 69  | `treatment_description_en` | TEXT    |     | NULL | 治疗说明(英文)   |
| 70  | `inclusion_criteria`       | TEXT    |     | NULL | 纳入标准(中文)   |
| 71  | `inclusion_criteria_en`    | TEXT    |     | NULL | 纳入标准(英文)   |
| 72  | `exclusion_criteria`       | TEXT    |     | NULL | 排除标准(中文)   |
| 73  | `exclusion_criteria_en`    | TEXT    |     | NULL | 排除标准(英文)   |




#### 时间相关字段


| 序号  | 字段名                          | 数据类型    | 约束  | 默认值  | 说明       |
| --- | ---------------------------- | ------- | --- | ---- | -------- |
| 74  | `study_execution_start_time` | VARCHAR |     | NULL | 研究执行开始时间 |
| 75  | `study_execution_end_time`   | VARCHAR |     | NULL | 研究执行结束时间 |
| 76  | `recruiting_start_time`      | VARCHAR |     | NULL | 招募开始时间   |
| 77  | `recruiting_end_time`        | VARCHAR |     | NULL | 招募结束时间   |




#### JSON 格式字段


| 序号  | 字段名                     | 数据类型 | 约束  | 默认值  | 说明            |
| --- | ----------------------- | ---- | --- | ---- | ------------- |
| 78  | `interventions`         | TEXT |     | NULL | 干预措施（JSON 格式） |
| 79  | `recruitment_locations` | TEXT |     | NULL | 招募地点（JSON 格式） |
| 80  | `outcomes`              | TEXT |     | NULL | 结局指标（JSON 格式） |
| 81  | `sample_collection`     | TEXT |     | NULL | 样本采集（JSON 格式） |




#### 其他研究信息字段


| 序号  | 字段名                       | 数据类型    | 约束  | 默认值  | 说明                 |
| --- | ------------------------- | ------- | --- | ---- | ------------------ |
| 82  | `recruiting_status`       | VARCHAR |     | NULL | 招募状态(中文)           |
| 83  | `recruiting_status_en`    | VARCHAR |     | NULL | 招募状态(英文)           |
| 84  | `participant_age`         | VARCHAR |     | NULL | 参与者年龄              |
| 85  | `gender`                  | VARCHAR |     | NULL | 性别                 |
| 86  | `randomization_method`    | VARCHAR |     | NULL | 随机化方法(中文)          |
| 87  | `randomization_method_en` | VARCHAR |     | NULL | 随机化方法(英文)          |
| 88  | `result_publication`      | VARCHAR |     | NULL | 结果发表               |
| 89  | `blinding`                | VARCHAR |     | NULL | 盲法(中文)             |
| 90  | `blinding_en`             | VARCHAR |     | NULL | 盲法(英文)             |
| 91  | `final_results`           | TEXT    |     | NULL | 最终结果(中文)           |
| 92  | `final_results_en`        | TEXT    |     | NULL | 最终结果(英文)           |
| 93  | `ipd_sharing`             | VARCHAR |     | NULL | IPD共享(中文)          |
| 94  | `ipd_sharing_method`      | VARCHAR |     | NULL | IPD共享方式(中文)        |
| 95  | `ipd_sharing_method_en`   | VARCHAR |     | NULL | IPD共享方式(英文)        |
| 96  | `data_management`         | VARCHAR |     | NULL | 数据管理(中文)           |
| 97  | `data_management_en`      | VARCHAR |     | NULL | 数据管理(英文)           |
| 98  | `safety_committee`        | VARCHAR |     | NULL | 安全委员会(中文)          |
| 99  | `safety_committee_en`     | VARCHAR |     | NULL | 安全委员会(英文)          |
| 100 | `is_parsed`               | INTEGER |     | 0    | 是否已解析（0=未解析，1=已解析） |




### 索引


| 索引名                                               | 字段                    | 类型     |
| ------------------------------------------------- | --------------------- | ------ |
| `idx_ctr_trial_detail_is_parsed`                  | `is_parsed`           | 普通     |
| `idx_ctr_trial_detail_last_refreshed_date`        | `last_refreshed_date` | 普通     |
| `idx_ctr_trial_detail_registration_date`          | `registration_date`   | 普通     |
| `idx_ctr_trial_detail_registration_number`        | `registration_number` | 普通     |
| `idx_ctr_trial_detail_registration_number_unique` | `registration_number` | UNIQUE |


---



## 5. ctr_trial_institution — ChiCTR 参与机构表



### 字段


| 序号  | 字段名                   | 数据类型    | 约束                         | 默认值  | 说明     |
| --- | --------------------- | ------- | -------------------------- | ---- | ------ |
| 1   | `id`                  | INTEGER | PRIMARY KEY, AUTOINCREMENT | -    | 自增主键   |
| 2   | `registration_number` | VARCHAR | NOT NULL                   | -    | 注册号    |
| 3   | `institution_name`    | VARCHAR | NOT NULL                   | -    | 机构名称   |
| 4   | `organization_level`  | VARCHAR |                            | NULL | 机构级别   |
| 5   | `country`             | VARCHAR |                            | NULL | 国家     |
| 6   | `province`            | VARCHAR |                            | NULL | 省      |
| 7   | `city`                | VARCHAR |                            | NULL | 市      |
| 8   | `district`            | VARCHAR |                            | NULL | 区      |
| 9   | `address`             | VARCHAR |                            | NULL | 详细地址   |
| 10  | `is_lead_unit`        | INTEGER | NOT NULL                   | 0    | 是否牵头单位 |




### 索引


| 索引名                                             | 字段                                        | 类型     |
| ----------------------------------------------- | ----------------------------------------- | ------ |
| `idx_ctr_trial_institution_institution_name`    | `institution_name`                        | 普通     |
| `idx_ctr_trial_institution_registration_number` | `registration_number`                     | 普通     |
| `idx_ctr_trial_institution_unique`              | `registration_number`, `institution_name` | UNIQUE |


---



## 6. ctr_trial_investigator — ChiCTR 研究者表



### 字段


| 序号  | 字段名                   | 数据类型    | 约束                         | 默认值  | 说明    |
| --- | --------------------- | ------- | -------------------------- | ---- | ----- |
| 1   | `id`                  | INTEGER | PRIMARY KEY, AUTOINCREMENT | -    | 自增主键  |
| 2   | `registration_number` | VARCHAR | NOT NULL                   | -    | 注册号   |
| 3   | `institution_name`    | VARCHAR |                            | NULL | 机构名称  |
| 4   | `investigator_name`   | VARCHAR |                            | NULL | 研究者姓名 |
| 5   | `phone`               | VARCHAR |                            | NULL | 电话    |
| 6   | `fax`                 | VARCHAR |                            | NULL | 传真    |
| 7   | `email`               | VARCHAR |                            | NULL | 邮箱    |
| 8   | `country`             | VARCHAR |                            | NULL | 国家    |
| 9   | `province`            | VARCHAR |                            | NULL | 省     |
| 10  | `city`                | VARCHAR |                            | NULL | 市     |
| 11  | `district`            | VARCHAR |                            | NULL | 区     |
| 12  | `address`             | VARCHAR |                            | NULL | 详细地址  |




### 索引


| 索引名                                              | 字段                                                             | 类型     |
| ------------------------------------------------ | -------------------------------------------------------------- | ------ |
| `idx_ctr_trial_investigator_institution_name`    | `institution_name`                                             | 普通     |
| `idx_ctr_trial_investigator_registration_number` | `registration_number`                                          | 普通     |
| `idx_ctr_trial_investigator_unique`              | `registration_number`, `institution_name`, `investigator_name` | UNIQUE |


---



## 7. ctr_trial_change_detail — ChiCTR 变更详情表

字段与 `ctr_trial_detail` 完全相同（不含 `is_parsed`），用于存储历史版本的完整详情快照。

### 字段



#### 基本信息字段


| 序号  | 字段名                      | 数据类型    | 约束                         | 默认值  | 说明       |
| --- | ------------------------ | ------- | -------------------------- | ---- | -------- |
| 1   | `id`                     | INTEGER | PRIMARY KEY, AUTOINCREMENT | -    | 自增主键     |
| 2   | `registration_number`    | VARCHAR | NOT NULL                   | -    | 注册号      |
| 3   | `last_refreshed_date`    | VARCHAR |                            | NULL | 最后刷新日期   |
| 4   | `registration_date`      | VARCHAR |                            | NULL | 注册日期     |
| 5   | `registration_status`    | VARCHAR |                            | NULL | 注册状态(中文) |
| 6   | `registration_status_en` | VARCHAR |                            | NULL | 注册状态(英文) |




#### 标题相关字段


| 序号  | 字段名                   | 数据类型    | 约束  | 默认值  | 说明       |
| --- | --------------------- | ------- | --- | ---- | -------- |
| 7   | `public_title`        | VARCHAR |     | NULL | 公开标题(中文) |
| 8   | `public_title_en`     | VARCHAR |     | NULL | 公开标题(英文) |
| 9   | `english_acronym`     | VARCHAR |     | NULL | 英文缩写(中文) |
| 10  | `english_acronym_en`  | VARCHAR |     | NULL | 英文缩写(英文) |
| 11  | `scientific_title`    | VARCHAR |     | NULL | 科学标题(中文) |
| 12  | `scientific_title_en` | VARCHAR |     | NULL | 科学标题(英文) |
| 13  | `study_subject_id`    | VARCHAR |     | NULL | 研究受试者ID  |




#### 申请人信息字段


| 序号  | 字段名                        | 数据类型    | 约束  | 默认值  | 说明          |
| --- | -------------------------- | ------- | --- | ---- | ----------- |
| 14  | `applicant`                | VARCHAR |     | NULL | 申请人(中文)     |
| 15  | `applicant_en`             | VARCHAR |     | NULL | 申请人(英文)     |
| 16  | `study_leader`             | VARCHAR |     | NULL | 研究负责人(中文)   |
| 17  | `study_leader_en`          | VARCHAR |     | NULL | 研究负责人(英文)   |
| 18  | `applicant_phone`          | VARCHAR |     | NULL | 申请人电话       |
| 19  | `study_leader_phone`       | VARCHAR |     | NULL | 研究负责人电话     |
| 20  | `applicant_fax`            | VARCHAR |     | NULL | 申请人传真       |
| 21  | `study_leader_fax`         | VARCHAR |     | NULL | 研究负责人传真     |
| 22  | `applicant_email`          | VARCHAR |     | NULL | 申请人邮箱       |
| 23  | `study_leader_email`       | VARCHAR |     | NULL | 研究负责人邮箱     |
| 24  | `applicant_website`        | VARCHAR |     | NULL | 申请人网站       |
| 25  | `study_leader_website`     | VARCHAR |     | NULL | 研究负责人网站     |
| 26  | `applicant_address`        | VARCHAR |     | NULL | 申请人地址(中文)   |
| 27  | `applicant_address_en`     | VARCHAR |     | NULL | 申请人地址(英文)   |
| 28  | `study_leader_address`     | VARCHAR |     | NULL | 研究负责人地址(中文) |
| 29  | `study_leader_address_en`  | VARCHAR |     | NULL | 研究负责人地址(英文) |
| 30  | `applicant_postcode`       | VARCHAR |     | NULL | 申请人邮编       |
| 31  | `study_leader_postcode`    | VARCHAR |     | NULL | 研究负责人邮编     |
| 32  | `applicant_institution`    | VARCHAR |     | NULL | 申请人单位(中文)   |
| 33  | `applicant_institution_en` | VARCHAR |     | NULL | 申请人单位(英文)   |
| 34  | `leader_affiliation`       | VARCHAR |     | NULL | 负责人所属单位(中文) |
| 35  | `leader_affiliation_en`    | VARCHAR |     | NULL | 负责人所属单位(英文) |




#### 伦理委员会信息字段


| 序号  | 字段名                                  | 数据类型    | 约束  | 默认值  | 说明            |
| --- | ------------------------------------ | ------- | --- | ---- | ------------- |
| 36  | `ethic_committee_approved`           | VARCHAR |     | NULL | 伦理委员会批准(中文)   |
| 37  | `ethic_committee_approved_en`        | VARCHAR |     | NULL | 伦理委员会批准(英文)   |
| 38  | `ethic_committee_no`                 | VARCHAR |     | NULL | 伦理委员会批件号      |
| 39  | `ethic_committee_file`               | VARCHAR |     | NULL | 伦理委员会批件文件     |
| 40  | `ethic_committee_name`               | VARCHAR |     | NULL | 伦理委员会名称(中文)   |
| 41  | `ethic_committee_name_en`            | VARCHAR |     | NULL | 伦理委员会名称(英文)   |
| 42  | `ethic_committee_approval_date`      | VARCHAR |     | NULL | 伦理委员会批准日期     |
| 43  | `ethic_committee_contact_name`       | VARCHAR |     | NULL | 伦理委员会联系人(中文)  |
| 44  | `ethic_committee_contact_name_en`    | VARCHAR |     | NULL | 伦理委员会联系人(英文)  |
| 45  | `ethic_committee_contact_address`    | VARCHAR |     | NULL | 伦理委员会联系地址(中文) |
| 46  | `ethic_committee_contact_address_en` | VARCHAR |     | NULL | 伦理委员会联系地址(英文) |
| 47  | `ethic_committee_contact_phone`      | VARCHAR |     | NULL | 伦理委员会联系电话     |
| 48  | `ethic_committee_contact_email`      | VARCHAR |     | NULL | 伦理委员会联系邮箱     |




#### 赞助商和资金来源字段


| 序号  | 字段名                          | 数据类型    | 约束  | 默认值  | 说明          |
| --- | ---------------------------- | ------- | --- | ---- | ----------- |
| 49  | `primary_sponsor`            | VARCHAR |     | NULL | 主要申办方(中文)   |
| 50  | `primary_sponsor_en`         | VARCHAR |     | NULL | 主要申办方(英文)   |
| 51  | `primary_sponsor_address`    | VARCHAR |     | NULL | 主要申办方地址(中文) |
| 52  | `primary_sponsor_address_en` | VARCHAR |     | NULL | 主要申办方地址(英文) |
| 53  | `secondary_sponsor`          | VARCHAR |     | NULL | 副申办方        |
| 54  | `funding_source`             | VARCHAR |     | NULL | 资金来源(中文)    |
| 55  | `funding_source_en`          | VARCHAR |     | NULL | 资金来源(英文)    |




#### 研究相关信息字段


| 序号  | 字段名                        | 数据类型    | 约束  | 默认值  | 说明         |
| --- | -------------------------- | ------- | --- | ---- | ---------- |
| 56  | `target_disease`           | VARCHAR |     | NULL | 目标疾病(中文)   |
| 57  | `target_disease_en`        | VARCHAR |     | NULL | 目标疾病(英文)   |
| 58  | `target_disease_code`      | VARCHAR |     | NULL | 目标疾病代码(中文) |
| 59  | `target_disease_code_en`   | VARCHAR |     | NULL | 目标疾病代码(英文) |
| 60  | `study_type`               | VARCHAR |     | NULL | 研究类型(中文)   |
| 61  | `study_type_en`            | VARCHAR |     | NULL | 研究类型(英文)   |
| 62  | `study_phase`              | VARCHAR |     | NULL | 研究分期(中文)   |
| 63  | `study_phase_en`           | VARCHAR |     | NULL | 研究分期(英文)   |
| 64  | `study_design`             | TEXT    |     | NULL | 研究设计(中文)   |
| 65  | `study_design_en`          | TEXT    |     | NULL | 研究设计(英文)   |
| 66  | `study_objectives`         | TEXT    |     | NULL | 研究目标(中文)   |
| 67  | `study_objectives_en`      | TEXT    |     | NULL | 研究目标(英文)   |
| 68  | `treatment_description`    | TEXT    |     | NULL | 治疗说明(中文)   |
| 69  | `treatment_description_en` | TEXT    |     | NULL | 治疗说明(英文)   |
| 70  | `inclusion_criteria`       | TEXT    |     | NULL | 纳入标准(中文)   |
| 71  | `inclusion_criteria_en`    | TEXT    |     | NULL | 纳入标准(英文)   |
| 72  | `exclusion_criteria`       | TEXT    |     | NULL | 排除标准(中文)   |
| 73  | `exclusion_criteria_en`    | TEXT    |     | NULL | 排除标准(英文)   |




#### 时间相关字段


| 序号  | 字段名                          | 数据类型    | 约束  | 默认值  | 说明       |
| --- | ---------------------------- | ------- | --- | ---- | -------- |
| 74  | `study_execution_start_time` | VARCHAR |     | NULL | 研究执行开始时间 |
| 75  | `study_execution_end_time`   | VARCHAR |     | NULL | 研究执行结束时间 |
| 76  | `recruiting_start_time`      | VARCHAR |     | NULL | 招募开始时间   |
| 77  | `recruiting_end_time`        | VARCHAR |     | NULL | 招募结束时间   |




#### JSON 格式字段


| 序号  | 字段名                     | 数据类型 | 约束  | 默认值  | 说明            |
| --- | ----------------------- | ---- | --- | ---- | ------------- |
| 78  | `interventions`         | TEXT |     | NULL | 干预措施（JSON 格式） |
| 79  | `recruitment_locations` | TEXT |     | NULL | 招募地点（JSON 格式） |
| 80  | `outcomes`              | TEXT |     | NULL | 结局指标（JSON 格式） |
| 81  | `sample_collection`     | TEXT |     | NULL | 样本采集（JSON 格式） |




#### 其他研究信息字段


| 序号  | 字段名                       | 数据类型    | 约束  | 默认值  | 说明          |
| --- | ------------------------- | ------- | --- | ---- | ----------- |
| 82  | `recruiting_status`       | VARCHAR |     | NULL | 招募状态(中文)    |
| 83  | `recruiting_status_en`    | VARCHAR |     | NULL | 招募状态(英文)    |
| 84  | `participant_age`         | VARCHAR |     | NULL | 参与者年龄       |
| 85  | `gender`                  | VARCHAR |     | NULL | 性别          |
| 86  | `randomization_method`    | VARCHAR |     | NULL | 随机化方法(中文)   |
| 87  | `randomization_method_en` | VARCHAR |     | NULL | 随机化方法(英文)   |
| 88  | `result_publication`      | VARCHAR |     | NULL | 结果发表        |
| 89  | `blinding`                | VARCHAR |     | NULL | 盲法(中文)      |
| 90  | `blinding_en`             | VARCHAR |     | NULL | 盲法(英文)      |
| 91  | `final_results`           | TEXT    |     | NULL | 最终结果(中文)    |
| 92  | `final_results_en`        | TEXT    |     | NULL | 最终结果(英文)    |
| 93  | `ipd_sharing`             | VARCHAR |     | NULL | IPD共享(中文)   |
| 94  | `ipd_sharing_method`      | VARCHAR |     | NULL | IPD共享方式(中文) |
| 95  | `ipd_sharing_method_en`   | VARCHAR |     | NULL | IPD共享方式(英文) |
| 96  | `data_management`         | VARCHAR |     | NULL | 数据管理(中文)    |
| 97  | `data_management_en`      | VARCHAR |     | NULL | 数据管理(英文)    |
| 98  | `safety_committee`        | VARCHAR |     | NULL | 安全委员会(中文)   |
| 99  | `safety_committee_en`     | VARCHAR |     | NULL | 安全委员会(英文)   |




### 索引


| 索引名                                               | 字段                                           | 类型     |
| ------------------------------------------------- | -------------------------------------------- | ------ |
| `idx_ctr_trial_change_detail_last_refreshed_date` | `last_refreshed_date`                        | 普通     |
| `idx_ctr_trial_change_detail_registration_date`   | `registration_date`                          | 普通     |
| `idx_ctr_trial_change_detail_registration_number` | `registration_number`                        | 普通     |
| `idx_ctr_trial_change_detail_reg_no_refresh`      | `registration_number`, `last_refreshed_date` | UNIQUE |


---



## 8. ctr_trial_change — ChiCTR 版本变更表



### 字段


| 序号  | 字段名                   | 数据类型    | 约束                         | 默认值  | 说明    |
| --- | --------------------- | ------- | -------------------------- | ---- | ----- |
| 1   | `id`                  | INTEGER | PRIMARY KEY, AUTOINCREMENT | -    | 自增主键  |
| 2   | `registration_number` | VARCHAR | NOT NULL                   | -    | 注册号   |
| 3   | `version_time`        | VARCHAR |                            | NULL | 版本时间  |
| 4   | `is_download`         | INTEGER | NOT NULL                   | 0    | 是否已下载 |
| 5   | `file_url`            | VARCHAR |                            | NULL | 文件URL |
| 6   | `diff_data`           | TEXT    |                            | NULL | 差异数据  |




### 索引


| 索引名                                        | 字段                                    | 类型     |
| ------------------------------------------ | ------------------------------------- | ------ |
| `idx_ctr_trial_change_registration_number` | `registration_number`                 | 普通     |
| `idx_ctr_trial_change_unique`              | `registration_number`, `version_time` | UNIQUE |


---



## 🔗 表关系

所有表通过 `registration_number` 逻辑关联（无外键约束），以 `ctr_trial` 为主表：

```
ctr_trial (主表)
  ├── ctr_trial_detail        (1:1 — 一个注册号对应一条详情)
  ├── ctr_trial_ethic         (1:N — 一个注册号可有多条伦理记录)
  ├── ctr_trial_disease       (1:N — 一个注册号可有多条疾病记录)
  ├── ctr_trial_institution   (1:N — 一个注册号可有多个参与机构)
  ├── ctr_trial_investigator  (1:N — 一个注册号可有多个研究者)
  ├── ctr_trial_change        (1:N — 一个注册号可有多个版本变更)
  └── ctr_trial_change_detail (1:N — 一个注册号可有多条变更详情)
```

---



## 💻 SQL 创建语句



### ctr_trial

```sql
CREATE TABLE IF NOT EXISTS ctr_trial (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    research_title VARCHAR,
    institution VARCHAR,
    trial_id VARCHAR,
    research_type VARCHAR,
    registration_time VARCHAR,
    history_url VARCHAR,
    is_download INTEGER DEFAULT 0,
    is_update INTEGER DEFAULT 0,
    delete_status INTEGER DEFAULT 0,
    sync_guid VARCHAR(36) NOT NULL UNIQUE,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ctr_trial_delete_status ON ctr_trial (delete_status);
CREATE INDEX idx_ctr_trial_is_download ON ctr_trial (is_download);
CREATE UNIQUE INDEX idx_ctr_trial_registration_number_unique ON ctr_trial (registration_number);
```



### ctr_trial_ethic

```sql
CREATE TABLE IF NOT EXISTS ctr_trial_ethic (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    ethic_committee_name VARCHAR,
    ethic_committee_name_en VARCHAR,
    ethic_committee_approved VARCHAR,
    ethic_committee_approved_en VARCHAR,
    ethic_committee_no VARCHAR,
    ethic_committee_file VARCHAR,
    ethic_committee_approval_date VARCHAR,
    ethic_committee_contact_name VARCHAR,
    ethic_committee_contact_name_en VARCHAR,
    ethic_committee_contact_address VARCHAR,
    ethic_committee_contact_address_en VARCHAR,
    ethic_committee_contact_phone VARCHAR,
    ethic_committee_contact_email VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ctr_trial_ethic_registration_number ON ctr_trial_ethic (registration_number);
CREATE UNIQUE INDEX idx_ctr_trial_ethic_unique ON ctr_trial_ethic (registration_number, ethic_committee_name);
```



### ctr_trial_disease

```sql
CREATE TABLE IF NOT EXISTS ctr_trial_disease (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    target_disease VARCHAR,
    target_disease_en VARCHAR,
    target_disease_code VARCHAR,
    target_disease_code_en VARCHAR,
    is_update INTEGER NOT NULL DEFAULT 0,
    delete_status INTEGER NOT NULL DEFAULT 0,
    sync_guid VARCHAR(36) NOT NULL UNIQUE,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ctr_trial_disease_registration_number ON ctr_trial_disease (registration_number);
CREATE UNIQUE INDEX idx_ctr_trial_disease_unique ON ctr_trial_disease (registration_number, target_disease);
```



### ctr_trial_detail

```sql
CREATE TABLE IF NOT EXISTS ctr_trial_detail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    last_refreshed_date VARCHAR,
    registration_date VARCHAR,
    registration_status VARCHAR,
    registration_status_en VARCHAR,
    public_title VARCHAR,
    public_title_en VARCHAR,
    english_acronym VARCHAR,
    english_acronym_en VARCHAR,
    scientific_title VARCHAR,
    scientific_title_en VARCHAR,
    study_subject_id VARCHAR,
    applicant VARCHAR,
    applicant_en VARCHAR,
    study_leader VARCHAR,
    study_leader_en VARCHAR,
    applicant_phone VARCHAR,
    study_leader_phone VARCHAR,
    applicant_fax VARCHAR,
    study_leader_fax VARCHAR,
    applicant_email VARCHAR,
    study_leader_email VARCHAR,
    applicant_website VARCHAR,
    study_leader_website VARCHAR,
    applicant_address VARCHAR,
    applicant_address_en VARCHAR,
    study_leader_address VARCHAR,
    study_leader_address_en VARCHAR,
    applicant_postcode VARCHAR,
    study_leader_postcode VARCHAR,
    applicant_institution VARCHAR,
    applicant_institution_en VARCHAR,
    leader_affiliation VARCHAR,
    leader_affiliation_en VARCHAR,
    ethic_committee_approved VARCHAR,
    ethic_committee_approved_en VARCHAR,
    ethic_committee_no VARCHAR,
    ethic_committee_file VARCHAR,
    ethic_committee_name VARCHAR,
    ethic_committee_name_en VARCHAR,
    ethic_committee_approval_date VARCHAR,
    ethic_committee_contact_name VARCHAR,
    ethic_committee_contact_name_en VARCHAR,
    ethic_committee_contact_address VARCHAR,
    ethic_committee_contact_address_en VARCHAR,
    ethic_committee_contact_phone VARCHAR,
    ethic_committee_contact_email VARCHAR,
    primary_sponsor VARCHAR,
    primary_sponsor_en VARCHAR,
    primary_sponsor_address VARCHAR,
    primary_sponsor_address_en VARCHAR,
    secondary_sponsor VARCHAR,
    funding_source VARCHAR,
    funding_source_en VARCHAR,
    target_disease VARCHAR,
    target_disease_en VARCHAR,
    target_disease_code VARCHAR,
    target_disease_code_en VARCHAR,
    study_type VARCHAR,
    study_type_en VARCHAR,
    study_phase VARCHAR,
    study_phase_en VARCHAR,
    study_design TEXT,
    study_design_en TEXT,
    study_objectives TEXT,
    study_objectives_en TEXT,
    treatment_description TEXT,
    treatment_description_en TEXT,
    inclusion_criteria TEXT,
    inclusion_criteria_en TEXT,
    exclusion_criteria TEXT,
    exclusion_criteria_en TEXT,
    study_execution_start_time VARCHAR,
    study_execution_end_time VARCHAR,
    recruiting_start_time VARCHAR,
    recruiting_end_time VARCHAR,
    interventions TEXT,
    recruitment_locations TEXT,
    outcomes TEXT,
    sample_collection TEXT,
    recruiting_status VARCHAR,
    recruiting_status_en VARCHAR,
    participant_age VARCHAR,
    gender VARCHAR,
    randomization_method VARCHAR,
    randomization_method_en VARCHAR,
    result_publication VARCHAR,
    blinding VARCHAR,
    blinding_en VARCHAR,
    final_results TEXT,
    final_results_en TEXT,
    ipd_sharing VARCHAR,
    ipd_sharing_method VARCHAR,
    ipd_sharing_method_en VARCHAR,
    data_management VARCHAR,
    data_management_en VARCHAR,
    safety_committee VARCHAR,
    safety_committee_en VARCHAR,
    is_parsed INTEGER DEFAULT 0,
    sync_guid VARCHAR(36) NOT NULL UNIQUE,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ctr_trial_detail_is_parsed ON ctr_trial_detail (is_parsed);
CREATE INDEX idx_ctr_trial_detail_last_refreshed_date ON ctr_trial_detail (last_refreshed_date);
CREATE INDEX idx_ctr_trial_detail_registration_date ON ctr_trial_detail (registration_date);
CREATE INDEX idx_ctr_trial_detail_registration_number ON ctr_trial_detail (registration_number);
CREATE UNIQUE INDEX idx_ctr_trial_detail_registration_number_unique ON ctr_trial_detail (registration_number);
```



### ctr_trial_institution

```sql
CREATE TABLE IF NOT EXISTS ctr_trial_institution (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    institution_name VARCHAR NOT NULL,
    organization_level VARCHAR,
    country VARCHAR,
    province VARCHAR,
    city VARCHAR,
    district VARCHAR,
    address VARCHAR,
    is_lead_unit INTEGER NOT NULL DEFAULT 0,
    sync_guid VARCHAR(36) NOT NULL UNIQUE,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ctr_trial_institution_institution_name ON ctr_trial_institution (institution_name);
CREATE INDEX idx_ctr_trial_institution_registration_number ON ctr_trial_institution (registration_number);
CREATE UNIQUE INDEX idx_ctr_trial_institution_unique ON ctr_trial_institution (registration_number, institution_name);
```



### ctr_trial_investigator

```sql
CREATE TABLE IF NOT EXISTS ctr_trial_investigator (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    institution_name VARCHAR,
    investigator_name VARCHAR,
    phone VARCHAR,
    fax VARCHAR,
    email VARCHAR,
    country VARCHAR,
    province VARCHAR,
    city VARCHAR,
    district VARCHAR,
    address VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ctr_trial_investigator_institution_name ON ctr_trial_investigator (institution_name);
CREATE INDEX idx_ctr_trial_investigator_registration_number ON ctr_trial_investigator (registration_number);
CREATE UNIQUE INDEX idx_ctr_trial_investigator_unique ON ctr_trial_investigator (registration_number, institution_name, investigator_name);
```



### ctr_trial_change_detail

```sql
CREATE TABLE IF NOT EXISTS ctr_trial_change_detail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    last_refreshed_date VARCHAR,
    registration_date VARCHAR,
    registration_status VARCHAR,
    registration_status_en VARCHAR,
    public_title VARCHAR,
    public_title_en VARCHAR,
    english_acronym VARCHAR,
    english_acronym_en VARCHAR,
    scientific_title VARCHAR,
    scientific_title_en VARCHAR,
    study_subject_id VARCHAR,
    applicant VARCHAR,
    applicant_en VARCHAR,
    study_leader VARCHAR,
    study_leader_en VARCHAR,
    applicant_phone VARCHAR,
    study_leader_phone VARCHAR,
    applicant_fax VARCHAR,
    study_leader_fax VARCHAR,
    applicant_email VARCHAR,
    study_leader_email VARCHAR,
    applicant_website VARCHAR,
    study_leader_website VARCHAR,
    applicant_address VARCHAR,
    applicant_address_en VARCHAR,
    study_leader_address VARCHAR,
    study_leader_address_en VARCHAR,
    applicant_postcode VARCHAR,
    study_leader_postcode VARCHAR,
    applicant_institution VARCHAR,
    applicant_institution_en VARCHAR,
    leader_affiliation VARCHAR,
    leader_affiliation_en VARCHAR,
    ethic_committee_approved VARCHAR,
    ethic_committee_approved_en VARCHAR,
    ethic_committee_no VARCHAR,
    ethic_committee_file VARCHAR,
    ethic_committee_name VARCHAR,
    ethic_committee_name_en VARCHAR,
    ethic_committee_approval_date VARCHAR,
    ethic_committee_contact_name VARCHAR,
    ethic_committee_contact_name_en VARCHAR,
    ethic_committee_contact_address VARCHAR,
    ethic_committee_contact_address_en VARCHAR,
    ethic_committee_contact_phone VARCHAR,
    ethic_committee_contact_email VARCHAR,
    primary_sponsor VARCHAR,
    primary_sponsor_en VARCHAR,
    primary_sponsor_address VARCHAR,
    primary_sponsor_address_en VARCHAR,
    secondary_sponsor VARCHAR,
    funding_source VARCHAR,
    funding_source_en VARCHAR,
    target_disease VARCHAR,
    target_disease_en VARCHAR,
    target_disease_code VARCHAR,
    target_disease_code_en VARCHAR,
    study_type VARCHAR,
    study_type_en VARCHAR,
    study_phase VARCHAR,
    study_phase_en VARCHAR,
    study_design TEXT,
    study_design_en TEXT,
    study_objectives TEXT,
    study_objectives_en TEXT,
    treatment_description TEXT,
    treatment_description_en TEXT,
    inclusion_criteria TEXT,
    inclusion_criteria_en TEXT,
    exclusion_criteria TEXT,
    exclusion_criteria_en TEXT,
    study_execution_start_time VARCHAR,
    study_execution_end_time VARCHAR,
    recruiting_start_time VARCHAR,
    recruiting_end_time VARCHAR,
    interventions TEXT,
    recruitment_locations TEXT,
    outcomes TEXT,
    sample_collection TEXT,
    recruiting_status VARCHAR,
    recruiting_status_en VARCHAR,
    participant_age VARCHAR,
    gender VARCHAR,
    randomization_method VARCHAR,
    randomization_method_en VARCHAR,
    result_publication VARCHAR,
    blinding VARCHAR,
    blinding_en VARCHAR,
    final_results TEXT,
    final_results_en TEXT,
    ipd_sharing VARCHAR,
    ipd_sharing_method VARCHAR,
    ipd_sharing_method_en VARCHAR,
    data_management VARCHAR,
    data_management_en VARCHAR,
    safety_committee VARCHAR,
    safety_committee_en VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ctr_trial_change_detail_last_refreshed_date ON ctr_trial_change_detail (last_refreshed_date);
CREATE INDEX idx_ctr_trial_change_detail_registration_date ON ctr_trial_change_detail (registration_date);
CREATE INDEX idx_ctr_trial_change_detail_registration_number ON ctr_trial_change_detail (registration_number);
CREATE UNIQUE INDEX idx_ctr_trial_change_detail_reg_no_refresh ON ctr_trial_change_detail (registration_number, last_refreshed_date);
```



### ctr_trial_change

```sql
CREATE TABLE IF NOT EXISTS ctr_trial_change (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    version_time VARCHAR,
    is_download INTEGER NOT NULL DEFAULT 0,
    file_url VARCHAR,
    diff_data TEXT,
    sync_guid VARCHAR(36) NOT NULL UNIQUE,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ctr_trial_change_registration_number ON ctr_trial_change (registration_number);
CREATE UNIQUE INDEX idx_ctr_trial_change_unique ON ctr_trial_change (registration_number, version_time);
```

---



## 📝 JSON 格式字段详细说明

以下字段存储 JSON 格式数据，出现在 `ctr_trial_detail` 和 `ctr_trial_change_detail` 表中。所有 JSON 字段都是数组格式，可能为空数组 `[]` 或空字符串 `""`。

### 1. interventions (干预措施)

**字段**: `interventions`
**类型**: TEXT (JSON 数组字符串)
**说明**: 存储干预措施的详细信息列表，每个元素代表一个干预组

**JSON 结构示例**:

```json
[
  {
    "group": "试验组",
    "group_en": "Experimental Group",
    "sample_size": "100",
    "intervention": "药物治疗",
    "intervention_en": "Drug Treatment",
    "intervention_code": "C001"
  },
  {
    "group": "对照组",
    "group_en": "Control Group",
    "sample_size": "100",
    "intervention": "安慰剂",
    "intervention_en": "Placebo",
    "intervention_code": "C002"
  }
]
```

**字段说明**:


| 字段名                 | 类型     | 说明         |
| ------------------- | ------ | ---------- |
| `group`             | string | 组别名称（中文）   |
| `group_en`          | string | 组别名称（英文）   |
| `sample_size`       | string | 样本量        |
| `intervention`      | string | 干预措施描述（中文） |
| `intervention_en`   | string | 干预措施描述（英文） |
| `intervention_code` | string | 干预措施代码     |




### 2. recruitment_locations (招募地点)

**字段**: `recruitment_locations`
**类型**: TEXT (JSON 数组字符串)
**说明**: 存储研究实施地点（招募地点）的详细信息列表，每个元素代表一个招募地点

**JSON 结构示例**:

```json
[
  {
    "country": "中国",
    "country_en": "China",
    "province": "北京市",
    "province_en": "Beijing",
    "city": "北京市",
    "city_en": "Beijing",
    "level": "三级",
    "level_en": "Tertiary",
    "institution_hospital": "XX医院",
    "institution_hospital_en": "XX Hospital"
  }
]
```

**字段说明**:


| 字段名                       | 类型     | 说明          |
| ------------------------- | ------ | ----------- |
| `country`                 | string | 国家（中文）      |
| `country_en`              | string | 国家（英文）      |
| `province`                | string | 省份（中文）      |
| `province_en`             | string | 省份（英文）      |
| `city`                    | string | 城市（中文）      |
| `city_en`                 | string | 城市（英文）      |
| `level`                   | string | 医院级别（中文）    |
| `level_en`                | string | 医院级别（英文）    |
| `institution_hospital`    | string | 机构/医院名称（中文） |
| `institution_hospital_en` | string | 机构/医院名称（英文） |




### 3. outcomes (结局指标)

**字段**: `outcomes`
**类型**: TEXT (JSON 数组字符串)
**说明**: 存储测量指标的详细信息列表，每个元素代表一个测量指标

**JSON 结构示例**:

```json
[
  {
    "outcome": "主要终点：有效率",
    "outcome_en": "Primary Endpoint: Response Rate",
    "type": "主要终点",
    "type_en": "Primary Endpoint",
    "measure_time_point": "治疗后4周",
    "measure_time_point_en": "4 weeks after treatment",
    "measure_method": "影像学评估",
    "measure_method_en": "Imaging Assessment"
  }
]
```

**字段说明**:


| 字段名                     | 类型     | 说明          |
| ----------------------- | ------ | ----------- |
| `outcome`               | string | 结果/指标名称（中文） |
| `outcome_en`            | string | 结果/指标名称（英文） |
| `type`                  | string | 指标类型（中文）    |
| `type_en`               | string | 指标类型（英文）    |
| `measure_time_point`    | string | 测量时间点（中文）   |
| `measure_time_point_en` | string | 测量时间点（英文）   |
| `measure_method`        | string | 测量方法（中文）    |
| `measure_method_en`     | string | 测量方法（英文）    |




### 4. sample_collection (样本采集)

**字段**: `sample_collection`
**类型**: TEXT (JSON 数组字符串)
**说明**: 存储采集人体标本的详细信息列表，每个元素代表一种样本类型

**JSON 结构示例**:

```json
[
  {
    "sample_name": "血液样本",
    "sample_name_en": "Blood Sample",
    "tissue": "血液",
    "tissue_en": "Blood",
    "fate_of_sample": "用于基因检测",
    "fate_of_sample_en": "For Genetic Testing",
    "note": "采集后立即处理",
    "note_en": "Process immediately after collection"
  }
]
```

**字段说明**:


| 字段名                 | 类型     | 说明          |
| ------------------- | ------ | ----------- |
| `sample_name`       | string | 样本名称（中文）    |
| `sample_name_en`    | string | 样本名称（英文）    |
| `tissue`            | string | 组织类型（中文）    |
| `tissue_en`         | string | 组织类型（英文）    |
| `fate_of_sample`    | string | 样本用途/去向（中文） |
| `fate_of_sample_en` | string | 样本用途/去向（英文） |
| `note`              | string | 备注信息（中文）    |
| `note_en`           | string | 备注信息（英文）    |




### 5. secondary_sponsor (副申办方)

**字段**: `secondary_sponsor`
**类型**: TEXT (JSON 对象字符串)
**说明**: 存储试验主办单位的详细信息，这是一个单独的对象（不是数组）

**JSON 结构示例**:

```json
{
  "country": "中国",
  "country_en": "China",
  "province": "北京市",
  "province_en": "Beijing",
  "city": "北京市",
  "city_en": "Beijing",
  "institution_hospital": "XX制药公司",
  "institution_hospital_en": "XX Pharmaceutical Company",
  "address": "北京市XX区XX路XX号",
  "address_en": "XX Road, XX District, Beijing"
}
```

**字段说明**:


| 字段名                       | 类型     | 说明          |
| ------------------------- | ------ | ----------- |
| `country`                 | string | 国家（中文）      |
| `country_en`              | string | 国家（英文）      |
| `province`                | string | 省份（中文）      |
| `province_en`             | string | 省份（英文）      |
| `city`                    | string | 城市（中文）      |
| `city_en`                 | string | 城市（英文）      |
| `institution_hospital`    | string | 机构/公司名称（中文） |
| `institution_hospital_en` | string | 机构/公司名称（英文） |
| `address`                 | string | 详细地址（中文）    |
| `address_en`              | string | 详细地址（英文）    |




### JSON 字段使用说明

1. **解析方式**: 使用 `json.loads()` 将 JSON 字符串解析为 Python 对象
  ```python
   import json

   interventions = json.loads(data["interventions"]) if data["interventions"] else []

   for intervention in interventions:
       print(intervention["group"], intervention["intervention"])
  ```
2. **空值处理**:
  - 如果字段为空字符串 `""`，应视为空数组 `[]`
  - 如果字段为 `NULL`，应视为空数组 `[]`
3. **数据验证**:
  - 解析前应检查字段是否为空
  - 解析后应验证 JSON 格式是否正确
  - 访问数组元素前应检查数组长度
4. **查询示例**:
  ```sql
   SELECT registration_number, interventions
   FROM ctr_trial_detail
   WHERE interventions IS NOT NULL AND interventions != '';
  ```

---



## 📝 双语字段

表中包含大量中英双语字段，格式为 `字段名` 和 `字段名_en`：

- 中文字段：存储中文内容
- 英文字段（`_en` 后缀）：存储对应的英文内容

---



## ⚠️ 注意事项

1. **逻辑关联**: 各表通过 `registration_number` 逻辑关联，无外键约束
2. **主键变更**: 所有表主键从 `registration_number` 改为自增 `id`，`registration_number` 通过 UNIQUE 索引保证唯一
3. **审计字段**: 每张表均包含 BaseModel 的 4 个审计字段（`sync_guid`, `is_deleted`, `created_at`, `updated_at`）
4. **软删除**: 使用 `is_deleted` 字段标记删除（0=否，1=是），而非物理删除
5. **JSON 字段**: `interventions`, `recruitment_locations`, `outcomes`, `sample_collection` 存储 JSON 格式数据，使用时需要解析
6. **TEXT 与 VARCHAR**: `study_design`、`study_objectives` 等长文本字段使用 TEXT 类型，其余普通字符串字段使用 VARCHAR
7. **FlexibleDate**: `ctr_trial.registration_time` 使用 `FlexibleDate` 自定义类型，兼容多种日期格式
8. **变更追踪**: `ctr_trial_change` 记录版本变更入口，`ctr_trial_change_detail` 存储对应版本的完整详情快照

