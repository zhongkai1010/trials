# CDE审评 - 共性问题

> 访问地址：`/cde/problem` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_problem` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：24

***

## 1. 基本信息

| 属性        | 值                                                                  | 状态     |
| --------- | ----------------------------------------------------------------- | ------ |
| 模块        | CDE审评                                                              | <br /> |
| 页面        | 共性问题                                                               | <br /> |
| 访问地址      | `/cde/problem`                                                     | <br /> |
| 数据表       | `cde_problem`                                                      | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde/problem.py`                  | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/problem.py`                  | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/problem/model/index.ts`              | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde/problem/components/problem-search.vue` | 已对齐    |

***

## 2. 表字段

| 中文名         | 英文字段名                                 | 类型          | 必填 | 说明             |
| ----------- | ------------------------------------- | ----------- | -- | -------------- |
| 条目编码          | id\_code                             | varchar     | 否  | 条目编码           |
| 类型            | problem\_type                        | varchar     | 否  | 类型             |
| 回答内容          | answer\_content                      | text        | 否  | 回答内容           |
| 问题内容          | problem\_content                     | text        | 否  | 问题内容           |
| 公示时间          | publish\_time                        | varchar     | 否  | 公示时间           |
| 主键编号           | id                                   | int         | 是  | 主键编号           |
| 唯一标识           | uid                                  | varchar(36) | 是  | 唯一标识（同步标识GUID） |
| 创建时间           | created\_at                          | datetime    | 否  | 创建时间           |
| 更新时间           | updated\_at                          | datetime    | 否  | 更新时间           |

***

## 3. 表格列

| 序号 | 列名          | 对应字段                                  | 宽度  | 对齐     | 排序     | 说明     |
| -- | ----------- | ------------------------------------- | --- | ------ | ------ | ------ |
| 1  | 序号          | <br />                                | 60  | center | <br /> | <br /> |
| 2  | 条目编码          | idCode                               | 160 | center | 是      | <br /> |
| 3  | 问题内容          | problemContent                       | 220 | left   | 是      | <br /> |
| 4  | 类型            | problemType                          | 120 | center | 是      | <br /> |
| 5  | 回答内容          | answerContent                        | 220 | left   | <br /> | <br /> |
| 6  | 公示时间          | publishTime                          | 120 | center | 是      | 默认倒序   |

***

## 4. 筛选条件

| 序号 | 筛选项    | 对应字段                               | 匹配方式 | 控件类型  | 说明       |
| -- | ------ | ---------------------------------- | ---- | ----- | -------- |
| 1  | 关键字    | keyword                            | 模糊，问题内容/回答内容/类型 | input | 基本搜索默认字段 |
| 2  | 问题内容   | problemContent                     | 模糊   | input | <br />   |
| 3  | 类型     | exactProblemType                   | 精确   | input | <br />   |
| 4  | 条目编码   | exactIdCode                        | 精确   | input | <br />   |

***

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入共性问题数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

***

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整问答信息 |

***

## 7. 备注

- 数据来源：CDE 官网爬虫同步的「共性问题」公示信息，只读。
- 对标 CDE 官网常见问题解答栏目。
