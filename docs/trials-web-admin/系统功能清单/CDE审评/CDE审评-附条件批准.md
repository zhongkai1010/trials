# CDE审评 - 附条件批准

> 访问地址：`/cde/consultation` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_conditional` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：21

***

## 1. 基本信息

| 属性        | 值                                                                  | 状态     |
| --------- | ----------------------------------------------------------------- | ------ |
| 模块        | CDE审评                                                              | <br /> |
| 页面        | 附条件批准                                                               | <br /> |
| 访问地址      | `/cde/consultation`                                                | <br /> |
| 数据表       | `cde_conditional`                                                  | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde/consultation.py`             | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/consultation.py`             | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/consultation/model/index.ts`         | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde/consultation/components/consultation-search.vue` | 已对齐    |

***

## 2. 表字段

| 中文名         | 英文字段名                                 | 类型          | 必填 | 说明             |
| ----------- | ------------------------------------- | ----------- | -- | -------------- |
| 品种名称         | variety\_name                         | varchar     | 否  | 品种名称           |
| 上市许可持有人       | marketing\_authorization\_holder      | varchar     | 否  | 上市许可持有人         |
| 适应症          | indication                           | varchar     | 否  | 适应症            |
| 附条件批准时间       | conditional\_approval\_date          | varchar     | 否  | 附条件批准时间         |
| 研究时限          | conditional\_study\_years            | varchar     | 否  | 研究时限           |
| 注册证书有效期       | certificate\_validity                | varchar     | 否  | 注册证书有效期         |
| 品种状态          | variety\_status                      | varchar     | 否  | 品种状态           |
| 主键编号          | id                                   | int         | 是  | 主键编号           |
| 唯一标识          | uid                                  | varchar(36) | 是  | 唯一标识（同步标识GUID） |
| 创建时间          | created\_at                          | datetime    | 否  | 创建时间           |
| 更新时间          | updated\_at                          | datetime    | 否  | 更新时间           |

***

## 3. 表格列

| 序号 | 列名          | 对应字段                                  | 宽度  | 对齐     | 排序     | 说明     |
| -- | ----------- | ------------------------------------- | --- | ------ | ------ | ------ |
| 1  | 序号          | <br />                                | 60  | center | <br /> | <br /> |
| 2  | 品种名称         | varietyName                           | 200 | left   | 是      | <br /> |
| 3  | 上市许可持有人       | marketingAuthorizationHolder          | 200 | left   | 是      | <br /> |
| 4  | 适应症          | indication                           | 200 | left   | <br /> | <br /> |
| 5  | 附条件批准时间       | conditionalApprovalDate              | 120 | center | 是      | 默认倒序   |
| 6  | 研究时限          | conditionalStudyYears                | 120 | center | <br /> | <br /> |
| 7  | 品种状态          | varietyStatus                        | 120 | center | 是      | <br /> |

***

## 4. 筛选条件

| 序号 | 筛选项    | 对应字段                               | 匹配方式 | 控件类型  | 说明       |
| -- | ------ | ---------------------------------- | ---- | ----- | -------- |
| 1  | 关键字    | keyword                            | 模糊，品种名称/上市许可持有人/适应症 | input | 基本搜索默认字段 |
| 2  | 品种名称   | varietyName                        | 模糊   | input | <br />   |
| 3  | 上市许可持有人 | marketingAuthorizationHolder       | 模糊   | input | <br />   |
| 4  | 适应症    | indication                         | 模糊   | input | <br />   |
| 5  | 品种状态   | exactVarietyStatus                 | 精确   | input | <br />   |

***

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入附条件批准数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

***

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整公示信息 |

***

## 7. 备注

- 数据来源：CDE 官网爬虫同步的「附条件批准」公示信息，只读。
- 对标 Insight 和医药魔方的附条件批准品种追踪。
