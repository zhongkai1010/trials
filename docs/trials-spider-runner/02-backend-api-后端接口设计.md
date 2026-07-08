# trials-web-api 后端接口设计方案

## 总述

### 角色边界

后端开发工程师负责 `trials-web-api` 中的任务数据模型、API 契约、Service 编排和数据库访问。后端不直接启动 `trials-spider` 进程，只负责把前端的任务指令转化为数据库中的待执行任务，并向 UI 提供任务目录、执行记录、执行进度、执行日志和终止指令接口。

真正执行采集程序的是 `trials-spider-runner`。后端与 Runner 通过数据库协作，不通过 HTTP 同步等待采集完成。

### 核心变化

本次重构在现有 `sys_task`、`sys_task_spider`、`sys_task_log` 基础上调整为 `task_` 前缀，并新增"基础采集任务表"。

新模型关系：

```text
task_spider_worker       trials-spider worker 基础目录，一条 worker 一条数据
        |
        | 创建执行任务时选择 worker_id
        v
task_execution           通用任务执行主表，替代 sys_task
        |
        | 1:1
        v
task_spider_execution    spider 执行上下文表，替代 sys_task_spider
        |
        | 1:N
        v
task_execution_log       执行日志表，替代 sys_task_log
```

### 关键约定

- `task_spider_worker` 是可选 worker 目录，不是执行历史。
- UI 创建任务时只能从 `task_spider_worker` 中选择一个启用的 worker。
- 每次创建任务都会新增一条 `task_execution` 和一条 `task_spider_execution`。
- 每次执行过程中都持续追加多条 `task_execution_log`，不能只在任务结束时写一条结果。
- 前端不传 shell 命令；命令由后端或 Runner 基于 worker 目录和白名单规则生成。

---

## 分述

### 一、表设计

#### 1.1 task_spider_worker

基础采集任务表，存放 `trials-spider` 目录中可执行的 worker。一个 worker 一条数据，供创建任务时选择。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | bigint | 主键 |
| `app_name` | varchar(64) | spider 应用名，如 `region`、`cde`、`cfdi` |
| `worker_name` | varchar(128) | worker 机器标识，建议等于 config.ini 中对应的 section 名，如 `clean_cde_trial` |
| `worker_dir` | varchar(128) | worker 目录名，如 `1_country_code` |
| `worker_module` | varchar(255) | Python 模块路径，如 `workers.1_country_code` |
| `display_name` | varchar(128) | UI 展示名，默认来自 `[worker_name]` 节点中的 `name` |
| `description` | varchar(500) nullable | worker 说明 |
| `default_config_path` | varchar(500) nullable | 默认配置文件路径 |
| `cwd` | varchar(500) | 默认执行工作目录 |
| `run_mode` | varchar(32) | 默认 `worker`，预留 `app` |
| `enabled` | tinyint/bool | 是否允许创建任务 |
| `risk_level` | varchar(32) | `normal` / `high` 等，便于后续权限控制 |
| `sort_order` | int | 排序 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |
| `is_deleted` | tinyint/bool | 软删除 |

建议唯一约束：

```text
uniq_task_spider_worker_app_dir(app_name, worker_dir, is_deleted)
```

`worker_name` 命名约定：

- `worker_name` 存放程序稳定识别用的 worker 标识，不存中文展示名。
- 第一阶段建议让 `worker_name` 与 worker 对应的 `config.ini` section 名保持一致，例如 `trials-spider/apps/institution/workers/14_clean_cde_trial` 对应 `[clean_cde_trial]`，则 `worker_name=clean_cde_trial`。
- `display_name` 存放给人看的名称，默认读取 `[clean_cde_trial]` 节点中的 `name = CDE临床试验机构数据清洗`。
- `[institution]` 这类 section 在现有配置中更像应用级公共配置，里面放 `cde_trial_db_path`、`cfdi_db_path` 等共享参数，不应默认作为 worker 记录写入 `task_spider_worker`。
- 如果某个 worker 将来确实需要使用与目录名不同的 config section，应由扫描规则或注册表显式映射，仍然把最终 section key 写入 `worker_name`。

字段维护边界：

| 分类 | 字段 | 维护方式 |
| --- | --- | --- |
| 展示信息 | `display_name`、`description`、`risk_level`、`sort_order` | 允许通过后台接口修改 |
| 控制信息 | `enabled` | 允许通过后台接口启用/禁用 |
| 执行参数 | `app_name`、`worker_name`、`worker_dir`、`worker_module`、`default_config_path`、`cwd`、`run_mode` | 不允许通过普通后台编辑接口修改，只能由扫描同步或受控初始化逻辑维护 |
| 系统字段 | `id`、`created_at`、`updated_at`、`is_deleted` | 由系统维护 |

这样可以让管理员优化 UI 展示和任务管理信息，同时避免误改程序执行路径、模块名、工作目录等关键参数导致 Runner 执行错误或产生安全风险。

#### 1.2 task_execution

通用任务执行主表，替代 `sys_task`。保留现有写入逻辑：创建任务时写 pending，Runner 领取后更新 running，结束后更新 completed/failed/terminated。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | bigint | 主键 |
| `task_name` | varchar(128) | 本次执行任务名称 |
| `task_description` | varchar(500) nullable | 本次执行说明 |
| `task_type` | varchar(64) | 建议固定为 `spider_worker` |
| `source_worker_id` | bigint | 来源 worker，关联 `task_spider_worker.id` |
| `status` | int | 0 待执行，1 执行中，2 完成，3 失败，4 已终止 |
| `progress` | int | 进度，第一阶段可用 0/1/100 |
| `total_progress` | int | 预留总进度 |
| `error_message` | text nullable | 错误信息 |
| `start_time` | datetime nullable | 开始时间 |
| `end_time` | datetime nullable | 结束时间 |
| `created_by` | bigint nullable | 创建人 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |
| `is_deleted` | tinyint/bool | 软删除 |

状态约定：

| status | 含义 | 写入方 |
| --- | --- | --- |
| 0 | pending，待执行 | API |
| 1 | running，执行中 | Runner |
| 2 | completed，完成 | Runner |
| 3 | failed，失败 | Runner |
| 4 | terminated，已终止 | API 或 Runner |

#### 1.3 task_spider_execution

spider 专属执行上下文表，替代 `sys_task_spider`。该表记录本次执行使用哪个 worker、Runner 进程信息、终止请求和心跳。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | bigint | 主键 |
| `execution_id` | bigint | 关联 `task_execution.id` |
| `worker_id` | bigint | 关联 `task_spider_worker.id` |
| `app_name` | varchar(64) | 执行时快照 |
| `worker_name` | varchar(128) | 执行时快照 |
| `worker_dir` | varchar(128) | 执行时快照 |
| `worker_module` | varchar(255) | 执行时快照 |
| `run_mode` | varchar(32) | `worker` / `app` |
| `command` | varchar(1000) | Runner 生成的命令快照，仅展示和审计 |
| `cwd` | varchar(500) | 子进程工作目录 |
| `config_path` | varchar(500) nullable | 配置路径 |
| `config_override` | json/text nullable | 本次执行覆盖参数，第一阶段可不做 |
| `pid` | int nullable | 子进程 PID |
| `exit_code` | int nullable | 子进程退出码 |
| `runner_id` | varchar(128) nullable | 领取任务的 Runner |
| `log_file` | varchar(500) nullable | 原始日志文件路径 |
| `heartbeat_at` | datetime nullable | Runner 心跳时间 |
| `terminate_requested_at` | datetime nullable | 用户请求终止时间 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |

建议唯一约束：

```text
uniq_task_spider_execution_execution_id(execution_id)
```

#### 1.4 task_execution_log

执行日志表，替代 `sys_task_log`。日志是执行过程的增量记录，每次执行都会写入多条，不只写最终结果。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | bigint | 主键 |
| `execution_id` | bigint | 关联 `task_execution.id` |
| `stream` | varchar(32) | `stdout` / `stderr` / `log` / `system` |
| `level` | varchar(32) | `info` / `warning` / `error` |
| `content` | text | 单行日志内容 |
| `line_no` | int | 本次任务内的日志行号 |
| `created_at` | datetime | 创建时间 |

建议索引：

```text
idx_task_execution_log_execution_id_id(execution_id, id)
idx_task_execution_log_created_at(created_at)
```

### 二、API 模块建议

建议按"worker 目录"和"任务执行"拆分：

```text
trials-web-api/app/routers/admin/task_spider_worker.py
trials-web-api/app/routers/admin/task_spider_config.py
trials-web-api/app/routers/admin/task_execution.py
trials-web-api/app/schemas/admin/task_spider_worker.py
trials-web-api/app/schemas/admin/task_spider_config.py
trials-web-api/app/schemas/admin/task_execution.py
trials-web-api/app/services/system/task_spider_worker_service.py
trials-web-api/app/services/system/task_spider_config_service.py
trials-web-api/app/services/system/task_execution_service.py
trials-web-api/app/database/models/system/task_spider_worker.py
trials-web-api/app/database/models/system/task_execution.py
trials-web-api/app/database/models/system/task_spider_execution.py
trials-web-api/app/database/models/system/task_execution_log.py
trials-web-api/app/database/repositories/system/task_spider_worker.py
trials-web-api/app/database/repositories/system/task_execution.py
trials-web-api/app/database/repositories/system/task_spider_execution.py
trials-web-api/app/database/repositories/system/task_execution_log.py
```

### 三、接口清单

#### 3.1 采集任务目录

| 方法 | 接口 | 用途 | 阶段 |
| --- | --- | --- | --- |
| GET | `/api/admin/task-spider-worker/list` | 分页查询可执行 worker 目录 | 第一阶段 |
| POST | `/api/admin/task-spider-worker/sync` | 同步 `trials-spider` worker 到 `task_spider_worker` | 第一阶段 |
| PUT | `/api/admin/task-spider-worker/update` | 修改 worker 展示信息、启用状态、风险等级和排序 | 第一阶段 |

#### 3.2 采集配置

| 方法 | 接口 | 用途 | 阶段 |
| --- | --- | --- | --- |
| GET | `/api/admin/task-spider-config/detail` | 查询 worker 对应的 `config.ini` 配置项 | 第一阶段 |
| POST | `/api/admin/task-spider-config/preview` | 预览配置修改并返回差异 | 第一阶段 |
| PUT | `/api/admin/task-spider-config/update` | 保存白名单内的 `config.ini` 配置修改 | 第一阶段 |
| GET | `/api/admin/task-spider-config/change-log` | 查询配置修改审计记录 | 第一阶段 |

#### 3.3 执行任务

| 方法 | 接口 | 用途 | 阶段 |
| --- | --- | --- | --- |
| POST | `/api/admin/task-execution/create` | 基于 worker 创建一次待执行任务 | 第一阶段 |
| GET | `/api/admin/task-execution/list` | 分页查询执行记录 | 第一阶段 |
| GET | `/api/admin/task-execution/detail` | 查询执行详情 | 第一阶段 |
| GET | `/api/admin/task-execution/progress` | 查询执行状态、进度、心跳和错误信息 | 第一阶段 |
| POST | `/api/admin/task-execution/terminate` | 请求终止 pending/running 任务 | 第一阶段 |

#### 3.4 执行日志

| 方法 | 接口 | 用途 | 阶段 |
| --- | --- | --- | --- |
| GET | `/api/admin/task-execution/logs` | 按 `afterId` 增量查询执行日志 | 第一阶段 |
| GET | `/api/admin/task-execution/events` | SSE 推送进度和日志 | 第二阶段 |

### 四、API 设计

#### 4.1 config.ini 修改原则

后台可以提供 API 修改 `trials-spider/apps/{app_name}/config.ini`，但它属于执行配置能力，和 `task_spider_worker` 展示信息编辑分开设计。

原则：

- 前端不能传任意文件路径，只能通过 `workerId` 或受控的 `appName + section` 定位配置。
- 普通 worker 展示信息仍通过 `PUT /api/admin/task-spider-worker/update` 修改。
- `config.ini` 修改接口只允许修改白名单 section/key，不允许修改任意 section/key。
- `worker_name` 对应 config section key，`display_name` 默认来自该 section 的 `name`。
- 修改前应返回预览或至少做类型校验，修改后写审计日志。
- 文件写入要保留注释和原有结构，避免使用会重排或丢注释的简单 `configparser.write()` 直接覆盖原文件。
- 修改 `config.ini` 不影响已经创建的 `task_execution` 快照，只影响之后创建和执行的任务。

#### 4.2 查询 worker 目录

```http
GET /api/admin/task-spider-worker/list
```

Query：

| 参数 | 说明 |
| --- | --- |
| `page` | 页码 |
| `limit` | 每页条数 |
| `appName` | spider 应用 |
| `enabled` | 是否启用 |
| `keyword` | 按展示名、worker 名、目录模糊搜索 |

返回字段建议：

```json
{
  "id": 1,
  "appName": "region",
  "workerName": "country_code",
  "workerDir": "1_country_code",
  "workerModule": "workers.1_country_code",
  "displayName": "国家代码采集",
  "description": "采集国家代码基础数据",
  "defaultConfigPath": "trials-spider/apps/region/config.ini",
  "enabled": true,
  "riskLevel": "normal"
}
```

#### 4.3 同步 worker 目录

```http
POST /api/admin/task-spider-worker/sync
```

用途：

- 从 Runner 或后端配置中同步 `trials-spider/apps/*/workers/*`。
- 新发现的 worker 插入 `task_spider_worker`。
- 已存在的 worker 只更新模块路径、默认配置、工作目录等程序扫描字段。
- 已由管理员维护过的展示信息不应被同步覆盖；如 `display_name`、`description` 为空，可在首次同步时填充默认值。
- 不建议物理删除消失的 worker，可标记 `enabled=false` 或 `is_deleted=true`。

如果后端无法直接访问 `trials-spider` 文件系统，也可以由 `trials-spider-runner` 提供同步命令写库，后端只保留查询和维护接口。

同步时 `worker_name` 的取值规则：

1. 优先使用 worker 注册表中的 key，例如 `workers/__init__.py` 中 `_WORKER_DIRS` 的 key。
2. 如果没有注册表，则使用去掉数字前缀后的 `worker_dir`，例如 `14_clean_cde_trial` -> `clean_cde_trial`。
3. 使用 `worker_name` 到 `config.ini` 中查找同名 section。
4. 如果 section 存在且有 `name`，首次插入时将 `display_name` 设置为该 `name`。
5. 如果 section 不存在，`display_name` 可以退化为 `worker_name`，并在同步结果中提示配置缺失。

#### 4.4 更新 worker 展示信息

```http
PUT /api/admin/task-spider-worker/update
```

用途：修改 `task_spider_worker` 中面向 UI 展示和任务管理的字段。该接口不能修改程序执行相关参数。

Body：

```json
{
  "id": 1,
  "displayName": "国家代码采集",
  "description": "采集国家代码基础数据",
  "enabled": true,
  "riskLevel": "normal",
  "sortOrder": 10
}
```

允许修改字段：

| 字段 | 说明 |
| --- | --- |
| `displayName` | UI 展示名 |
| `description` | worker 说明 |
| `enabled` | 是否允许创建执行任务 |
| `riskLevel` | 风险等级，用于后续权限和提醒 |
| `sortOrder` | 排序 |

禁止修改字段：

| 字段 | 禁止原因 |
| --- | --- |
| `appName` / `app_name` | 影响应用目录定位 |
| `workerName` / `worker_name` | 影响 worker 识别和历史关联 |
| `workerDir` / `worker_dir` | 影响 filesystem 路径 |
| `workerModule` / `worker_module` | 影响 Python 模块执行 |
| `defaultConfigPath` / `default_config_path` | 影响配置文件加载 |
| `cwd` | 影响子进程工作目录 |
| `runMode` / `run_mode` | 影响命令生成规则 |

Service 校验：

1. 根据 `id` 查询 `task_spider_worker`，不存在或已删除则返回业务错误。
2. 只从请求 DTO 中读取允许修改的字段，禁止使用整对象 merge。
3. 如果请求体中出现执行参数字段，建议直接返回参数错误，而不是静默忽略。
4. `displayName` 建议必填或至少不能为空字符串。
5. `riskLevel` 只能取预设值，如 `normal`、`high`。
6. `enabled=false` 只影响后续创建任务，不影响已经创建的 `task_execution`。
7. 修改成功后返回最新 worker 数据，便于前端刷新当前行。

返回：

```json
{
  "id": 1,
  "appName": "region",
  "workerName": "country_code",
  "workerDir": "1_country_code",
  "workerModule": "workers.1_country_code",
  "displayName": "国家代码采集",
  "description": "采集国家代码基础数据",
  "enabled": true,
  "riskLevel": "normal",
  "sortOrder": 10
}
```

后续如果确实需要修改执行参数，应单独设计"系统级 worker 配置管理"能力，要求更高权限、审计日志和执行安全校验，不与普通展示信息编辑接口混用。

#### 4.5 查询 worker 配置

```http
GET /api/admin/task-spider-config/detail?workerId=1
```

用途：读取某个 worker 对应的 `config.ini` section，以及必要的公共 section。第一阶段建议默认返回 worker section，公共 section 只读展示。

返回：

```json
{
  "workerId": 1,
  "appName": "institution",
  "workerName": "clean_cde_trial",
  "configPath": "trials-spider/apps/institution/config.ini",
  "section": "clean_cde_trial",
  "items": [
    {
      "key": "name",
      "value": "CDE临床试验机构数据清洗",
      "valueType": "string",
      "editable": true,
      "description": "任务名称"
    },
    {
      "key": "enabled",
      "value": "True",
      "valueType": "boolean",
      "editable": true,
      "description": "是否启用本 Worker"
    },
    {
      "key": "thread_count",
      "value": "4",
      "valueType": "integer",
      "editable": true,
      "description": "并发线程数"
    }
  ],
  "readonlySections": [
    {
      "section": "institution",
      "reason": "应用级公共配置，第一阶段只读展示"
    }
  ],
  "updatedAt": "2026-06-30 10:01:01"
}
```

#### 4.6 预览配置修改

```http
POST /api/admin/task-spider-config/preview
```

Body：

```json
{
  "workerId": 1,
  "section": "clean_cde_trial",
  "items": [
    {
      "key": "thread_count",
      "value": "6"
    }
  ]
}
```

用途：

- 校验 section 是否属于该 worker。
- 校验 key 是否在允许修改的白名单中。
- 校验值类型，例如 boolean、integer、float、path、url。
- 返回修改前后 diff，供前端二次确认。

#### 4.7 保存配置修改

```http
PUT /api/admin/task-spider-config/update
```

Body：

```json
{
  "workerId": 1,
  "section": "clean_cde_trial",
  "items": [
    {
      "key": "enabled",
      "value": "True"
    },
    {
      "key": "thread_count",
      "value": "6"
    }
  ],
  "remark": "提高机构清洗并发数"
}
```

Service 校验：

1. 根据 `workerId` 查询 `task_spider_worker`，确认存在且未删除。
2. 使用 `worker.worker_name` 作为默认 section；如果请求传入 section，必须等于 `worker.worker_name`，除非后续显式开放公共 section 编辑。
3. 根据配置白名单校验允许修改的 key。
4. 校验值类型和范围，例如 `thread_count` 必须为正整数，`enabled` 必须是布尔值。
5. 禁止修改 `database_path`、`log_dir`、`cwd`、`worker_module` 等能改变执行边界或文件位置的敏感配置，除非系统管理员接口单独开放。
6. 写入前备份原 `config.ini`。
7. 使用保留注释和顺序的方式修改原文件。
8. 写入审计日志，记录 operator、appName、section、before、after、remark。
9. 如果修改了 `name`，可以选择同步更新 `task_spider_worker.display_name`；但只在用户确认"同步展示名"时执行，避免覆盖后台单独维护的展示名。

返回：

```json
{
  "success": true,
  "workerId": 1,
  "section": "clean_cde_trial",
  "changedKeys": ["enabled", "thread_count"],
  "backupPath": "trials-spider/apps/institution/config.ini.20260630100101.bak"
}
```

#### 4.8 查询配置修改记录

```http
GET /api/admin/task-spider-config/change-log?workerId=1&page=1&limit=20
```

建议新增审计表 `task_spider_config_change`：

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | bigint | 主键 |
| `worker_id` | bigint | 关联 `task_spider_worker.id` |
| `app_name` | varchar(64) | 应用名 |
| `config_path` | varchar(500) | 配置文件路径 |
| `section` | varchar(128) | 修改的 section |
| `before_json` | json/text | 修改前值 |
| `after_json` | json/text | 修改后值 |
| `remark` | varchar(500) nullable | 修改说明 |
| `created_by` | bigint nullable | 修改人 |
| `created_at` | datetime | 修改时间 |

#### 4.9 创建执行任务

```http
POST /api/admin/task-execution/create
```

Body：

```json
{
  "workerId": 1,
  "taskName": "国家代码采集",
  "taskDescription": "手动触发",
  "configOverride": null
}
```

Service 流程：

1. 查询 `task_spider_worker`，确认存在且 `enabled=true`。
2. 校验 worker 的 `app_name`、`worker_dir`、`cwd` 在允许范围内。
3. 创建 `task_execution`，状态为 `pending`。
4. 创建 `task_spider_execution`，写入 worker 快照、配置路径、工作目录。
5. 写入一条 `task_execution_log`，`stream=system`，说明任务由谁创建。
6. 返回 execution id。

返回：

```json
{
  "id": 1001,
  "status": 0,
  "workerId": 1,
  "appName": "region",
  "workerName": "country_code"
}
```

#### 4.10 查询执行记录

```http
GET /api/admin/task-execution/list
```

Query：

| 参数 | 说明 |
| --- | --- |
| `page` | 页码 |
| `limit` | 每页条数 |
| `status` | 执行状态 |
| `appName` | spider 应用 |
| `workerId` | worker ID |
| `keyword` | 任务名、worker 名模糊搜索 |
| `startTimeBegin` | 开始时间起 |
| `startTimeEnd` | 开始时间止 |

返回建议合并 `task_execution` 和 `task_spider_execution` 的展示字段。

#### 4.11 查询执行详情

```http
GET /api/admin/task-execution/detail?id=1001
```

返回：

```json
{
  "id": 1001,
  "taskName": "国家代码采集",
  "status": 1,
  "progress": 1,
  "appName": "region",
  "workerName": "country_code",
  "workerDir": "1_country_code",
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

#### 4.12 查询进度

```http
GET /api/admin/task-execution/progress?id=1001
```

第一阶段可直接返回详情中的状态、进度、Runner、心跳、错误信息。后续可增加 `runnerOffline`：

```json
{
  "id": 1001,
  "status": 1,
  "progress": 1,
  "runnerOffline": false,
  "heartbeatAt": "2026-06-30 10:01:12",
  "errorMessage": null
}
```

#### 4.13 查询增量日志

```http
GET /api/admin/task-execution/logs?id=1001&afterId=200&limit=200
```

返回：

```json
{
  "list": [
    {
      "id": 201,
      "stream": "stdout",
      "level": "info",
      "content": "步骤1: 加载配置",
      "lineNo": 42,
      "createdAt": "2026-06-30 10:01:01"
    }
  ],
  "lastId": 201
}
```

约束：

- `limit` 设置最大值，如 500。
- 按 `execution_id` 和 `id > afterId` 查询，确保前端轮询不重复。
- 日志接口只读数据库，不读取服务器日志文件。

#### 4.14 终止执行任务

```http
POST /api/admin/task-execution/terminate?id=1001
```

行为：

- `pending`：API 可直接将 `task_execution.status` 更新为 `terminated`，并写一条 system 日志。
- `running`：API 写入 `task_spider_execution.terminate_requested_at`，由 Runner 停止子进程后标记 `terminated`。
- `completed` / `failed` / `terminated`：返回业务错误，不重复终止。

### 五、数据迁移建议

如果现有环境已有 `sys_*` 表，可以采用分阶段迁移：

1. 新建 `task_spider_worker`、`task_execution`、`task_spider_execution`、`task_execution_log`。
2. 保留旧 `sys_*` 表只读一段时间，避免立即破坏历史查询。
3. 新功能只写 `task_*` 表。
4. 如需迁移历史数据，将 `sys_task` 映射到 `task_execution`，`sys_task_spider` 映射到 `task_spider_execution`，`sys_task_log` 映射到 `task_execution_log`。
5. 前后端确认不再使用旧接口后，再移除旧模型和旧路由。

如果当前尚未上线，可直接按 `task_*` 表实现，不保留 `sys_*` 兼容层。

### 六、第一阶段验收

- [ ] `task_spider_worker` 可以维护 worker 基础目录。
- [ ] UI 创建任务时只能选择启用 worker。
- [ ] 创建任务会写入 `task_execution` 和 `task_spider_execution`。
- [ ] 每次执行过程都会追加 `task_execution_log`。
- [ ] 任务列表能展示 pending/running/completed/failed/terminated。
- [ ] 详情页能查询进度、Runner、PID、心跳和退出码。
- [ ] 前端可以请求终止 pending/running 任务。
- [ ] 后端不执行 shell 命令，不接收前端传入的命令字符串。

---

## 总结

### 设计要点

1. **表结构迁移**：从 `sys_*` 表迁移到 `task_*` 表，新增 `task_spider_worker` 基础目录表。
2. **字段维护边界**：展示信息可后台编辑，执行参数只能由扫描同步维护，避免误改导致安全问题。
3. **命令不前端传入**：前端只传 `workerId`，命令由 Runner 基于 worker 目录和白名单规则生成。
4. **日志逐行追加**：`task_execution_log` 按执行过程逐行写入，不只写最终结果。
5. **配置编辑受控**：只允许修改白名单 section/key，写入前备份、写入后审计。
6. **增量日志查询**：按 `afterId` 增量查询，确保前端轮询不重复。
7. **分阶段迁移**：保留旧表只读一段时间，确认前后端切换完成后再移除。

### 关键约定

| 约定 | 说明 |
| --- | --- |
| 任务类型 | `task_type` 固定为 `spider_worker` |
| 状态码 | 0=pending, 1=running, 2=completed, 3=failed, 4=terminated |
| worker_name | 等于 config.ini section key，不存中文 |
| display_name | 默认来自 config.ini `[section].name` |
| 日志流类型 | stdout / stderr / log / system |
| 配置编辑 | 只允许改 Worker 专属 section，未登记 key 拒绝 |
| 终止逻辑 | pending 由 API 直接标记，running 由 Runner 检测终止请求 |
