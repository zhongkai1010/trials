# trials-spider-runner 执行器状态监控设计方案

## 总述

### 目标定位

执行器状态页不是传统表格列表，而是面向运营和运维的监控页面。页面目标是让用户一眼看清：

1. 当前有多少执行器在线、空闲、执行中、疑似离线。
2. 哪些执行器正在执行任务，执行到什么状态，最后心跳是否正常。
3. 哪些任务积压、失败、终止或疑似卡住。
4. 某个执行器最近执行了哪些任务，是否稳定。

现有 `task_execution` 和 `task_spider_execution` 更偏"任务执行记录"。新增执行器状态表后，页面可以展示"空闲但在线"的 Runner，而不是只能从历史任务中反推。

### 核心设计

新增一张执行器状态表：`task_runner`。

`trials-spider-runner` 启动时写入或更新 `task_runner`，运行中持续心跳，领取任务、任务完成、正常退出时同步更新当前状态。异常断电或进程崩溃时不依赖 Runner 主动写离线，而由后端根据 `last_heartbeat_at` 超时判断为"疑似离线"。

### 表协作关系

| 表 | 作用 |
|----|------|
| `task_runner` | 执行器当前状态，一台 Runner 一条当前状态记录 |
| `task_execution` | 每一次任务执行主记录 |
| `task_spider_execution` | spider 任务执行上下文，记录 runner、PID、心跳、命令快照 |
| `task_execution_log` | 每次执行过程日志 |

`task_runner` 解决"执行器是否在线、当前忙不忙、最近在跑什么"；`task_execution` 解决"每个任务执行过程和结果"。

---

## 分述

### 一、task_runner 表设计

#### 1.1 字段设计

| 字段 | 类型建议 | 说明 |
|------|----------|------|
| `id` | bigint | 主键 |
| `runner_id` | varchar(128) | 执行器唯一标识，建议唯一 |
| `runner_name` | varchar(128) nullable | 用户侧展示名，可默认等于 runner_id |
| `hostname` | varchar(128) nullable | 所在主机名 |
| `host_ip` | varchar(64) nullable | 主机 IP |
| `pid` | int nullable | Runner 主进程 PID |
| `status` | varchar(32) | `starting`、`idle`、`busy`、`stopping`、`stopped` |
| `computed_status` | 非落库 | 后端根据状态和心跳计算：在线、空闲、执行中、疑似离线、已停止 |
| `current_execution_id` | bigint nullable | 当前执行中的任务 ID |
| `current_task_name` | varchar(191) nullable | 当前任务名称快照 |
| `current_app_name` | varchar(64) nullable | 当前应用名 |
| `current_worker_name` | varchar(128) nullable | 当前 Worker 标识 |
| `current_worker_display_name` | varchar(191) nullable | 当前 Worker 展示名 |
| `started_at` | datetime nullable | Runner 本次启动时间 |
| `last_heartbeat_at` | datetime nullable | 最近心跳时间 |
| `last_task_started_at` | datetime nullable | 最近任务开始时间 |
| `last_task_finished_at` | datetime nullable | 最近任务结束时间 |
| `total_claimed_count` | int | 累计领取任务数 |
| `success_count` | int | 累计成功数 |
| `failed_count` | int | 累计失败数 |
| `terminated_count` | int | 累计终止数 |
| `last_error_message` | text nullable | 最近一次 Runner 级错误 |
| `version` | varchar(64) nullable | Runner 版本或 git commit，可选 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |

#### 1.2 建议索引

```text
uq_task_runner_runner_id(runner_id)
idx_task_runner_status(status)
idx_task_runner_heartbeat(last_heartbeat_at)
idx_task_runner_current_execution(current_execution_id)
```

#### 1.3 状态定义

落库状态：

| status | 写入方 | 含义 |
|--------|--------|------|
| `starting` | Runner | Runner 启动中 |
| `idle` | Runner | 在线空闲，可领取任务 |
| `busy` | Runner | 正在执行任务 |
| `stopping` | Runner | 收到停止信号或准备退出 |
| `stopped` | Runner | 正常退出 |

页面展示状态由后端计算：

| 展示状态 | 判断规则 |
|----------|----------|
| 执行中 | `status = busy` 且心跳未超时 |
| 空闲 | `status = idle` 且心跳未超时 |
| 疑似离线 | `status in starting/idle/busy/stopping` 且 `last_heartbeat_at` 超过阈值 |
| 已停止 | `status = stopped` |
| 未知 | 缺少心跳或状态无法识别 |

### 二、Runner 写入生命周期

#### 2.1 启动

Runner 启动时 upsert `task_runner`：

| 字段 | 写入 |
|------|------|
| `runner_id` | 配置文件或启动参数中的 Runner 标识 |
| `hostname` / `host_ip` / `pid` | 当前机器信息 |
| `status` | `starting`，初始化完成后改为 `idle` |
| `started_at` | 当前时间 |
| `last_heartbeat_at` | 当前时间 |
| `current_execution_id` | 清空 |
| `last_error_message` | 清空或保留最近错误按实现决定 |

启动完成后写一条 system 日志或 Runner 事件日志，便于排查重启。

#### 2.2 空闲心跳

Runner 空闲时按配置周期更新：

| 字段 | 写入 |
|------|------|
| `status` | `idle` |
| `last_heartbeat_at` | 当前时间 |
| `pid` | 当前 Runner PID |

#### 2.3 领取任务

Runner 原子领取 `task_execution.status = pending` 的任务成功后：

1. 更新 `task_execution.status = running`。
2. 更新 `task_spider_execution.runner_id`、`pid`、`heartbeat_at`。
3. 更新 `task_runner.status = busy`。
4. 更新 `task_runner.current_execution_id` 和当前任务快照。
5. `total_claimed_count + 1`。
6. 写入 `last_task_started_at`。

#### 2.4 执行中

执行任务期间，Runner 每次心跳同步两边：

| 表 | 字段 |
|----|------|
| `task_runner` | `last_heartbeat_at`、`status=busy` |
| `task_spider_execution` | `heartbeat_at` |

这样任务详情页和执行器监控页都能显示最新心跳。

#### 2.5 任务结束

任务完成、失败或终止后：

1. 更新 `task_execution.status`。
2. 更新 `task_spider_execution.exit_code`、`heartbeat_at` 等执行上下文。
3. 更新 `task_runner.status = idle`。
4. 清空 `current_execution_id` 和当前任务快照。
5. 更新 `last_task_finished_at`。
6. 根据结果累加 `success_count`、`failed_count`、`terminated_count`。

#### 2.6 正常退出

Runner 收到正常停止信号：

| 字段 | 写入 |
|------|------|
| `status` | `stopping`，退出前改为 `stopped` |
| `last_heartbeat_at` | 当前时间 |
| `current_execution_id` | 如无任务则清空；如有任务按终止或失败流程收敛 |

#### 2.7 异常离线

异常断电、进程崩溃、网络中断时，Runner 无法写 `stopped`。

后端查询时根据：

```text
now - task_runner.last_heartbeat_at > runner_offline_seconds
```

计算为"疑似离线"。不要只依赖数据库里的 `status` 字段判断在线。

### 三、API 设计

建议新增模块：

```text
trials-web-api/app/routers/admin/task/task_runner.py
trials-web-api/app/schemas/admin/task/task_runner.py
trials-web-api/app/services/system/task_runner_service.py
trials-web-api/app/database/models/system/task_runner.py
trials-web-api/app/database/repositories/system/task_runner.py
```

#### 3.1 汇总接口

```http
GET /admin/task-runner/summary
```

返回：

```ts
interface TaskRunnerSummary {
  total: number;
  onlineTotal: number;
  idleTotal: number;
  busyTotal: number;
  offlineTotal: number;
  stoppedTotal: number;
  pendingExecutionTotal: number;
  runningExecutionTotal: number;
  todayCompletedTotal: number;
  todayFailedTotal: number;
}
```

用途：顶部监控指标卡。

#### 3.2 卡片列表接口

```http
GET /admin/task-runner/list
```

Query：

| 参数 | 说明 |
|------|------|
| `status` | 展示状态：all / online / idle / busy / offline / stopped |
| `keyword` | runnerId、runnerName、hostname、当前任务模糊搜索 |
| `appName` | 当前任务应用名 |
| `limit` | 返回数量，默认 100 |

返回：

```ts
interface TaskRunnerCard {
  id: number;
  runnerId: string;
  runnerName?: string | null;
  hostname?: string | null;
  hostIp?: string | null;
  pid?: number | null;
  status: string;
  computedStatus: 'idle' | 'busy' | 'offline' | 'stopped' | 'unknown';
  currentExecutionId?: number | null;
  currentTaskName?: string | null;
  currentAppName?: string | null;
  currentWorkerName?: string | null;
  currentWorkerDisplayName?: string | null;
  startedAt?: string | null;
  lastHeartbeatAt?: string | null;
  lastTaskStartedAt?: string | null;
  lastTaskFinishedAt?: string | null;
  totalClaimedCount: number;
  successCount: number;
  failedCount: number;
  terminatedCount: number;
  lastErrorMessage?: string | null;
}
```

用途：执行器状态卡片墙。

#### 3.3 执行器详情接口

```http
GET /admin/task-runner/detail?runnerId=runner-local-01
```

返回：

```ts
interface TaskRunnerDetail extends TaskRunnerCard {
  recentExecutions: TaskRunnerExecutionItem[];
}

interface TaskRunnerExecutionItem {
  id: number;
  taskName: string;
  status: number;
  appName: string;
  workerName: string;
  workerDisplayName?: string | null;
  startTime?: string | null;
  endTime?: string | null;
  heartbeatAt?: string | null;
  errorMessage?: string | null;
}
```

用途：点击执行器卡片后打开详情抽屉。

#### 3.4 当前任务接口

```http
GET /admin/task-runner/current-executions
```

返回当前所有 running 任务，可用于页面中部"正在执行"区域。

#### 3.5 趋势接口

```http
GET /admin/task-runner/activity-trend?range=today
```

返回近 24 小时或近 7 天的任务完成、失败、终止趋势。

第一版可以先不做趋势接口，使用 summary + list + detail 即可。

### 四、前端页面方案

页面路径：

```text
trials-web-admin/src/views/task/runner/index.vue
```

页面不使用传统表格作为主体，而采用运营监控布局。

#### 4.1 页面整体布局

```text
顶部：状态总览指标卡
中部：筛选工具条 + 自动刷新控制
主体：执行器状态卡片墙
右侧/弹窗：执行器详情抽屉
底部：正在执行任务横向列表 / 最近异常列表
```

#### 4.2 顶部指标卡

建议 6-8 个小卡片：

| 卡片 | 主值 | 辅助说明 |
|------|------|----------|
| 执行器总数 | total | 当前登记过的 Runner |
| 在线执行器 | onlineTotal | 空闲 + 执行中 |
| 空闲 | idleTotal | 可领取任务 |
| 执行中 | busyTotal | 正在运行任务 |
| 疑似离线 | offlineTotal | 心跳超时 |
| 待执行任务 | pendingExecutionTotal | 等待 Runner 领取 |
| 今日完成 | todayCompletedTotal | 今日 completed |
| 今日失败 | todayFailedTotal | 今日 failed |

视觉建议：

- 在线：绿色
- 空闲：蓝色
- 执行中：主色
- 疑似离线：红色
- 已停止：灰色
- 待执行：橙色

#### 4.3 筛选工具条

筛选项放在一行，保持轻量：

| 筛选项 | 控件 |
|--------|------|
| 状态 | segmented：全部 / 在线 / 空闲 / 执行中 / 疑似离线 / 已停止 |
| 应用 | select |
| 关键词 | input，匹配 runner、主机、当前任务 |
| 自动刷新 | switch + 间隔选择 |

页面默认每 5 秒刷新 summary 和 runner list。用户可以关闭自动刷新。

#### 4.4 执行器状态卡片

每个 Runner 一张卡片，不放在表格中。

卡片内容：

```text
左上：runnerName / runnerId
右上：状态 Tag
主信息：当前任务名称或"空闲"
辅助信息：主机、IP、PID
心跳信息：最近心跳，超时用红色提示
执行统计：成功 / 失败 / 终止 / 累计领取
操作：详情、执行记录、当前日志、终止当前任务
```

卡片状态表现：

| 状态 | 卡片表现 |
|------|----------|
| 空闲 | 轻量边框，显示"等待任务" |
| 执行中 | 顶部进度感或强调色，显示当前任务 |
| 疑似离线 | 红色边框/警告提示，禁用终止外的直接操作 |
| 已停止 | 灰色弱化 |

卡片操作：

| 操作 | 条件 |
|------|------|
| 详情 | 全部状态 |
| 执行记录 | 全部状态，跳转 `/task/execution?runnerId=xxx` |
| 当前日志 | 有 `currentExecutionId` 时可用 |
| 终止当前任务 | `computedStatus=busy` 且有当前任务时可用 |

#### 4.5 正在执行任务区域

可以在卡片墙上方或下方放一组"正在执行任务"紧凑卡片：

| 信息 | 说明 |
|------|------|
| 任务名称 | 点击打开执行详情 |
| 执行器 | runnerId |
| 应用 / Worker | 当前任务来源 |
| 开始时间 | 运行时长 |
| 心跳 | 最近心跳 |
| 操作 | 查看日志、终止 |

这块用于运营人员快速找到当前正在跑的任务。

#### 4.6 异常提示区域

页面底部或右侧可展示：

- 疑似离线 Runner
- running 但心跳超时的任务
- 今日失败任务
- 已请求终止但仍未结束的任务

第一版可以只在卡片中标红，不单独做异常列表。

#### 4.7 详情抽屉

点击 Runner 卡片打开详情抽屉：

```text
顶部：Runner 基本信息和状态
中部：当前任务详情
中部：心跳和运行信息
底部：最近 10 次执行记录
```

详情抽屉操作：

- 打开当前任务日志
- 跳转执行记录
- 终止当前任务

### 五、前端组件拆分

建议目录：

```text
src/views/task/runner/
├─ index.vue
└─ components/
   ├─ runner-summary-cards.vue
   ├─ runner-filter-bar.vue
   ├─ runner-card-grid.vue
   ├─ runner-status-card.vue
   ├─ runner-current-executions.vue
   └─ runner-detail-drawer.vue
```

组件职责：

| 组件 | 职责 |
|------|------|
| `runner-summary-cards.vue` | 调用 summary 接口，展示顶部指标 |
| `runner-filter-bar.vue` | 状态、应用、关键词、自动刷新 |
| `runner-card-grid.vue` | 调用 runner list，管理卡片列表 loading/empty |
| `runner-status-card.vue` | 单个执行器卡片展示和操作 |
| `runner-current-executions.vue` | 展示正在执行任务 |
| `runner-detail-drawer.vue` | 执行器详情和最近执行记录 |

页面根组件只维护公共筛选条件和刷新信号，不等待所有接口完成。

### 六、刷新策略

第一版使用轮询，不做 WebSocket。

| 区块 | 默认刷新 |
|------|----------|
| summary | 5 秒 |
| runner list | 5 秒 |
| current executions | 5 秒 |
| detail drawer | 打开时 3 秒 |

刷新规则：

1. 页面隐藏时暂停或降低刷新频率。
2. 用户关闭自动刷新后，只保留手动刷新按钮。
3. 单个接口失败只影响对应组件，不影响其他区域。
4. 连续失败时在组件内部显示"刷新失败"，避免全局反复弹错误。

第二阶段可以用 SSE 推送 Runner 状态变更，但不作为首版依赖。

### 七、与现有任务页面的关系

| 页面 | 定位 |
|------|------|
| 采集任务目录 | 管理可执行 Worker，创建任务 |
| 任务执行记录 | 查每一次任务执行明细、日志、终止 |
| 执行器状态 | 看 Runner 在线状态、当前任务和异常心跳 |

执行器状态页不是执行记录列表的替代，而是监控入口。用户从执行器卡片进入执行记录和日志。

### 八、首版范围

首版建议包含：

1. 新增 `task_runner` 表。
2. Runner 启动、心跳、领取任务、任务结束、正常退出时写入 `task_runner`。
3. 后端提供 summary、list、detail 三类接口。
4. 前端用指标卡 + Runner 卡片墙 + 详情抽屉展示。
5. 支持跳转执行记录、打开当前任务日志、终止当前任务。

首版暂不做：

- Runner 远程启动/停止。
- WebSocket/SSE 实时推送。
- Runner 事件流水表。
- 资源监控如 CPU、内存、磁盘。
- 多机器远程进程管理。

### 九、后续扩展

后续可新增 `task_runner_event` 表记录事件流水：

| 事件 | 示例 |
|------|------|
| `started` | Runner 启动 |
| `heartbeat_lost` | 心跳超时 |
| `task_claimed` | 领取任务 |
| `task_completed` | 任务完成 |
| `task_failed` | 任务失败 |
| `task_terminated` | 任务终止 |
| `stopped` | Runner 正常退出 |

也可以扩展资源指标：

- CPU 使用率
- 内存占用
- 当前子进程数
- 日志积压
- 任务平均耗时

这些指标适合第二阶段做成更完整的 Runner 运维面板。

---

## 总结

### 设计要点

1. **监控视角**：执行器状态页是监控页面，不是传统表格列表，采用卡片墙布局。
2. **新增状态表**：`task_runner` 记录执行器当前状态，解决"空闲但在线"无法展示的问题。
3. **心跳判断在线**：不依赖 Runner 主动写离线，后端根据 `last_heartbeat_at` 超时计算"疑似离线"。
4. **双表协作**：`task_runner` 看执行器状态，`task_execution` 看任务执行过程，职责分离。
5. **轮询刷新**：第一版使用轮询，summary/list/detail 各自独立刷新，单接口失败不影响其他区域。
6. **页面联动**：执行器卡片可跳转执行记录、打开当前任务日志、终止当前任务。
7. **渐进增强**：首版只做状态监控，后续再扩展事件流水和资源指标。

### 关键约定

| 约定 | 说明 |
| --- | --- |
| 落库状态 | starting / idle / busy / stopping / stopped |
| 展示状态 | 执行中 / 空闲 / 疑似离线 / 已停止 / 未知 |
| 在线判断 | `now - last_heartbeat_at <= runner_offline_seconds` |
| 心跳同步 | 执行中同时刷新 `task_runner` 和 `task_spider_execution` |
| 刷新频率 | summary/list/current 5 秒，detail drawer 3 秒 |
| 卡片操作 | 详情全状态可用，终止仅 busy 状态可用 |
| 页面定位 | 监控入口，不是执行记录列表的替代 |
