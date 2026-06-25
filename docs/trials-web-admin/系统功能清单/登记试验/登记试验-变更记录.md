# 登记试验 - 变更记录

> 访问地址：`/cde-trials/change-log` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_trial_change_log` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：39

---

## 1. 基本信息

| 属性        | 值                                                                             | 状态     |
| --------- | ----------------------------------------------------------------------------- | ------ |
| 模块        | 登记试验                                                                          | <br /> |
| 页面        | 变更日志                                                                          | <br /> |
| 访问地址      | `/cde-trials/change-log`                                                      | <br /> |
| 数据表       | `cde_trial_change_log`                                                        | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde_trial/change_log.py`                    | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde_trial/change_log.py`                    | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde-trials/change-log/model/index.ts`               | 已对齐    |

---

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 主键编号 | id | int | 是 | 主键编号 |
| 注册号 | registration_number | varchar | 是 | 注册号 |
| 来源日期 | source_date | varchar | 是 | 来源日期 |
| 对比日期 | compare_date | varchar | 是 | 对比日期 |
| 相关注册号（旧值） | related_registration_number_old | text | 否 | 相关注册号（旧值） |
| 相关注册号（新值） | related_registration_number_new | text | 否 | 相关注册号（新值） |
| 曾用名（旧值） | former_name_old | text | 否 | 曾用名（旧值） |
| 曾用名（新值） | former_name_new | text | 否 | 曾用名（新值） |
| 通俗标题（旧值） | popular_title_old | text | 否 | 通俗标题（旧值） |
| 通俗标题（新值） | popular_title_new | text | 否 | 通俗标题（新值） |
| 方案重复原因（旧值） | trial_protocol_dup_reason_old | text | 否 | 方案重复原因（旧值） |
| 方案重复原因（新值） | trial_protocol_dup_reason_new | text | 否 | 方案重复原因（新值） |
| 最新方案版本（旧值） | latest_protocol_version_old | text | 否 | 最新方案版本（旧值） |
| 最新方案版本（新值） | latest_protocol_version_new | text | 否 | 最新方案版本（新值） |
| 版本日期（旧值） | version_date_old | text | 否 | 版本日期（旧值） |
| 版本日期（新值） | version_date_new | text | 否 | 版本日期（新值） |
| 联系人姓名（旧值） | contact_name_old | text | 否 | 联系人姓名（旧值） |
| 联系人姓名（新值） | contact_name_new | text | 否 | 联系人姓名（新值） |
| 联系人座机（旧值） | contact_landline_old | text | 否 | 联系人座机（旧值） |
| 联系人座机（新值） | contact_landline_new | text | 否 | 联系人座机（新值） |
| 联系人手机（旧值） | contact_mobile_old | text | 否 | 联系人手机（旧值） |
| 联系人手机（新值） | contact_mobile_new | text | 否 | 联系人手机（新值） |
| 联系人邮箱（旧值） | contact_email_old | text | 否 | 联系人邮箱（旧值） |
| 联系人邮箱（新值） | contact_email_new | text | 否 | 联系人邮箱（新值） |
| 联系人地址（旧值） | contact_address_old | text | 否 | 联系人地址（旧值） |
| 联系人地址（新值） | contact_address_new | text | 否 | 联系人地址（新值） |
| 联系人邮编（旧值） | contact_zip_code_old | text | 否 | 联系人邮编（旧值） |
| 联系人邮编（新值） | contact_zip_code_new | text | 否 | 联系人邮编（新值） |
| 资金来源（旧值） | funding_source_old | text | 否 | 资金来源（旧值） |
| 资金来源（新值） | funding_source_new | text | 否 | 资金来源（新值） |
| 纳入标准（旧值） | inclusion_criteria_old | text | 否 | 纳入标准（旧值） |
| 纳入标准（新值） | inclusion_criteria_new | text | 否 | 纳入标准（新值） |
| 排除标准（旧值） | exclusion_criteria_old | text | 否 | 排除标准（旧值） |
| 排除标准（新值） | exclusion_criteria_new | text | 否 | 排除标准（新值） |
| 受试者保险（旧值） | insurance_for_subjects_old | text | 否 | 受试者保险（旧值） |
| 受试者保险（新值） | insurance_for_subjects_new | text | 否 | 受试者保险（新值） |
| 主要研究者信息（旧值） | principal_investigator_info_old | text | 否 | 主要研究者信息（旧值） |
| 主要研究者信息（新值） | principal_investigator_info_new | text | 否 | 主要研究者信息（新值） |
| 参与机构信息（旧值） | participating_institutions_info_old | mediumtext | 否 | 参与机构信息（旧值） |
| 参与机构信息（新值） | participating_institutions_info_new | mediumtext | 否 | 参与机构信息（新值） |
| 试验状态（旧值） | trial_status_old | text | 否 | 试验状态（旧值） |
| 试验状态（新值） | trial_status_new | text | 否 | 试验状态（新值） |
| 当前入组人数（国内）（旧值） | current_enrollment_domestic_old | int | 否 | 当前入组人数（国内）（旧值） |
| 当前入组人数（国内）（新值） | current_enrollment_domestic_new | int | 否 | 当前入组人数（国内）（新值） |
| 当前入组人数（国外）（旧值） | current_enrollment_foreign_old | int | 否 | 当前入组人数（国外）（旧值） |
| 当前入组人数（国外）（新值） | current_enrollment_foreign_new | int | 否 | 当前入组人数（国外）（新值） |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

---

## 3. 表格列

| 序号 | 列名   | 对应字段              | 宽度 | 对齐     | 排序     | 说明     |
| -- | ---- | ----------------- | -- | ------ | ------ | ------ |
| 1  | 序号   | <br />            | 60  | center | <br /> | <br /> |
| 2  | 注册号  | registrationNumber | 160 | center | 是      | <br /> |
| 3  | 来源日期 | sourceDate         | 120 | center | 是      | 默认倒序   |
| 4  | 对比日期 | compareDate        | 120 | center | 是      | <br /> |

---

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段  | 匹配方式       | 控件类型 | 说明       |
| -- | --- | ----- | ---------- | ---- | -------- |
| 1  | 关键字 | keyword | 模糊，注册号     | input | 基本搜索默认字段 |

---

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入变更记录数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

---

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整变更记录信息 |

---

## 7. 备注

- CDE 临床试验登记的「变更日志」明细；通过定时比对历史数据增量生成。
- 对标 Insight 的试验变更追踪模块。
