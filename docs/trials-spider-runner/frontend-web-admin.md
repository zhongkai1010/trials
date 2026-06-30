# Trials Runner 前端开发方案（trials-web-admin）

## 角色边界

前端工程师负责 `trials-web-admin` 的任务创建、任务列表、任务详情、实时状态展示和日志展示。前端不直接接触 `trials-spider`，也不拼接命令；所有操作通过 `trials-web-api`。

## 页面目标

- 管理员可以选择 spider 应用和 Worker 并创建任务。
- 列表页可以查看任务状态、进度、开始/结束时间。
- 详情页可以轮询展示任务执行情况和日志。
- 用户可以对 pending/running 任务发起终止。
- 第一版使用轮询；后续可升级 SSE。

## 建议页面结构

```text
src/views/system/spider-task/
├── index.vue
└── components/
    ├── spider-task-search.vue
    ├── spider-task-create.vue
    └── spider-task-detail.vue
```

API：

```text
src/api/system/spider-task/
├── index.ts
└── model/index.ts
```

## API 函数

建议定义：

```ts
/**
 * 创建 spider 任务
 *
 * 请求参数：见 SpiderTaskCreateParam
 *
 * 对应接口：`POST /api/admin/spider-task/create`
 */
export async function createSpiderTask(data: SpiderTaskCreateParam) {}

/**
 * 分页查询 spider 任务
 *
 * 请求参数：见 SpiderTaskListQuery
 *
 * 对应接口：`GET /api/admin/spider-task/list`
 */
export async function pageSpiderTasks(params?: SpiderTaskListQuery) {}

/**
 * 查询 spider 任务进度
 *
 * 对应接口：`GET /api/admin/spider-task/progress`
 */
export async function getSpiderTaskProgress(id: number) {}

/**
 * 查询 spider 任务增量日志
 *
 * 对应接口：`GET /api/admin/spider-task/logs`
 */
export async function listSpiderTaskLogs(params: SpiderTaskLogQuery) {}

/**
 * 终止 spider 任务
 *
 * 对应接口：`POST /api/admin/spider-task/terminate`
 */
export async function terminateSpiderTask(id: number) {}
```

## 数据模型

```ts
export interface SpiderTaskRead {
  // 任务 ID
  id: number;
  // 任务名称
  taskName: string;
  // 任务状态：0待执行，1执行中，2完成，3失败，4已终止
  status: number;
  // 任务进度
  progress: number;
  // spider 应用名称
  appName: string;
  // Worker 名称
  workerName?: string | null;
  // 运行模式：app / worker
  runMode: string;
  // 子进程 PID
  pid?: number | null;
  // 退出码
  exitCode?: number | null;
  // 错误信息
  errorMessage?: string | null;
  // 开始时间
  startTime?: string | null;
  // 结束时间
  endTime?: string | null;
  // runner 心跳时间
  heartbeatAt?: string | null;
}

export interface SpiderTaskLogRead {
  // 日志 ID
  id: number;
  // 输出流：stdout / stderr / log / system
  stream: string;
  // 日志级别
  level: string;
  // 日志内容
  content: string;
  // 行号
  lineNo: number;
  // 创建时间
  createdAt: string;
}
```

## 列表页设计

表格列建议：

| 列 | 展示 |
| --- | --- |
| 任务名称 | 可点击打开详情 |
| 应用 | `appName` |
| Worker | `workerName`，为空显示“全流程” |
| 状态 | `el-tag` |
| 进度 | `el-progress` |
| PID | `pid` |
| 开始时间 | `startTime` |
| 结束时间 | `endTime` |
| 操作 | 查看、终止、重跑 |

状态颜色：

| 状态 | 标签 |
| --- | --- |
| 0 | 待执行 / info |
| 1 | 执行中 / primary |
| 2 | 已完成 / success |
| 3 | 失败 / danger |
| 4 | 已终止 / warning |

工具栏：

- 新建任务
- 刷新
- 可选：只看运行中

行操作：

- 查看：打开详情弹窗/页面。
- 终止：仅 pending/running 可见或可点击。
- 重跑：基于当前任务参数重新创建任务，可第二阶段做。

## 创建任务弹窗

组件：`spider-task-create.vue`

字段：

- 应用：`appName`
- 运行模式：`runMode`，选项 `app` / `worker`
- Worker：`workerName` / `workerDir`，运行模式为 `worker` 时必填
- 配置文件：`configPath`，默认由后端或前端根据应用填充

注意：

- 前端只传结构化参数，不传命令。
- 应用和 Worker 选项建议由后端接口提供白名单；第一版也可以前端静态配置。
- 提交成功后关闭弹窗并刷新列表。

## 详情页/弹窗设计

组件：`spider-task-detail.vue`

布局：

```text
顶部：任务名称 / 状态 Tag / 进度条 / 终止按钮
中部：app、worker、runMode、PID、runnerId、开始时间、运行时长、心跳时间、退出码
下部：日志终端区域
底部：错误信息 / 结果摘要
```

日志终端建议：

- 黑底或浅色代码块风格。
- 每行展示时间、stream、content。
- 新日志追加到底部。
- 提供“自动滚动到底部”开关。
- 提供“清屏显示”仅清前端视图，不删除后端日志。

## 轮询策略

第一版使用轮询，简单可靠。

详情弹窗打开时：

1. 立即请求 `progress`。
2. 立即请求 `logs?id=taskId&afterId=0`。
3. 每 2 秒请求一次 `progress`。
4. 每 2 秒请求一次 `logs?id=taskId&afterId=lastLogId`。
5. 收到日志后追加到本地数组，更新 `lastLogId`。
6. 状态进入 completed/failed/terminated 后，停止轮询。

伪代码：

```ts
const timer = ref<number | null>(null);
const lastLogId = ref(0);

const poll = async () => {
  progress.value = await getSpiderTaskProgress(props.id);
  const logs = await listSpiderTaskLogs({ id: props.id, afterId: lastLogId.value, limit: 200 });
  logList.value.push(...logs.list);
  lastLogId.value = logs.lastId || lastLogId.value;
  if ([2, 3, 4].includes(progress.value.status)) {
    stopPoll();
  }
};
```

注意：

- 弹窗关闭时必须清理 timer。
- 页面切换或组件卸载时必须清理 timer。
- 接口失败时可保留重试，但避免频繁弹错误提示。

## SSE 升级方案

第二阶段可把轮询替换为 SSE：

```http
GET /api/admin/spider-task/events?id=1
```

前端用 `EventSource` 接收：

- `progress` 事件更新进度。
- `log` 事件追加日志。
- `done` 事件关闭连接。

SSE 只作为增强，不影响第一版轮询实现。

## 前端验收清单

- [ ] 可以创建 app 全流程任务。
- [ ] 可以创建指定 Worker 任务。
- [ ] 列表展示状态、进度、开始/结束时间。
- [ ] 详情打开后自动轮询状态。
- [ ] 日志能增量追加，不重复。
- [ ] completed/failed/terminated 后停止轮询。
- [ ] pending/running 可以发起终止。
- [ ] 弹窗关闭或页面卸载后不再轮询。
