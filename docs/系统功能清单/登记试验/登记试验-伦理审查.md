# 登记试验 - 伦理审查

> 访问地址：`/cde-trials/ethic` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_trial_ethic` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：38

---

## 1. 基本信息

| 属性        | 值                                                                          | 状态     |
| --------- | -------------------------------------------------------------------------- | ------ |
| 模块        | 登记试验                                                                       | <br /> |
| 页面        | 伦理审查                                                                       | <br /> |
| 访问地址      | `/cde-trials/ethic`                                                        | <br /> |
| 数据表       | `cde_trial_ethic`                                                          | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde_trial/ethic.py`                      | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde_trial/ethic.py`                      | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde-trials/ethic/model/index.ts`                 | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde-trials/ethic/components/ethic-search.vue` | 已对齐    |

---

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 主键编号 | id | int | 是 | 主键编号 |
| 注册号 | registration_number | varchar | 是 | 注册号 |
| 伦理委员会名称 | name | text | 否 | 伦理委员会名称 |
| 伦理委员会清洗名称 | clean_name | varchar | 否 | 伦理委员会清洗名称 |
| 审查结论 | review_conclusion | varchar | 否 | 审查结论 |
| 批准日期 | approval_date | varchar | 否 | 批准日期 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

---

## 3. 表格列

| 序号 | 列名          | 对应字段              | 宽度 | 对齐     | 排序     | 说明               |
| -- | ----------- | ----------------- | -- | ------ | ------ | ---------------- |
| 1  | 序号          | <br />            | 60  | center | <br /> | <br />           |
| 2  | 注册号         | registrationNumber | 160 | center | 是      | <br />           |
| 3  | 伦理委员会名称     | name             | 200 | left   | 是      | <br />           |
| 4  | 清洗后名称       | cleanName         | 200 | left   | 是      | <br />           |
| 5  | 审查结论        | reviewConclusion  | 120 | center | 是      | 同意/修改后同意/不同意       |
| 6  | 批准日期        | approvalDate      | 120 | center | 是      | <br />           |

---

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段                | 匹配方式              | 控件类型   | 说明       |
| -- | --- | ------------------- | ----------------- | ------ | -------- |
| 1  | 关键字 | keyword             | 模糊，注册号/伦理委员会名称     | input  | 基本搜索默认字段 |
| 2  | 注册号（精确） | exactRegistrationNumber | 精确               | input  | <br />   |
| 3  | 注册号（模糊） | registrationNumber | 模糊               | input  | <br />   |
| 4  | 伦理委员会名称 | name | 模糊               | input  | <br />   |
| 5  | 审查结论 | reviewConclusion | 精确               | input  | 同意/修改后同意/不同意 |

---

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入伦理审查数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

---

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整伦理审查信息 |

---

## 7. 备注

- CDE 临床试验登记的「伦理审查」明细；建议从主表「临床试验」行进入以保持注册号上下文。数据只读。
