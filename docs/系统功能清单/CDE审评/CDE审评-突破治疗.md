# CDE审评 - 突破治疗

> 访问地址：`/cde/breakthrough` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_breakthrough` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：22

***

## 1. 基本信息

| 属性        | 值                                                                  | 状态     |
| --------- | ----------------------------------------------------------------- | ------ |
| 模块        | CDE审评                                                              | <br /> |
| 页面        | 突破性治疗                                                               | <br /> |
| 访问地址      | `/cde/breakthrough`                                                | <br /> |
| 数据表       | `cde_breakthrough`                                                 | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde/breakthrough.py`             | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/breakthrough.py`             | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/breakthrough/model/index.ts`         | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde/breakthrough/components/breakthrough-search.vue` | 已对齐    |

***

## 2. 表字段

| 中文名         | 英文字段名                                 | 类型          | 必填 | 说明             |
| ----------- | ------------------------------------- | ----------- | -- | -------------- |
| 受理号          | accept\_id                            | varchar     | 否  | 受理号            |
| 药品名称         | drug\_name                            | varchar     | 否  | 药品名称           |
| 药品类型         | drug\_type                            | varchar     | 否  | 药品类型           |
| 注册申请人         | registrant                           | text        | 否  | 注册申请人          |
| 申请日期          | application\_date                    | varchar     | 否  | 申请日期           |
| 公示日期          | publicity\_date                      | varchar     | 否  | 公示日期           |
| 公示截止日期        | publicity\_deadline                  | varchar     | 否  | 公示截止日期         |
| 是否罕见病药物       | is\_rare\_disease                    | varchar     | 否  | 是否罕见病药物        |
| 适应症           | indication                           | text        | 否  | 适应症            |
| 拟纳入理由          | reason                               | text        | 否  | 拟纳入理由          |
| 受理侧编码          | acceptid\_code                       | varchar     | 否  | 受理侧编码          |
| BCAID 编码      | bcaid\_code                          | varchar     | 否  | BCAID 编码       |
| BCNID 编码      | bcnid\_code                          | varchar     | 否  | BCNID 编码       |
| 主键编号           | id                                   | int         | 是  | 主键编号           |
| 唯一标识           | uid                                  | varchar(36) | 是  | 唯一标识（同步标识GUID） |
| 创建时间           | created\_at                          | datetime    | 否  | 创建时间           |
| 更新时间           | updated\_at                          | datetime    | 否  | 更新时间           |

***

## 3. 表格列

| 序号 | 列名          | 对应字段                                  | 宽度  | 对齐     | 排序     | 说明     |
| -- | ----------- | ------------------------------------- | --- | ------ | ------ | ------ |
| 1  | 序号          | <br />                                | 60  | center | <br /> | <br /> |
| 2  | 受理号          | acceptId                              | 160 | center | 是      | <br /> |
| 3  | 药品名称         | drugName                              | 180 | left   | 是      | <br /> |
| 4  | 注册申请人         | registrant                           | 200 | left   | 是      | <br /> |
| 5  | 药品类型         | drugType                              | 120 | center | 是      | <br /> |
| 6  | 公示日期          | publicityDate                        | 120 | center | 是      | 默认倒序   |
| 7  | 拟纳入理由          | reason                               | 220 | left   | <br /> | <br /> |
| 8  | 适应症           | indication                           | 200 | left   | 是      | <br /> |

***

## 4. 筛选条件

| 序号 | 筛选项    | 对应字段                               | 匹配方式 | 控件类型  | 说明       |
| -- | ------ | ---------------------------------- | ---- | ----- | -------- |
| 1  | 关键字    | keyword                            | 模糊，受理号/药品名称/注册申请人 | input | 基本搜索默认字段 |
| 2  | 受理号    | exactAcceptId                      | 精确   | input | <br />   |
| 3  | 药品名称   | drugName                           | 模糊   | input | <br />   |
| 4  | 注册申请人  | registrant                         | 模糊   | input | <br />   |
| 5  | 药品类型   | exactDrugType                      | 精确   | input | <br />   |

***

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入突破性治疗数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

***

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整公示信息 |

***

## 7. 备注

- 数据来源：CDE 官网爬虫同步的「突破性治疗」公示信息，只读。
- 对标 Insight/医药魔方的突破性治疗药物品种。
