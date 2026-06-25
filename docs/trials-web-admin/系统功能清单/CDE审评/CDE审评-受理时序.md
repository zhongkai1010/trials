# CDE审评 - 受理时序

> 访问地址：`/cde/timeline-accept` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_timeline_accept` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：31

***

## 1. 基本信息

| 属性 | 值 | 状态 |
|------|-----|------|
| 模块 | CDE审评 | <br /> |
| 页面 | 受理号时间线 | <br /> |
| 访问地址 | `/cde/timeline-accept` | <br /> |
| 数据表 | `cde_timeline_accept` | <br /> |
| 后端-筛选接口 | `trials-web-api/app/routers/admin/cde/timeline_accept.py` | 已对齐 |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/timeline_accept.py` | 已对齐 |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/timeline-accept/model/index.ts` | 已对齐 |
| 筛选组件 | `trials-web-admin/src/views/cde/timeline-accept/components/timeline-accept-search.vue` | 已对齐 |

***

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 受理号 | accept_id | varchar | 否 | 受理号 |
| CDE 受理侧编码 | acceptid_code | varchar | 否 | CDE 受理侧编码 |
| 药品名称 | drug_name | text | 否 | 药品名称 |
| 药品清洗名称 | drug_clean_name | varchar | 否 | 药品清洗名称 |
| 药品类型（中药/化药/生物制品） | drug_type | varchar | 否 | 药品类型（中药/化药/生物制品） |
| 企业名称 | company_name | text | 否 | 企业名称 |
| 企业清洗名称 | company_clean_name | varchar | 否 | 企业清洗名称 |
| 事件类型 | event_type | varchar | 否 | 事件类型 |
| 事件日期 | event_date | varchar | 否 | 事件日期 |
| 事件状态/结论 | event_status | varchar | 否 | 事件状态/结论 |
| 数据来源表名 | source_table | varchar | 否 | 数据来源表名 |
| 备注/补充信息 | remark | text | 否 | 备注/补充信息 |
| 排序序号 | sort_order | int | 是 | 排序序号 |
| 主键编号 | id | int | 是 | 主键编号 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

***

## 3. 表格列

| 序号 | 列名 | 对应字段 | 宽度 | 对齐 | 排序 | 说明 |
| -- | -- | -- | -- | -- | -- | -- |
| 1 | 序号 | <br /> | 60 | center | <br /> | <br /> |
| 2 | 受理号 | acceptId | 160 | center | 是 | <br /> |
| 3 | 药品名称 | drugName | 200 | left | 是 | <br /> |
| 4 | 企业名称 | companyName | 200 | left | 是 | <br /> |
| 5 | 药品类型 | drugType | 150 | center | 是 | 中药/化药/生物制品 |
| 6 | 事件类型 | eventType | 140 | center | 是 | <br /> |
| 7 | 事件日期 | eventDate | 120 | center | 是 | 默认倒序 |

***

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段 | 匹配方式 | 控件类型 | 说明 |
| -- | -- | -- | -- | -- | -- |
| 1 | 关键字 | keyword | 模糊，受理号/药品名称/企业名称 | input | 基本搜索默认字段 |
| 2 | 药品名称 | drugName | 模糊 | input | <br /> |
| 3 | 企业名称 | companyName | 模糊 | input | <br /> |
| 4 | 受理号 | exactAcceptId | 精确 | input | <br /> |
| 5 | 主键 ID | id | 精确 | input | 数字类型 |
| 6 | 药品类型 | exactDrugType | 精确 | input | 中药/化药/生物制品 |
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

- 数据来源：CDE 官网爬虫同步的「受理号时间线」信息，只读。
- 对标 Insight 的受理号进度追踪时间轴。
