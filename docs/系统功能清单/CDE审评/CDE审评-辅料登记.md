# CDE审评 - 辅料登记

> 访问地址：`/cde/material-certificate` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_material_certificate` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：28

***

## 1. 基本信息

| 属性 | 值 | 状态 |
|------|-----|------|
| 模块 | CDE审评 | <br /> |
| 页面 | 药用辅料登记 | <br /> |
| 访问地址 | `/cde/material-certificate` | <br /> |
| 数据表 | `cde_material_certificate` | <br /> |
| 后端-筛选接口 | `trials-web-api/app/routers/admin/cde/material_certificate.py` | 已对齐 |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/material_certificate.py` | 已对齐 |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/material-certificate/model/index.ts` | 已对齐 |
| 筛选组件 | `trials-web-admin/src/views/cde/material-certificate/components/material-certificate-search.vue` | 已对齐 |

***

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 登记号 | registration_number | varchar | 否 | 登记号 |
| 品种名称 | variety_name | text | 否 | 品种名称 |
| 企业名称 | company_name | varchar | 否 | 企业名称 |
| 企业地址 | company_address | text | 否 | 企业地址 |
| 产品来源 | product_source | varchar | 否 | 产品来源 |
| 包装规格 | package_spec | text | 否 | 包装规格 |
| 规格 | specification | text | 否 | 规格 |
| 更新日期 | update_date | varchar | 否 | 更新日期 |
| 与制剂共同审评审批结果 | co_review_with_preparation_result | varchar | 否 | 与制剂共同审评审批结果 |
| 省份 | province | varchar | 否 | 省份 |
| 备注 | remarks | text | 否 | 备注 |
| 主键编号 | id | int | 是 | 主键编号 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

***

## 3. 表格列

| 序号 | 列名 | 对应字段 | 宽度 | 对齐 | 排序 | 说明 |
| -- | -- | -- | -- | -- | -- | -- |
| 1 | 序号 | <br /> | 60 | center | <br /> | <br /> |
| 2 | 登记号 | registrationNumber | 160 | center | 是 | <br /> |
| 3 | 品种名称 | varietyName | 200 | left | 是 | <br /> |
| 4 | 企业名称 | companyName | 180 | left | 是 | <br /> |
| 5 | 产品来源 | productSource | 100 | center | 是 | 国产/进口 |
| 6 | 包装规格 | packageSpec | 150 | left | <br /> | <br /> |
| 7 | 与制剂共同审评审批结果 | coReviewWithPreparationResult | 220 | center | 是 | <br /> |
| 8 | 更新日期 | updateDate | 120 | center | 是 | 默认倒序 |

***

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段 | 匹配方式 | 控件类型 | 说明 |
| -- | -- | -- | -- | -- | -- |
| 1 | 关键字 | keyword | 模糊，登记号/品种名称/企业名称 | input | 基本搜索默认字段 |
| 2 | 品种名称 | varietyName | 模糊 | input | <br /> |
| 3 | 企业名称 | companyName | 模糊 | input | <br /> |
| 4 | 登记号 | exactRegistrationNumber | 精确 | input | <br /> |
| 5 | 主键 ID | id | 精确 | input | 数字类型 |
| 6 | 产品来源 | exactProductSource | 精确 | input | 国产/进口 |
| 7 | 审评审批结果 | exactCoReviewWithPreparationResult | 精确 | input | <br /> |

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

- 数据来源：CDE 官网爬虫同步的「药用辅料登记」信息，只读。
- 对标药智数据的药用辅料数据库。
