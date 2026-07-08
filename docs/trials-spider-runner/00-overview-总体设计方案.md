# trials-spider-runner 设计方案

## 总述

### 项目定位

`trials-spider-runner` 是 `trials` monorepo 中的独立常驻执行器，负责从 `trials-web-api` 所使用的业务数据库中领取 `spider_worker` 类型的待执行任务，以子进程方式启动 `trials-spider` 下的 Worker 脚本，并在执行过程中持续回写状态、心跳和日志，直到任务完成、失败或被终止。

Runner 不解析定时规则、不直接暴露 HTTP 接口、不接受前端命令拼接，仅通过数据库与 `trials-web-api` 协作，是一个纯粹的"任务消费方 + 子进程托管者"。

### 核心能力一览

| 能力 | 说明 |
| --- | --- |
| 配置加载 | 从 `config.ini` 读取数据库、路径、并发、心跳、日志、Worker 目录、配置编辑白名单 |
| 环境检查 | 启动前校验 Python 解释器可用、Worker 目录可扫描 |
| Worker 目录同步 | 扫描 `trials-spider/apps/*/workers/*`，upsert 到 `task_spider_worker` |
| 任务领取 | 原子 `UPDATE ... WHERE status=pending` 抢占，支持多 Runner 并发 |
| 子进程托管 | `subprocess.Popen` 启动 Worker 脚本，捕获 stdout/stderr |
| 日志采集 | 逐行读取子进程输出，追加写入 `task_execution_log` |
| 心跳保活 | 主循环、执行线程、监控线程三处独立刷新心跳 |
| 终止控制 | 检测 `terminate_requested_at`，优雅 terminate 后超时强杀 |
| 异常恢复 | 启动时将心跳超时的 running 任务标记失败，避免重复执行 |
| 执行器状态 | 维护 `task_runner` 状态行，展示在线/空闲/忙碌/停止 |
| 配置管理 | 受控读取、预览、修改 `trials-spider` 下 Worker 的 `config.ini` |

### 技术栈

- **语言**：Python 3.9+（兼容至 3.14）
- **ORM**：SQLAlchemy 2.x 同步会话
- **数据库**：MySQL（与 `trials-web-api` 共享业务库）
- **日志**：loguru
- **并发**：`ThreadPoolExecutor` + `threading`
- **子进程**：`subprocess.Popen`
- **配置**：`configparser`（ini 格式）
- **代码检查**：ruff（line-length=180）、pyrefly

### 总体架构

```text
┌─────────────────────────────────────────────────────────────┐
│                     trials-web-admin                        │
│   采集任务目录 / 采集配置 / 任务执行记录 / 执行器状态        │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP
┌────────────────────────▼────────────────────────────────────┐
│                     trials-web-api                          │
│   创建 task_execution / task_spider_execution               │
│   查询状态、日志、执行器                                    │
│   写入 terminate_requested_at                               │
└────────────────────────┬────────────────────────────────────┘
                         │ 共享数据库
┌────────────────────────▼────────────────────────────────────┐
│                   MySQL 业务数据库                          │
│  task_spider_worker / task_execution / task_spider_execution │
│  task_execution_log / task_runner / task_spider_config_change│
└────────────────────────┬────────────────────────────────────┘
                         │ 轮询领取
┌────────────────────────▼────────────────────────────────────┐
│                  trials-spider-runner                        │
│  主循环 → 领取 → 子进程托管 → 日志采集 → 状态回写           │
└────────────────────────┬────────────────────────────────────┘
                         │ subprocess.Popen
┌────────────────────────▼────────────────────────────────────┐
│                     trials-spider                            │
│  apps/{app}/workers/{worker_dir}/run.py                     │
└─────────────────────────────────────────────────────────────┘
```

---

## 分述

### 一、目录结构

```text
trials-spider-runner/
├─ main.py                                  # 常驻入口：主循环 + 任务执行 + 监控线程
├─ config.ini                               # 本地配置（数据库/路径/并发/心跳/日志/白名单）
├─ pyproject.toml                           # ruff + pyrefly 配置
├─ README.md                                # 启动说明
├─ logs/                                    # 运行时日志目录（YYYYMMDD/trials-runner.log）
├─ common/                                  # 通用模块层
│  ├─ __init__.py
│  ├─ config.py                             # 配置加载与 RunnerConfig 数据类
│  ├─ logging_config.py                     # loguru 初始化（文件 + 控制台双 sink）
│  ├─ log_collector.py                      # 子进程 stdout 逐行采集器
│  ├─ process_manager.py                    # 安全命令构造 + 子进程启动/终止
│  ├─ runtime_check.py                      # Python 解释器可用性检查
│  ├─ worker_catalog_sync.py                # Worker 目录扫描与数据库同步
│  └─ spider_config_manager.py              # 受控读写 spider config.ini
├─ database/                                # 数据库访问层
│  ├─ __init__.py                           # 导出 create_session_factory
│  ├─ session.py                            # SQLAlchemy 同步会话工厂
│  ├─ models/                               # ORM 模型（最小字段映射）
│  │  ├─ __init__.py                        # 统一导出
│  │  ├─ base.py                            # RunnerBase 声明式基类
│  │  ├─ system/                            # 旧 sys_* 模型（兼容保留）
│  │  │  ├─ sys_task.py
│  │  │  ├─ sys_task_spider.py
│  │  │  └─ sys_task_log.py
│  │  └─ task/                              # 新 task_* 模型
│  │     ├─ task_execution.py               # 执行主表
│  │     ├─ task_spider_execution.py        # spider 执行上下文
│  │     ├─ task_execution_log.py           # 执行日志
│  │     ├─ task_runner.py                  # 执行器状态
│  │     ├─ task_spider_worker.py           # Worker 目录
│  │     └─ task_spider_config_change.py    # 配置修改审计
│  └─ repositories/                         # 仓储函数（无状态）
│     ├─ __init__.py                        # 统一导出
│     ├─ task_claim.py                      # 任务领取 + 恢复
│     ├─ task_reporter.py                   # 状态/心跳/日志回写
│     ├─ task_runner.py                     # 执行器状态维护
│     ├─ task_spider_worker_repository.py   # Worker 目录 upsert
│     ├─ task_spider_config_repository.py   # 配置审计记录
│     └─ time_utils.py                      # UTC naive 时间工具
```

**分层原则**：

- `common/`：与业务数据库无关的通用能力（配置、日志、进程、扫描）。
- `database/models/`：纯 ORM 字段映射，不包含业务方法，只映射 Runner 需要的最小字段集。
- `database/repositories/`：无状态函数，接收 `Session` 执行具体 SQL，不持有连接。
- `main.py`：编排层，组合 `common` 和 `database` 能力完成运行时流程。

### 二、配置系统设计

#### 2.1 配置文件结构

`config.ini` 是 Runner 唯一配置入口，启动时一次性读取，运行期不热加载。包含 6 个配置段：

| 段 | 用途 |
| --- | --- |
| `[database]` | 业务数据库连接 URL |
| `[paths]` | spider 根目录、Python 解释器路径 |
| `[runner]` | 实例标识、并发、轮询、心跳、终止超时、stale 恢复阈值 |
| `[logging]` | 日志级别、日志目录 |
| `[worker_catalog]` | 允许同步的 app 白名单、启动时是否自动同步 |
| `[spider_config]` | 可编辑配置项白名单、URL/路径类编辑开关 |

#### 2.2 RunnerConfig 数据类

配置加载后生成不可变 `RunnerConfig`（`@dataclass(frozen=True)`），字段与配置段一一对应：

```python
@dataclass(frozen=True)
class RunnerConfig:
    runner_id: str
    database_url: str
    repo_root: Path
    spider_root: Path
    python_executable: Path
    max_concurrency: int
    poll_interval: float
    heartbeat_interval: float
    terminate_timeout: float
    stale_running_seconds: int
    log_level: str
    log_dir: Path
    enabled_apps: tuple[str, ...]
    sync_worker_catalog_on_start: bool
    editable_config_keys: tuple[str, ...]
    allow_url_edit: bool
    allow_path_edit: bool
```

#### 2.3 配置加载策略

| 策略 | 实现 |
| --- | --- |
| 空值回退 | `_get_str` 对空字符串回退到默认值；`_get_csv` 对空值回退到调用方默认项 |
| 路径解析 | `_resolve_repo_path`：绝对路径原样解析，相对路径按 monorepo 根目录拼接 |
| 文件校验 | `_ensure_file`：Python 解释器路径不存在时启动阶段直接抛错 |
| 下限保护 | `max_concurrency >= 1`、`poll_interval >= 1.0`、`heartbeat_interval >= 1.0`、`stale_running_seconds >= 30` |
| 标识生成 | `runner_id` 留空时使用 `主机名-进程号` |

#### 2.4 启动日志

`log_runner_config_at_startup` 按 ini 分段输出最终生效值，便于核对默认值、空值回退和路径解析结果。

### 三、数据库模型设计

Runner 采用"最小字段映射"策略，只映射运行所需字段，不依赖 `trials-web-api` 的完整模型定义。所有模型继承 `RunnerBase(DeclarativeBase)`，独立声明式基类，避免与 Web API 模型冲突。

#### 3.1 表协作关系

```text
task_spider_worker (Worker 目录)
       │
       │ 创建任务时选择 worker_id
       ▼
task_execution (执行主表)
       │
       │ 1:1
       ▼
task_spider_execution (spider 执行上下文)
       │
       │ 1:N
       ▼
task_execution_log (执行日志)

task_runner (执行器状态) ← Runner 启动/心跳/停止时维护
task_spider_config_change (配置审计) ← 配置修改时写入
```

#### 3.2 task_execution（执行主表）

Runner 只映射领取、状态流转和错误回写所需字段：

| 字段 | 类型 | 用途 |
| --- | --- | --- |
| `id` | BigInteger PK | 执行任务 ID |
| `task_name` | String(128) | 本次执行任务名称 |
| `task_type` | String(64) | 任务类型（Runner 只处理 `spider_worker`） |
| `source_worker_id` | BigInteger | 来源 Worker 编号 |
| `status` | Integer | 执行状态：0=pending, 1=running, 2=completed, 3=failed, 4=terminated |
| `progress` / `total_progress` | Integer | 进度（第一阶段 running=1, 完成=100） |
| `error_message` | Text | 错误信息 |
| `start_time` / `end_time` | DateTime | 开始/结束时间 |
| `is_deleted` | Integer | 软删除标记 |

#### 3.3 task_spider_execution（spider 执行上下文）

保存本次执行快照、Runner 心跳和终止请求：

| 字段 | 类型 | 用途 |
| --- | --- | --- |
| `execution_id` | BigInteger | 关联 task_execution.id |
| `worker_id` | BigInteger | Worker 编号 |
| `app_name` | String(64) | Spider 应用名 |
| `worker_name` / `worker_dir` / `worker_module` | String | Worker 标识 |
| `run_mode` | String(32) | 运行模式（app / worker） |
| `command` | String(1000) | Runner 执行命令快照 |
| `cwd` | String(500) | 子进程工作目录 |
| `pid` | Integer | 子进程 PID |
| `exit_code` | Integer | 子进程退出码 |
| `runner_id` | String(128) | 领取该任务的 Runner 标识 |
| `heartbeat_at` | DateTime | Runner 心跳时间 |
| `terminate_requested_at` | DateTime | 终止请求时间（API 写入） |

#### 3.4 task_execution_log（执行日志）

| 字段 | 类型 | 用途 |
| --- | --- | --- |
| `execution_id` | BigInteger | 关联执行任务 |
| `stream` | String(32) | 日志流类型：stdout / stderr / system |
| `level` | String(32) | 日志级别：info / warning / error |
| `content` | Text | 单行日志内容（截断至 5000 字符） |
| `line_no` | Integer | 任务内递增行号 |

#### 3.5 task_runner（执行器状态）

| 字段 | 类型 | 用途 |
| --- | --- | --- |
| `runner_id` | String(128) | 执行器唯一标识 |
| `status` | String(32) | starting / idle / busy / stopped |
| `current_execution_id` | BigInteger | 当前执行任务编号 |
| `current_app_name` / `current_worker_name` | String | 当前任务快照 |
| `started_at` / `last_heartbeat_at` | DateTime | 启动时间 / 最近心跳 |
| `total_claimed_count` / `success_count` / `failed_count` / `terminated_count` | Integer | 累计统计 |
| `last_error_message` | Text | 最近 Runner 级错误 |

#### 3.6 task_spider_worker（Worker 目录）

| 字段 | 类型 | 用途 |
| --- | --- | --- |
| `app_name` / `worker_name` / `worker_dir` / `worker_module` | String | Worker 标识 |
| `display_name` | String(128) | UI 展示名 |
| `default_config_path` | String(500) | 默认配置文件路径 |
| `cwd` | String(500) | 默认执行工作目录 |
| `run_mode` | String(32) | 运行模式 |
| `enabled` | Integer | 是否启用 |
| `sort_order` | Integer | 排序值（目录数字前缀） |

#### 3.7 task_spider_config_change（配置修改审计）

| 字段 | 类型 | 用途 |
| --- | --- | --- |
| `worker_id` | BigInteger | Worker 编号 |
| `config_path` | String(500) | 配置文件路径 |
| `section` | String(128) | 修改的 section |
| `before_json` / `after_json` | Text | 修改前后 JSON |
| `remark` | String(500) | 修改说明 |
| `created_by` | BigInteger | 操作人 |

### 四、核心流程设计

#### 4.1 启动流程

```text
main()
  ├─ load_runner_config()                    # 读取 config.ini
  ├─ setup_runner_logger(config)             # 初始化 loguru 双 sink
  ├─ log_runner_config_at_startup(...)       # 打印生效配置
  ├─ check_python_executable(...)            # 校验 Python 解释器
  ├─ sync_worker_catalog(config)             # 同步 Worker 目录（可选）
  ├─ create_session_factory(database_url)    # 创建会话工厂
  ├─ register_runner_starting(...)           # 注册 starting 状态
  ├─ mark_runner_idle(...)                   # 切换 idle 状态
  ├─ ThreadPoolExecutor(max_workers)         # 创建线程池
  └─ 进入主循环
```

**启动阶段保证**：配置错误、解释器不存在、数据库不可达等问题在启动阶段就暴露，避免任务领取后才失败。

#### 4.2 主循环流程

```text
while True:
  ├─ recover_stale_running_tasks(stale_seconds)   # 恢复心跳超时任务
  ├─ 计算可用并发 = max_concurrency - len(running_tasks)
  ├─ heartbeat_runner(busy=running_count > 0)     # 刷新 Runner 心跳
  ├─ if available <= 0:
  │     sleep(poll_interval); continue
  ├─ candidate_limit = max(available, max_concurrency * 5)
  ├─ execution_ids = list_pending_execution_ids(limit=candidate_limit)
  └─ for execution_id in execution_ids:
       ├─ if 本地并发已满: break
       ├─ if claim_execution(execution_id, runner_id):
       │     running_tasks.add(execution_id)
       │     executor.submit(_run_task_guarded, ...)
       └─ else: 跳过（已被其他 Runner 抢占或同 app 忙碌）
  sleep(poll_interval)
```

**关键设计**：

- `running_tasks` 集合 + `threading.Lock` 保护本地并发计数。
- 候选任务数量取 `max(可用并发, 最大并发*5)`，保证并发已满时也有候选列表。
- 领取成功后才提交线程池，避免无效提交。

#### 4.3 任务领取流程

任务领取是并发安全的核心，采用"乐观锁 + 行锁"双重保障：

```text
claim_execution(execution_id, runner_id)
  ├─ 查询 spider app_name；不存在 → rollback, return False
  ├─ _lock_app_execution_rows(app_name)         # SELECT ... FOR UPDATE 锁同 app 行
  ├─ 查询 pending spider_execution；非 pending → rollback, return False
  ├─ if _has_running_app_execution(app_name):   # 同 app 只允许一个 running
  │     rollback; return False
  ├─ UPDATE task_execution
  │     SET status=running, start_time=now
  │     WHERE id=? AND status=pending AND is_deleted=0
  ├─ if rowcount != 1: rollback; return False   # 原子抢占失败
  ├─ 更新 spider_execution.runner_id, heartbeat_at
  ├─ mark_runner_busy_for_execution(...)
  ├─ write_execution_log("Runner 已领取任务")
  ├─ commit
  └─ return True
```

**同应用互斥**：同一个 `app_name` 下只允许一个 running 任务，避免浏览器实例、数据库文件锁冲突。冲突任务保持 pending，等下一轮领取。

#### 4.4 任务执行流程

```text
_run_task(config, session_factory, execution_id, logger)
  ├─ 查询 TaskSpiderExecution 上下文
  ├─ build_safe_process_args(config, spider_execution)
  │     ├─ 校验 app_dir 位于 trials-spider/apps 下
  │     ├─ 按 run_mode 选择入口脚本（app→main.py, worker→run.py）
  │     ├─ 校验脚本路径位于 app_dir 下且存在
  │     └─ 返回 args, cwd, command
  ├─ get_next_line_no(execution_id)             # 获取当前日志行号
  ├─ start_process(args, cwd)                   # subprocess.Popen
  ├─ report_process_started(pid, command, cwd)  # 写入启动信息
  ├─ _start_task_monitor(...)                   # 启动监控线程
  │
  ├─ for line in iter_process_lines(process, heartbeat_interval):
  │     ├─ heartbeat(execution_id)              # 刷新心跳
  │     ├─ if line:
  │     │     clean_line = line.rstrip()
  │     │     if clean_line.strip():
  │     │       logger.bind(hide_console=True).info(...)  # 只写文件不刷控制台
  │     │       line_no += 1
  │     │       write_execution_log(stream="stdout", content=clean_line, line_no)
  │     ├─ if is_terminate_requested(execution_id):
  │     │     terminate_process(process, timeout)
  │     │     mark_terminated(exit_code)
  │     │     return
  │     └─ commit
  │
  ├─ exit_code = process.wait()
  └─ if terminate_requested_event.is_set():
        mark_terminated(exit_code)
     elif exit_code == 0:
        mark_completed(exit_code)
     else:
        mark_failed(exit_code, "进程退出码: {exit_code}")
```

**日志采集策略**：

- `iter_process_lines` 在有输出时立即返回日志行，无输出时按 `heartbeat_interval` 产生心跳 tick。
- 进程退出后补读缓冲区剩余日志，避免丢失最后几行。
- ANSI 控制字符由 `_clean_process_line` 正则清理。
- 空白行不落库，避免占用数据库日志行号。
- 任务输出日志使用 `logger.bind(hide_console=True)` 只写文件，不刷控制台。

#### 4.5 监控线程设计

独立监控线程解决"子进程无 stdout 输出时心跳不刷新"问题：

```text
_monitor_task_lifecycle(execution_id, process, ...)
  while process.poll() is None:
    ├─ if monitor_stop_event.wait(heartbeat_interval):  # 主线程通知退出
    │     return
    ├─ heartbeat(execution_id)
    ├─ if is_terminate_requested(execution_id):
    │     terminate_requested_event.set()    # 通知主线程
    │     terminate_process(process)
    │     return
    └─ commit
```

**双线程协作**：

| 线程 | 职责 |
| --- | --- |
| 主执行线程 | 采集 stdout、写日志、判断退出码、收敛最终状态 |
| 监控线程 | 独立心跳、检测终止请求、通知主线程 |

终止请求可被任一线程发现：主线程在 stdout 循环中发现则直接处理；监控线程发现则设置 `terminate_requested_event` 并终止子进程，主线程在 `process.wait()` 后统一收敛状态。

#### 4.6 任务终止流程

```text
终止请求来源：API 写入 task_spider_execution.terminate_requested_at
          │
          ▼
Runner 检测（主线程 stdout 循环 / 监控线程心跳循环）
          │
          ▼
terminate_process(process, timeout)
  ├─ Windows: process.terminate()  →  等待 timeout  →  process.kill()
  └─ Linux:   os.killpg(SIGTERM)   →  等待 timeout  →  os.killpg(SIGKILL)
          │
          ▼
mark_terminated(execution_id, exit_code)
  ├─ task_execution.status = 4 (terminated)
  ├─ task_spider_execution.exit_code = exit_code
  ├─ task_runner 释放当前任务、terminated_count += 1
  └─ write_execution_log("任务已由 runner 终止", level="warning")
```

#### 4.7 异常恢复流程

Runner 启动时和主循环每轮都会执行 `recover_stale_running_tasks`：

```text
recover_stale_running_tasks(stale_seconds)
  ├─ threshold = now_db() - timedelta(seconds=stale_seconds)
  ├─ 查询 status=running AND heartbeat_at < threshold 的任务（limit=20）
  └─ 逐条:
       ├─ task_execution.status = failed
       ├─ error_message = "Runner 心跳超时，任务已恢复为失败"
       ├─ end_time = now
       ├─ mark_runner_task_finished(status=failed)
       └─ write_execution_log("Runner 心跳超时", level="error")
```

**恢复策略**：第一阶段将心跳超时任务直接标记 failed，不做复杂接管。`stale_running_seconds` 默认 3600 秒，远大于 `heartbeat_interval`（5 秒），避免正常长任务被误恢复。

#### 4.8 退出流程

```text
KeyboardInterrupt / 主循环异常
  ├─ 异常时: mark_runner_error(error_message)
  └─ finally:
       mark_runner_stopped(runner_id)    # 状态改为 stopped
       logger.info("Trials Runner 已停止")
```

**注意**：Runner 退出时不主动终止已运行的子进程，依赖心跳超时恢复机制处理残留任务。

### 五、关键模块设计

#### 5.1 进程管理模块（process_manager.py）

**安全命令构造** `build_safe_process_args`：

```text
输入: RunnerConfig + TaskSpiderExecution
  ├─ app_dir = spider_root/apps/{app_name}.resolve()
  ├─ 校验 app_dir 位于 spider_root/apps 下且存在
  ├─ 按 run_mode 选择脚本:
  │     app 模式   → app_dir/main.py
  │     worker 模式 → app_dir/workers/{worker_dir}/run.py
  ├─ script.resolve() 校验位于 app_dir 下且存在
  └─ 输出: args=[python, script], cwd=spider_root, command=shlex 拼接文本
```

**子进程启动** `start_process`：

| 配置 | 值 | 原因 |
| --- | --- | --- |
| `stdout` | `PIPE` | 捕获输出 |
| `stderr` | `STDOUT` | 合并到 stdout 统一采集 |
| `text` | `True` | 文本模式 |
| `encoding` | `utf-8` | 统一编码 |
| `bufsize` | `1` | 行缓冲 |
| `creationflags` | `CREATE_NEW_PROCESS_GROUP`（Windows） | 便于 Ctrl-Break 隔离 |
| `start_new_session` | `True`（Linux） | 新进程组 |
| `env` | 注入 `PYTHONPATH=spider_root` | 保证 apps/common/database 可导入 |
| `PYTHONIOENCODING` | `utf-8` | 强制子进程 UTF-8 输出 |
| `PYTHONUTF8` | `1` | 启用 UTF-8 模式 |
| `NO_COLOR` | `1` | 禁用颜色输出 |

**进程终止** `terminate_process`：

- 已退出进程不重复终止。
- Windows: `terminate()` → 等待 `timeout` → `kill()`。
- Linux: `killpg(SIGTERM)` → 等待 `timeout` → `killpg(SIGKILL)`。
- 等待期间每 0.2 秒轮询 `process.poll()`。

#### 5.2 日志采集模块（log_collector.py）

`iter_process_lines` 是一个生成器，产出 `str | None`：

| 产出 | 含义 |
| --- | --- |
| `str` | 一行日志（已清理 ANSI） |
| `None` | 心跳 tick（无输出但需刷新心跳） |

**工作原理**：

```text
next_tick = monotonic() + heartbeat_interval
while process.poll() is None:
  line = stdout.readline()       # 阻塞读取一行
  if line:
    yield clean(line)            # 有输出立即返回
    next_tick = monotonic() + heartbeat_interval
  elif monotonic() >= next_tick:
    yield None                   # 无输出达间隔，返回心跳 tick
    next_tick = monotonic() + heartbeat_interval
  else:
    sleep(0.1)                   # 短暂让出 CPU
# 进程退出后读完缓冲剩余日志
for line in stdout:
  yield clean(line)
```

#### 5.3 Worker 目录同步模块（worker_catalog_sync.py）

**扫描流程**：

```text
scan_worker_catalog(config)
  ├─ apps_root = spider_root/apps
  ├─ for app_dir in sorted(apps_root 子目录):
  │     ├─ if enabled_apps 非空且 app_dir.name 不在白名单: skip
  │     └─ items.extend(_scan_app_workers(app_dir))
  └─ return items
```

**单个 app 扫描** `_scan_app_workers`：

| 信息 | 来源 |
| --- | --- |
| `worker_name` → `worker_dir` 映射 | 优先解析 `workers/__init__.py` 中的 `_WORKER_DIRS` 字面量；缺失时按目录名推断 |
| `worker_name` | 去掉目录数字前缀，如 `14_clean_cde_trial` → `clean_cde_trial` |
| `display_name` | app `config.ini` 中 `[worker_name].name`；缺失时用 `worker_name` |
| `enabled` | app `config.ini` 中 `[worker_name].enabled`；缺失默认 `True` |
| `sort_order` | 目录名数字前缀；无法解析时用注册表顺序 |
| `default_config_path` | `app_dir/config.ini` 绝对路径 |
| `cwd` | `app_dir` 绝对路径 |

**数据库同步** `upsert_worker_catalog`：

| 场景 | 操作 |
| --- | --- |
| 文件系统有、数据库无 | 插入新记录，默认 `enabled=1, risk_level=normal` |
| 文件系统有、数据库有 | 更新系统字段（worker_name/module/cwd/config_path/enabled/sort_order）；`display_name` 为空时才补默认值 |
| 文件系统无、数据库有 | `enabled` 置 0（不物理删除） |

#### 5.4 配置管理模块（spider_config_manager.py）

受控读取和修改 `trials-spider` 下 Worker 的 `config.ini`，由 API 调用。

**读取流程** `read_worker_config`：

```text
查 worker → 解析 config.ini 路径 → 校验路径边界 → 加载 parser
→ 读取 [worker_name] section → 返回 ConfigItem 列表（含 editable 标记）
```

**修改流程** `update_worker_config`：

```text
1. 校验 worker 存在
2. 校验 section == worker_name（第一阶段只允许改 Worker 专属 section）
3. 校验 key 在 editable_config_keys 白名单中
4. 校验 URL 类 key 需 allow_url_edit=true
5. 校验 path 类 key 需 allow_path_edit=true
6. 校验值类型（thread_count 等必须整数，enabled 必须布尔）
7. 预览修改前后差异
8. 行级替换原始 ini 文本中的 key（保留注释和顺序）
9. 校验更新后文本可被 configparser 解析
10. 备份原文件为 config.ini.yyyymmddHHMMSS.bak
11. 写回原文件
12. 写入 task_spider_config_change 审计记录
13. commit
```

**安全约束**：

- 配置路径必须等于 `spider_root/apps/{app_name}/config.ini`，避免任意路径写入。
- 未登记 key 默认拒绝编辑。
- 不自动新增 key（避免拼写错误写入配置）。
- 行级替换保留原有注释、空行和顺序。

#### 5.5 日志系统设计（logging_config.py）

**双 sink 架构**：

| Sink | 输出 | 过滤 |
| --- | --- | --- |
| 文件 | `logs/YYYYMMDD/trials-runner.log`（每天覆盖，mode=w） | 无过滤，全量写入 |
| 控制台 | `stderr` | `hide_console=True` 时过滤 |

**设计意图**：

- Runner 状态日志输出到控制台，方便运维查看。
- 任务 stdout 日志通过 `logger.bind(hide_console=True)` 只写文件，避免刷屏。
- 文件日志按天组织，当天启动覆盖当天文件。

### 六、仓储层设计

仓储层采用无状态函数风格，所有函数接收 `Session`，不持有连接，不维护状态。

#### 6.1 任务领取仓储（task_claim.py）

| 函数 | 职责 |
| --- | --- |
| `list_pending_execution_ids(limit)` | 查询 pending spider execution ID，按创建时间排序 |
| `claim_execution(execution_id, runner_id)` | 原子领取（同 app 互斥 + 乐观锁） |
| `recover_stale_running_tasks(stale_seconds, limit)` | 恢复心跳超时 running 任务为 failed |

#### 6.2 状态回写仓储（task_reporter.py）

| 函数 | 职责 |
| --- | --- |
| `write_execution_log(...)` | 追加一条执行日志（空内容不落库） |
| `get_next_line_no(execution_id)` | 查询当前最大 line_no + 1 |
| `heartbeat(execution_id)` | 刷新 spider_execution.heartbeat_at + runner 心跳 |
| `report_process_started(...)` | 写入 PID、command、cwd |
| `is_terminate_requested(execution_id)` | 判断 terminate_requested_at 是否非空 |
| `mark_completed(exit_code)` | status=2 + runner 释放 + success_count++ |
| `mark_failed(exit_code, error_message)` | status=3 + runner 释放 + failed_count++ |
| `mark_terminated(exit_code)` | status=4 + runner 释放 + terminated_count++ |

#### 6.3 执行器状态仓储（task_runner.py）

| 函数 | 职责 |
| --- | --- |
| `register_runner_starting(runner_id)` | 写入/更新 starting 状态 + 主机信息 |
| `mark_runner_idle(runner_id)` | 切换 idle 状态 |
| `mark_runner_busy_for_execution(runner_id, execution_id)` | 切换 busy + 写入当前任务快照 + total_claimed_count++ |
| `heartbeat_runner(runner_id, busy)` | 刷新心跳 + 状态 |
| `mark_runner_task_finished(runner_id, status, error_message)` | 释放当前任务 + 累加统计 |
| `mark_runner_stopped(runner_id)` | 状态改为 stopped |
| `mark_runner_error(runner_id, error_message)` | 记录 Runner 级错误 |

#### 6.4 时间工具（time_utils.py）

`now_db()` 返回 UTC naive datetime，与 `trials-web-api` 约定一致，避免时区不一致导致心跳判断错误。

### 七、并发与线程模型

```text
┌──────────────────────────────────────────────────────┐
│                    主线程（主循环）                    │
│  poll_interval 轮询 → 领取任务 → 提交线程池           │
│  刷新 runner 心跳 → 恢复 stale 任务                  │
└──────────────────────────────────────────────────────┘
          │ executor.submit
          ▼
┌──────────────────────────────────────────────────────┐
│              执行线程（_run_task_guarded）             │
│  启动子进程 → 采集 stdout → 写日志 → 收敛状态         │
│  finally: running_tasks.discard(execution_id)        │
└──────────────────────────────────────────────────────┘
          │ _start_task_monitor
          ▼
┌──────────────────────────────────────────────────────┐
│            监控线程（_monitor_task_lifecycle）         │
│  独立心跳 → 检测终止请求 → 通知主线程                │
│  daemon=True，主线程退出时自动结束                    │
└──────────────────────────────────────────────────────┘
```

**线程安全保证**：

- `running_tasks: set[int]` 由 `threading.Lock` 保护。
- 每个线程独立创建 `Session`（`with session_factory() as session`），不共享会话。
- `threading.Event` 用于线程间通知（`monitor_stop_event`、`terminate_requested_event`）。
- 监控线程为 daemon，主线程退出时自动结束。

### 八、安全约束设计

Runner 作为子进程托管者，安全边界至关重要：

| 约束 | 实现 |
| --- | --- |
| 不执行前端命令 | 命令由 `build_safe_process_args` 从 `task_spider_worker` 白名单字段生成 |
| 不拼接 shell 字符串 | 使用 `subprocess.Popen(args=[...])`，不使用 `shell=True` |
| 脚本路径校验 | 必须位于 `spider_root/apps/{app_name}/` 下，防止路径穿越 |
| 同应用互斥 | `claim_execution` 中 `SELECT ... FOR UPDATE` + running 检查 |
| 原子领取 | `UPDATE ... WHERE status=pending`，rowcount=1 才成功 |
| 配置编辑白名单 | 未登记 key 拒绝编辑，URL/path 类需显式开关 |
| 配置路径边界 | 必须等于 `spider_root/apps/{app_name}/config.ini` |
| 子进程环境隔离 | `CREATE_NEW_PROCESS_GROUP` / `start_new_session` |
| 不物理删除 Worker | 文件系统消失的 Worker 仅 `enabled=0` |
| 不自动新增配置 key | 行级替换，缺失 key 报错而非新增 |

### 九、跨平台兼容设计

| 场景 | Windows | Linux |
| --- | --- | --- |
| 进程组创建 | `CREATE_NEW_PROCESS_GROUP` | `start_new_session=True` |
| 优雅终止 | `process.terminate()` | `os.killpg(pid, SIGTERM)` |
| 强制终止 | `process.kill()` | `os.killpg(pid, SIGKILL)` |
| 路径分隔 | `Path.resolve()` 统一处理 | 同左 |
| Python 3.9 兼容 | `_is_relative_to` 手动实现 | 同左 |

### 十、数据库会话设计

```python
engine = create_engine(
    database_url,
    pool_pre_ping=True,   # 长驻进程启用连接预检查，降低 MySQL 断连影响
    future=True,
)
sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False, future=True)
```

**设计要点**：

- `pool_pre_ping=True`：长驻进程防 MySQL 8 小时空闲断连。
- `expire_on_commit=False`：commit 后对象不过期，避免跨 session 访问报错。
- 每次数据库操作独立 `with session_factory() as session`，不共享会话。
- 领取、状态回写等关键操作在函数内 `commit`，调用方无需关心事务。

---

## 总结

### 设计特点

1. **单一职责**：Runner 只做任务消费和子进程托管，不解析定时规则、不暴露 HTTP、不接受前端命令。
2. **数据库协作**：与 `trials-web-api` 通过共享数据库协作，无直接通信，解耦清晰。
3. **安全第一**：命令由白名单字段生成、路径校验防穿越、配置编辑受控、同应用互斥。
4. **最小映射**：ORM 只映射运行所需字段，独立声明式基类，不依赖 Web API 模型。
5. **双线程心跳**：主执行线程 + 监控线程独立心跳，解决无输出时心跳不刷新问题。
6. **优雅恢复**：启动时恢复 stale running 任务，避免 Runner 重启后重复执行。
7. **跨平台**：Windows/Linux 双平台兼容，进程组隔离和终止策略自动适配。
8. **可观测**：Runner 状态、任务状态、执行日志、配置审计全链路可查。

### 关键约定

| 约定 | 说明 |
| --- | --- |
| 任务类型 | Runner 只处理 `task_type="spider_worker"` 的任务 |
| 状态码 | 0=pending, 1=running, 2=completed, 3=failed, 4=terminated |
| Runner 状态 | starting → idle → busy → idle → stopped |
| 时间统一 | `now_db()` 返回 UTC naive datetime |
| 心跳阈值 | `stale_running_seconds`（默认 3600）远大于 `heartbeat_interval`（默认 5） |
| 同应用互斥 | 同一 `app_name` 只允许一个 running 任务 |
| 日志行号 | 每个 execution 内递增，空白行不落库 |
| 配置编辑 | 只允许改 Worker 专属 section，未登记 key 拒绝 |

### 扩展方向

| 方向 | 说明 |
| --- | --- |
| 进度上报 | Worker 输出 `__TRIALS_WORKER_RESULT__` JSON 摘要，Runner 解析写入进度 |
| 进程树终止 | 引入 `psutil` 处理浏览器类 Worker 的子进程树 |
| 日志归档 | `task_execution_log` 增长快，需设计归档或清理策略 |
| 多 Runner 部署 | 不同机器部署 Runner，共享同一数据库，天然支持水平扩展 |
| 文件日志 tail | 补足三方库不走 stdout 的日志，支持下载完整日志 |
| 配置热加载 | 当前重启生效，未来可支持 SIGHUP 重载配置 |
| Worker 版本管理 | `task_spider_worker` 增加 version 字段，支持 Worker 升级回滚 |
