# CDE审评 - 企业时序

> 访问地址：`/cde/timeline-company` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_timeline_company` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：32

***

## 1. 基本信息

| 属性 | 值 | 状态 |
|------|-----|------|
| 模块 | CDE审评 | <br /> |
| 页面 | 企业时间线 | <br /> |
| 访问地址 | `/cde/timeline-company` | <br /> |
| 数据表 | `cde_timeline_company` | <br /> |
| 后端-筛选接口 | `trials-web-api/app/routers/admin/cde/timeline_company.py` | 已对齐 |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/timeline_company.py` | 已对齐 |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/timeline-company/model/index.ts` | 已对齐 |
| 筛选组件 | `trials-web-admin/src/views/cde/timeline-company/components/timeline-company-search.vue` | 已对齐 |

***

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 企业名称（已拆分） | company_name | text | 否 | 企业名称（已拆分） |
| 企业清洗名称 | company_clean_name | varchar | 否 | 企业清洗名称 |
| 原始企业名称 | raw_company_name | text | 否 | 原始企业名称 |
| 企业角色 | company_role | varchar | 否 | 企业角色 |
| 事件类型 | event_type | varchar | 否 | 事件类型 |
| 事件日期 | event_date | varchar | 否 | 事件日期 |
| 关联品种名称 | drug_name | text | 否 | 关联品种名称 |
| 药品清洗名称 | drug_clean_name | varchar | 否 | 药品清洗名称 |
| 关联受理号 | accept_id | varchar | 否 | 关联受理号 |
| 数据来源表名 | source_table | varchar | 否 | 数据来源表名 |
| 来源业务键 | source_id | varchar | 否 | 来源业务键 |
| 主键编号 | id | int | 是 | 主键编号 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

***

## 3. 表格列

| 序号 | 列名 | 对应字段 | 宽度 | 对齐 | 排序 | 说明 |
| -- | -- | -- | -- | -- | -- | -- |
| 1 | 序号 | <br /> | 60 | center | <br /> | <br /> |
| 2 | 企业名称 | companyName | 200 | left | 是 | <br /> |
| 3 | 关联品种名称 | drugName | 200 | left | 是 | <br /> |
| 4 | 关联受理号 | acceptId | 160 | center | 是 | <br /> |
| 5 | 企业角色 | companyRole | 120 | center | 是 | <br /> |
| 6 | 事件类型 | eventType | 140 | center | 是 | <br /> |
| 7 | 事件日期 | eventDate | 120 | center | 是 | 默认倒序 |

***

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段 | 匹配方式 | 控件类型 | 说明 |
| -- | -- | -- | -- | -- | -- |
| 1 | 关键字 | keyword | 模糊，企业名称/关联受理号/关联品种名称 | input | 基本搜索默认字段 |
| 2 | 企业名称 | companyName | 模糊 | input | <br /> |
| 3 | 关联品种名称 | drugName | 模糊 | input | <br /> |
| 4 | 关联受理号 | exactAcceptId | 精确 | input | <br /> |
| 5 | 主键 ID | id | 精确 | input | 数字类型 |
| 6 | 企业角色 | exactCompanyRole | 精确 | input | <br /> |
| 7 | 事件类型 | exactEventType | 精确 | input | <br /> |

***

## 5. 工具栏

| 序号 | 操作 | 状态 | 操作步骤 | 说明 |
| -- | -- | -- | -- | -- |
| 1 | 导入 | 🚧 规划中 | <br /> | Excel 批量导入数据 |
| 2 | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel |

***

## 6. 操作列

| 序号 | 操作 | 状态 | 操作步骤 | 说明 |
| -- | -- | -- | -- | -- |
| 1 | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整信息 |

***

## 7. 备注

- 数据来源：CDE 官网爬虫同步的「企业时间线」信息，只读。
- 对标医药魔方企业管线时间轴。
