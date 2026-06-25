# CDE审评 - 上市目录

> 访问地址：`/cde/market-drug` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_market_drug` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：30

***

## 1. 基本信息

| 属性 | 值 | 状态 |
|------|-----|------|
| 模块 | CDE审评 | <br /> |
| 页面 | 上市药品目录 | <br /> |
| 访问地址 | `/cde/market-drug` | <br /> |
| 数据表 | `cde_market_drug` | <br /> |
| 后端-筛选接口 | `trials-web-api/app/routers/admin/cde/market_drug.py` | 已对齐 |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/market_drug.py` | 已对齐 |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/market-drug/model/index.ts` | 已对齐 |
| 筛选组件 | `trials-web-admin/src/views/cde/market-drug/components/market-drug-search.vue` | 已对齐 |

***

## 2. 表字段

| 中文名 | 英文字段名 | 类型 | 必填 | 说明 |
|--------|-----------|------|------|------|
| 受理侧 ID | accept_id | varchar | 否 | 受理侧 ID |
| 受理侧编码 | acceptid_code | varchar | 否 | 受理侧编码 |
| 创建日期 | createddate | varchar | 否 | 创建日期 |
| 企业名称 | companys | text | 否 | 企业名称 |
| 药品中文名称 | drgnamecn | varchar | 否 | 药品中文名称 |
| 药品类型 | drug_type | varchar | 否 | 药品类型 |
| 注册分类 | registerkind | varchar | 否 | 注册分类 |
| 附件 | attachment | text | 否 | 附件 |
| 是否下载 | is_downloaded | int | 是 | 是否下载 |
| 公示日期 | public_notice_date | varchar | 否 | 公示日期 |
| 主键编号 | id | int | 是 | 主键编号 |
| 唯一标识 | uid | varchar(36) | 是 | 唯一标识（同步标识GUID） |
| 创建时间 | created_at | datetime | 否 | 创建时间 |
| 更新时间 | updated_at | datetime | 否 | 更新时间 |

***

## 3. 表格列

| 序号 | 列名 | 对应字段 | 宽度 | 对齐 | 排序 | 说明 |
| -- | -- | -- | -- | -- | -- | -- |
| 1 | 序号 | <br /> | 60 | center | <br /> | <br /> |
| 2 | 药品中文名称 | drgnamecn | 200 | left | 是 | <br /> |
| 3 | 企业名称 | companys | 180 | left | 是 | <br /> |
| 4 | 药品类型 | drugType | 120 | center | 是 | <br /> |
| 5 | 注册分类 | registerkind | 140 | center | <br /> | <br /> |
| 6 | 公示日期 | publicNoticeDate | 120 | center | 是 | 默认倒序 |

***

## 4. 筛选条件

| 序号 | 筛选项 | 对应字段 | 匹配方式 | 控件类型 | 说明 |
| -- | -- | -- | -- | -- | -- |
| 1 | 关键字 | keyword | 模糊，药品中文名称/企业名称/受理侧编码 | input | 基本搜索默认字段 |
| 2 | 药品中文名称 | drgnamecn | 模糊 | input | <br /> |
| 3 | 企业名称 | companys | 模糊 | input | <br /> |
| 4 | 主键 ID | id | 精确 | input | 数字类型 |
| 5 | 药品类型 | exactDrugType | 精确 | input | <br /> |
| 6 | 注册分类 | exactRegisterkind | 精确 | input | <br /> |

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

- 数据来源：CDE 官网爬虫同步的「上市药品目录」信息，只读。
- 对标 Informa/Cortellis 的上市药品数据库。
