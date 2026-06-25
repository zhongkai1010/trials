# 登记试验 - 登记研究者

> 访问地址：`/cde-trials/investigator` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_trial_investigator` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：36

---

## 1. 基本信息

| 属性        | 值                                                                                      | 状态     |
| --------- | -------------------------------------------------------------------------------------- | ------ |
| 模块        | 登记试验                                                                                   | <br /> |
| 页面        | 试验研究者                                                                                  | <br /> |
| 访问地址      | `/cde-trials/investigator`                                                             | <br /> |
| 数据表       | `cde_trial_investigator`                                                               | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde_trial/investigator.py`                           | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde_trial/investigator.py`                           | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde-trials/investigator/model/index.ts`                      | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde-trials/investigator/components/investigator-search.vue` | 已对齐    |

---

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 主键编号 | id | int | 是 | 主键编号 |
| 注册号 | registration_number | varchar | 是 | 注册号 |
| 机构名称 | institution_name | text | 是 | 机构名称 |
| 机构清洗名称 | institution_clean_name | varchar | 否 | 机构清洗名称 |
| 名称 | name | varchar | 否 | 名称 |
| 研究者清洗名称 | clean_name | varchar | 否 | 研究者清洗名称 |
| 学位 | degree | varchar | 否 | 学位 |
| 专业标题 | professional_title | varchar | 否 | 专业标题 |
| 联系电话 | phone | varchar | 否 | 联系电话 |
| 邮箱 | email | varchar | 否 | 邮箱 |
| 邮寄地址 | postal_address | varchar | 否 | 邮寄地址 |
| 邮政编码 | postal_code | varchar | 否 | 邮政编码 |
| 国家或地区 | country_or_region | varchar | 否 | 国家或地区 |
| 省份 | province | varchar | 否 | 省份 |
| 城市 | city | varchar | 否 | 城市 |
| 是否主要研究者 | is_principal_investigator | int | 是 | 是否主要研究者 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

---

## 3. 表格列

| 序号 | 列名     | 对应字段              | 宽度 | 对齐     | 排序     | 说明     |
| -- | ------ | ----------------- | -- | ------ | ------ | ------ |
| 1  | 序号     | <br />            | 60  | center | <br /> | <br /> |
| 2  | 注册号    | registrationNumber | 160 | center | 是      | <br /> |
| 3  | 研究者姓名  | name             | 120 | left   | 是      | <br /> |
| 4  | 清洗后名称  | cleanName         | 120 | left   | 是      | <br /> |
| 5  | 机构名称   | institutionName   | 180 | left   | 是      | <br /> |
| 6  | 专业标题   | professionalTitle  | 120 | center | 是      | <br /> |
| 7  | 省份     | province          | 100 | center | 是      | <br /> |
| 8  | 城市     | city              | 100 | center | 是      | <br /> |
| 9  | 是否主要研究者 | isPrincipalInvestigator | 100 | center | 是      | <br /> |

---

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段                | 匹配方式              | 控件类型 | 说明       |
| -- | --- | ------------------- | ----------------- | ---- | -------- |
| 1  | 关键字 | keyword             | 模糊，注册号/研究者姓名/机构名称   | input | 基本搜索默认字段 |
| 2  | 主键 ID | idEq               | 精确               | input | 数字类型     |
| 3  | 注册号（精确） | exactRegistrationNumber | 精确               | input | <br />   |
| 4  | 注册号（模糊） | registrationNumber | 模糊               | input | <br />   |
| 5  | 机构名称 | institutionName    | 模糊               | input | <br />   |
| 6  | 研究者姓名 | name               | 模糊               | input | <br />   |
| 7  | 主要研究者 | isPrincipalInvestigator | 精确               | select | 是/否      |

---

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入研究者数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

---

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整研究者信息 |

---

## 7. 备注

- CDE 临床试验登记的「试验研究者」明细；建议从主表「临床试验」行进入以保持注册号上下文。数据只读。
