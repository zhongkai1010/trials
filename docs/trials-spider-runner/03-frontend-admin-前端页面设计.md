# trials-web-admin 前端页面设计方案

## 总述

### 角色边界

前端开发工程师负责 `trials-web-admin` 中的任务管理菜单、worker 基础目录页面、任务执行记录页面、任务详情和实时日志展示。前端不直接访问 `trials-spider`，不拼接命令，不读取服务器日志文件，所有能力都通过 `trials-web-api` 提供的接口完成。

### 菜单设计

建议新增独立主菜单：

```text
任务管理
├─ 采集任务目录
├─ 采集配置
├─ 任务执行记录
├─ 执行日志
└─ 执行器状态
```

第一阶段建议优先实现：

- `采集任务目录`：展示 `task_spider_worker`，从 worker 行创建执行任务。
- `采集配置`：查看和修改 worker 对应的 `config.ini` 配置项。
- `任务执行记录`：展示 `task_execution`，查看详情、日志、终止任务。

`执行日志` 和 `执行器状态` 可以先作为二阶段功能；第一阶段日志可放在任务详情抽屉中展示。

### 页面与路由

```text
src/views/task/
├─ spider-worker/
│  ├─ index.vue
│  └─ components/
│     ├─ spider-worker-search.vue
│     ├─ spider-worker-edit.vue
│     └─ spider-worker-create-execution.vue
├─ spider-config/
│  ├─ index.vue
│  └─ components/
│     ├─ spider-config-editor.vue
│     └─ spider-config-change-log.vue
├─ execution/
│  ├─ index.vue
│  └─ components/
│     ├─ task-execution-search.vue
│     ├─ task-execution-detail.vue
│     └─ task-execution-log-panel.vue
└─ runner/
   └─ index.vue
```

API 目录：

```text
src/api/task/spider-worker/
├─ index.ts
└─ model/index.ts

src/api/task/spider-config/
├─ index.ts
└─ model/index.ts

src/api/task/execution/
├─ index.ts
└─ model/index.ts
```

如果项目现有菜单习惯放在 `system` 下，也可以使用 `src/views/system/task/`，但 UI 菜单上建议仍然独立展示为"任务管理"。

---

## 分述

### 一、API 函数设计

#### 1.1 采集任务目录

```ts
/**
 * 分页查询 spider worker 基础目录
 *
 * 请求参数：见 TaskSpiderWorkerListQuery
 *
 * 对应接口：GET /api/admin/task-spider-worker/list
 */
export async function pageTaskSpiderWorkers(params?: TaskSpiderWorkerListQuery) {}

/**
 * 同步 trials-spider worker 目录
 *
 * 对应接口：POST /api/admin/task-spider-worker/sync
 */
export async function syncTaskSpiderWorkers() {}

/**
 * 更新 worker 展示和启用状态
 *
 * 请求参数：见 TaskSpiderWorkerUpdateParam
 *
 * 对应接口：PUT /api/admin/task-spider-worker/update
 */
export async function updateTaskSpiderWorker(data: TaskSpiderWorkerUpdateParam) {}
```

#### 1.2 采集配置

```ts
/**
 * 查询 worker 对应的 config.ini 配置
 *
 * 对应接口：GET /api/admin/task-spider-config/detail
 */
export async function getTaskSpiderConfigDetail(workerId: number) {}

/**
 * 预览 config.ini 配置修改
 *
 * 请求参数：见 TaskSpiderConfigUpdateParam
 *
 * 对应接口：POST /api/admin/task-spider-config/preview
 */
export async function previewTaskSpiderConfig(data: TaskSpiderConfigUpdateParam) {}

/**
 * 保存 config.ini 配置修改
 *
 * 请求参数：见 TaskSpiderConfigUpdateParam
 *
 * 对应接口：PUT /api/admin/task-spider-config/update
 */
export async function updateTaskSpiderConfig(data: TaskSpiderConfigUpdateParam) {}

/**
 * 查询 config.ini 修改记录
 *
 * 对应接口：GET /api/admin/task-spider-config/change-log
 */
export async function pageTaskSpiderConfigChangeLogs(params?: TaskSpiderConfigChangeLogQuery) {}
```

#### 1.3 任务执行

```ts
/**
 * 基于 worker 创建一次执行任务
 *
 * 请求参数：见 TaskExecutionCreateParam
 *
 * 对应接口：POST /api/admin/task-execution/create
 */
export async function createTaskExecution(data: TaskExecutionCreateParam) {}

/**
 * 分页查询任务执行记录
 *
 * 请求参数：见 TaskExecutionListQuery
 *
 * 对应接口：GET /api/admin/task-execution/list
 */
export async function pageTaskExecutions(params?: TaskExecutionListQuery) {}

/**
 * 查询任务执行详情
 *
 * 对应接口：GET /api/admin/task-execution/detail
 */
export async function getTaskExecutionDetail(id: number) {}

/**
 * 查询任务执行进度
 *
 * 对应接口：GET /api/admin/task-execution/progress
 */
export async function getTaskExecutionProgress(id: number) {}

/**
 * 查询任务执行增量日志
 *
 * 请求参数：见 TaskExecutionLogQuery
 *
 * 对应接口：GET /api/admin/task-execution/logs
 */
export async function listTaskExecutionLogs(params: TaskExecutionLogQuery) {}

/**
 * 请求终止任务执行
 *
 * 对应接口：POST /api/admin/task-execution/terminate
 */
export async function terminateTaskExecution(id: number) {}
```

### 二、前端模型设计

```ts
export interface TaskSpiderWorkerRead {
  // worker ID
  id: number;
  // spider 应用名
  appName: string;
  // worker 机器标识，对应 config.ini section key
  workerName: string;
  // worker 目录
  workerDir: string;
  // worker 模块路径
  workerModule: string;
  // 展示名称
  displayName: string;
  // 说明
  description?: string | null;
  // 默认配置路径
  defaultConfigPath?: string | null;
  // 是否启用
  enabled: boolean;
  // 风险等级
  riskLevel?: string | null;
  // 排序
  sortOrder?: number;
}

export interface TaskSpiderConfigItem {
  // 配置键
  key: string;
  // 配置值，按字符串提交，由后端按类型转换和校验
  value: string;
  // 值类型：string / boolean / integer / float / path / url
  valueType: string;
  // 是否允许编辑
  editable: boolean;
  // 配置说明
  description?: string | null;
}

export interface TaskSpiderConfigDetail {
  // worker ID
  workerId: number;
  // spider 应用名
  appName: string;
  // worker 机器标识，也是默认配置 section
  workerName: string;
  // config.ini 路径
  configPath: string;
  // 当前编辑 section
  section: string;
  // 配置项
  items: TaskSpiderConfigItem[];
  // 只读 section
  readonlySections?: Array<{ section: string; reason: string }>;
}

export interface TaskExecutionRead {
  // 执行任务 ID
  id: number;
  // 执行任务名称
  taskName: string;
  // 状态：0待执行，1执行中，2完成，3失败，4已终止
  status: number;
  // 进度
  progress: number;
  // 来源 worker ID
  sourceWorkerId: number;
  // spider 应用名
  appName: string;
  // worker 名称
  workerName: string;
  // worker 目录
  workerDir: string;
  // 运行模式
  runMode: string;
  // 子进程 PID
  pid?: number | null;
  // 执行器标识
  runnerId?: string | null;
  // 退出码
  exitCode?: number | null;
  // 错误信息
  errorMessage?: string | null;
  // 开始时间
  startTime?: string | null;
  // 结束时间
  endTime?: string | null;
  // 执行器心跳时间
  heartbeatAt?: string | null;
}

export interface TaskExecutionLogRead {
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

### 三、采集任务目录页面

页面目标：让管理员知道当前有哪些 `trials-spider` worker 可以执行，并从目录中选择 worker 创建执行任务。

筛选项：

| 筛选 | 说明 |
| --- | --- |
| 应用 | `appName` |
| 状态 | 启用 / 禁用 |
| 关键词 | 展示名、worker 名、目录 |

表格列：

| 列 | 展示 |
| --- | --- |
| 展示名称 | `displayName` |
| 应用 | `appName` |
| Worker | `workerName`，即 config section key |
| 目录 | `workerDir` |
| 配置 | `defaultConfigPath` |
| 风险 | `riskLevel` |
| 状态 | 启用/禁用标签 |
| 操作 | 创建任务、编辑展示信息、配置、查看执行记录 |

工具栏：

- 同步 worker：调用 `syncTaskSpiderWorkers`。
- 刷新：重新加载目录。

行操作：

- 创建任务：打开弹框，默认带入 worker 信息。
- 编辑：只编辑展示名、说明、启用状态、风险等级、排序。
- 配置：跳转到采集配置页，带上 `workerId`。
- 查看执行记录：跳转到执行记录页，并带上 `workerId` 筛选。

说明：

- `workerName` 是程序标识，建议等于 `config.ini` 的 section 名，例如 `clean_cde_trial`。
- `displayName` 是中文展示名，默认来自 `[clean_cde_trial]` 下的 `name`。
- 前端编辑 worker 展示信息时不允许修改 `workerName`、`workerDir`、`workerModule`、`configPath`。

### 四、采集配置页面

页面目标：让管理员在 UI 中查看和修改 `trials-spider/apps/{appName}/config.ini` 中与 worker 相关的安全配置项。

入口：

- "任务管理 / 采集配置"菜单。
- "采集任务目录"行操作中的"配置"。

布局建议：

```text
左侧：应用 / worker 列表
右侧顶部：appName、workerName、configPath、section
右侧主体：配置表单
右侧底部：预览修改、保存、重置
抽屉/Tab：修改记录
```

配置编辑规则：

- 默认只编辑当前 worker section，例如 workerName 为 `clean_cde_trial` 时编辑 `[clean_cde_trial]`。
- 公共 section 如 `[database]`、`[log]`、`[browser]`、`[institution]` 第一阶段只读展示。
- 表单只渲染后端返回 `editable=true` 的字段为可编辑控件。
- `boolean` 使用开关，`integer`/`float` 使用数字输入，`url`/`path` 使用文本输入并显示风险提示。
- 保存前先调用 preview 接口展示 diff，再二次确认保存。
- 修改 `name` 后可以提示"是否同步为任务目录展示名称"，但默认不覆盖 `task_spider_worker.displayName`。

不允许前端能力：

- 不允许手动输入任意 config 文件路径。
- 不允许新增任意 section。
- 不允许修改后端标记为 `editable=false` 的字段。
- 不允许把配置编辑和"创建执行任务"放在同一个提交动作中，避免用户误以为本次执行有独立配置快照。

### 五、创建执行任务弹框

组件建议：`spider-worker-create-execution.vue`

弹框职责：

- 展示选中的 worker 基本信息。
- 允许填写本次执行任务名称和说明。
- 第一阶段不开放任意命令和任意路径输入。
- 提交时调用 `createTaskExecution`。
- 成功后关闭弹框，提示成功，并可跳转到执行详情。

字段：

| 字段 | 说明 |
| --- | --- |
| worker | 只读，展示应用、worker、目录 |
| taskName | 默认使用 worker 展示名 + 当前时间 |
| taskDescription | 可选 |
| configOverride | 第一阶段可隐藏，后续再做高级配置 |

### 六、任务执行记录页面

页面目标：展示每一次任务执行的状态和结果。

筛选项：

| 筛选 | 说明 |
| --- | --- |
| 状态 | pending/running/completed/failed/terminated |
| 应用 | `appName` |
| worker | `workerId` |
| 时间范围 | 创建时间或开始时间 |
| 关键词 | 任务名、worker 名 |

表格列：

| 列 | 展示 |
| --- | --- |
| 任务名称 | 可点击打开详情 |
| 状态 | `el-tag` |
| 进度 | `el-progress` |
| 应用 | `appName` |
| Worker | `workerName` |
| PID | `pid` |
| 执行器 | `runnerId` |
| 开始时间 | `startTime` |
| 结束时间 | `endTime` |
| 操作 | 查看、终止、重跑 |

状态标签：

| 状态 | 标签 |
| --- | --- |
| 0 | 待执行 / info |
| 1 | 执行中 / primary |
| 2 | 已完成 / success |
| 3 | 失败 / danger |
| 4 | 已终止 / warning |

操作约束：

- `pending` / `running` 可显示"终止"。
- `completed` / `failed` / `terminated` 不允许终止。
- "重跑"可作为二阶段功能，基于原 `sourceWorkerId` 重新创建任务。

### 七、任务详情与日志展示

建议用抽屉或详情页，组件：`task-execution-detail.vue`。

布局：

```text
顶部：任务名称 / 状态 Tag / 进度条 / 终止按钮
信息区：应用、worker、目录、PID、执行器、心跳、开始时间、结束时间、退出码
日志区：增量日志终端
底部：错误信息或结果摘要
```

日志面板建议：

- 每行展示时间、stream、level、content。
- 支持自动滚动到底部开关。
- 支持清屏显示，但只清前端本地数组，不删除后端日志。
- `stderr` 和 `error` 使用不同颜色突出。
- 日志内容较长时横向滚动或换行，避免撑破页面。

### 八、轮询策略

第一阶段使用轮询，足够稳定且实现成本低。

详情打开时：

1. 立即请求 `detail`。
2. 立即请求 `logs?id=executionId&afterId=0`。
3. 每 2 秒请求一次 `progress`。
4. 每 2 秒请求一次 `logs?id=executionId&afterId=lastLogId&limit=200`。
5. 新日志追加到本地数组，并更新 `lastLogId`。
6. 状态进入 `completed`、`failed`、`terminated` 后停止轮询。
7. 抽屉关闭或组件卸载时必须清理定时器。

伪代码：

```ts
const timer = ref<number | null>(null);
const lastLogId = ref(0);

const poll = async () => {
  progress.value = await getTaskExecutionProgress(props.id);
  const logs = await listTaskExecutionLogs({
    id: props.id,
    afterId: lastLogId.value,
    limit: 200
  });
  logList.value.push(...logs.list);
  lastLogId.value = logs.lastId || lastLogId.value;
  if ([2, 3, 4].includes(progress.value.status)) {
    stopPoll();
  }
};
```

接口失败处理：

- 偶发失败只在日志区显示轻提示，不频繁弹窗。
- 连续失败可暂停轮询并显示"连接异常，请刷新"。
- 页面隐藏时可降低轮询频率，避免无效请求。

### 九、SSE 升级方向

第二阶段可增加：

```http
GET /api/admin/task-execution/events?id=1001
```

前端通过 `EventSource` 接收：

- `progress`：更新状态和进度。
- `log`：追加日志行。
- `done`：停止事件连接。

SSE 是增强项，不影响第一阶段轮询实现。

### 十、第一阶段验收

- [ ] 菜单中存在"任务管理"主菜单。
- [ ] "采集任务目录"可以展示 `task_spider_worker`。
- [ ] 可以从 worker 行创建执行任务。
- [ ] 创建任务时前端不传命令，只传 `workerId` 和任务说明。
- [ ] "任务执行记录"可以展示状态、进度、时间、PID、执行器。
- [ ] 详情打开后能自动轮询状态和增量日志。
- [ ] 日志不会重复追加。
- [ ] 完成、失败、终止后停止轮询。
- [ ] pending/running 任务可以发起终止请求。

---

## 总结

### 设计要点

1. **菜单独立**：新增"任务管理"主菜单，与系统管理分离。
2. **不拼接命令**：前端只传 `workerId`，命令由 Runner 基于白名单生成。
3. **配置编辑受控**：只渲染 `editable=true` 字段，保存前预览 diff。
4. **增量日志轮询**：按 `afterId` 增量查询，避免重复追加。
5. **轮询自动停止**：任务进入终态后停止轮询，组件卸载时清理定时器。
6. **页面跳转联动**：worker 目录、执行记录、执行详情之间可互相跳转筛选。
7. **SSE 预留**：第一阶段轮询，第二阶段可升级为 SSE 推送。

### 关键约定

| 约定 | 说明 |
| --- | --- |
| 创建任务 | 只传 `workerId` + 任务名 + 说明，不传命令 |
| 配置编辑 | 只改 Worker 专属 section，`editable=false` 字段不可改 |
| 日志增量 | 按 `afterId` 查询，`lastId` 更新到本地 |
| 轮询间隔 | 默认 2 秒，页面隐藏可降频 |
| 轮询停止 | status 为 2/3/4 时停止 |
| 状态标签 | 0=info, 1=primary, 2=success, 3=danger, 4=warning |
| 终止约束 | pending/running 可终止，终态不可终止 |
