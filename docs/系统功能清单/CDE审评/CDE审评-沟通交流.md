# CDE审评 - 沟通交流

> 访问地址：`/cde/communication` &nbsp;&nbsp;|&nbsp;&nbsp; 数据表：`cde_communication` &nbsp;&nbsp;|&nbsp;&nbsp; 序号：20

***

## 1. 基本信息

| 属性        | 值                                                                  | 状态     |
| --------- | ----------------------------------------------------------------- | ------ |
| 模块        | CDE审评                                                              | <br /> |
| 页面        | 沟通交流                                                                | <br /> |
| 访问地址      | `/cde/communication`                                               | <br /> |
| 数据表       | `cde_communication`                                                | <br /> |
| 后端-筛选接口   | `trials-web-api/app/routers/admin/cde/communication.py`            | 已对齐    |
| 后端-筛选接口参数 | `trials-web-api/app/schemas/admin/cde/communication.py`            | 已对齐    |
| 前端-筛选接口定义 | `trials-web-admin/src/api/cde/communication/model/index.ts`        | 已对齐    |
| 筛选组件      | `trials-web-admin/src/views/cde/communication/components/communication-search.vue` | 已对齐    |

***

## 2. 表字段

| 中文名         | 英文字段名                                 | 类型          | 必填 | 说明             |
| ----------- | ------------------------------------- | ----------- | -- | -------------- |
| 申请编号         | application\_number                   | varchar     | 否  | 申请编号           |
| 申请单位         | applicant\_unit                       | varchar     | 否  | 申请单位           |
| 会议类型         | meeting\_type                         | varchar     | 否  | 会议类型           |
| 收到时间         | received\_time                        | varchar     | 否  | 收到时间           |
| 当前状态         | current\_status                       | varchar     | 否  | 当前状态           |
| 主键编号         | id                                    | int         | 是  | 主键编号           |
| 唯一标识         | uid                                   | varchar(36) | 是  | 唯一标识（同步标识GUID） |
| 创建时间         | created\_at                           | datetime    | 否  | 创建时间           |
| 更新时间         | updated\_at                           | datetime    | 否  | 更新时间           |

***

## 3. 表格列

| 序号 | 列名          | 对应字段                                  | 宽度  | 对齐     | 排序     | 说明     |
| -- | ----------- | ------------------------------------- | --- | ------ | ------ | ------ |
| 1  | 序号          | <br />                                | 60  | center | <br /> | <br /> |
| 2  | 申请编号         | applicationNumber                     | 160 | center | 是      | <br /> |
| 3  | 申请单位         | applicantUnit                         | 200 | left   | 是      | <br /> |
| 4  | 会议类型         | meetingType                           | 120 | center | 是      | <br /> |
| 5  | 收到时间         | receivedTime                          | 120 | center | 是      | 默认倒序   |
| 6  | 当前状态         | currentStatus                         | 120 | center | 是      | <br /> |

***

## 4. 筛选条件

| 序号 | 筛选项    | 对应字段                               | 匹配方式 | 控件类型  | 说明       |
| -- | ------ | ---------------------------------- | ---- | ----- | -------- |
| 1  | 关键字    | keyword                            | 模糊，申请编号/申请单位/会议类型 | input | 基本搜索默认字段 |
| 2  | 申请编号   | exactApplicationNumber             | 精确   | input | <br />   |
| 3  | 申请单位   | applicantUnit                      | 模糊   | input | <br />   |
| 4  | 会议类型   | exactMeetingType                   | 精确   | input | <br />   |
| 5  | 当前状态   | exactCurrentStatus                 | 精确   | input | <br />   |

***

## 5. 工具栏

| 序号 | 操作 | 状态     | 操作步骤   | 说明                |
| -- | -- | ------ | ------ | ----------------- |
| 1  | 导入 | 🚧 规划中 | <br /> | Excel 批量导入沟通交流数据 |
| 2  | 导出 | 🚧 规划中 | <br /> | 导出当前筛选结果为 Excel   |

***

## 6. 操作列

| 序号 | 操作   | 状态     | 操作步骤   | 说明         |
| -- | ---- | ------ | ------ | ---------- |
| 1  | 查看详情 | 🚧 规划中 | <br /> | 弹窗展示完整公示信息 |

***

## 7. 备注

- 数据来源：CDE 官网爬虫同步的「沟通交流」公示信息，只读。
- 对标 Insight/药智数据 的 CDE 沟通交流查询。
