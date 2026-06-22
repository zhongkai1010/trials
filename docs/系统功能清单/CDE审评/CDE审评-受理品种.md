# CDE审评 - 受理品种

> 访问地址：`/cde/accept` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_accept` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：15

---

## 1. 基本信息

| 属性 | 值 | 状态 |
|------|-----|------|
| 模块 | CDE审评 | |
| 页面 | 受理品种 | |
| 访问地址 | `/cde/accept` | |
| 数据表 | `cde_accept` | |
| 后端-筛选接口 | `trials-web-api/app/routers/admin/cde/accept.py` | 已对齐 |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/accept.py` | 已对齐 |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/accept/model/index.ts` | 已对齐 |
| 筛选组件 | `trials-web-admin/src/views/cde/accept/components/accept-search.vue` | 已对齐 |

---

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| CDE 受理侧编码 | acceptid_code | varchar | 否 | CDE 受理侧编码 |
| 受理号 | accept_id | varchar | 否 | 受理号 |
| 药品名称 | drug_name | text | 否 | 药品名称 |
| 药品类型 | drug_type | varchar | 否 | 药品类型 |
| 申请类型 | application_type | varchar | 否 | 申请类型 |
| 注册分类 | registration_class | varchar | 否 | 注册分类 |
| 企业名称 | company_name | text | 否 | 企业名称 |
| 承办日期 | acceptance_date | varchar | 否 | 承办日期 |
| 主键编号 | id | int | 是 | 主键编号 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

---

## 3. 表格列

| 序号 | 列名 | 对应字段 | 宽度 | 对齐 | 排序 | 说明 |
|------|------|---------|------|------|------|------|
| 1 | 序号 | | 60 | center | | |
| 2 | 受理号 | acceptId | 160 | center | 是 | |
| 3 | 药品名称 | drugName | 200 | left | 是 | |
| 4 | 药品类型 | drugType | 100 | center | 是 | |
| 5 | 申请类型 | applicationType | 120 | center | 是 | |
| 6 | 注册分类 | registrationClass | 100 | center | | |
| 7 | 企业名称 | companyName | 180 | left | 是 | |
| 8 | 承办日期 | acceptanceDate | 120 | center | 是 | 默认倒序 |

---

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段 | 匹配方式 | 控件类型 | 说明 |
|------|--------|---------|---------|---------|------|
| 1 | 关键字 | keyword | 模糊，受理号/药品名称/企业名称 | input | 基本搜索默认字段 |
| 2 | 受理号 | exactAcceptId | 精确 | input | |
| 3 | 药品类型 | exactDrugType | 精确 | input | |
| 4 | 申请类型 | exactApplicationType | 精确 | input | |
| 5 | 注册分类 | exactRegistrationClass | 精确 | input | |
| 6 | 承办日期 | acceptanceDate | 范围 | datepicker | |

---

## 5. 工具栏

| 序号 | 操作 | 状态 | 操作步骤 | 说明 |
|------|------|------|---------|------|
| 1 | 导入 | 🚧 规划中 | | Excel 批量导入受理品种数据 |
| 2 | 导出 | 🚧 规划中 | | 导出当前筛选结果为 Excel |

---

## 6. 操作列

| 序号 | 操作 | 状态 | 操作步骤 | 说明 |
|------|------|------|---------|------|
| 1 | 查看详情 | 🚧 规划中 | | 弹窗展示完整公示字段 |

---

## 7. 备注

- 数据来源：CDE 官网爬虫同步的「受理品种」公示信息，只读。
- 用于跟踪药品注册审评进度，对标 Insight/药智数据/医药魔方 的 CDE 受理查询。
