# 登记试验 - 登记试验

> 访问地址：`/cde-trials/trial` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_trial` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：33

---

## 1. 基本信息

| 属性        | 值                                                                      | 状态     |
| --------- | ---------------------------------------------------------------------- | ------ |
| 模块        | 登记试验                                                                   | <br /> |
| 页面        | 临床试验                                                                   | <br /> |
| 访问地址      | `/cde-trials/trial`                                                    | <br /> |
| 数据表       | `cde_trial`                                                            | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde_trial/trial.py`                   | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde_trial/trial.py`                   | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde-trials/trial/model/index.ts`             | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde-trials/trial/components/trial-search.vue` | 已对齐    |

---

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 主键编号 | id | int | 是 | 主键编号 |
| 注册号 | registration_number | varchar | 是 | 注册号 |
| 首次公开信息日期 | first_public_info_date | text | 否 | 首次公开信息日期 |
| 相关注册号 | related_registration_number | text | 否 | 相关注册号 |
| 药品名称 | drug_name | text | 否 | 药品名称 |
| 曾用名 | former_name | text | 否 | 曾用名 |
| 药品类型 | drug_type | text | 否 | 药品类型 |
| 受理号 | acceptance_number | text | 否 | 受理号 |
| 适应症 | indication | text | 否 | 适应症 |
| 专业标题 | professional_title | text | 否 | 专业标题 |
| 通俗标题 | popular_title | text | 否 | 通俗标题 |
| 试验方案编号 | trial_protocol_number | text | 否 | 试验方案编号 |
| 最新方案版本 | latest_protocol_version | text | 否 | 最新方案版本 |
| 版本日期 | version_date | text | 否 | 版本日期 |
| 是否联合用药 | combined_medication | text | 否 | 是否联合用药 |
| 申请人名称 | applicant_name | text | 否 | 申请人名称 |
| 联系人姓名 | contact_name | text | 否 | 联系人姓名 |
| 联系人座机 | contact_landline | text | 否 | 联系人座机 |
| 联系人手机 | contact_mobile | text | 否 | 联系人手机 |
| 联系人邮箱 | contact_email | text | 否 | 联系人邮箱 |
| 联系人地址 | contact_address | text | 否 | 联系人地址 |
| 联系人邮编 | contact_zip_code | text | 否 | 联系人邮编 |
| 试验目的 | trial_purpose | text | 否 | 试验目的 |
| 试验分类 | trial_classification | text | 否 | 试验分类 |
| 试验阶段 | trial_phase | text | 否 | 试验阶段 |
| 设计类型 | design_type | text | 否 | 设计类型 |
| 随机化 | randomization | text | 否 | 随机化 |
| 盲法 | blinding | text | 否 | 盲法 |
| 试验范围 | trial_scope | text | 否 | 试验范围 |
| 年龄 | age | text | 否 | 年龄 |
| 性别 | gender | text | 否 | 性别 |
| 健康志愿者 | healthy_volunteers | text | 否 | 健康志愿者 |
| 纳入标准 | inclusion_criteria | text | 否 | 纳入标准 |
| 排除标准 | exclusion_criteria | text | 否 | 排除标准 |
| 试验药物 | test_drug | mediumtext | 否 | 试验药物 |
| 对照药物 | control_drug | text | 否 | 对照药物 |
| 主要终点 | primary_endpoints | text | 否 | 主要终点 |
| 次要终点 | secondary_endpoints | text | 否 | 次要终点 |
| 数据监查委员会 | data_monitoring_committee | text | 否 | 数据监查委员会 |
| 受试者保险 | insurance_for_subjects | text | 否 | 受试者保险 |
| 主要研究者信息 | principal_investigator_info | text | 否 | 主要研究者信息 |
| 参与机构信息 | participating_institutions_info | mediumtext | 否 | 参与机构信息 |
| 伦理委员会信息 | ethics_committee_info | text | 否 | 伦理委员会信息 |
| 试验状态 | trial_status | text | 否 | 试验状态 |
| 状态描述 | trial_status_desc | text | 否 | 状态描述 |
| 目标入组人数（国内） | target_enrollment_domestic | int | 否 | 目标入组人数（国内） |
| 目标入组人数（国外） | target_enrollment_foreign | int | 否 | 目标入组人数（国外） |
| 当前入组人数（国内） | current_enrollment_domestic | int | 否 | 当前入组人数（国内） |
| 当前入组人数（国外） | current_enrollment_foreign | int | 否 | 当前入组人数（国外） |
| 实际入组总人数（国内） | total_actual_enrollment_domestic | int | 否 | 实际入组总人数（国内） |
| 实际入组总人数（国外） | total_actual_enrollment_foreign | int | 否 | 实际入组总人数（国外） |
| 目标入组人数文本 | target_enrollment | text | 否 | 目标入组人数文本 |
| 已入组人数文本 | current_enrollment | text | 否 | 已入组人数文本 |
| 实际入组总人数文本 | total_actual_enrollment | text | 否 | 实际入组总人数文本 |
| 首次知情同意日期（国内） | first_consent_date_domestic | text | 否 | 首次知情同意日期（国内） |
| 首次知情同意日期（国外） | first_consent_date_foreign | text | 否 | 首次知情同意日期（国外） |
| 首次入组日期（国内） | first_enrollment_date_domestic | text | 否 | 首次入组日期（国内） |
| 首次入组日期（国外） | first_enrollment_date_foreign | text | 否 | 首次入组日期（国外） |
| 完成日期（国内） | completion_date_domestic | text | 否 | 完成日期（国内） |
| 完成日期（国外） | completion_date_foreign | text | 否 | 完成日期（国外） |
| 临床试验结果摘要 | clinical_trial_results_summary | text | 否 | 临床试验结果摘要 |
| 是否已解析 | is_parsed | int | 否 | 是否已解析 |
| 删除状态 | delete_status | int | 否 | 删除状态 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

---

## 3. 表格列

| 序号 | 列名       | 对应字段              | 宽度 | 对齐     | 排序     | 说明     |
| -- | -------- | ----------------- | -- | ------ | ------ | ------ |
| 1  | 序号       | <br />            | 60  | center | <br /> | <br /> |
| 2  | 注册号      | registrationNumber | 160 | center | 是      | <br /> |
| 3  | 药品名称     | drugName          | 200 | left   | 是      | <br /> |
| 4  | 申请人名称    | applicantName     | 200 | left   | 是      | <br /> |
| 5  | 适应症      | indication        | 200 | left   | <br /> | <br /> |
| 6  | 试验阶段     | trialPhase        | 120 | center | 是      | <br /> |
| 7  | 试验状态     | trialStatus       | 120 | center | 是      | <br /> |
| 8  | 首次公开信息日期 | firstPublicInfoDate | 120 | center | 是      | <br /> |

---

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段                | 匹配方式                      | 控件类型 | 说明       |
| -- | --- | ------------------- | ------------------------- | ---- | -------- |
| 1  | 关键字 | keyword             | 模糊，注册号/药物名称/适应症/申请人名称        | input | 基本搜索默认字段 |
| 2  | 主键 ID | idEq               | 精确                       | input | 数字类型     |
| 3  | 注册号（精确） | exactRegistrationNumber | 精确                       | input | <br />   |
| 4  | 注册号（模糊） | registrationNumber | 模糊                       | input | <br />   |
| 5  | 药品名称 | drugName            | 模糊                       | input | <br />   |
| 6  | 适应症 | indication          | 模糊                       | input | <br />   |
| 7  | 试验阶段 | trialPhase          | 精确                       | input | <br />   |
| 8  | 试验状态 | trialStatus         | 精确                       | input | <br />   |
| 9  | 申请人 | applicantName       | 模糊                       | input | <br />   |
| 10 | 是否已解析 | isParsed            | 精确                       | select | 是/否      |
| 11 | 删除状态 | deleteStatus        | 精确                       | input | 数字类型     |

---

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入临床试验数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

---

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整登记信息 |

---

## 7. 备注

- CDE「药物临床试验登记与信息公示平台」主表；注册号为业务主键。
- 子表（申办方、机构、研究者、药物、伦理、变更、统计）建议以注册号关联查看。
- 对标 Insight/医药魔方的中国临床试验数据库。
