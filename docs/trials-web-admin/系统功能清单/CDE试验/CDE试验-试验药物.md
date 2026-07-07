# 登记试验 - 试验药物

> 访问地址：`/cde-trials/drug` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_trial_drug` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：37

---

## 1. 基本信息

| 属性        | 值                                                                      | 状态     |
| --------- | ---------------------------------------------------------------------- | ------ |
| 模块        | 登记试验                                                                   | <br /> |
| 页面        | 试验药物                                                                   | <br /> |
| 访问地址      | `/cde-trials/drug`                                                     | <br /> |
| 数据表       | `cde_trial_drug`                                                       | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde_trial/drug.py`                    | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde_trial/drug.py`                    | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde-trials/drug/model/index.ts`              | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde-trials/drug/components/drug-search.vue` | 已对齐    |

---

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 主键编号 | id | int | 是 | 主键编号 |
| 注册号 | registration_number | varchar | 是 | 注册号 |
| 药物名称 | drug_name | varchar | 否 | 药物名称 |
| 药物类型 | drug_type | varchar | 否 | 药物类型 |
| 适应症 | indication | text | 否 | 适应症 |
| 中文通用名 | generic_name_cn | varchar | 否 | 中文通用名 |
| 英文通用名 | generic_name_en | varchar | 否 | 英文通用名 |
| 商品名称 | product_name | varchar | 否 | 商品名称 |
| 剂型 | dosage_form | varchar | 否 | 剂型 |
| 规格 | specification | text | 否 | 规格 |
| 用法用量 | dosage_usage | text | 否 | 用法用量 |
| 用药时程 | treatment_duration | text | 否 | 用药时程 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

---

## 3. 表格列

| 序号 | 列名    | 对应字段          | 宽度  | 对齐     | 排序     | 说明     |
| -- | ----- | ------------- | --- | ------ | ------ | ------ |
| 1  | 序号    | <br />        | 60  | center | <br /> | <br /> |
| 2  | 注册号   | registrationNumber | 160 | center | 是      | <br /> |
| 3  | 药物名称  | drugName       | 180 | left   | 是      | <br /> |
| 4  | 药物类型  | drugType       | 120 | center | 是      | <br /> |
| 5  | 适应症   | indication    | 200 | left   | <br /> | <br /> |
| 6  | 中文通用名 | genericNameCn  | 160 | left   | <br /> | <br /> |
| 7  | 商品名称  | productName    | 160 | left   | <br /> | <br /> |

---

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段                | 匹配方式              | 控件类型 | 说明       |
| -- | --- | ------------------- | ----------------- | ---- | -------- |
| 1  | 关键字 | keyword             | 模糊，注册号/药物名称         | input | 基本搜索默认字段 |
| 2  | 注册号（精确） | exactRegistrationNumber | 精确               | input | <br />   |
| 3  | 注册号（模糊） | registrationNumber | 模糊               | input | <br />   |
| 4  | 药物名称 | drugName            | 模糊               | input | <br />   |
| 5  | 药物类型 | exactDrugType       | 精确               | input | <br />   |

---

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入试验药物数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

---

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整药物信息 |

---

## 7. 备注

- CDE 临床试验登记的「试验药物」明细；建议从主表「临床试验」行进入以保持注册号上下文。数据只读。
