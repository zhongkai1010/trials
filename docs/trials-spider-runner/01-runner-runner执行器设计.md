# trials-spider-runner 执行器设计方案

## 总述

### 角色边界

全栈开发工程师负责 `trials-spider-runner` 和 `trials-spider` 目录中的执行能力建设。职责划分如下：

| 组件 | 职责 |
| --- | --- |
| `trials-spider-runner` | 真正启动、监控、终止 spider 子进程的组件 |
| `trials-spider` | 只做必要的执行协议适配，第一阶段尽量不改动现有 worker 业务逻辑 |
| `trials-web-api` | 负责写入任务和暴露查询接口 |
| `trials-web-admin` | 负责展示和交互 |

Runner 通过数据库领取任务、更新状态、追加日志，与 Web API 之间无直接 HTTP 通信。

### 现有目录基线

当前仓库已经存在 `trials-spider-runner/`，不是从零新建项目。后续开发应沿用现有目录和分层，避免再创建一套并行结构。

```text
trials-spider-runner/
├─ main.py
├─ config.ini
├─ pyproject.toml
├─ common/
│  ├─ config.py
│  ├─ logging_config.py
│  ├─ log_collector.py
│  ├─ process_manager.py
│  └─ runtime_check.py
├─ database/
│  ├─ session.py
│  ├─ models/
│  │  ├─ base.py
│  │  └─ system/
│  │     ├─ sys_task.py
│  │     ├─ sys_task_spider.py
│  │     └─ sys_task_log.py
│  └─ repositories/
│     ├─ task_claim.py
│     └─ task_reporter.py
└─ logs/
```

现有实现状态：

- `main.py` 已经是常驻 runner 主循环。
- `common/config.py` 已经从 `config.ini` 读取数据库、路径、并发、心跳、日志配置。
- `common/process_manager.py` 已经负责安全构造命令、启动子进程和终止进程。
- `database/repositories/task_claim.py` 已经负责 pending 任务领取和 stale running 恢复。
- `database/repositories/task_reporter.py` 已经负责心跳、进程启动信息和完成/失败/终止状态回写。
- 当前 ORM 仍映射旧表 `sys_task`、`sys_task_spider`、`sys_task_log`。
- 当前 stdout 主要写入 runner 文件日志，`sys_task_log` 只写最终结果日志；新方案需要改成每次执行过程中持续追加 `task_execution_log`。

### 总体架构

```text
trials-spider-runner 扫描 trials-spider workers
  -> 写入/更新 task_spider_worker

trials-web-admin
  -> trials-web-api 从 task_spider_worker 选择 worker
    -> DB: task_execution / task_spider_execution
      -> trials-spider-runner 领取 pending 任务
        -> subprocess 启动 trials-spider worker
          -> stdout/stderr
        -> runner 持续写 task_execution_log
        -> runner 更新 task_execution 状态
  -> trials-web-admin 轮询 progress/logs 展示执行情况
```

### 表协作关系

Runner 主要读写 4 张表：

| 表 | Runner 行为 |
| --- | --- |
| `task_spider_worker` | 同步 worker 目录；执行前读取 worker 元信息 |
| `task_execution` | 领取 pending；更新 running/completed/failed/terminated |
| `task_spider_execution` | 写入 runner、PID、命令快照、心跳、退出码；读取终止请求 |
| `task_execution_log` | 持续追加 stdout/stderr/system 日志 |

其中 `task_execution_log` 必须按执行过程逐行追加，不能等执行结束只写一条结果。

---

## 分述

### 一、目录改造建议

不建议再新增 `trials-spider/runner/`，当前已经有独立 `trials-spider-runner/`，应在该目录内完成改造。

建议改造后的目录：

```text
trials-spider-runner/
├─ main.py                                # 保留常驻入口，改为读取 task_* 表
├─ config.ini                             # 保留本地配置，补充 worker 同步和配置编辑白名单
├─ common/
│  ├─ config.py                           # 扩展 RunnerConfig
│  ├─ logging_config.py                   # 保留
│  ├─ log_collector.py                    # 保留，负责逐行读取 stdout/stderr
│  ├─ process_manager.py                  # 保留，按新 task_spider_execution 构造命令
│  ├─ runtime_check.py                    # 保留
│  ├─ worker_catalog_sync.py              # 新增：扫描 trials-spider worker 并同步 task_spider_worker
│  └─ spider_config_manager.py            # 新增：读取、校验、备份、写回 config.ini
├─ database/
│  ├─ session.py                          # 保留
│  ├─ models/
│  │  ├─ base.py                          # 保留
│  │  ├─ system/                          # 保留旧 sys_* 模型，迁移完成后再删除
│  │  └─ task/
│  │     ├─ task_spider_worker.py         # 新增，基础 worker 目录映射
│  │     ├─ task_execution.py             # 新增，替代 sys_task
│  │     ├─ task_spider_execution.py      # 新增，替代 sys_task_spider
│  │     ├─ task_execution_log.py         # 新增，替代 sys_task_log
│  │     └─ task_spider_config_change.py  # 新增，配置修改审计
│  └─ repositories/
│     ├─ task_claim.py                    # 保留文件名，内部改为领取 task_execution
│     ├─ task_reporter.py                 # 保留文件名，内部改为写 task_* 状态和日志
│     ├─ task_spider_worker_repository.py # 新增
│     ├─ task_execution_log_repository.py # 新增，可由 task_reporter 调用
│     └─ task_spider_config_repository.py # 新增，配置审计记录
└─ logs/
```

迁移原则：

- 先在 `database/models/task/` 新增 `task_*` 模型和 Repository，不要直接删除 `database/models/system/` 下的 `sys_*` 文件。
- `main.py`、`task_claim.py`、`task_reporter.py` 先切到 `task_*` 表。
- 确认前后端不再使用旧表后，再删除 `sys_*` 模型和旧逻辑。
- `pyproject.toml` 中 `known-first-party = ["common", "database"]` 已符合当前结构，新模块继续放在 `common` 和 `database` 下即可。

### 二、配置设计

当前 `config.ini` 已有 `[database]`、`[paths]`、`[runner]`、`[logging]`。建议在现有配置基础上扩展，不重新设计配置文件。

| 配置 | 说明 |
| --- | --- |
| `runner_id` | 当前 runner 标识，如 `runner-local-01` |
| `database_url` | 连接 `trials-web-api` 使用的同一业务库 |
| `trials_spider_root` | `trials-spider` 根目录 |
| `python_executable` | 执行 spider 使用的 Python |
| `max_concurrency` | 最大并发任务数 |
| `poll_interval_seconds` | 领取任务轮询间隔 |
| `heartbeat_interval_seconds` | 心跳更新间隔 |
| `terminate_timeout_seconds` | terminate 后等待时间 |
| `enabled_apps` | 允许扫描和执行的 app 白名单 |
| `editable_config_keys` | 允许 UI 修改的 config.ini section/key 白名单 |

建议新增配置段：

```ini
[worker_catalog]
; 允许同步和执行的 spider app，逗号分隔；空值表示扫描 apps 下所有有 workers 目录的应用
enabled_apps =
; runner 启动时是否自动同步 task_spider_worker
sync_on_start = true

[spider_config]
; 允许编辑的 worker 专属配置项，逗号分隔
editable_keys = name,enabled,thread_count,max_pages,batch_count,upsert_batch_size,update_batch_size
; URL 类配置是否允许编辑，第一阶段建议 false
allow_url_edit = false
; 文件路径类配置是否允许编辑，第一阶段建议 false
allow_path_edit = false
```

安全约束：

- Runner 不执行前端传入的命令。
- Runner 不直接执行数据库中的任意 command 字符串。
- command 字段只作为 Runner 生成后的快照，便于审计和展示。
- 真正执行参数必须由 `task_spider_worker` 的白名单字段生成。

### 三、Worker 目录同步

新增 `common/worker_catalog_sync.py`，用于扫描 `trials-spider` 中的 worker 并写入 `task_spider_worker`。

扫描范围：

```text
trials-spider/apps/*/workers/*/run.py
```

识别规则：

| 信息 | 来源 |
| --- | --- |
| `app_name` | `apps/{app_name}` |
| `worker_dir` | `workers/{worker_dir}` |
| `worker_module` | `workers.{worker_dir}` |
| `worker_name` | worker 机器标识，优先使用注册表 key；否则使用去掉数字前缀后的目录名；应等于 config.ini section key |
| `display_name` | 首次同步优先使用 `[worker_name].name`，否则使用 `worker_name`，后续由后台维护 |
| `cwd` | `trials-spider/apps/{app_name}` |
| `default_config_path` | `trials-spider/apps/{app_name}/config.ini` |

同步策略：

1. 扫描 filesystem 得到 worker 清单。
2. 按 `app_name + worker_dir` 查询 `task_spider_worker`。
3. 不存在则插入，默认 `enabled=true`。
4. 已存在则更新模块路径、默认配置路径、工作目录等系统字段。
5. 数据库存在但文件系统不存在的 worker，标记 `enabled=false`，不直接删除。
6. 用户维护的 `display_name`、`description`、`risk_level` 不被扫描程序覆盖，除非为空。

`worker_name` 与 `config.ini` 的关系：

- `worker_name` 不存 `[section].name` 的中文值，而是存 section key。
- 示例：目录 `workers/14_clean_cde_trial` 对应配置 `[clean_cde_trial]`，则 `worker_name=clean_cde_trial`，`display_name=CDE临床试验机构数据清洗`。
- `[institution]`、`[database]`、`[log]` 这类公共 section 不默认写入 `task_spider_worker`。
- 如果目录名和 section key 不一致，优先以 `workers/__init__.py` 或 worker 注册表里的映射为准。

同步入口：

- Runner 启动时自动同步一次。
- 提供命令 `cd trials-spider-runner && python -m common.worker_catalog_sync`，由 API 或运维手动触发。

### 四、config.ini 管理

新增 `common/spider_config_manager.py`，由后端 API 调用或由 Runner 暴露受控命令执行。

职责：

- 按 `workerId` 定位 `task_spider_worker`。
- 使用 `app_name` 找到 `trials-spider/apps/{app_name}/config.ini`。
- 使用 `worker_name` 定位默认 section。
- 读取 section 下的配置项并返回给 API。
- 按白名单修改允许编辑的 key。
- 写入前备份，写入时保留注释和顺序。
- 写入后记录 `task_spider_config_change` 审计数据。

Section 权限：

```text
[main]       只读
[database]   只读
[log]        只读或仅允许 log level
[browser]    可二阶段开放
[institution] 等应用公共配置 只读
[worker_name] worker 专属配置 可按白名单修改
```

配置项白名单示例：

| key | 类型 | 建议 |
| --- | --- | --- |
| `name` | string | 可编辑，但只影响配置内任务名称 |
| `enabled` | boolean | 可编辑 |
| `thread_count` | integer | 可编辑，需限制范围 |
| `max_pages` | integer | 可编辑，允许 `-1` 表示不限制 |
| `batch_count` | integer | 可编辑，需限制范围 |
| `upsert_batch_size` / `update_batch_size` | integer | 可编辑，需限制范围 |
| `target_url` / `web_url` | url | 谨慎开放，需校验 URL |

敏感项默认禁止：

| key | 原因 |
| --- | --- |
| `database_path` | 可能切换数据源或覆盖数据 |
| `log_dir` | 可能写入任意目录 |
| `download_dir` / `save_dir` / `output_path` | 涉及文件系统边界，第一阶段建议只读 |
| `cwd` | 不属于 config.ini 普通编辑项 |
| 任意未登记 key | 避免误改和注入 |

写文件策略：

1. 读取原始 `config.ini` 文本。
2. 校验目标 path 位于 `trials_spider_root/apps/{app_name}/config.ini`。
3. 校验 section 存在，且默认等于 `worker_name`。
4. 校验所有 key 在白名单中。
5. 使用能保留注释和顺序的 INI 更新工具，或实现行级替换；不建议用简单 `configparser.write()` 覆盖整个文件。
6. 写入临时文件。
7. 校验临时文件可被解析。
8. 备份原文件为 `config.ini.yyyymmddHHMMSS.bak`。
9. 原子替换原文件。
10. 写审计记录。

部署选择：

- 如果 `trials-web-api` 与 `trials-spider` 在同一机器且共享文件系统，API 可以直接调用配置管理模块。
- 如果 API 与 Runner 分开部署，建议由 API 写入配置修改请求，再由 Runner 执行落盘，避免 API 直接访问远程文件系统。
- 不建议让前端上传完整 `config.ini` 内容覆盖文件。

### 五、任务领取协议

Runner 周期性扫描 `task_execution.status=0` 的任务。领取必须是原子操作，避免多个 Runner 重复执行同一任务。

原子领取伪 SQL：

```sql
UPDATE task_execution
SET status = 1,
    start_time = CURRENT_TIMESTAMP,
    updated_at = CURRENT_TIMESTAMP
WHERE id = :execution_id
  AND status = 0
  AND is_deleted = 0;
```

更新成功 1 行才表示领取成功。领取成功后继续更新：

- `task_spider_execution.runner_id`
- `task_spider_execution.heartbeat_at`
- `task_execution_log` 写入 system 日志："runner 已领取任务"

多 Runner 场景流程：

1. 查询少量 pending execution id。
2. 逐个尝试原子领取。
3. 领取成功才启动子进程。
4. 领取失败说明已被其他 Runner 拿走，跳过。

现有代码调整点：

- `task_claim.py` 保留文件名，但把 `SysTask`、`SysTaskSpider` 替换为 `TaskExecution`、`TaskSpiderExecution`。
- `SPIDER_TASK_TYPE = 9001` 可保留为兼容常量，但新表中建议使用 `task_type="spider_worker"`。
- `list_pending_task_ids` 建议改名或补充为 `list_pending_execution_ids`，返回 `task_execution.id`。
- `claim_task` 建议改为 `claim_execution`；如果为了减少改动保留函数名，也要在注释里说明参数已是 execution id。
- 领取成功后写入 `task_spider_execution.runner_id`、`heartbeat_at`，并追加一条 `task_execution_log` system 日志。

### 六、命令生成

第一阶段只支持执行单个 worker。

根据 `task_spider_worker` 和 `task_spider_execution` 生成命令：

```text
cwd: trials-spider
args: {python_executable} trials-spider/apps/{app_name}/workers/{worker_dir}/run.py
```

示例：

```bash
cd trials-spider
python D:\projects\trials\trials-spider\apps\region\workers\1_country_code\run.py
```

Runner 写入 `task_spider_execution.command` 的快照：

```text
python D:\projects\trials\trials-spider\apps\region\workers\1_country_code\run.py
```

注意事项：

- `cwd` 第一阶段固定为 `trials_spider_root`，沿用当前 `process_manager.py` 的执行方式。
- worker 脚本路径必须落在 `trials_spider_root/apps/{app_name}/workers/{worker_dir}/run.py` 下。
- 当前 `process_manager.py` 已经使用 `run.py` 脚本路径执行，且 `cwd` 为 `trials-spider` 根目录；方案应沿用这个方式。
- `worker_dir` 必须来自 `task_spider_worker`，并经过扫描或白名单校验。
- `worker_module` 可继续保存为审计字段，但不作为第一阶段实际执行入口。
- 不接受 UI 传入 command。
- 不支持任意 shell 字符串拼接，使用 `subprocess.Popen(args=[...])`。
- 现有 `_build_child_env` 已注入 `PYTHONPATH=trials-spider`，继续保留，保证 `apps/common/database` 等根包可导入。

### 七、子进程管理

启动建议：

```python
process = subprocess.Popen(
    args,
    cwd=cwd,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    encoding="utf-8",
    errors="replace",
)
```

启动后写入：

- `task_spider_execution.pid`
- `task_spider_execution.command`
- `task_spider_execution.heartbeat_at`
- `task_execution_log` system 日志

现有代码调整点：

- `process_manager.py` 的 `build_safe_process_args` 当前接收 `SysTaskSpider`，需要改为接收 `TaskSpiderExecution`，并从其快照字段中读取 `app_name`、`worker_dir`、`run_mode`。
- 现有 `start_process` 可以保留。
- Windows 下当前只 terminate 当前进程；如果 worker 会启动浏览器，后续建议引入 `psutil` 终止进程树。

Windows 注意：

- 如 worker 会启动浏览器或 Playwright，终止时要处理子进程树。
- 可以评估使用 `psutil` 来终止进程树。
- Runner 异常退出后，需要有 running 任务恢复策略。

### 八、日志采集

第一阶段以 stdout/stderr 捕获为主。

每读取一行：

1. 写入 `task_execution_log`。
2. 更新 `task_spider_execution.heartbeat_at`。
3. 可选解析步骤信息更新 `task_execution.progress`。
4. 检查 `terminate_requested_at`，如有终止请求则停止子进程。

日志字段建议：

| 字段 | 写入规则 |
| --- | --- |
| `execution_id` | 当前执行任务 ID |
| `stream` | `stdout`、`stderr` 或 `system` |
| `level` | 默认 `info`，错误流可为 `error` |
| `content` | 单行日志内容 |
| `line_no` | 当前任务内递增 |

原 `trials-spider/logs` 文件仍可保留，第一阶段不建议把监听日志文件作为唯一实时来源。原因：

- 不同 worker 日志文件命名可能不一致。
- 文件刷新和轮转不稳定。
- stdout/stderr 更适合 Runner 统一采集并写入数据库。

第二阶段可以补充 tail log file，用于下载完整日志或补足三方库不走 stdout 的日志。

现有代码调整点：

- `main.py` 当前在读取 stdout 时只写 runner 文件日志，不逐行写入数据库。
- `task_reporter.py` 当前 `write_task_result_log` 注释为"每个任务只保留一条 sys_task_log"，需要改为 `write_execution_log`，每行追加 `task_execution_log`。
- 日志行号建议在 `_run_task` 内维护 `line_no` 计数，或由 Repository 查询当前 execution 最大 `line_no` 后递增。
- 完成、失败、终止时仍然额外写一条 `stream=system` 的结果日志。

### 九、进度策略

第一阶段不追求精确百分比：

| 阶段 | progress |
| --- | --- |
| pending | 0 |
| running | 1 |
| completed | 100 |
| failed | 100 |
| terminated | 100 |

增强阶段：

- 解析 worker 输出中的"步骤N"日志。
- 在 `BaseWorker.step(...)` 中增加可选 progress callback。
- worker 结束时输出机器可读摘要。

建议后续统一输出：

```text
__TRIALS_WORKER_RESULT__ {"ok": true, "total": 100, "inserted": 80, "skipped": 20, "error": 0}
```

Runner 识别该行后可以写入执行结果摘要，前端展示更清晰。

### 十、终止任务

终止流程：

1. API 写入 `task_spider_execution.terminate_requested_at`。
2. Runner 循环中检测该字段。
3. Runner 向子进程发送 terminate。
4. 超过 `terminate_timeout_seconds` 仍未退出则 kill。
5. 更新 `task_execution.status=4`。
6. 写入 system 日志："任务已终止"。

边界情况：

- 如果任务仍是 pending，API 可直接标记 `terminated`，Runner 不需要领取。
- 如果 Runner 已离线，前端可通过 `heartbeat_at` 超时提示"runner 可能离线"，但不要在 API 中直接 kill 进程。

### 十一、running 任务恢复

Runner 重启后需要处理历史 running 任务。

策略建议：

- 如果 `runner_id` 是当前 Runner，且本机 PID 不存在，标记 failed，并写 system 日志。
- 如果 `heartbeat_at` 超过阈值，标记 failed 或 runner_lost，第一阶段可先标记 failed。
- 如果 PID 仍存在且可确认是当前任务进程，可选择重新接管；第一阶段不建议做复杂接管。

### 十二、主循环与单任务执行

主循环伪代码：

```python
def main() -> None:
    config = load_runner_config()
    if config.sync_worker_catalog_on_start:
        sync_worker_catalog(config)
    recover_running_tasks(config)

    while True:
        available = config.max_concurrency - count_local_running_tasks()
        if available <= 0:
            sleep(config.poll_interval_seconds)
            continue

        execution_ids = list_pending_execution_ids(limit=available)
        for execution_id in execution_ids:
            if claim_execution(execution_id, config.runner_id):
                start_execution_thread(execution_id)

        sleep(config.poll_interval_seconds)
```

单任务执行伪代码：

```python
def run_execution(execution_id: int) -> None:
    context = load_execution_context(execution_id)
    args, cwd, command = build_command(context)
    write_system_log(execution_id, "开始执行采集任务")
    process = start_process(args=args, cwd=cwd)
    report_process_started(execution_id, process.pid, command)

    try:
        for line in iter_process_lines(process):
            write_output_log(execution_id, line)
            heartbeat(execution_id)
            if is_terminate_requested(execution_id):
                terminate_process_tree(process)
                mark_terminated(execution_id)
                return

        exit_code = process.wait()
        report_exit_code(execution_id, exit_code)
        if exit_code == 0:
            mark_completed(execution_id)
        else:
            mark_failed(execution_id, f"进程退出码: {exit_code}")
    except Exception as exc:
        terminate_process_tree_if_running(process)
        mark_failed(execution_id, str(exc))
```

### 十三、对 trials-spider 的适配

第一阶段尽量不改现有 worker：

- 保持 `apps/*/workers/*/run.py` 结构。
- 保持现有 `python apps/{app_name}/workers/{worker_dir}/run.py` 可执行方式。
- 保持现有日志输出，Runner 捕获 stdout/stderr。
- 如 worker 当前不向 stdout 输出关键日志，可少量补充必要日志。

第二阶段增强：

- 在 `BaseWorker` 增加可选 reporter，不影响已有 worker。
- `with self.step(...)` 时主动上报步骤。
- 统一输出最终 JSON 摘要。
- 对浏览器类 worker 增加更明确的清理钩子，降低终止后的残留进程风险。

### 十四、开发顺序与验收

第一阶段开发顺序：

1. 在 `database/models/task/` 新增 `task_*` 模型，暂时保留 `database/models/system/` 下的旧 `sys_*` 模型。
2. 在 `database/repositories/` 新增 worker 目录、执行日志、配置审计 Repository。
3. 改造 `task_claim.py`，从 `task_execution` 和 `task_spider_execution` 领取任务。
4. 改造 `task_reporter.py`，将状态、心跳、PID、exit_code、日志全部写入 `task_*` 表。
5. 新增 `common/worker_catalog_sync.py`，扫描现有 `trials-spider/apps/*/workers/*/run.py`。
6. 新增 `common/spider_config_manager.py`，支持受控读取和修改 `config.ini`。
7. 改造 `common/process_manager.py`，继续按现有脚本路径方式执行 worker，但数据来源改为 `task_spider_execution`。
8. 改造 `main.py`，启动时可同步 worker 目录，主循环读取新的 pending execution。
9. 验证完成后再考虑删除旧 `sys_*` 模型和兼容代码。

第一阶段验收清单：

- [ ] Runner 能扫描 `trials-spider/apps/*/workers/*/run.py` 并写入 `task_spider_worker`。
- [ ] 每个 worker 在基础采集任务表中只有一条有效数据。
- [ ] Runner 能领取 `task_execution.status=0` 的任务。
- [ ] Runner 能根据 `source_worker_id` 执行指定 worker。
- [ ] Runner 能写入 PID、runner_id、heartbeat、command 快照。
- [ ] Runner 能把 stdout/stderr 持续追加到 `task_execution_log`，不是只写最终结果。
- [ ] 子进程退出码 0 时标记 completed。
- [ ] 子进程退出码非 0 或异常时标记 failed。
- [ ] API 请求终止后 Runner 能停止子进程并标记 terminated。
- [ ] Runner 重启后不会重复执行已 running 的历史任务。

### 十五、风险与注意事项

- 不要执行数据库中未经校验的任意命令。
- 不要让 Web API 阻塞等待 spider 执行完成。
- 日志表增长会很快，需要后续设计归档或清理策略。
- 多 Runner 场景必须保证领取任务是原子操作。
- Windows 下需要认真处理进程树终止。
- 浏览器类 worker 失败时可能残留浏览器进程，需要在 Runner 或 worker 清理钩子中处理。

---

## 总结

### 设计要点

1. **沿用现有结构**：在 `trials-spider-runner/` 内完成改造，不新增并行目录。
2. **表结构迁移**：从 `sys_*` 表迁移到 `task_*` 表，保留旧模型直到前后端切换完成。
3. **配置扩展**：在现有 `config.ini` 基础上新增 Worker 目录同步和配置编辑白名单段。
4. **安全第一**：命令由白名单字段生成、配置编辑受控、不接受前端命令拼接。
5. **日志逐行追加**：`task_execution_log` 必须按执行过程逐行写入，不能只写最终结果。
6. **原子领取**：多 Runner 场景下通过 `UPDATE ... WHERE status=pending` 保证领取原子性。
7. **渐进增强**：第一阶段保持现有 worker 不变，第二阶段再引入 reporter 和进度上报。

### 关键约定

| 约定 | 说明 |
| --- | --- |
| 任务类型 | 新表使用 `task_type="spider_worker"` |
| 状态码 | 0=pending, 1=running, 2=completed, 3=failed, 4=terminated |
| 进度策略 | 第一阶段 running=1, 完成=100，不追求精确百分比 |
| 执行入口 | `trials_spider_root/apps/{app_name}/workers/{worker_dir}/run.py` |
| 工作目录 | `cwd` 固定为 `trials_spider_root` |
| 同步策略 | 文件系统消失的 worker 仅 `enabled=false`，不物理删除 |
| 配置编辑 | 只允许改 Worker 专属 section，未登记 key 拒绝 |
| 日志来源 | 第一阶段以 stdout/stderr 捕获为主，不依赖文件 tail |
