# Trials Runner 后端开发方案（trials-web-api）

## 角色边界

后端工程师负责 `trials-web-api` 内的任务接口、数据库模型、Service 编排和查询能力。后端不直接执行长时间采集进程，只负责把 UI 指令落库、暴露任务状态、日志和终止指令。

执行 `trials-spider` 的职责属于 `trials-spider-runner`，不是 API 请求生命周期的一部分。

## 目标

- UI 可以创建 spider 采集任务。
- API 可以返回任务列表、详情、进度、日志。
- API 可以发起终止请求。
- 任务状态以数据库为事实来源。
- 支持第一版“轮询展示执行情况”，后续可扩展 SSE。

## 建议数据模型

复用现有 `sys_task` 作为通用任务主表，新增 spider 专属表和日志表。

### sys_task（已有，建议复用）

现有字段已覆盖：

- `id`
- `task_name`
- `task_description`
- `task_type`
- `status`
- `progress`
- `total_progress`
- `error_message`
- `start_time`
- `end_time`
- `created_at`
- `updated_at`

状态约定：

| status | 含义 |
| --- | --- |
| 0 | pending，待执行 |
| 1 | running，执行中 |
| 2 | completed，完成 |
| 3 | failed，失败 |
| 4 | terminated，已终止 |

### sys_spider_task（新增）

用于保存 spider 执行上下文。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | int | 主键 |
| `task_id` | int | 关联 `sys_task.id`，不建数据库外键 |
| `app_name` | varchar(64) | spider 应用，如 `region`、`cde`、`cfdi` |
| `worker_name` | varchar(64) nullable | Worker 业务名，如 `country_code`；为空表示跑应用全流程 |
| `worker_dir` | varchar(128) nullable | Worker 目录，如 `1_country_code` |
| `run_mode` | varchar(32) | `app` / `worker` |
| `command` | varchar(500) | runner 最终执行命令，仅后端/runner 生成 |
| `cwd` | varchar(500) | 子进程工作目录 |
| `config_path` | varchar(500) nullable | config.ini 路径 |
| `pid` | int nullable | 子进程 PID |
| `exit_code` | int nullable | 子进程退出码 |
| `runner_id` | varchar(128) nullable | 领取任务的 runner 标识 |
| `log_file` | varchar(500) nullable | spider 日志文件路径 |
| `heartbeat_at` | datetime nullable | runner 心跳时间 |
| `terminate_requested_at` | datetime nullable | 用户请求终止时间 |

### sys_task_log（新增）

用于 UI 展示最近日志。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | int | 主键 |
| `task_id` | int | 关联 `sys_task.id` |
| `stream` | varchar(32) | `stdout` / `stderr` / `log` / `system` |
| `level` | varchar(32) | `info` / `warning` / `error` |
| `content` | text | 单行日志内容 |
| `line_no` | int | 当前任务内日志行号 |
| `created_at` | datetime | 创建时间 |

## API 设计

建议新增模块：

```text
trials-web-api/app/routers/admin/spider_task.py
trials-web-api/app/schemas/admin/spider_task.py
trials-web-api/app/services/system/spider_task_service.py
trials-web-api/app/database/models/system/sys_spider_task.py
trials-web-api/app/database/models/system/sys_task_log.py
trials-web-api/app/database/repositories/system/sys_spider_task.py
trials-web-api/app/database/repositories/system/sys_task_log.py
```

### 创建任务

```http
POST /api/admin/spider-task/create
```

Body：

```json
{
  "appName": "region",
  "runMode": "worker",
  "workerName": "country_code",
  "workerDir": "1_country_code",
  "configPath": "trials-spider/apps/region/config.ini"
}
```

返回：

```json
{
  "id": 1,
  "status": 0,
  "appName": "region",
  "workerName": "country_code"
}
```

后端校验：

- `appName` 必须在白名单内。
- `runMode=worker` 时必须有 `workerName` 或 `workerDir`。
- 不接受前端直接传 shell 命令。
- 同一 `appName + workerName` 可按需求限制同时只能有一个 running/pending 任务。

### 任务列表

```http
GET /api/admin/spider-task/list
```

Query：

- `page`
- `limit`
- `order`
- `sort`
- `appName`
- `workerName`
- `status`
- `keyword`

返回分页 `PageResult[SpiderTaskRead]`。

### 任务详情/进度

```http
GET /api/admin/spider-task/progress?id=1
```

返回：

```json
{
  "id": 1,
  "status": 1,
  "progress": 35,
  "totalProgress": 0,
  "appName": "region",
  "workerName": "country_code",
  "runMode": "worker",
  "pid": 12345,
  "runnerId": "runner-01",
  "heartbeatAt": "2026-06-30 10:01:12",
  "startTime": "2026-06-30 10:00:00",
  "endTime": null,
  "exitCode": null,
  "errorMessage": null
}
```

### 增量日志

```http
GET /api/admin/spider-task/logs?id=1&afterId=100&limit=200
```

返回：

```json
{
  "list": [
    {
      "id": 101,
      "stream": "stdout",
      "level": "info",
      "content": "步骤1: 加载配置",
      "lineNo": 42,
      "createdAt": "2026-06-30 10:01:01"
    }
  ],
  "lastId": 101
}
```

### 终止任务

```http
POST /api/admin/spider-task/terminate?id=1
```

后端行为：

- 如果任务 `pending`：直接标记 `terminated`。
- 如果任务 `running`：写入 `terminate_requested_at`，由 runner 终止子进程。
- 如果任务已完成/失败/终止：返回业务错误。

## Service 关键流程

### create_spider_task

1. 校验 app/worker 白名单。
2. 创建 `sys_task`，状态为 `pending`。
3. 创建 `sys_spider_task`，记录 app/worker/config 等执行上下文。
4. 返回创建结果。

### get_spider_task_progress

1. 查询 `sys_task`。
2. 查询 `sys_spider_task`。
3. 组合响应 DTO。
4. 可选：若 `running` 但 `heartbeat_at` 超过阈值，返回 `runnerOffline=true`。

### list_spider_task_logs

1. 校验任务存在。
2. 按 `task_id` 和 `id > afterId` 查询日志。
3. 限制 `limit` 上限，如 500。

### terminate_spider_task

1. 查询任务并校验状态。
2. `pending` 直接终止。
3. `running` 仅写终止请求，不在 API 内 kill 进程。
4. 写一条 `system` 日志，说明用户请求终止。

## 与 trials-spider-runner 的契约

runner 通过数据库交互，不调用 Web API：

- 领取任务：pending -> running。
- 写入 `pid`、`runner_id`、`heartbeat_at`。
- 写入 `sys_task_log`。
- 完成后写 `status`、`progress=100`、`exit_code`、`end_time`。
- 发现 `terminate_requested_at` 后终止子进程并标记 `terminated`。

## 第一阶段验收

- [ ] UI 能创建 spider 任务。
- [ ] 任务进入 `pending`。
- [ ] runner 执行后任务变为 `running`。
- [ ] 子进程结束后任务变为 `completed` 或 `failed`。
- [ ] UI 能轮询看到状态变化。
- [ ] UI 能看到最近日志。
- [ ] running 任务可以请求终止。

## 后续增强

- SSE：`GET /api/admin/spider-task/events?id=1`，推送 progress/log。
- 任务重试：基于历史任务重新创建 pending 任务。
- 调度计划：支持定时创建 spider task。
- 权限：限制哪些用户可以启动高风险 worker。
