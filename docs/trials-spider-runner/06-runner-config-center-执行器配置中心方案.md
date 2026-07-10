# Runner 配置中心设计方案

## 一、整体目标

当前 `trials-spider-runner` 已经具备执行任务、上报心跳、领取任务和写入执行日志的基础能力，但配置文件仍主要依赖本地 `ini` 文件人工维护。后续如果要在 UI 层修改某个执行器的配置，或者把一套模板快速覆盖到指定执行器，就需要把“执行器本地配置文件”纳入数据库管理。

本方案目标是新增一套 Runner 配置中心能力：

1. `trials-spider-runner` 启动时根据 `runner_id` 和 `spider_root` 扫描目录下的 `ini` 文件，并将配置文件内容写入数据库。
2. `trials-web-api` 提供接口查询、修改指定 `runner_id` 的配置文件内容。
3. 支持配置模板，模板内容可以快速覆盖到某个 `runner_id` 的一个或多个配置文件。
4. `trials-spider-runner` 启动后台线程定期监听数据库中属于自己 `runner_id` 的配置变化，并将新配置安全写回本地 `ini` 文件。
5. 保留完整审计，能追踪配置从本地导入、Web 修改、模板覆盖到 Runner 落盘的全过程。

本方案不改变现有任务执行表的职责，配置中心只负责 Runner 配置文件管理，不负责替代任务执行、调度和日志。

## 二、现有任务表结构分析

当前 `trials-web-api/app/database/models/task` 下已有任务相关表：

| 表名 | 当前职责 | 是否适合承载 Runner 配置中心 |
| --- | --- | --- |
| `task_runner` | 记录执行器唯一标识、运行状态、心跳、当前执行任务、统计计数 | 可扩展少量 Runner 配置扫描状态字段，但不适合存配置文件正文 |
| `task_spider_worker` | 记录 `trials-spider` 中可执行 Worker 的基础信息 | 适合存程序结构信息，但必须按新方案改为相对 `spider_root` 的路径，不再存执行器本机绝对路径 |
| `task_execution` | 记录一次执行任务的主状态 | 不适合。配置管理不应混入执行记录 |
| `task_spider_execution` | 记录 Spider 子进程执行快照、命令、cwd、日志文件等 | 不适合。它是一次执行快照，不是长期配置状态 |
| `task_execution_log` | 记录执行日志 | 不适合 |
| `task_schedule` | 定时任务定义 | 不适合。它只保留任务调度配置 |
| `task_schedule_run` | 定时任务触发记录 | 不适合 |
| `task_scheduler_lock` | Web API 调度锁 | 不适合 |
| `task_spider_config_change` | 记录 Worker 配置修改前后文本 | 可参考，但字段不够。缺少 `runner_id`、配置版本、模板来源、应用状态，不建议继续扩展为主表 |

结论：

1. `task_runner` 需要补充 `spider_root`、`python_executable` 和配置扫描状态字段。
2. `task_spider_worker` 需要按新结构存相对路径，表达统一程序结构，不再表达某台执行器设备的本机绝对路径。
3. 需要新增 Runner 配置文件当前状态表。
4. 需要新增配置模板表。
5. 需要新增 Runner 配置变更审计表。
6. 可保留 `task_spider_config_change` 作为历史兼容表，但新功能不要继续依赖它。

## 三、核心设计原则

### 1. 当前配置与审计分离

配置中心至少需要区分两类数据：

| 数据类型 | 表职责 |
| --- | --- |
| 当前状态 | 某个 `runner_id` 下某个 `ini` 文件当前数据库期望内容、本地最近内容、应用状态 |
| 审计历史 | 每一次导入、修改、模板覆盖、Runner 落盘的前后内容和操作者 |

不要用审计表反推当前配置。当前配置必须有独立主表，否则查询、筛选、同步判断都会变复杂。

### 2. 版本号优先于时间判断

用户提出的思路是：Runner 启动时记录启动时间，Web 修改配置时记录最后修改时间，如果修改时间大于启动时间，就覆盖对应配置文件。

这个思路可以作为辅助判断，但不建议作为主判断。原因是 Runner 离线期间可能发生 Web 修改：

1. Runner 离线。
2. Web 修改数据库配置。
3. Runner 重新启动，此时 `started_at` 晚于配置修改时间。
4. 如果只判断 `last_modified_at > started_at`，Runner 会误认为无需写入本地配置。

推荐主判断为：

```text
config_revision > applied_revision
```

含义：

| 字段 | 含义 |
| --- | --- |
| `config_revision` | 数据库期望配置版本，每次 Web 修改或模板覆盖递增 |
| `applied_revision` | Runner 已成功写入本地文件的版本 |

只要 `config_revision > applied_revision`，Runner 就需要写入本地文件。时间字段用于展示、审计和排查，不作为唯一判断条件。

### 3. Runner 启动时以本地 ini 为启动基线

按最新启动流程，Runner 每次启动都会清空当前 `runner_id` 对应的 ini 配置数据，并重新扫描 `spider_root` 下的本地 `ini` 文件写入数据库。

处理规则：

1. Runner 启动阶段以本地 `ini` 文件作为当前 `runner_id` 的配置基线。
2. 清空范围只限当前 `runner_id` 的 `task_runner_config_file` 数据，不清空模板表和变更审计表。
3. 启动导入后的配置记录统一初始化为 `config_revision = 1`、`applied_revision = 1`、`apply_status = synced`。
4. Runner 启动完成后，Web API 对配置文件的修改继续使用 `config_revision > applied_revision` 作为后续落盘判断。

注意：

1. 该策略简单直接，适合第一版快速落地。
2. 如果后续要求 Runner 离线期间 Web 修改不能在 Runner 重启时丢失，需要把启动导入策略改回增量模式，不再启动时清空当前 `runner_id` 配置数据。

### 4. Worker 路径必须按 `spider_root` 动态解析

每个执行器设备都有一份 `trials-spider` 程序，程序内容和目录结构一致，但部署根目录可能不同。因此任务定义不能绑定某台设备的绝对路径。

新方案明确：

1. `task_spider_worker` 只存 `trials-spider` 内部的相对路径和模块信息。
2. `task_runner` 存当前执行器设备的 `spider_root` 和 `python_executable`。
3. Runner 领取任务后，使用自己的 `spider_root` 拼接 `task_spider_worker` 的相对路径，得到本机实际执行目录。
4. 不考虑旧数据兼容，不再保留“`task_spider_worker.default_config_path/cwd` 存绝对路径”的模式。
5. 历史数据需要按新结构重新初始化，不做旧字段自动转换逻辑。

路径解析公式：

```text
实际执行目录 = task_runner.spider_root + task_spider_worker.relative_cwd
实际配置文件 = task_runner.spider_root + task_spider_worker.relative_config_path
实际 Python = task_runner.python_executable
```

示例：

| 数据来源 | 字段 | 示例值 |
| --- | --- | --- |
| `task_runner` | `spider_root` | `D:\deploy\runner-a\trials-spider` |
| `task_runner` | `python_executable` | `D:\deploy\runner-a\trials-spider\.venv\Scripts\python.exe` |
| `task_spider_worker` | `relative_cwd` | `apps/cde_trial` |
| `task_spider_worker` | `relative_config_path` | `apps/cde_trial/config.ini` |
| `task_spider_worker` | `worker_module` | `apps.cde_trial.workers.7_sponsor.run` |

Runner 解析后：

```text
cwd = D:\deploy\runner-a\trials-spider\apps\cde_trial
config_path = D:\deploy\runner-a\trials-spider\apps\cde_trial\config.ini
command = D:\deploy\runner-a\trials-spider\.venv\Scripts\python.exe -m apps.cde_trial.workers.7_sponsor.run
```

## 四、建议表结构

### 1. 扩展 `task_runner`

建议在现有 `task_runner` 中补充以下字段：

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `spider_root` | `String(500)` | Runner 本次启动使用的 `trials-spider` 根目录 |
| `python_executable` | `String(500)` | Runner 本机执行 Spider Worker 使用的 Python 解释器 |
| `config_scan_status` | `String(32)` | 配置扫描状态：`pending/scanning/success/failed` |
| `config_last_scan_at` | `DateTime` | 最近一次扫描配置文件时间 |
| `config_scan_error` | `Text` | 最近一次扫描失败原因 |

说明：

1. `task_runner.started_at` 继续记录本次启动时间。
2. `spider_root` 放在 `task_runner` 中，便于 Web 侧展示执行器路径和定位配置文件来源。
3. `python_executable` 放在 `task_runner` 中，表示当前执行器设备实际使用的 Python 环境。
4. 扫描状态只表达 Runner 层面的最后扫描结果，不存具体配置内容。

### 2. 重构 `task_spider_worker`

`task_spider_worker` 表达统一的 `trials-spider` 程序结构。由于每个执行器设备的 `trials-spider` 根目录不同，该表不能再存本机绝对路径。

新字段建议：

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | `BigInteger` | 主键 |
| `app_name` | `String(64)` | Spider 应用名，例如 `cde_trial` |
| `worker_name` | `String(128)` | Worker 机器标识 |
| `worker_dir` | `String(128)` | Worker 目录名，例如 `7_sponsor` |
| `worker_module` | `String(255)` | Python 模块路径，例如 `apps.cde_trial.workers.7_sponsor.run` |
| `display_name` | `String(128)` | UI 展示名 |
| `description` | `String(500)` | Worker 说明 |
| `relative_cwd` | `String(500)` | 相对 `spider_root` 的默认执行目录，例如 `apps/cde_trial` |
| `relative_config_path` | `String(500)` | 相对 `spider_root` 的默认配置文件路径，例如 `apps/cde_trial/config.ini` |
| `run_mode` | `String(32)` | 运行模式：`app/worker` |
| `enabled` | `Integer` | 是否允许创建任务 |
| `risk_level` | `String(32)` | 风险等级 |
| `sort_order` | `Integer` | 排序号 |

废弃字段语义：

| 旧字段 | 新处理 |
| --- | --- |
| `cwd` | 不再存绝对路径，按新方案替换为 `relative_cwd` |
| `default_config_path` | 不再存绝对路径，按新方案替换为 `relative_config_path` |

唯一索引建议：

```text
uq_task_spider_worker_app_dir(app_name, worker_dir, is_deleted)
```

普通索引建议：

```text
idx_task_spider_worker_app_enabled(app_name, enabled, sort_order)
idx_task_spider_worker_worker_name(worker_name)
```

任务创建规则：

1. Web API 创建任务时从 `task_spider_worker` 读取 `relative_cwd`、`relative_config_path`、`worker_module`。
2. `task_execution` 和 `task_spider_execution` 中保存这些相对路径快照。
3. Web API 不根据某台 Runner 的 `spider_root` 拼接绝对路径。
4. 具体绝对路径只允许 Runner 在执行任务时解析。

### 3. 新增 `task_runner_config_file`

该表是 Runner 配置中心的核心主表，记录每个 `runner_id` 下每个 `ini` 文件的当前配置状态。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | `BigInteger` | 主键 |
| `runner_id` | `String(128)` | 执行器唯一标识 |
| `spider_root` | `String(500)` | Runner 扫描时的根目录快照 |
| `app_name` | `String(64)` | 应用名，例如 `syn_mysql`、`cde_trial` |
| `worker_id` | `BigInteger` | 可为空，能匹配 `task_spider_worker` 时写入 |
| `worker_name` | `String(128)` | 可为空，Worker 机器标识快照 |
| `config_scope` | `String(32)` | 配置范围：`global/app/worker/unknown` |
| `relative_path` | `String(500)` | 相对 `spider_root` 的路径，作为稳定文件标识 |
| `absolute_path` | `String(500)` | 本机绝对路径快照 |
| `config_name` | `String(128)` | 文件名，例如 `config.ini` |
| `config_text` | `Text` | 数据库期望配置内容 |
| `config_hash` | `String(64)` | `config_text` 的 hash |
| `local_text` | `Text` | Runner 最近一次读取到的本地文件内容 |
| `local_hash` | `String(64)` | `local_text` 的 hash |
| `config_revision` | `Integer` | 数据库期望配置版本，每次 Web 修改或模板覆盖递增 |
| `applied_revision` | `Integer` | Runner 已成功落盘的版本 |
| `apply_status` | `String(32)` | 应用状态：`synced/pending/applying/failed/conflict` |
| `last_loaded_at` | `DateTime` | Runner 最近读取本地文件时间 |
| `last_modified_at` | `DateTime` | Web/API 最近修改数据库期望配置时间 |
| `last_applied_at` | `DateTime` | Runner 最近成功写入本地文件时间 |
| `last_apply_error` | `Text` | 最近写入失败原因 |
| `is_missing` | `Integer` | 最近扫描时本地文件是否已不存在 |

建议唯一索引：

```text
uq_task_runner_config_file_runner_path(runner_id, relative_path)
```

建议普通索引：

```text
idx_task_runner_config_file_runner_status(runner_id, apply_status)
idx_task_runner_config_file_revision(runner_id, config_revision, applied_revision)
idx_task_runner_config_file_app(runner_id, app_name)
idx_task_runner_config_file_worker(worker_id)
```

字段说明：

1. `relative_path` 是业务上最稳定的文件标识，不能只存绝对路径。
2. `absolute_path` 只是快照，用于排查和展示。
3. `config_text` 是数据库希望 Runner 最终写入本地的内容。
4. `local_text` 是 Runner 最近一次从本地读到的实际内容，用于差异对比。
5. `apply_status=conflict` 用于未来处理本地文件被人工改动且数据库也有未应用版本的场景。

### 4. 新增 `task_runner_config_template`

该表存配置模板主信息。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | `BigInteger` | 主键 |
| `template_name` | `String(128)` | 模板名称 |
| `template_description` | `String(500)` | 模板说明 |
| `template_scope` | `String(32)` | 模板范围：`single_file/app/runner` |
| `app_name` | `String(64)` | 可为空，模板适用应用 |
| `enabled` | `Integer` | 是否启用 |
| `created_by` | `BigInteger` | 创建人 |

建议唯一索引：

```text
uq_task_runner_config_template_name(template_name)
```

### 5. 新增 `task_runner_config_template_file`

一个模板可能覆盖一个或多个 `ini` 文件，所以模板正文建议单独拆表。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | `BigInteger` | 主键 |
| `template_id` | `BigInteger` | 模板编号 |
| `relative_path` | `String(500)` | 要覆盖的配置文件相对路径 |
| `config_text` | `Text` | 模板配置内容 |
| `config_hash` | `String(64)` | 模板配置内容 hash |
| `remark` | `String(500)` | 文件说明 |

建议唯一索引：

```text
uq_task_runner_config_template_file_path(template_id, relative_path)
```

设计理由：

1. 单文件模板可以只存一条 `template_file`。
2. 应用级模板可以存多个 `relative_path`，例如 `apps/syn_mysql/config.ini` 和相关 worker 配置。
3. 未来如果 runner 级模板要覆盖多个应用，也可以复用该结构。

### 6. 新增 `task_runner_config_change`

该表记录 Runner 配置中心的完整审计历史。建议不要继续使用 `task_spider_config_change`，避免语义混乱。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | `BigInteger` | 主键 |
| `config_file_id` | `BigInteger` | 对应 `task_runner_config_file.id` |
| `runner_id` | `String(128)` | 执行器唯一标识快照 |
| `relative_path` | `String(500)` | 配置文件相对路径快照 |
| `change_type` | `String(32)` | 变更类型：`runner_import/web_update/template_apply/runner_apply/conflict` |
| `before_text` | `Text` | 修改前内容 |
| `after_text` | `Text` | 修改后内容 |
| `before_revision` | `Integer` | 修改前版本 |
| `after_revision` | `Integer` | 修改后版本 |
| `template_id` | `BigInteger` | 来源模板编号，可为空 |
| `remark` | `String(500)` | 修改说明 |
| `created_by` | `BigInteger` | 操作人，Runner 自动写入时可为空 |

建议索引：

```text
idx_task_runner_config_change_file_created(config_file_id, created_at)
idx_task_runner_config_change_runner_created(runner_id, created_at)
idx_task_runner_config_change_type(change_type)
```

### 7. 可选新增 `task_runner_config_apply_log`

如果希望排查 Runner 写文件失败更加直观，可以新增应用日志表。若前期希望少建表，也可以先把失败原因写入 `task_runner_config_file.last_apply_error` 和 `task_runner_config_change`。

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | `BigInteger` | 主键 |
| `config_file_id` | `BigInteger` | 配置文件编号 |
| `runner_id` | `String(128)` | 执行器 |
| `relative_path` | `String(500)` | 文件相对路径 |
| `target_revision` | `Integer` | 本次尝试应用的版本 |
| `status` | `String(32)` | `success/failed/skipped` |
| `message` | `Text` | 应用说明或失败原因 |

## 五、Runner 启动流程

Runner 启动必须按固定步骤执行启动检查。每个步骤都需要同时写入控制台日志和文件日志，便于部署时直接在控制台确认启动状态，也便于后续根据日志文件排查问题。

Runner 启动时根据自身 `config.ini` 读取：

| 配置项 | 说明 |
| --- | --- |
| `runner_id` | 执行器唯一标识 |
| `runner_name` | 执行器展示名称，可选 |
| `spider_root` | `trials-spider` 根目录 |
| `python_executable` | 执行 spider worker 使用的 Python 解释器 |
| `config_scan_patterns` | 可选，默认扫描 `**/*.ini` |
| `config_poll_interval_seconds` | 配置轮询间隔 |
| `heartbeat_interval_seconds` | 心跳间隔 |
| `database` | Web API 或任务数据库连接配置 |

### 步骤 1：打印 Runner 配置

Runner 读取自身 `config.ini` 后，第一步必须打印配置内容。

日志要求：

1. 控制台打印 `config.ini` 文件路径。
2. 控制台打印 `config.ini` 配置内容。
3. 文件日志记录同样内容。
4. 打印完成后输出“步骤 1 完成：Runner 配置读取成功”。

建议日志格式：

```text
步骤 1: 读取 Runner 配置
配置文件: D:\projects\trials\trials-spider-runner\config.ini
配置内容:
[runner]
runner_id = runner-local-01
spider_root = D:\projects\trials\trials-spider
python_executable = D:\projects\trials\trials-spider\.venv\Scripts\python.exe
步骤 1 完成: Runner 配置读取成功
```

说明：

1. 第一版按完整内容打印，方便部署排查。
2. 如果后续配置中出现密码、Token 等敏感字段，再增加脱敏规则。

### 步骤 2：检查 `spider_root` 和 Python 环境

Runner 必须检查 `spider_root` 目录是否存在，并检查 `python_executable` 指向的 Python 环境是否可用。

检查项：

| 检查项 | 通过条件 | 失败处理 |
| --- | --- | --- |
| `spider_root` 是否配置 | 非空 | 启动失败 |
| `spider_root` 是否存在 | 目录存在 | 启动失败 |
| `spider_root/apps` 是否存在 | 目录存在 | 启动失败 |
| `python_executable` 是否配置 | 非空 | 启动失败 |
| `python_executable` 是否存在 | 文件存在 | 启动失败 |
| Python 是否可执行 | 执行 `python_executable --version` 成功 | 启动失败 |
| Python 是否能进入 spider 工作目录 | 在 `spider_root` 下执行最小命令成功 | 启动失败 |

建议最小命令：

```text
{python_executable} --version
{python_executable} -c "import sys; print(sys.executable)"
```

日志要求：

1. 控制台和文件日志打印 `spider_root` 检查结果。
2. 控制台和文件日志打印 `python_executable` 检查结果。
3. 控制台和文件日志打印 Python 版本。
4. 失败时记录明确失败原因，并停止 Runner 启动。

### 步骤 3：检查数据库连接和任务表

Runner 必须检查数据库连接是否正常，并确认任务运行依赖的表已经存在。

检查项：

| 检查项 | 说明 |
| --- | --- |
| 数据库连接 | 使用 Runner 配置连接任务数据库 |
| `task_runner` | Runner 注册、心跳、状态上报依赖 |
| `task_execution` | 任务主表 |
| `task_spider_execution` | Spider 执行详情表 |
| `task_execution_log` | 任务日志表 |
| `task_spider_worker` | Worker 基础清单 |
| `task_runner_config_file` | Runner 配置文件当前状态表 |
| `task_runner_config_template` | Runner 配置模板表 |
| `task_runner_config_template_file` | Runner 配置模板文件表 |
| `task_runner_config_change` | Runner 配置变更审计表 |

日志要求：

1. 控制台和文件日志打印数据库连接目标。
2. 控制台和文件日志逐表打印存在性检查结果。
3. 任一必需表不存在时，记录缺失表名并停止 Runner 启动。
4. 检查通过后输出“步骤 3 完成：数据库连接和任务表检查通过”。

### 步骤 4：清空当前 Runner 的 ini 配置数据并重新导入

数据库检查通过后，Runner 以本地 `spider_root` 下的 `ini` 文件作为启动时配置来源，重建当前 `runner_id` 的配置文件数据。

处理流程：

1. 更新或注册 `task_runner`：
   - `runner_id`
   - `runner_name`
   - `spider_root`
   - `started_at`
   - `status=starting`
   - `config_scan_status=scanning`
2. 清空当前 `runner_id` 对应的 `task_runner_config_file` 数据。
3. 扫描 `spider_root` 下的 `ini` 文件。
4. 对每个 `ini` 文件读取文本、计算 hash、解析 `app_name/config_scope/worker_name`。
5. 将扫描结果写入 `task_runner_config_file`：
   - `runner_id = 当前 runner_id`
   - `spider_root = 当前 spider_root`
   - `relative_path = 相对 spider_root 的路径`
   - `absolute_path = 本地绝对路径`
   - `config_text = 本地 ini 内容`
   - `config_hash = 本地 ini hash`
   - `local_text = 本地 ini 内容`
   - `local_hash = 本地 ini hash`
   - `config_revision = 1`
   - `applied_revision = 1`
   - `apply_status = synced`
   - `last_loaded_at = now()`
   - `last_applied_at = now()`
   - `is_missing = 0`
6. 写入审计 `task_runner_config_change(change_type=runner_import)`。
7. 更新 `task_runner.config_scan_status=success`、`config_last_scan_at=now()`。

日志要求：

1. 控制台和文件日志打印清空当前 `runner_id` 配置数据的结果。
2. 控制台和文件日志打印扫描到的 `ini` 文件数量。
3. 控制台和文件日志逐个打印导入的 `relative_path`。
4. 导入失败时打印失败文件路径和异常原因。

注意：

1. 该流程按当前要求会在 Runner 每次启动时清空并重建当前 `runner_id` 的 ini 配置数据。
2. 如果未来需要保留 Runner 离线期间 Web 修改但尚未落盘的配置，需要切回“版本号优先”的增量导入策略，避免本地旧文件覆盖数据库新配置。

### 步骤 5：启动完成确认

前四个步骤全部通过后，Runner 才进入可领取任务状态。

处理流程：

1. 更新 `task_runner.status=idle`。
2. 写入首次心跳时间 `last_heartbeat_at=now()`。
3. 启动心跳线程。
4. 启动配置监听线程。
5. 启动任务领取线程。
6. 控制台和文件日志输出启动完成汇总。

建议日志格式：

```text
步骤 5: 启动检查完成
runner_id: runner-local-01
spider_root: D:\projects\trials\trials-spider
python_executable: D:\projects\trials\trials-spider\.venv\Scripts\python.exe
导入 ini 文件数: 18
数据库检查: 通过
Runner 状态: idle
步骤 5 完成: Runner 已启动并开始监听任务
```

## 六、Web API 修改配置流程

### 1. 修改指定 Runner 配置文件

输入：

| 参数 | 说明 |
| --- | --- |
| `runner_id` | 执行器标识 |
| `relative_path` | 配置文件相对路径 |
| `config_text` | 修改后的配置文本 |
| `remark` | 修改说明 |

处理流程：

1. 查询 `task_runner_config_file`。
2. 校验配置文件存在且未删除。
3. 可选：解析 `ini`，校验语法正确。
4. 写入审计 `task_runner_config_change(change_type=web_update)`。
5. 更新主表：
   - `config_text = 新文本`
   - `config_hash = 新 hash`
   - `config_revision = config_revision + 1`
   - `apply_status = pending`
   - `last_modified_at = now()`
6. 返回最新配置状态。

### 2. 使用模板覆盖 Runner 配置

输入：

| 参数 | 说明 |
| --- | --- |
| `runner_id` | 目标执行器 |
| `template_id` | 配置模板 |
| `relative_paths` | 可选，只覆盖模板中的部分文件 |
| `remark` | 覆盖说明 |

处理流程：

1. 查询模板和模板文件列表。
2. 对每个模板文件定位目标 `task_runner_config_file`。
3. 若目标配置不存在，可选择报错或创建记录。建议第一版报错，避免写入不存在的本地路径。
4. 写入审计 `change_type=template_apply`。
5. 更新目标配置：
   - `config_text = template_file.config_text`
   - `config_hash = template_file.config_hash`
   - `config_revision = config_revision + 1`
   - `apply_status = pending`
   - `last_modified_at = now()`

## 七、Runner 定期监听与落盘流程

Runner 启动后台线程，按 `config_poll_interval_seconds` 定期查询：

```text
runner_id = 当前 runner_id
AND (
  config_revision > applied_revision
  OR apply_status IN ('pending', 'failed')
)
```

处理流程：

1. 查询待应用配置列表。
2. 对每个配置尝试设置 `apply_status=applying`。
3. 读取本地当前文件内容并计算 hash。
4. 如果本地文件 hash 与 `local_hash` 不一致，说明有人绕过 Web 改了本地文件：
   - 第一版建议记录 `local_text/local_hash`
   - 若数据库仍有未应用版本，继续以数据库 `config_text` 为准覆盖
   - 可选标记 `conflict`，等待人工确认
5. 写入前创建备份文件，例如：
   - `config.ini.bak.20260710123045`
6. 使用临时文件原子替换：
   - 写入 `config.ini.tmp`
   - flush
   - rename/replace 到 `config.ini`
7. 成功后更新主表：
   - `applied_revision = config_revision`
   - `apply_status = synced`
   - `last_applied_at = now()`
   - `last_apply_error = null`
   - `local_text = config_text`
   - `local_hash = config_hash`
8. 写入审计 `change_type=runner_apply`。
9. 失败时：
   - `apply_status = failed`
   - `last_apply_error = 异常信息`
   - 写入审计或应用日志。

### Runner 运行期日志要求

Runner 启动完成后，以下运行期事件必须同时写入控制台日志和文件日志。

| 事件 | 控制台日志 | 文件日志 | 说明 |
| --- | --- | --- | --- |
| 心跳上报 | 必须打印 | 必须记录 | 每次心跳都打印，不只在异常时打印 |
| 配置监听开始 | 必须打印 | 必须记录 | Runner 启动配置监听线程时打印 |
| 配置监听结果 | 必须打印 | 必须记录 | 每轮发现待应用配置时打印数量；无变化时可打印简洁日志 |
| 配置写入成功 | 必须打印 | 必须记录 | 打印 `relative_path`、`config_revision`、`applied_revision` |
| 配置写入失败 | 必须打印 | 必须记录 | 打印文件路径和异常原因 |
| 任务领取成功 | 必须打印 | 必须记录 | 打印 `execution_id`、任务名称、Worker 信息 |
| 任务启动 | 必须打印 | 必须记录 | 子进程启动前打印命令、cwd、runner_id |
| 任务完成 | 必须打印 | 必须记录 | 打印 `execution_id`、退出码、耗时、成功/失败状态 |
| 任务异常 | 必须打印 | 必须记录 | 打印异常类型、错误信息和必要上下文 |

心跳日志建议格式：

```text
Runner 心跳: runner_id=runner-local-01, status=idle, current_execution_id=-, heartbeat_at=2026-07-10 10:30:00
```

任务启动日志建议格式：

```text
任务启动: execution_id=1024, runner_id=runner-local-01, worker=cde_trial/7_sponsor, cwd=D:\projects\trials\trials-spider\apps\cde_trial
执行命令: D:\projects\trials\trials-spider\.venv\Scripts\python.exe -m apps.cde_trial.workers.7_sponsor.run
```

任务完成日志建议格式：

```text
任务完成: execution_id=1024, runner_id=runner-local-01, exit_code=0, status=success, duration=126s
```

日志落盘要求：

1. Runner 主日志单独写入 `trials-spider-runner/logs/YYYYMMDD/trials-runner.log`。
2. 心跳、配置监听、任务领取、任务启动、任务完成都进入 Runner 主日志。
3. 子进程自身业务日志仍由 `trials-spider` 原有日志体系记录。
4. Runner 不在控制台刷任务执行过程日志，只打印任务启动、停止、完成、失败等状态信息。
5. 文件日志必须使用 `utf-8` 编码，避免中文变成问号。

## 八、配置文件解析与路径识别建议

### 1. 文件扫描范围

默认扫描：

```text
{spider_root}/apps/**/config.ini
{spider_root}/apps/**/*.ini
```

第一版可以只扫描 `apps/**/config.ini`，减少误收集。

### 2. `app_name` 推导

对于路径：

```text
apps/syn_mysql/config.ini
```

推导：

| 字段 | 值 |
| --- | --- |
| `app_name` | `syn_mysql` |
| `config_scope` | `app` |
| `relative_path` | `apps/syn_mysql/config.ini` |

对于未来可能存在的 worker 级配置：

```text
apps/cde_trial/workers/7_sponsor/config.ini
```

推导：

| 字段 | 值 |
| --- | --- |
| `app_name` | `cde_trial` |
| `worker_name` | `7_sponsor` |
| `config_scope` | `worker` |

### 3. 配置校验

Web API 修改配置时建议至少做三类校验：

1. 文本非空。
2. 能被 `configparser` 正常解析。
3. 不允许修改 Runner 本地安全字段，除非后续明确开放。

安全字段示例：

| 字段 | 原因 |
| --- | --- |
| 数据库密码 | 避免 UI 明文泄露或误覆盖 |
| 本地绝对路径 | 不同 Runner 机器路径可能不同 |
| runner_id | 执行器身份不应通过模板覆盖 |

第一版可以先按整文件文本管理，后续再增加“字段级可编辑/不可编辑”能力。

## 九、建议接口清单

### 1. Runner 上报接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/api/admin/task/runners/register` | Runner 启动注册，写入 `runner_id/spider_root/started_at` |
| `POST` | `/api/admin/task/runners/{runnerId}/config-files/import` | Runner 批量上报扫描到的配置文件 |
| `GET` | `/api/admin/task/runners/{runnerId}/config-files/pending` | Runner 轮询待应用配置 |
| `POST` | `/api/admin/task/runners/{runnerId}/config-files/{id}/apply-result` | Runner 上报配置落盘结果 |

### 2. Web 管理接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/admin/task/runner-config-files` | 分页查询 Runner 配置文件 |
| `GET` | `/api/admin/task/runner-config-files/{id}` | 查询配置详情和本地差异 |
| `PUT` | `/api/admin/task/runner-config-files/{id}` | 修改配置正文 |
| `GET` | `/api/admin/task/runner-config-files/{id}/changes` | 查询配置变更历史 |

### 3. 模板接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/admin/task/runner-config-templates` | 查询模板列表 |
| `POST` | `/api/admin/task/runner-config-templates` | 创建模板 |
| `PUT` | `/api/admin/task/runner-config-templates/{id}` | 修改模板 |
| `DELETE` | `/api/admin/task/runner-config-templates/{id}` | 删除或禁用模板 |
| `POST` | `/api/admin/task/runner-config-templates/{id}/apply` | 将模板覆盖到指定 runner |

## 十、与现有任务执行链路的关系

Runner 配置中心不改变以下现有链路：

1. Web API 创建任务仍写入 `task_execution` 和 `task_spider_execution`。
2. Runner 领取任务仍按已有任务表执行。
3. 执行日志仍写入 `task_execution_log`。
4. `task_spider_worker` 仍作为可执行 Worker 清单。

配置中心只影响 Runner 本地 `ini` 文件。配置变更是否影响已经运行中的任务，需要在 Runner 侧明确规则：

| 场景 | 建议 |
| --- | --- |
| Runner 空闲 | 立即应用配置 |
| Runner 正在执行任务 | 可写入文件，但不影响当前已启动子进程；下一次任务生效 |
| 修改的是当前运行任务使用的配置 | UI 提示“当前任务不受影响，下一次执行生效” |

### 任务执行路径解析规则

任务创建和任务执行必须分层处理路径：

| 阶段 | 负责方 | 路径规则 |
| --- | --- | --- |
| Worker 注册 | Web API | 只写入相对路径和模块路径 |
| 创建任务 | Web API | 保存相对路径快照，不拼绝对路径 |
| 领取任务 | Runner | 读取自己的 `spider_root` 和 `python_executable` |
| 执行任务 | Runner | 动态拼接实际 `cwd/config_path` 并启动子进程 |

`task_spider_execution` 建议保存以下快照字段：

| 字段 | 说明 |
| --- | --- |
| `cwd` | 相对 `spider_root` 的执行目录快照，例如 `apps/cde_trial` |
| `config_path` | 相对 `spider_root` 的配置路径快照，例如 `apps/cde_trial/config.ini` |
| `resolved_cwd` | Runner 实际解析后的绝对执行目录 |
| `resolved_config_path` | Runner 实际解析后的绝对配置文件路径 |
| `python_executable` | Runner 本次执行使用的 Python 解释器 |
| `command` | Runner 本次执行命令快照 |

Runner 执行前校验：

1. `resolved_cwd` 必须位于 `spider_root` 内。
2. `resolved_config_path` 必须位于 `spider_root` 内。
3. `resolved_cwd` 必须存在。
4. `resolved_config_path` 必须存在。
5. `python_executable` 必须存在且可执行。

命令生成示例：

```text
resolved_cwd = {spider_root}/apps/cde_trial
resolved_config_path = {spider_root}/apps/cde_trial/config.ini
command = {python_executable} -m apps.cde_trial.workers.7_sponsor.run
```

日志要求：

1. 任务启动日志必须打印相对路径和解析后的绝对路径。
2. 任务完成日志必须打印 `execution_id`、`runner_id`、`exit_code`、耗时。
3. 路径解析失败时，任务必须标记失败，并记录明确错误信息。

## 十一、实施步骤

### 阶段一：数据库模型

1. 扩展 `task_runner`。
2. 重构 `task_spider_worker`，将 `cwd/default_config_path` 绝对路径模式替换为 `relative_cwd/relative_config_path`。
3. 扩展 `task_spider_execution`，保存相对路径快照和 Runner 解析后的绝对路径快照。
4. 新增 `task_runner_config_file`。
5. 新增 `task_runner_config_template`。
6. 新增 `task_runner_config_template_file`。
7. 新增 `task_runner_config_change`。
8. 同步注册模型、生成迁移并升级数据库。
9. 按新结构重新初始化 `task_spider_worker` 数据，不做旧绝对路径兼容。

### 阶段二：Runner 配置扫描

1. Runner 启动时读取并打印自身 `config.ini`。
2. 检查 `spider_root` 目录是否存在。
3. 检查 `python_executable` 是否存在且 Python 环境可执行。
4. 检查数据库连接是否正常。
5. 检查任务和配置中心相关表是否存在。
6. 清空当前 `runner_id` 对应的 ini 配置数据。
7. 扫描 `spider_root` 下的 `ini` 文件并写入数据库。
8. 启动心跳线程，每次心跳同时打印控制台日志和文件日志。
9. 启动配置监听线程，定期轮询待应用配置。
10. 安全写入本地文件并回报结果。
11. 领取任务后按 `spider_root + relative_cwd/relative_config_path` 解析实际执行目录和配置路径。
12. 路径校验通过后启动任务，并打印任务启动日志。
13. 任务结束时打印任务完成日志。

### 阶段三：Web API 管理接口

1. Runner 配置列表。
2. 配置详情与差异对比。
3. 修改配置正文。
4. 配置变更历史。
5. 模板 CRUD。
6. 模板覆盖 Runner 配置。

### 阶段四：前端页面

建议在任务管理下新增：

```text
任务管理
├─ 执行器管理
├─ Worker 管理
├─ 执行记录
├─ 定时任务
├─ Runner 配置
└─ 配置模板
```

页面建议：

| 页面 | 功能 |
| --- | --- |
| Runner 配置 | 按 runner、应用、配置状态筛选配置文件；查看差异；编辑配置；查看历史 |
| 配置模板 | 维护模板；维护模板文件；一键覆盖到指定 runner |

## 十二、风险与控制

| 风险 | 控制方案 |
| --- | --- |
| Runner 离线期间 Web 修改在重启时被本地 ini 覆盖 | 当前启动策略会清空并重建当前 `runner_id` 配置；如需保留离线 Web 修改，后续改为增量导入策略 |
| 本地文件被人工修改 | 保留 `local_text/local_hash`，必要时标记 `conflict` |
| 写文件中断导致配置损坏 | 使用临时文件 + 原子替换 + 备份 |
| 模板覆盖错误 Runner | 覆盖前展示目标 runner、relative_path 和 diff |
| 敏感字段泄露 | 第一版控制接口权限；后续支持字段级脱敏 |
| 配置文件过大 | `ini` 通常较小，使用 `Text` 足够；后续可限制大小 |
| 控制台日志过多 | 心跳和任务状态必须打印，任务执行过程日志不在 Runner 控制台刷屏 |
| 多执行器 `trials-spider` 根目录不同导致任务路径错配 | `task_spider_worker` 只存相对路径，Runner 使用自己的 `spider_root` 动态解析绝对路径 |
| 历史绝对路径数据残留 | 不做兼容逻辑，按新结构重新初始化 `task_spider_worker` 数据 |

## 十三、总结

本方案建议将 Runner 配置中心独立建模，不把配置正文塞进 `task_runner`，也不继续扩展旧的 `task_spider_config_change` 作为主表。

最终结构为：

1. `task_runner` 记录 Runner 生命周期和配置扫描状态。
2. `task_spider_worker` 只记录统一程序结构中的相对路径和模块信息，不再保存执行器本机绝对路径。
3. `task_spider_execution` 保存一次任务的相对路径快照和 Runner 解析后的绝对路径快照。
4. `task_runner_config_file` 记录每个 Runner 下每个配置文件的当前状态。
5. `task_runner_config_template` 和 `task_runner_config_template_file` 记录可复用模板。
6. `task_runner_config_change` 记录完整审计。

按最新启动要求，Runner 启动时会先完整检查自身配置、`spider_root`、Python 环境、数据库连接和任务表，然后清空当前 `runner_id` 的 ini 配置数据并重新导入本地 ini 文件。Runner 启动完成后，Web API 修改配置和 Runner 后台线程落盘仍使用 `config_revision > applied_revision` 判断是否需要写入本地文件。

按最新任务执行要求，Web API 创建任务时只保存 `task_spider_worker` 中的相对路径快照，Runner 领取任务后用自己的 `spider_root` 和 `python_executable` 动态解析实际执行目录、配置文件路径和执行命令。该方案不考虑旧绝对路径数据兼容，历史 `task_spider_worker` 数据应按新结构重新初始化。

Runner 运行期日志必须明确：心跳每次打印，任务启动和任务完成必须打印，配置监听与配置写入也必须打印；这些日志同时进入控制台和文件日志。Runner 控制台不刷任务执行过程日志，只输出启动检查、心跳、任务状态和配置应用状态。
