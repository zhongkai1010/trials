# CDE审评 - 化药目录

> 访问地址：`/cde/chemical-drug` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_chemical_drug` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：26

***

## 1. 基本信息

| 属性        | 值                                                                  | 状态     |
| --------- | ----------------------------------------------------------------- | ------ |
| 模块        | CDE审评                                                              | <br /> |
| 页面        | 化学药品目录                                                             | <br /> |
| 访问地址      | `/cde/chemical-drug`                                               | <br /> |
| 数据表       | `cde_chemical_drug`                                                | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde/chemical_drug.py`            | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/chemical_drug.py`            | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/chemical-drug/model/index.ts`        | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde/chemical-drug/components/chemical-drug-search.vue` | 已对齐    |

***

## 2. 表字段

| 中文名         | 英文字段名                                 | 类型          | 必填 | 说明             |
| ----------- | ------------------------------------- | ----------- | -- | -------------- |
| 目录记录编码（业务唯一） | id\_code                             | varchar     | 否  | 目录记录编码（业务唯一）  |
| 批准文号         | approval\_number                     | varchar     | 否  | 批准文号           |
| 活性成分（中文）     | active\_ingredient                   | text        | 否  | 活性成分（中文）       |
| 活性成分（英文）     | active\_ingredient\_en              | text        | 否  | 活性成分（英文）       |
| 药品通用名称（中文）   | drug\_name                           | varchar     | 否  | 药品通用名称（中文）     |
| 药品通用名称（英文）   | drug\_name\_en                      | text        | 否  | 药品通用名称（英文）     |
| 商品名（中文）      | product\_name                        | text        | 否  | 商品名（中文）        |
| 商品名（英文）      | product\_name\_en                   | text        | 否  | 商品名（英文）        |
| 剂型           | dosage\_form                         | varchar     | 否  | 剂型             |
| 给药途径          | route\_of\_administration           | varchar     | 否  | 给药途径           |
| 规格           | strength                             | varchar     | 否  | 规格             |
| 是否参比制剂目录收载   | is\_reference\_listed               | varchar     | 否  | 是否参比制剂目录收载     |
| ATC 代码        | atc\_code                            | varchar     | 否  | ATC 代码         |
| 批准日期          | approval\_date                       | varchar     | 否  | 批准日期           |
| 上市许可持有人       | marketing\_authorization\_holder     | text        | 否  | 上市许可持有人        |
| 生产企业          | manufacturer                         | text        | 否  | 生产企业           |
| 上市状态          | marketing\_status                    | varchar     | 否  | 上市状态           |
| 收录类别          | inclusion\_category                  | varchar     | 否  | 收录类别           |
| 说明书链接或路径      | package\_insert                      | text        | 否  | 说明书链接或路径       |
| 审评报告链接或路径     | review\_report                       | text        | 否  | 审评报告链接或路径      |
| 详情 HTML 是否已下载 | is\_downloaded                       | int         | 是  | 详情 HTML 是否已下载  |
| 主键编号           | id                                   | int         | 是  | 主键编号           |
| 唯一标识           | uid                                  | varchar(36) | 是  | 唯一标识（同步标识GUID） |
| 创建时间           | created\_at                          | datetime    | 否  | 创建时间           |
| 更新时间           | updated\_at                          | datetime    | 否  | 更新时间           |

***

## 3. 表格列

| 序号 | 列名          | 对应字段                                  | 宽度  | 对齐     | 排序     | 说明     |
| -- | ----------- | ------------------------------------- | --- | ------ | ------ | ------ |
| 1  | 序号          | <br />                                | 60  | center | <br /> | <br /> |
| 2  | 批准文号         | approvalNumber                     | 160 | center | 是      | <br /> |
| 3  | 药品通用名称       | drugName                           | 200 | left   | 是      | <br /> |
| 4  | 活性成分          | activeIngredient                   | 180 | left   | 是      | <br /> |
| 5  | 剂型           | dosageForm                         | 120 | center | 是      | <br /> |
| 6  | 规格           | strength                             | 120 | left   | <br /> | <br /> |
| 7  | 上市许可持有人       | marketingAuthorizationHolder     | 200 | left   | <br /> | <br /> |
| 8  | 批准日期          | approvalDate                       | 120 | center | 是      | 默认倒序   |

***

## 4. 筛选条件

| 序号 | 筛选项    | 对应字段                               | 匹配方式 | 控件类型  | 说明       |
| -- | ------ | ---------------------------------- | ---- | ----- | -------- |
| 1  | 关键字    | keyword                            | 模糊，药品通用名称/活性成分/上市许可持有人/批准文号 | input | 基本搜索默认字段 |
| 2  | 药品通用名称 | drugName                           | 模糊   | input | <br />   |
| 3  | 活性成分   | activeIngredient                   | 模糊   | input | <br />   |
| 4  | 剂型     | exactDosageForm                    | 精确   | input | <br />   |
| 5  | 批准文号   | exactApprovalNumber                | 精确   | input | <br />   |
| 6  | 上市状态   | exactMarketingStatus               | 精确   | input | <br />   |

***

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入化学药品目录数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

***

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整目录信息 |

***

## 7. 备注

- 数据来源：CDE 官网爬虫同步的「化学药品目录」信息，只读。
- 对标药智数据的化学药品数据库。
