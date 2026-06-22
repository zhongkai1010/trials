# 登记试验 - 登记统计

> 访问地址：`/cde-trials/statistic` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_trial_statistic` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：40

---

## 1. 基本信息

| 属性        | 值                                                                               | 状态     |
| --------- | ------------------------------------------------------------------------------- | ------ |
| 模块        | 登记试验                                                                            | <br /> |
| 页面        | 试验统计                                                                            | <br /> |
| 访问地址      | `/cde-trials/statistic`                                                         | <br /> |
| 数据表       | `cde_trial_statistic`                                                           | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde_trial/statistic.py`                       | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde_trial/statistic.py`                       | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde-trials/statistic/model/index.ts`                  | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde-trials/statistic/components/statistic-search.vue` | 已对齐    |

---

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 主键编号 | id | int | 是 | 主键编号 |
| 注册号 | registration_number | varchar | 是 | 注册号 |
| 国内入组完成率(%) | enrollment_completion_rate_domestic | float | 否 | 国内入组完成率(%) |
| 国外入组完成率(%) | enrollment_completion_rate_foreign | float | 否 | 国外入组完成率(%) |
| 总体入组完成率(%) | enrollment_completion_rate_overall | float | 否 | 总体入组完成率(%) |
| 国内入组贡献率(%) | domestic_contribution_rate | float | 否 | 国内入组贡献率(%) |
| 国内入组速度(人/天) | enrollment_speed_domestic | float | 否 | 国内入组速度(人/天) |
| 国外入组速度(人/天) | enrollment_speed_foreign | float | 否 | 国外入组速度(人/天) |
| 国内平均每中心入组人数 | avg_enrollment_per_center_domestic | float | 否 | 国内平均每中心入组人数 |
| 国外平均每中心入组人数 | avg_enrollment_per_center_foreign | float | 否 | 国外平均每中心入组人数 |
| 试验总时长(天) | trial_total_duration_days | int | 否 | 试验总时长(天) |
| 启动时间(天) | startup_time_days | int | 否 | 启动时间(天) |
| 招募期(天) | recruitment_period_days | int | 否 | 招募期(天) |
| 随访期(天) | followup_period_days | int | 否 | 随访期(天) |
| 试验分期 | trial_phase | text | 否 | 试验分期 |
| 设计类型 | design_type | varchar | 否 | 设计类型 |
| 随机化 | randomization | varchar | 否 | 随机化 |
| 盲法 | blinding | varchar | 否 | 盲法 |
| 试验范围 | trial_scope | varchar | 否 | 试验范围 |
| 是否有数据监察委员会(0/1) | has_dmc | int | 否 | 是否有数据监察委员会(0/1) |
| 是否有受试者保险(0/1) | has_insurance | int | 否 | 是否有受试者保险(0/1) |
| 主要终点数量 | primary_endpoint_count | int | 否 | 主要终点数量 |
| 次要终点数量 | secondary_endpoint_count | int | 否 | 次要终点数量 |
| 入选标准条数 | inclusion_criteria_count | int | 否 | 入选标准条数 |
| 排除标准条数 | exclusion_criteria_count | int | 否 | 排除标准条数 |
| 入排标准总条数 | criteria_total_count | int | 否 | 入排标准总条数 |
| 性别要求 | gender_requirement | varchar | 否 | 性别要求 |
| 年龄要求 | age_requirement | varchar | 否 | 年龄要求 |
| 是否允许健康受试者(0/1) | allows_healthy_volunteers | int | 否 | 是否允许健康受试者(0/1) |
| 参与中心总数 | participating_center_count | int | 否 | 参与中心总数 |
| 国内中心数 | domestic_center_count | int | 否 | 国内中心数 |
| 国外中心数 | foreign_center_count | int | 否 | 国外中心数 |
| 主要研究者人数 | pi_count | int | 否 | 主要研究者人数 |
| 药物类型 | drug_type | varchar | 否 | 药物类型 |
| 试验药条数 | test_drug_count | int | 否 | 试验药条数 |
| 对照药条数 | control_drug_count | int | 否 | 对照药条数 |
| 是否联合用药(0/1) | is_combined_medication | int | 否 | 是否联合用药(0/1) |
| 试验状态 | trial_status | varchar | 否 | 试验状态 |
| 是否有结果摘要(0/1) | has_results_summary | int | 否 | 是否有结果摘要(0/1) |
| 是否提前终止(0/1) | is_terminated_early | int | 否 | 是否提前终止(0/1) |
| 入组效率指数 | enrollment_efficiency_index | float | 否 | 入组效率指数 |
| 国内贡献指数 | domestic_contribution_index | float | 否 | 国内贡献指数 |
| 复杂度指数 | complexity_index | float | 否 | 复杂度指数 |
| 计算版本 | calc_version | varchar | 否 | 计算版本 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

---

## 3. 表格列

| 序号 | 列名   | 对应字段              | 宽度 | 对齐     | 排序     | 说明     |
| -- | ---- | ----------------- | -- | ------ | ------ | ------ |
| 1  | 序号   | <br />            | 60  | center | <br /> | <br /> |
| 2  | 注册号  | registrationNumber | 160 | center | 是      | <br /> |
| 3  | 试验分期 | trialPhase         | 120 | center | 是      | <br /> |
| 4  | 试验状态 | trialStatus        | 120 | center | 是      | <br /> |

---

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段                | 匹配方式          | 控件类型 | 说明       |
| -- | --- | ------------------- | ------------- | ---- | -------- |
| 1  | 关键字 | keyword             | 模糊，注册号/试验分期   | input | 基本搜索默认字段 |
| 2  | 注册号（精确） | exactRegistrationNumber | 精确           | input | <br />   |
| 3  | 注册号（模糊） | registrationNumber | 模糊           | input | <br />   |
| 4  | 试验分期 | trialPhase          | 精确           | input | <br />   |
| 5  | 药物类型 | exactDrugType       | 精确           | input | <br />   |
| 6  | 试验状态 | trialStatus         | 精确           | input | <br />   |

---

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入试验统计数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

---

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整统计信息 |

---

## 7. 备注

- CDE 临床试验登记的统计维度（如各阶段试验数量、申办方分布等），数据只读。
- 对标 Insight/医药魔方 的临床试验统计看板。
