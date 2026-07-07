# 登记试验 - 试验申办

> 访问地址：`/cde-trials/sponsor` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_trial_sponsor` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：34

---

## 1. 基本信息

| 属性        | 值                                                                          | 状态     |
| --------- | -------------------------------------------------------------------------- | ------ |
| 模块        | 登记试验                                                                       | <br /> |
| 页面        | 申办方                                                                        | <br /> |
| 访问地址      | `/cde-trials/sponsor`                                                      | <br /> |
| 数据表       | `cde_trial_sponsor`                                                        | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde_trial/sponsor.py`                     | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde_trial/sponsor.py`                     | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde-trials/sponsor/model/index.ts`               | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde-trials/sponsor/components/sponsor-search.vue` | 已对齐    |

---

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 主键编号 | id | int | 是 | 主键编号 |
| 注册号 | registration_number | varchar | 是 | 注册号 |
| 机构名称 | institution_name | text | 是 | 机构名称 |
| 机构清洗名称 | institution_clean_name | varchar | 否 | 机构清洗名称 |
| 联系人姓名 | contact_name | varchar | 否 | 联系人姓名 |
| 联系人座机 | contact_landline | varchar | 否 | 联系人座机 |
| 联系人手机 | contact_mobile | varchar | 否 | 联系人手机 |
| 联系人邮箱 | contact_email | varchar | 否 | 联系人邮箱 |
| 联系邮寄地址 | contact_postal_address | varchar | 否 | 联系邮寄地址 |
| 联系邮编 | contact_postal_code | varchar | 否 | 联系邮编 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

---

## 3. 表格列

| 序号 | 列名     | 对应字段              | 宽度 | 对齐     | 排序     | 说明     |
| -- | ------ | ----------------- | -- | ------ | ------ | ------ |
| 1  | 序号     | <br />            | 60  | center | <br /> | <br /> |
| 2  | 注册号    | registrationNumber | 160 | center | 是      | <br /> |
| 3  | 机构名称   | institutionName   | 200 | left   | 是      | <br /> |
| 4  | 清洗后名称  | institutionCleanName | 200 | left   | 是      | <br /> |
| 5  | 联系人姓名  | contactName       | 120 | left   | 是      | <br /> |
| 6  | 联系人手机  | contactMobile     | 140 | center | <br /> | <br /> |
| 7  | 联系人邮箱  | contactEmail      | 160 | left   | <br /> | <br /> |

---

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段                | 匹配方式              | 控件类型 | 说明       |
| -- | --- | ------------------- | ----------------- | ---- | -------- |
| 1  | 关键字 | keyword             | 模糊，注册号/机构名称        | input | 基本搜索默认字段 |
| 2  | 主键 ID | idEq               | 精确               | input | 数字类型     |
| 3  | 注册号（精确） | exactRegistrationNumber | 精确               | input | <br />   |
| 4  | 注册号（模糊） | registrationNumber | 模糊               | input | <br />   |
| 5  | 机构名称 | institutionName    | 模糊               | input | <br />   |
| 6  | 联系人 | contactName        | 模糊               | input | <br />   |

---

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入申办方数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

---

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整申办方信息 |

---

## 7. 备注

- CDE 临床试验登记的「申办方」明细；建议从主表「临床试验」行进入以保持注册号上下文。数据只读，由爬虫按公示页面结构同步。
