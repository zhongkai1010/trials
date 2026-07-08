# trials-spider-runner 定时任务设计方案

## 总述

### 核心结论

定时任务的核心职责不是执行 Worker，而是"在正确的时间创建一条普通执行任务"。所有手动任务、定时任务、立即触发、后续重跑任务，都应该统一进入 `task_execution` 队列，再由 `trials-spider-runner` 领取和执行。

推荐首版架构：

```text
trials-web-admin
    ↓ 维护定时规则
trials-web-api
    ↓ 统一调度 tick，按规则创建执行任务
task_schedule / task_schedule_run / task_scheduler_lock
    ↓ 记录规则、触发历史、调度锁
task_execution + task_spider_execution
    ↓ 普通 pending 执行任务
trials-spider-runner
    ↓ 只领取 pending，不解析定时规则
task_execution_log
```

### 明确建议

1. 定时调度首版放在 `trials-web-api`，不要放在每个 `trials-spider-runner` 执行器里。
2. `trials-spider-runner` 保持纯执行器职责，只扫描和领取 `task_execution.status = pending`。
3. `trials-web-api` 如果未来多实例部署，需要用 `task_scheduler_lock` 做单活调度。
4. 到点后创建执行任务必须复用现有 `task_execution_service.create_execution(...)` 链路，不允许在定时任务 Service 中复制写入 `task_execution`、`task_spider_execution` 的逻辑。
5. `task_schedule_run` 必须保留唯一约束，用于防重复、追踪历史、展示跳过和失败原因。

### 设计收益

- 定时任务只管"什么时候应该产生任务"。
- Runner 只管"如何执行任务"。
- 多个 Runner 不会各自 tick 造成重复调度竞争。
- 手动任务和定时任务使用同一套日志、终止、状态监控和执行详情页面。
- 后续如果需要独立 scheduler 服务，可以从 Web API 平滑拆出，不影响 Runner 执行逻辑。

### 目标范围

首版支持三类规则：

1. 指定日期时间执行一次 Worker。
2. 每周指定周几、指定时间执行 Worker。
3. 每月指定日期、指定时间执行 Worker。

首版支持两类并发策略：

1. `skip`：上一次同计划任务仍未结束时，本次跳过。
2. `queue`：即使上一次未结束，也创建新任务排队。

首版支持两类错过策略：

1. `skip`：错过就跳过，只计算下一次。
2. `fire_once`：恢复后补触发一次，然后计算下一次。

首版暂不做：

- cron 表达式。
- 每月最后一天。
- 节假日规则。
- 失败自动重试。
- 远程唤醒 Runner。
- Runner 内置定时规则解析。
- 多时区复杂展示，只保留规则时区字段，默认 `Asia/Shanghai`。

---

## 分述

### 一、职责边界

#### 1.1 模块职责

| 模块 | 职责 |
|------|------|
| `trials-web-admin` | 维护定时规则、查看触发历史、启用/停用规则、手动立即触发 |
| `trials-web-api` | 提供定时任务 CRUD、计算下次执行时间、统一调度 tick、创建执行任务、防重复 |
| `trials-spider-runner` | 只领取 `task_execution.pending` 并执行，不读取 `task_schedule` |
| `task_schedule` | 保存定时规则和下次执行时间 |
| `task_schedule_run` | 保存每一次计划触发记录 |
| `task_scheduler_lock` | 保证 Web API 多实例时只有一个调度器工作 |
| `task_execution` | 保存真正进入执行队列的任务 |
| `task_spider_execution` | 保存 Spider Worker 执行上下文 |
| `task_execution_log` | 保存执行过程日志 |

#### 1.2 为什么不建议每个 Runner 都有调度器 tick

| 问题 | 说明 |
|------|------|
| 重复扫描 | 每个 Runner 都会周期性查询到期规则，数据库压力和日志噪音增加 |
| 重复竞争 | 多 Runner 同时插入同一个 `task_schedule_run`，虽然唯一约束能兜底，但属于被动防重 |
| 职责混乱 | Runner 是执行器，不应该决定什么时候生成任务 |
| 扩容复杂 | Runner 增减会改变调度 tick 数量，调度行为跟执行容量耦合 |
| 时钟风险 | 多机器 Runner 存在系统时间偏差，定时触发不稳定 |
| 版本风险 | 不同 Runner 版本可能存在调度规则计算差异 |
| 停机影响 | 如果所有 Runner 都停了，定时任务也无法被下发；但 Web API 通常仍在线 |

#### 1.3 为什么推荐 Web API 统一调度

- 定时规则由 Web API 维护。
- 执行任务由 Web API 已有 Service 创建。
- 前端查询规则、历史、执行详情都走 Web API。
- Runner 不需要感知任务来源。
- 多 Runner 时只竞争执行任务，不竞争调度规则。

推荐职责：

```text
Web API：生成任务
Runner：领取任务
Admin：管理规则和查看结果
```

#### 1.4 Web API 多实例时的要求

如果 Web API 只有一个实例，调度器可以直接在应用启动后运行后台 tick。

如果 Web API 可能多实例部署，必须增加调度锁 `task_scheduler_lock`，只有抢到锁的 Web API 实例执行 tick。其它实例只提供普通 API，不参与调度。

### 二、核心流程

#### 2.1 总流程

```text
用户创建定时规则
    ↓
写入 task_schedule，计算 next_run_at
    ↓
Web API scheduler tick 扫描到期规则
    ↓
抢占 task_scheduler_lock
    ↓
插入 task_schedule_run(status=processing)
    ↓
判断并发策略、错过策略
    ↓
调用 task_execution_service.create_execution(...)
    ↓
生成 task_execution.pending + task_spider_execution
    ↓
更新 task_schedule_run(status=created, execution_id=xxx)
    ↓
更新 task_schedule.last_run_at、next_run_at
    ↓
runner 领取 pending 任务并执行
```

#### 2.2 创建定时任务

前端提交定时规则后，后端执行：

1. 校验 `worker_id` 是否存在。
2. 校验 Worker 是否启用。
3. 校验 `schedule_type` 和对应字段。
4. 校验 `concurrency_policy`、`misfire_policy`。
5. 按规则计算 `next_run_at`。
6. 写入 `task_schedule`。
7. 返回定时任务详情。

关键点：

- 前端不传命令，只能选择已有启用 Worker。
- Worker 的应用名、Worker 标识、展示名可以写快照，便于规则列表展示。
- 真正执行时仍以当前 Worker 表为准，避免执行已禁用或已删除 Worker。

#### 2.3 调度 tick

Web API scheduler 每 30 秒或 60 秒执行一次。

推荐 tick 伪代码：

```text
tick_scheduler():
    now = 当前数据库时间

    if 获取 task_scheduler_lock 失败:
        return

    schedules = 查询 enabled=1、is_deleted=0、next_run_at <= now 的规则

    for schedule in schedules:
        planned_run_at = schedule.next_run_at

        try:
            创建 task_schedule_run(schedule_id, planned_run_at, status=processing)
        except 唯一键冲突:
            continue

        try:
            如果属于 misfire:
                按 misfire_policy 处理
            否则:
                按 concurrency_policy 判断是否创建执行任务

            需要创建任务时:
                调用 create_execution(...)
                更新 task_schedule_run.status = created
                更新 task_schedule_run.execution_id

            需要跳过时:
                更新 task_schedule_run.status = skipped
                更新 skip_reason

            更新 task_schedule.last_run_at = planned_run_at
            重新计算 task_schedule.next_run_at

        except Exception as exc:
            更新 task_schedule_run.status = failed
            写 error_message
            重新计算 task_schedule.next_run_at，避免卡死在同一个时间点
```

#### 2.4 到点创建执行任务

定时任务到点后，不直接写 `task_execution` 和 `task_spider_execution`。

必须调用现有：

```python
task_execution_service.create_execution(...)
```

原因：

- 当前创建执行任务已经包含 Worker 解析。
- 已经包含同 app 活跃任务校验。
- 已经包含 `task_execution` 写入。
- 已经包含 `task_spider_execution` 写入。
- 已经包含系统日志写入。
- 后续创建逻辑变化时，定时任务无需重复改。

定时任务创建执行任务时，建议传入：

```json
{
  "workerId": 12,
  "taskName": "每周一三五采集备案机构 - 2026-07-10 02:00",
  "taskDescription": "由定时任务触发，计划时间：2026-07-10 02:00:00",
  "configOverride": null
}
```

#### 2.5 Runner 执行逻辑

Runner 不读取 `task_schedule`。

Runner 继续只做：

```text
扫描 task_execution.status = pending
原子领取任务
执行 task_spider_execution 中的 Worker 快照
写日志、心跳、状态
```

Runner 不需要区分：

- 手动创建任务。
- 定时创建任务。
- 立即触发任务。
- 后续重跑任务。

### 三、表设计

#### 3.1 task_schedule

定时任务规则表。

| 字段 | 类型建议 | 说明 |
|------|----------|------|
| `id` | bigint | 主键 |
| `schedule_name` | varchar(191) | 定时任务名称 |
| `schedule_description` | varchar(500) nullable | 说明 |
| `worker_id` | bigint | 关联 `task_spider_worker.id` |
| `app_name` | varchar(64) | Worker 应用快照 |
| `worker_name` | varchar(128) | Worker 标识快照 |
| `worker_display_name` | varchar(191) nullable | Worker 展示名快照 |
| `schedule_type` | varchar(32) | `once` / `weekly` / `monthly` |
| `run_at` | datetime nullable | 单次执行时间，`once` 使用 |
| `weekdays` | varchar(64) nullable | 每周执行日，如 `1,3,5`，周一为 1 |
| `month_days` | varchar(128) nullable | 每月执行日，如 `1,15,28` |
| `time_of_day` | time nullable | 周期任务当天执行时间 |
| `timezone` | varchar(64) | 时区，默认 `Asia/Shanghai` |
| `next_run_at` | datetime nullable | 下次计划执行时间 |
| `last_run_at` | datetime nullable | 上次计划执行时间 |
| `enabled` | tinyint | 是否启用 |
| `concurrency_policy` | varchar(32) | `skip` / `queue` |
| `misfire_policy` | varchar(32) | `skip` / `fire_once` |
| `misfire_threshold_seconds` | int | 错过阈值，默认 600 秒 |
| `created_by` | bigint nullable | 创建人 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |
| `is_deleted` | tinyint | 软删除 |

建议索引：

```text
idx_task_schedule_next_run(enabled, next_run_at)
idx_task_schedule_worker(worker_id)
idx_task_schedule_type(schedule_type)
idx_task_schedule_app(app_name)
```

字段细节：

- `weekdays` 使用 `1-7`，周一为 1，周日为 7。
- `month_days` 支持 `1-31`。
- 如果某个月没有对应日期，例如 2 月 30 日，则跳过该月。
- `next_run_at` 是调度扫描核心字段，不建议每次 tick 全量解析规则。
- 修改规则后立即重新计算 `next_run_at`。
- 停用规则时可保留 `next_run_at`，但 tick 必须过滤 `enabled = 1`。

#### 3.2 task_schedule_run

定时触发记录表。

| 字段 | 类型建议 | 说明 |
|------|----------|------|
| `id` | bigint | 主键 |
| `schedule_id` | bigint | 关联 `task_schedule.id` |
| `planned_run_at` | datetime | 本次计划触发时间 |
| `actual_run_at` | datetime nullable | 实际触发时间 |
| `execution_id` | bigint nullable | 创建出的 `task_execution.id` |
| `status` | varchar(32) | `processing` / `created` / `skipped` / `failed` |
| `skip_reason` | varchar(500) nullable | 跳过原因 |
| `error_message` | text nullable | 失败原因 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |

建议唯一约束：

```text
uq_task_schedule_run_schedule_planned(schedule_id, planned_run_at)
```

作用：

- 防止重复触发同一次计划。
- 支持后台展示每次计划是否创建任务。
- 支持排查为什么跳过或失败。
- 支持后续补偿执行。

状态说明：

| 状态 | 说明 |
|------|------|
| `processing` | 已抢占本次计划，正在判断和创建任务 |
| `created` | 已创建 `task_execution` |
| `skipped` | 已按策略跳过 |
| `failed` | 调度过程失败 |

#### 3.3 task_scheduler_lock

调度锁表，用于 Web API 多实例时保证单活调度。

| 字段 | 类型建议 | 说明 |
|------|----------|------|
| `id` | bigint | 主键 |
| `lock_name` | varchar(128) | 锁名称，例如 `task_schedule_dispatcher` |
| `owner_id` | varchar(128) | 当前持有者实例 ID |
| `locked_until` | datetime | 锁有效期 |
| `heartbeat_at` | datetime nullable | 最近续期时间 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |

建议唯一约束：

```text
uq_task_scheduler_lock_name(lock_name)
```

抢锁逻辑：

```text
where lock_name = 'task_schedule_dispatcher'
  and (locked_until is null or locked_until < now or owner_id = current_owner)
```

抢到锁后：

- 设置 `owner_id = 当前 API 实例 ID`。
- 设置 `locked_until = now + 90 秒`。
- tick 执行过程中定期续期。

如果 Web API 首版确认单实例部署，也可以先不做锁表，但建议表设计一次到位。

### 四、规则计算

#### 4.1 单次执行 once

字段：

| 字段 | 示例 |
|------|------|
| `schedule_type` | `once` |
| `run_at` | `2026-07-10 02:00:00` |

规则：

- 创建时 `run_at` 必须大于当前时间。
- `next_run_at = run_at`。
- 执行成功或跳过后，`next_run_at = null`。
- 执行后可自动设置 `enabled = 0`。

#### 4.2 每周执行 weekly

字段：

| 字段 | 示例 |
|------|------|
| `schedule_type` | `weekly` |
| `weekdays` | `1,3,5` |
| `time_of_day` | `02:00:00` |

规则：

- `weekdays` 至少选一个。
- 周一为 1，周日为 7。
- 每次触发后计算下一个符合 weekday + time 的时间。
- 如果今天符合 weekday，但时间已经过了，则从下一次符合日期开始。

#### 4.3 每月执行 monthly

字段：

| 字段 | 示例 |
|------|------|
| `schedule_type` | `monthly` |
| `month_days` | `1,15,28` |
| `time_of_day` | `02:00:00` |

规则：

- `month_days` 至少选一个。
- 只支持 1-31。
- 如果某个月不存在配置日期，例如 2 月 30 日，则跳过该日期。
- 如果当月所有配置日期都已过，则计算下月。

#### 4.4 next_run_at 计算原则

`next_run_at` 必须由后端计算，不由前端决定。

计算输入：

- `schedule_type`
- `run_at`
- `weekdays`
- `month_days`
- `time_of_day`
- `timezone`
- 当前时间或本次计划时间

计算输出：

- 下一个可执行时间。
- 如果没有下次，例如单次任务执行后，返回 `null`。

修改规则后必须重新计算 `next_run_at`。

### 五、并发与防重复

#### 5.1 concurrency_policy

| 策略 | 含义 | 首版建议 |
|------|------|----------|
| `skip` | 上一次同计划任务仍未结束时，本次跳过 | 默认 |
| `queue` | 即使上一次未结束，也创建新任务排队 | 支持 |
| `replace` | 终止旧任务并创建新任务 | 首版不做 |

判断"上一次未结束"：

```text
同 schedule_id 最近创建的 execution.status in (pending, running)
```

更稳的实现方式：

1. `task_schedule_run` 保存 `execution_id`。
2. 查询该 `schedule_id` 下最近的 `created` run。
3. 关联 `task_execution.status`。
4. 如果状态为 `pending` 或 `running`，视为未结束。

如果跳过：

- 写入 `task_schedule_run.status = skipped`。
- 写入 `skip_reason = 上一次任务仍未结束`。
- 仍然计算下一次 `next_run_at`。

#### 5.2 防重复触发

防重复需要两层：

第一层：调度锁 `task_scheduler_lock`，让多 Web API 实例只有一个实例负责扫描到期规则。

第二层：触发唯一约束 `unique(schedule_id, planned_run_at)`，即使锁异常、重复 tick、手动补偿，也不会重复创建同一次计划任务。

推荐顺序：

1. 抢调度锁。
2. 查询到期 schedule。
3. 先插入 `task_schedule_run(status=processing)`。
4. 插入成功才继续创建执行任务。
5. 插入失败说明已被处理，跳过。

### 六、错过执行时间

`misfire_policy` 用于处理 Web API 停机或 scheduler 长时间未 tick 导致的错过时间。

| 策略 | 含义 |
|------|------|
| `skip` | 错过就跳过，只计算下一次 |
| `fire_once` | 恢复后补触发一次，然后计算下一次 |

判断错过：

```text
now - next_run_at > misfire_threshold_seconds
```

默认阈值建议 `misfire_threshold_seconds = 600`。

#### 6.1 misfire_policy = skip

处理：

1. 创建 `task_schedule_run(status=skipped)`。
2. `skip_reason = 错过计划时间，按策略跳过`。
3. 更新 `last_run_at = planned_run_at`。
4. 重新计算 `next_run_at`。

#### 6.2 misfire_policy = fire_once

处理：

1. 创建 `task_schedule_run(status=processing)`。
2. 立即创建一条 `task_execution.pending`。
3. `task_schedule_run.status = created`。
4. 更新 `last_run_at = planned_run_at`。
5. 重新计算 `next_run_at`。

注意：

- `fire_once` 只补一次，不回放所有历史错过时间点。
- 避免系统恢复后瞬间创建大量任务。

### 七、API 设计

建议新增模块：

```text
trials-web-api/app/routers/admin/task/task_schedule.py
trials-web-api/app/schemas/admin/task/task_schedule.py
trials-web-api/app/services/task/task_schedule_service.py
trials-web-api/app/database/models/task/task_schedule.py
trials-web-api/app/database/models/task/task_schedule_run.py
trials-web-api/app/database/models/task/task_scheduler_lock.py
trials-web-api/app/database/repositories/task/task_schedule.py
trials-web-api/app/database/repositories/task/task_schedule_run.py
trials-web-api/app/database/repositories/task/task_scheduler_lock.py
```

说明：

- 现有任务表在 `database/models/task/` 下，因此新表也建议放在 `task` 域，不再放 `system`。
- Service 建议放在 `app/services/task/`，与现有 `task_execution_service.py`、`task_runner_service.py` 对齐。
- Router 挂载在 `/admin/task-schedule`。

#### 7.1 定时任务列表

```http
GET /admin/task-schedule/list
```

Query：

| 参数 | 说明 |
|------|------|
| `keyword` | 名称、Worker、应用 |
| `scheduleType` | once / weekly / monthly |
| `enabled` | 是否启用 |
| `appName` | 应用 |
| `workerId` | Worker |
| `page` / `limit` | 分页 |
| `sort` / `order` | 排序 |

返回字段：

| 字段 | 说明 |
|------|------|
| `id` | 定时任务 ID |
| `scheduleName` | 定时任务名称 |
| `workerId` | Worker ID |
| `appName` | 应用名 |
| `workerName` | Worker 标识 |
| `workerDisplayName` | Worker 展示名 |
| `scheduleType` | 类型 |
| `scheduleRuleText` | 后端生成的规则文案 |
| `nextRunAt` | 下次执行时间 |
| `lastRunAt` | 上次执行时间 |
| `concurrencyPolicy` | 并发策略 |
| `misfirePolicy` | 错过策略 |
| `enabled` | 是否启用 |

#### 7.2 创建定时任务

```http
POST /admin/task-schedule/create
```

Body：

```json
{
  "scheduleName": "每周一三五采集备案机构",
  "scheduleDescription": "夜间自动采集",
  "workerId": 12,
  "scheduleType": "weekly",
  "weekdays": [1, 3, 5],
  "timeOfDay": "02:00:00",
  "timezone": "Asia/Shanghai",
  "concurrencyPolicy": "skip",
  "misfirePolicy": "skip",
  "enabled": true
}
```

后端处理：

1. 校验 Worker。
2. 校验规则字段。
3. 生成 Worker 快照。
4. 计算 `next_run_at`。
5. 写入 `task_schedule`。

#### 7.3 更新定时任务

```http
PUT /admin/task-schedule/update
```

要求：

- 更新规则后重新计算 `next_run_at`。
- 更新 Worker 后同步刷新 Worker 快照。
- 不影响已经创建的 `task_execution`。
- 不删除历史 `task_schedule_run`。

#### 7.4 启用/停用

```http
PUT /admin/task-schedule/set-enabled
```

Body：

```json
{
  "id": 1,
  "enabled": false
}
```

规则：

- 启用时重新计算 `next_run_at`。
- 停用时不删除 `next_run_at` 也可以，但 tick 必须过滤 `enabled = 1`。
- 停用不终止已经创建或执行中的任务。

#### 7.5 删除定时任务

```http
DELETE /admin/task-schedule/delete?id=1
```

规则：

- 软删除。
- 不删除历史触发记录。
- 不删除已经创建的执行任务。

#### 7.6 触发历史

```http
GET /admin/task-schedule/runs?scheduleId=1&page=1&limit=20
```

展示字段：

| 字段 | 说明 |
|------|------|
| `plannedRunAt` | 计划时间 |
| `actualRunAt` | 实际触发时间 |
| `status` | processing / created / skipped / failed |
| `executionId` | 执行任务 ID |
| `skipReason` | 跳过原因 |
| `errorMessage` | 失败原因 |
| `createdAt` | 创建时间 |

#### 7.7 手动立即触发

```http
POST /admin/task-schedule/run-now?id=1
```

用途：

- 不改变原来的 `next_run_at`。
- 立即根据该 schedule 创建一条 `task_execution.pending`。
- 写入 `task_schedule_run`。

`planned_run_at` 建议使用当前时间，必要时增加 `trigger_type` 字段区分 `scheduled / manual`。

如果不加 `trigger_type`，则 `run-now` 的 `planned_run_at` 使用当前秒级时间即可，避免与正常计划时间冲突。

#### 7.8 下次执行预览

```http
POST /admin/task-schedule/preview
```

Body 与 create 类似。

返回：

```json
{
  "nextRunTimes": [
    "2026-07-10 02:00:00",
    "2026-07-13 02:00:00",
    "2026-07-15 02:00:00",
    "2026-07-17 02:00:00",
    "2026-07-20 02:00:00"
  ]
}
```

建议由后端计算，避免前后端规则不一致。

### 八、前端页面设计

页面目录建议：

```text
trials-web-admin/src/views/task/schedule/
├─ index.vue
└─ components/
   ├─ task-schedule-search.vue
   ├─ task-schedule-edit-dialog.vue
   ├─ task-schedule-run-history-dialog.vue
   └─ task-schedule-next-run-preview.vue
```

#### 8.1 页面布局

定时任务页面是规则管理页，不是监控页，建议使用普通表格列表：

```text
顶部：筛选区
中间：定时任务列表
弹窗：新建/编辑规则
弹窗：触发历史
```

#### 8.2 列表字段

| 列 | 说明 |
|----|------|
| 定时任务名称 | 可点击查看编辑 |
| Worker | 应用 + Worker 展示名 |
| 类型 | 单次 / 每周 / 每月 |
| 执行规则 | 如"每周一、三、五 02:00" |
| 下次执行时间 | `next_run_at` |
| 上次执行时间 | `last_run_at` |
| 并发策略 | 跳过 / 排队 |
| 错过策略 | 跳过 / 补触发一次 |
| 状态 | 启用 / 停用 |
| 操作 | 编辑、启停、立即触发、触发历史、删除 |

#### 8.3 新建/编辑弹窗

表单字段：

| 字段 | 控件 |
|------|------|
| 任务名称 | input |
| Worker | tree select / cascader，按应用分组 |
| 执行类型 | radio：指定日期 / 每周 / 每月 |
| 指定日期时间 | datetime-picker，单次任务显示 |
| 周几 | checkbox group，每周任务显示 |
| 月日期 | checkbox group 或多选 select，每月任务显示 |
| 执行时间 | time-picker，周期任务显示 |
| 并发策略 | radio：上次未完成则跳过 / 排队创建 |
| 错过策略 | radio：跳过 / 补触发一次 |
| 启用状态 | switch |
| 说明 | textarea |

弹窗底部展示"下 5 次执行时间预览"，预览调用后端 `POST /admin/task-schedule/preview`。

#### 8.4 触发历史

触发历史展示：

| 列 | 说明 |
|----|------|
| 计划时间 | `planned_run_at` |
| 实际触发时间 | `actual_run_at` |
| 状态 | 已创建 / 已跳过 / 失败 |
| 跳过原因 | `skip_reason` |
| 失败原因 | `error_message` |
| 执行任务 | 点击跳转执行详情 |

#### 8.5 用户交互细节

创建或更新规则后：

- 刷新列表。
- 展示下次执行时间。
- 如果 `nextRunAt` 为空，提示"该规则暂无下一次执行时间"。

启用规则后：

- 重新计算下次执行时间。
- 如果规则已过期，例如单次时间早于当前时间，则提示用户修改时间。

立即触发后：

- 展示创建出的执行任务 ID。
- 提供"查看执行详情"入口。

### 九、后端实现细节

#### 9.1 Service 分层

建议新增：

```text
app/services/task/task_schedule_service.py
```

主要职责：

- 创建规则。
- 更新规则。
- 删除规则。
- 启用停用。
- 计算下次执行时间。
- 预览下次执行时间。
- 调度 tick。
- 立即触发。

调度 tick 内部可以拆私有函数：

```python
async def tick_due_schedules(db: AsyncSession, *, owner_id: str) -> int:
    ...

async def _dispatch_one_schedule(db: AsyncSession, schedule: TaskSchedule, now: datetime) -> None:
    ...

def _calculate_next_run_at(schedule: TaskSchedule, base_time: datetime) -> datetime | None:
    ...
```

#### 9.2 调用执行创建逻辑

定时任务创建执行任务时必须复用：

```python
task_execution_service.create_execution(db, payload)
```

不要在 `task_schedule_service` 中直接写：

- `TaskExecution(...)`
- `TaskSpiderExecution(...)`
- `TaskExecutionLog(...)`

这样可以避免两套创建逻辑不一致。

#### 9.3 事务边界

一个 schedule 的本次触发建议放在一个事务里。

关键写入：

1. 插入 `task_schedule_run(status=processing)`。
2. 根据策略创建或跳过。
3. 更新 `task_schedule_run`。
4. 更新 `task_schedule.next_run_at`。

注意：

- 现有 `task_execution_service.create_execution(...)` 内部会 `commit`。
- 如果调度 Service 希望整个过程一个事务，需要后续提供 `create_execution_no_commit(...)` 或重构现有创建逻辑。
- 首版可以接受 `create_execution(...)` 内部提交，但必须在文档和代码中明确事务边界。

更推荐的演进方式：

```text
task_execution_service.create_execution()
    ↓
内部调用 create_execution_no_commit()
    ↓
由外层决定 commit
```

这样定时触发可以做到完整事务。

#### 9.4 调度启动方式

Web API 启动时可以在 lifespan 中启动后台任务：

```text
startup:
    start scheduler loop

shutdown:
    cancel scheduler loop
```

后台 loop：

```text
while not stopped:
    tick_due_schedules()
    sleep(30)
```

注意：

- 需要捕获异常，不能让后台 loop 因单次错误退出。
- 需要记录 scheduler 级别日志。
- 如果使用多 worker 进程部署，例如 gunicorn 多进程，必须启用 `task_scheduler_lock`。

### 十、风险与约束

| 风险 | 处理建议 |
|------|----------|
| Web API 多实例重复 tick | 使用 `task_scheduler_lock` 单活调度 |
| 单次调度重复创建任务 | 使用 `task_schedule_run(schedule_id, planned_run_at)` 唯一约束 |
| 创建执行任务失败后卡住 | `task_schedule_run.status=failed`，并继续计算下一次 |
| Runner 忙碌导致任务堆积 | 使用 `concurrency_policy=skip` 作为默认 |
| 系统停机后大量补偿 | `misfire_policy` 默认 `skip`，`fire_once` 只补一次 |
| 前后端下次时间不一致 | 下次执行预览由后端计算 |
| Worker 被禁用 | 调度到点前再次校验 Worker 是否启用 |
| 已创建任务失去来源 | `task_schedule_run.execution_id` 关联执行任务 |
| 停用规则误终止任务 | 停用只影响未来，不终止已创建任务 |
| 删除规则丢历史 | 软删除规则，保留 `task_schedule_run` |

### 十一、实施阶段

#### 11.1 第一阶段：基础定时规则

完成：

1. 新增 `task_schedule`。
2. 新增规则 CRUD。
3. 支持 once / weekly / monthly。
4. 支持后端下次执行时间预览。
5. 前端完成规则管理页面。

#### 11.2 第二阶段：调度和触发历史

完成：

1. 新增 `task_schedule_run`。
2. 新增 `task_scheduler_lock`。
3. Web API 后台 scheduler tick。
4. 到点创建 `task_execution.pending`。
5. 支持触发历史页面。

#### 11.3 第三阶段：稳定性增强

完成：

1. 支持 `misfire_policy`。
2. 支持 `concurrency_policy`。
3. 增加 scheduler 日志。
4. 增加调度器健康检查。
5. 优化事务边界，抽出 `create_execution_no_commit(...)`。

#### 11.4 第四阶段：高级能力

可选：

1. cron 表达式。
2. 每月最后一天。
3. 失败自动重试。
4. 独立 scheduler 服务。
5. 调度日历视图。

---

## 总结

### 设计要点

1. **职责分离**：Web API 负责调度，Runner 负责执行，ScheduleRun 负责防重和历史。
2. **统一任务队列**：手动任务、定时任务、立即触发都进入同一 `task_execution` 队列。
3. **复用创建逻辑**：到点后必须调用 `task_execution_service.create_execution(...)`，不复制写入逻辑。
4. **双层防重**：调度锁防多实例重复 tick，唯一约束防同一次计划重复创建。
5. **错过策略**：默认 skip，fire_once 只补一次，避免恢复后瞬间创建大量任务。
6. **并发策略**：默认 skip，避免 Runner 忙碌时任务堆积。
7. **next_run_at 后端计算**：避免前后端规则不一致，修改规则后立即重算。

### 关键约定

| 约定 | 说明 |
| --- | --- |
| 调度位置 | Web API 统一调度，Runner 不解析定时规则 |
| 任务来源 | Runner 不区分手动/定时/立即触发 |
| 防重第一层 | `task_scheduler_lock` 保证多实例单活 |
| 防重第二层 | `unique(schedule_id, planned_run_at)` 防同一次计划重复 |
| 并发策略 | skip（默认）/ queue / replace（首版不做） |
| 错过策略 | skip（默认）/ fire_once（只补一次） |
| 错过阈值 | 默认 600 秒 |
| 调度间隔 | 30 秒或 60 秒 |
| 创建任务 | 复用 `task_execution_service.create_execution(...)` |
| 事务边界 | 首版接受内部 commit，后续演进为 no_commit 由外层控制 |

### 推荐架构

```text
Web API 负责调度
Runner 负责执行
ScheduleRun 负责防重和历史
SchedulerLock 负责多实例单活
TaskExecution 负责统一任务队列
```

首版最稳的落地方式：

1. 先做 `task_schedule` 规则管理。
2. 再做 Web API scheduler tick。
3. 到点后复用 `task_execution_service.create_execution(...)` 创建普通执行任务。
4. Runner 不改执行逻辑，只继续领取 pending。

这样可以用最小改动接入定时任务，同时保持现有任务执行、日志、状态监控和终止机制的一致性。
