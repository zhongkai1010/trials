# trials-spider 项目代码优化分析报告

---

## 一、减少重复代码量

### 1.1 App main.py — 9 个文件 ~85% 重复（约 810 行重复）

**涉及文件：**
`apps/{cde, cde_trial, cfdi, chictr, company, drug, ethic, institution, investigator}/main.py`

每个 main.py 约 98-110 行，其中 ~90 行是同样的逻辑：

```python
# 所有 9 个 main.py 中完全相同的模式
config_path = resolve_config_path(...)
config = load_config(config_path)
logger = setup_app_logger(config)
db_cfg = load_database_config(config)
init_db(db_cfg)
create_tables()
# ... Worker 遍历循环（20 行，字面完全相同）
for section in config.sections():
    if not section.startswith("worker."):
        continue
    name = config.get(section, "name")
    worker_class = WORKER_MAP[name]  # 仅此行有差异
    worker = worker_class(section, config)
    worker.run()
```

**建议：** 提取 `common/runner.py`，提供 `run_standard_pipeline()` 函数，每个 main.py 缩减为 ~15-20 行：

```python
# 重构后
from common.runner import run_standard_pipeline
from apps.xxx.workers import WORKER_LIST

if __name__ == "__main__":
    run_standard_pipeline(WORKER_LIST)
```

---

### 1.2 Worker 样板文件 — 174 个文件 ~1305 行完全重复

**`apps/*/workers/*/__main__.py`**（~87 个，每个 5 行，共 ~435 行）：

```python
from .main import main
if __name__ == "__main__":
    main()
```

**`apps/*/workers/*/main.py`**（~87 个，每个 ~10 行，共 ~870 行）：

```python
from .run import FooWorker
def main():
    worker = FooWorker("section_name", config)
    worker.run()
```

**建议：** 将 `main()` 逻辑移到每个 `run.py` 文件的 `if __name__ == "__main__"` 块末尾，删除所有 `__main__.py` 和 `main.py`。

---

### 1.3 清洗 Worker run.py — 12 个文件 ~74% 样板代码（约 1680 行重复）

**涉及文件：**
`apps/{company, drug, ethic}/workers/{4,5,6,7}_*/run.py`

每个 ~190 行 run.py 中约 **140 行 (74%)** 是相同的样板：

- `_execute_steps` 方法 ~95% 相同
- `_run_thread_fetch` 方法 ~95% 相同
- `load_config` 方法 ~90% 相同

**建议：** 创建泛型 `CleansingWorker(BaseWorker)` 基类，参数化分类、数据库、清理函数：

```python
class CleansingWorker(BaseWorker):
    category: str      # "company", "drug", "ethic"
    repo_class: type   # Repository 类
    clean_func: Callable  # 具体清洗函数
```

**同时发现 4 个 bug：**

| #   | 位置                      | 问题                                                                                                 |
| --- | ------------------------- | ---------------------------------------------------------------------------------------------------- |
| 1   | company/drug cn_eng_mixed | 跳过去重时比较 `clean_name + category`，但 cn_pure 只比较 `clean_name` — 不一致                      |
| 2   | ethic cn_eng_mixed        | 从 `apps.ethic.utils.name_cn_eng_mixed` 导入（分叉的本地版本），而非共享的 `utils.name_cn_eng_mixed` |
| 3   | company/drug vs ethic     | 默认线程数不一致（8 vs 20），无文档说明差异原因                                                      |
| 4   | ethic load_config         | 不输出线程数日志（company/drug 输出）                                                                |

---

## 二、配置方面优化建议

### 2.1 [log] 节 — 12 个文件完全相同（仅 log_filename 不同）

12 个 `config.ini` 中的 `[log]` 节（5 个键值）完全相同。每个文件重复约 12 行，合计约 **144 行重复配置**。

### 2.2 [database] 节 — 9 个文件完全相同

`create_if_not_exists=True`, `use_wal_mode=True`, `busy_timeout_ms=30000` 在所有 9 个应用配置中均相同。合计约 **45 行重复配置**。

### 2.3 [browser] 节 — 6 个文件中 9/10 项相同

合计约 **60 行重复配置**。

**建议：** 引入 `base.ini` 继承机制：

```ini
; base.ini — 在 common/ 下
[log]
log_level = INFO
log_rotation = 10 MB
log_retention = 7 days
log_to_console = True

[database]
create_if_not_exists = True
use_wal_mode = True
busy_timeout_ms = 30000

[browser]
headless = True
slow_mo = 0
...
```

每个 app 的 `config.ini` 只需指定差异部分：

```ini
[DEFAULT]
inherit = ../../common/base.ini

[log]
log_filename = cde  ; 唯一的差异项
```

**预估节省：** 约 **150 行配置代码**。

---

### 2.4 发现的配置 bug

| #   | 位置                             | 问题                                                        |
| --- | -------------------------------- | ----------------------------------------------------------- |
| 1   | `apps/institution/config.ini:41` | `log_filename = ctr.log` 是复制粘贴错误，应为 `institution` |
| 2   | `apps/region/config.ini`         | 注释中仍引用 `apps/ctr` 目录                                |
| 3   | `apps/medicool/config.ini`       | **空文件**，缺少完整配置                                    |

---

## 三、日志方面优化建议

### 3.1 严重问题：`exception()` 零使用，80 处 `exc_info=True`

所有 100+ 个 worker run.py 文件全都使用 `self.logger.error(..., exc_info=True)`，没有一处调用 `self.logger.exception()`。

唯一正确使用 `exception()` 的是 `common/base_worker.py`（3 处）。

```python
# 当前写法（80 处）
self.logger.error("写入失败: %s", exc, exc_info=True)

# 应改为
self.logger.exception("写入失败: %s", exc)
```

### 3.2 日志级别使用严重失衡

| 级别      | 使用量       | 评估                                                             |
| --------- | ------------ | ---------------------------------------------------------------- |
| `info`    | 710 次 (91%) | **严重过量** — 大量应当用 `debug` 或 `warning` 的日志用了 `info` |
| `debug`   | 1 次 (<0.1%) | **严重缺失** — 仅有 `cde/workers/9_problem/run.py:253` 一处      |
| `success` | 0 次         | 方法存在但完全未使用 — `common/log.py:118-120` 已提供方法        |
| `warning` | 22 次 (3%)   | 偏少 — 可恢复异常、降级行为应有更多 warning                      |
| `error`   | 43 次 (6%)   | 基本合理                                                         |

**具体建议：**

- per-page、per-row、per-task 的进度日志降为 `debug()`，生产环境默认 `INFO` 自动过滤
- 跳过 worker、提前退出等降级行为改用 `warning()`
- Worker 完成、关键步骤成功等节点改用 `success()`

典型案例：

```python
# apps/region/workers/2_dmfw_mca/run.py:87-89 — 应该用 warning
self.logger.info("  当日目录已存在: %s", download_dir)
self.logger.info("  跳过本次采集任务")

# apps/cfdi/workers/7_parser/run.py:124-128 — 应该用 warning
self.logger.info(
    "  cfdi_institution 中 is_update=1 且 is_deleted=0 的数量为 %d，大于 0，跳过本 worker",
    pending_count,
)
```

### 3.3 格式化风格混用

| 风格        | 使用位置                                                      |
| ----------- | ------------------------------------------------------------- |
| `%s` / `%d` | 所有 worker run.py                                            |
| `{}`        | `common/base_worker.py` 的 `run()` 方法                       |
| f-string    | `apps/cde_trial/main.py` 第 40、96 行（唯一的 f-string 用法） |

虽然 `common/log.py` 的 `_emit()` 方法（92-104 行）兼容两种风格，但混用会导致维护负担。

**建议：** 统一为 `{}` 风格（更 Pythonic，与 loguru 原生行为一致）。

### 3.4 main.py 日志初始化顺序 bug

`apps/cde/main.py` 第 60-65 行：数据库在 logger 初始化之前就已初始化，导致数据库错误无法通过 logger 记录。

```python
# 当前顺序（错误）
db_cfg = load_database_config(config)     # 第 60 行
init_db(db_cfg)                            # 第 61 行
create_tables()                            # 第 62 行
app_name = config.get(...)                 # 第 64 行
logger = setup_app_logger(config)          # 第 65 行 ← 太晚了

# 应改为：logger 初始化放在数据库前面
```

### 3.5 无 print() 泄漏（优秀）

全量搜索 worker run.py 中 `print()` 调用返回 0 条 — 所有输出均通过 logger。worker 间 logger 传递模式一致，均正确将 logger 作为参数传递给静态方法。

---

## 四、优化优先级总览

### 高优先级（影响正确性与可维护性）

| #   | 类别 | 优化项                                          | 影响范围 |
| --- | ---- | ----------------------------------------------- | -------- |
| 1   | 配置 | 修复 `institution/config.ini` log_filename 错误 | 1 文件   |
| 2   | 配置 | 修复 `medicool/config.ini` 空文件               | 1 文件   |
| 3   | 日志 | `apps/cde/main.py` logger 初始化顺序修复        | 1 文件   |
| 4   | 代码 | 修复清洗 worker 的 4 个一致性问题               | 12 文件  |
| 5   | 日志 | 80 处 `exc_info=True` → `exception()`           | ~80 处   |

### 中优先级（显著减少代码量）

| #   | 类别 | 优化项                                  | 预计减少            |
| --- | ---- | --------------------------------------- | ------------------- |
| 6   | 代码 | 提取 `common/runner.py` 统一 main.py    | ~810 行             |
| 7   | 代码 | 删除 `__main__.py` + `main.py` 样板文件 | ~1305 行 / 174 文件 |
| 8   | 代码 | 泛型 `CleansingWorker` 基类             | ~1680 行            |
| 9   | 配置 | 引入 `base.ini` 继承                    | ~150 行             |

### 低优先级（改善质量与一致性）

| #   | 类别 | 优化项                                         |
| --- | ---- | ---------------------------------------------- |
| 10  | 日志 | 日志级别重新分配（info→debug/warning/success） |
| 11  | 日志 | 统一格式化风格为 `{}`                          |
| 12  | 日志 | 统一 main.py 分隔线风格                        |
| 13  | 配置 | 修复 `region/config.ini` 注释错误              |

---

## 五、汇总

| 维度     | 发现的问题                                                       | 预计优化收益                                        |
| -------- | ---------------------------------------------------------------- | --------------------------------------------------- |
| 重复代码 | main.py 85% 重复、174 个样板文件、清洗 worker 74% 重复           | 消除约 **3800 行**重复代码，删除 **174 个**样板文件 |
| 配置     | 12 个 config.ini 大量复制粘贴、3 个 bug                          | 节省约 **150 行**配置，修复 3 个配置错误            |
| 日志     | exception() 零使用、级别严重失衡、格式化混用、1 个初始化顺序 bug | ~80 处写法统一，日志可读性和可调试性显著提升        |

**共计发现 7 个 bug，建议 13 项优化措施。**
