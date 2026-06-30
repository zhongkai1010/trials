# Trials Runner 全栈开发方案（trials-spider-runner / trials-spider）

## 角色边界

全栈开发工程师负责新增 `trials-spider-runner` 执行器，并对 `trials-spider` 做必要的执行协议适配。Runner 是唯一负责启动、监控、终止 spider 子进程的组件。

`trials-web-api` 只写任务和状态；`trials-web-admin` 只调用 API 展示，不直接接触 spider。

## 总体架构

```text
trials-web-admin
  -> trials-web-api 创建 pending 任务
    -> DB: sys_task / sys_spider_task
      -> trials-spider-runner 领取任务
        -> subprocess 启动 trials-spider
          -> stdout/stderr/logs
        -> trials-spider-runner 写任务状态和日志
  -> trials-web-admin 轮询 progress/logs 展示
```

## 目录建议

建议在仓库根或 `trials-spider` 下新增：

```text
trials-spider-runner/
├── main.py
├── config.py
├── task_claim.py
├── process_manager.py
├── log_collector.py
├── task_reporter.py
└── README.md
```

如果希望 runner 与 spider 共用 Python 环境，也可放在：

```text
trials-spider/runner/
```

第一版建议放 `trials-spider/runner/`，因为它需要了解 spider 应用目录、Python 环境和命令执行方式。

## 模块职责

### main.py

- 常驻循环。
- 读取 runner 配置。
- 控制最大并发数。
- 定时扫描 pending 任务。
- 为每个领取成功的任务启动执行线程或进程。

### config.py

- runner ID。
- 数据库连接配置。
- `trials-spider` 根目录。
- 最大并发数。
- 轮询间隔。
- app/worker 白名单。

### task_claim.py

- 原子领取任务。
- pending -> running。
- 写入 `runner_id`、`heartbeat_at`。
- 防止多个 runner 重复领取同一任务。

### process_manager.py

- 根据 `sys_spider_task` 拼接安全命令。
- 启动 subprocess。
- 保存 PID。
- 等待退出码。
- 支持 terminate。

### log_collector.py

- 读取 stdout/stderr。
- 按行写入 `sys_task_log`。
- 可选 tail spider 自己生成的 log file。

### task_reporter.py

- 更新任务状态、进度、心跳、exit_code、错误信息。
- 标记 completed/failed/terminated。

## 任务领取协议

领取任务必须是原子操作。伪 SQL：

```sql
UPDATE sys_task
SET status = 1,
    start_time = CURRENT_TIMESTAMP,
    updated_at = CURRENT_TIMESTAMP
WHERE id = :task_id
  AND status = 0
  AND is_deleted = 0;
```

更新成功 1 行才表示领取成功。随后更新 `sys_spider_task.runner_id`、`heartbeat_at`。

如果支持多个 runner，扫描流程建议：

1. 查询少量 pending 任务 ID。
2. 对每个 ID 尝试原子领取。
3. 领取成功才启动子进程。

## 命令生成

Runner 必须基于白名单生成命令，不接受前端或数据库中的任意 shell 命令直接执行。

### app 全流程

```bash
cd trials-spider/apps/region
python main.py
```

### 单 Worker

```bash
cd trials-spider/apps/region
python -m workers.1_country_code
```

建议 `sys_spider_task` 保存：

```json
{
  "appName": "region",
  "runMode": "worker",
  "workerName": "country_code",
  "workerDir": "1_country_code",
  "configPath": "trials-spider/apps/region/config.ini"
}
```

Runner 内部映射：

```python
APP_MAP = {
    "region": {
        "cwd": "trials-spider/apps/region",
        "workers": {
            "country_code": "1_country_code",
            "dmfw_mca": "2_dmfw_mca",
        },
    },
}
```

## 子进程启动

推荐捕获 stdout/stderr：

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

每读取一行：

1. 写入 `sys_task_log`。
2. 更新 `heartbeat_at`。
3. 可选解析步骤，更新粗略进度。

## 进度策略

第一版不要追求精确百分比，建议：

| 阶段 | progress |
| --- | --- |
| pending | 0 |
| running | 1 |
| completed | 100 |
| failed | 100 |
| terminated | 100 |

增强版可以解析日志中的 `步骤N:`，估算步骤进度：

```text
步骤1: 加载配置
步骤2: 获取总页数
步骤3: 划分任务范围
```

长期最佳方案是在 `BaseWorker` 增加 progress callback，但这会影响所有 Worker，建议第二阶段再做。

## 日志策略

第一版：

- 捕获 subprocess stdout/stderr。
- 每行写入 `sys_task_log`。
- spider 原有 `logs/*.log` 保留，不作为核心状态来源。

第二版：

- runner 记录 `log_file`。
- UI 支持查看或下载完整日志。
- 可选 tail log file 补充 stdout 不完整的问题。

## 终止任务

终止不能只改数据库状态，runner 要真正停止子进程。

建议流程：

1. API 写 `terminate_requested_at`。
2. runner 心跳循环检查该字段。
3. runner 调用 terminate。
4. 超时未退出则 kill。
5. 更新任务为 `terminated`。

Windows 注意：

- 启动子进程时尽量创建独立进程组。
- 终止时要处理子进程树，避免浏览器/Playwright 子进程残留。

## Runner 主循环伪代码

```python
def main() -> None:
    config = load_runner_config()
    runner_id = config.runner_id
    while True:
        running_count = count_local_running_tasks()
        available = config.max_concurrency - running_count
        if available <= 0:
            sleep(config.poll_interval)
            continue

        task_ids = list_pending_task_ids(limit=available)
        for task_id in task_ids:
            if claim_task(task_id, runner_id):
                start_task_thread(task_id)

        sleep(config.poll_interval)
```

单任务执行伪代码：

```python
def run_task(task_id: int) -> None:
    task = load_spider_task(task_id)
    process = start_process(task)
    report_pid(task_id, process.pid)
    try:
        for line in iter_process_lines(process):
            write_log(task_id, line)
            heartbeat(task_id)
            if is_terminate_requested(task_id):
                terminate_process(process)
                mark_terminated(task_id)
                return
        exit_code = process.wait()
        if exit_code == 0:
            mark_completed(task_id)
        else:
            mark_failed(task_id, f"进程退出码: {exit_code}")
    except Exception as exc:
        terminate_process_if_running(process)
        mark_failed(task_id, str(exc))
```

## 对 trials-spider 的适配建议

第一阶段尽量不改现有 Worker：

- 继续使用 `main.py` 和 `python -m workers.x`。
- 保持现有日志输出。
- Runner 捕获 stdout 即可展示。

第二阶段再增强：

- 在 `BaseWorker` 增加可选 `task_reporter` 或 progress callback。
- `with self.step(...)` 时主动上报当前步骤。
- `make_result` 后输出统一 JSON summary，runner 可解析最终统计。

建议最终输出一行机器可读摘要：

```text
__TRIALS_WORKER_RESULT__ {"ok": true, "total": 100, "inserted": 80, "skipped": 20, "error": 0}
```

这样 runner 不必从普通中文日志里猜最终结果。

## 第一阶段验收

- [ ] runner 能领取 pending 任务。
- [ ] runner 能启动 app 全流程。
- [ ] runner 能启动指定 Worker。
- [ ] runner 能写入 pid、runner_id、heartbeat_at。
- [ ] runner 能把 stdout/stderr 写入 `sys_task_log`。
- [ ] 子进程退出码 0 时标记 completed。
- [ ] 子进程退出码非 0 时标记 failed。
- [ ] API 请求终止后 runner 能停止子进程并标记 terminated。
- [ ] runner 重启后不会重复执行 running 任务，需有超时恢复策略。

## 风险与注意事项

- 不要执行数据库中保存的任意 command；必须白名单生成。
- 不要让 Web API 请求阻塞等待 spider 完成。
- 多 runner 场景必须原子领取任务。
- Windows 下要处理进程树终止。
- 日志表可能增长很快，需要保留策略或定期清理。
- 浏览器类 Worker 失败时可能残留浏览器进程，需要终止进程树。
