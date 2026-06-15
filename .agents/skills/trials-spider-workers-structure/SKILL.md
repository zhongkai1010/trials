---
name: trials-spider-workers-structure
description: trials-spider Worker 开发规范。创建或修改 apps/*/workers/* 时必须遵循。涵盖目录结构、BaseWorker 继承、Config、步骤编排、多线程、浏览器隔离、抽象边界、数据库写入安全、workers 注册与应用 main 编排。
---

# trials-spider Worker 开发规范

本 Skill 定义所有 `apps/*/workers/*` 的统一结构。参考实现：

- `apps/region` — 单应用、少量 Worker
- `apps/cde` — 多 Worker、分页抓取
- `apps/chictr` / `apps/investigator` / `apps/institution` — 已迁移至 `BaseWorker` + `database` Repository

数据库读写见 [trials-spider-sqlite](../trials-spider-sqlite/SKILL.md)（`database` 包，禁止 `apps/*/database/`）。

***

## Quick start

| 项    | 规范                                                                |
| ---- | ----------------------------------------------------------------- |
| 目录   | `1_scraper`、`2_download` … 数字前缀表示执行顺序                             |
| 核心文件 | `run.py`（Config + Worker 类 + `if __name__ == "__main__"` 入口），**无特殊情况不单独创建 `main.py`**     |
| 禁止   | `task.py`、`def run()` 兼容函数、`apps/*/database/`、独立 `_XxxPageTask` 类 |
| 步骤   | `with self.step(n, desc)` 记录步骤与分隔线                                |
| 并发   | `split_task_ranges` + `run_thread_pool` + Worker `@staticmethod`  |
| 抽象   | 不引入中间基类；公共能力复用 `BaseWorker` + `utils/` 纯函数 + `Repository`         |
| 浏览器  | 每线程独立 browser；`try/finally` 确保释放；线程内复用 context/page               |
| 写入   | 分批提交 + 逐条回退；单批异常不丢整批数据                                            |

***

## 一、目录与文件结构

```
apps/<app>/workers/
├── __init__.py              # importlib 注册，导出 XxxWorker
├── 1_country_code/
│   ├── __init__.py          # from .run import XxxWorker, XxxConfig
│   ├── __main__.py          # 可选：python -m workers.1_country_code
│   └── run.py               # ★ Config dataclass + Worker(BaseWorker) + 入口
└── 2_xxx/
    └── ...
```

**不再创建** `task.py`。多线程逻辑放在 Worker 的 `@staticmethod`（如 `_process_range`）中。

### 单独运行入口

每个 Worker 的 `run.py` 末尾直接写入口，**无需单独创建 `main.py`**：

```python
# run.py 末尾

if __name__ == "__main__":
    XxxWorker.main()
```

`BaseWorker.main()` 会：`load_runtime` → 构造实例 → `run()`（打启动/汇总日志）→ `execute()`。

仅在 Worker 需要额外初始化逻辑（如预下载依赖、动态注册钩子等**特殊场景**）时才考虑单独 `main.py`，否则一律在 `run.py` 末尾写入口。

### run.py — Config + Worker

文件自上而下：

1. **imports**（`common.*`、`database.*`、应用 `utils` 解析模块等）
2. **`@dataclass class XxxConfig`**（继承 `DatabaseConfig` / `BrowserConfig` 等）
3. **`class XxxWorker(BaseWorker)`** — `SECTION`、`load_config()`、`execute()`、`_execute_steps()` 及静态辅助方法

`run.py` 中**只有一个 Worker 类**（不要另起 `_XxxPageTask` 等独立类）。

### 中文注释与审查说明

修改 `apps/*/workers/*/run.py` 时，模块 docstring、类 docstring、函数 docstring、`with self.step(...)` 步骤描述、日志文本、`# region` 标题和普通注释默认使用中文；除非第三方 API、固定英文术语或协议字段要求英文，不要无故把原有中文说明改成英文。

**`run.py`** **文件中的** **`if`** **判断、`for`** **循环、函数调用必须加单行中文注释**，说明业务意图而非翻译代码：

```python
# run.py 中的注释示例

def _execute_steps(self) -> Dict[str, Any]:
    with self.step(1, "加载配置"):
        cfg = self.load_config_safe()

    with self.step(2, "统计待处理记录"):
        # 只处理非人工录入的自动采集记录
        total_rows = repo.count_candidates(category="cn_pure", is_manual=0)
        if total_rows <= 0:                        # 无待处理记录，直接返回
            return self.empty_result(ok=True)

    with self.step(3, "划分任务"):
        task_ranges = self.split_task_ranges(total_rows, cfg.thread_count)

    with self.step(4, "多线程清洗"):
        # 每个线程独立处理一段 ID 范围的记录
        results = self._run_thread_fetch(cfg, task_ranges)

    with self.step(5, "汇总", end_division=False):
        agg = self.aggregate_thread_results(results)
        total = agg["inserted"] + agg["skipped"] + agg["error"]

    return self.make_result(total, agg["inserted"], agg["skipped"], agg["error"])


@staticmethod
def _process_range(start_idx, end_idx, thread_id, cfg, logger):
    for row in rows:                               # 逐条处理当前分片内的记录
        clean_name = clean_cn_pure_name(row["name"])  # 调用清洗函数
        if not clean_name:                         # 清洗后为空则跳过
            stats["skipped"] += 1
            continue
        repo.upsert(name=row["name"], clean_name=clean_name)  # 写入清洗结果
        stats["inserted"] += 1
```

注释应解释“为什么这样做 / 这一段负责什么业务”，不要只翻译下一行代码。尤其关注：跨库读写、id-window/keyset 分页、批量提交、写锁、重试、跳过人工记录、统计口径、清洗规则分支等审查重点。

### `__init__.py`（worker 子包）

```python
"""受理品种目录 worker 包."""

from .run import AcceptWorker, AcceptConfig

__all__ = ["AcceptWorker", "AcceptConfig"]
```

***

## 二、禁止模式（迁移后不得回退）

### 1. `def run(section, config, logger)` 兼容入口

```python
# ❌
def run(section, config, logger=None) -> Dict[str, Any]:
    return worker_run(...)
```

```python
# ✅
# run.py 末尾
if __name__ == "__main__":
    CountryCodeWorker.main()
# 应用 main.py 批量编排
worker = CountryCodeWorker(config, logger)
result = worker.execute()
```

### 2. 独立 `task.py` / `_XxxPageTask` 类

```python
# ❌ workers/2_download/task.py
class _DownloadTask:
    @staticmethod
    def process_range(...): ...
```

```python
# ✅ run.py 内
class DownloadWorker(BaseWorker):
    @staticmethod
    def _process_range(start_index, end_index, thread_id, cfg, logger, file_list):
        ...
```

### 3. `_Holder` 间接提交线程任务

```python
# ❌
holder.cls = _AcceptPageTask
executor.submit(holder.cls.process_range, ...)
```

```python
# ✅
executor.submit(AcceptWorker._process_page_range, start, end + 1, idx, cfg, target_url, self.logger)
```

### 4. 独立 `_load_xxx_config()` 函数

配置加载逻辑**直接写在** `load_config()` 内，不经过模块级 `_load_xxx_config`。

### 5. `apps/<app>/utils/config.py` 按 worker 拆加载函数

已迁移应用：各 worker 在 `run.py` 的 `load_config()` 内联读取 `config.ini` 节点，**不要**恢复 `load_scraper_config` 等跨 worker 配置函数。

### 6. `apps/<app>/database/` 表 CRUD

一律使用 `database.repositories.*`（见 sqlite Skill）。

***

## 三、命名约定

| 目录名              | Worker 类             | Config 类             | `SECTION`        |
| ---------------- | -------------------- | -------------------- | ---------------- |
| `1_country_code` | `CountryCodeWorker`  | `CountryCodeConfig`  | `"country_code"` |
| `3_parser`       | `ParserWorker`       | `ParserConfig`       | `"parser"`       |
| `6_consultation` | `ConsultationWorker` | `ConsultationConfig` | `"consultation"` |

- 目录：`数字_小写下划线`
- 类名：去掉数字前缀 → PascalCase + `Worker` / `Config`
- `SECTION` = 去掉数字前缀的下划线名（与 `config.ini` 节点一致）

***

## 四、Config dataclass

直接继承 `DatabaseConfig`、`BrowserConfig`（按需），**不做**应用级共享 Config 基类包装。

```python
from dataclasses import asdict, dataclass
from typing import ClassVar

from common.browser import BrowserConfig, load_browser_config
from common.config import DatabaseConfig, load_database_config


@dataclass
class ConsultationConfig(BrowserConfig, DatabaseConfig):
    """[consultation] 沟通交流配置。"""

    name: str = ""
    log_filename: str = ""
    enabled: bool = True
    target_url: str = ""
    thread_count: int = 5
    max_pages: int = -1
```

- 所有字段必须有默认值
- 标配：`name`、`enabled`、`log_filename`
- 按需：`target_url`、`thread_count`、`download_dir` 等

***

## 五、Worker 类核心方法

### `SECTION`

```python
class ConsultationWorker(BaseWorker):
    SECTION: ClassVar[str] = "consultation"
```

类文档字符串与 `SECTION` 之间保留一空行（PEP8）。

### `load_config()`

```python
def load_config(self) -> Any:
    """加载 consultation 节点配置。

    Returns:
        解析后的 ConsultationConfig 实例。
    """
    db_cfg = load_database_config(self.config, self.logger)
    browser_cfg = load_browser_config(self.config, self.logger)
    sec = "consultation"
    name = self.config.get(sec, "name", fallback="沟通交流")
    # ...
    if self.logger:
        self.logger.info("  任务名称: %s", name)
    return ConsultationConfig(
        **asdict(db_cfg),
        **asdict(browser_cfg),
        name=name,
        # ...
    )
```

### `execute()` / `_execute_steps()`

```python
def execute(self) -> Dict[str, Any]:
    """执行全流程。

    Returns:
        标准结果 dict；步骤中止时返回空结果。
    """
    try:
        return self._execute_steps()
    except STEP_ABORT_EXCEPTIONS:
        return self.empty_result()

def _execute_steps(self) -> Dict[str, Any]:
    with self.step(1, "加载配置和初始化"):
        cfg = self.load_config_safe()
        target_url = self.require_str(cfg.target_url, "target_url")

    with self.step(2, "获取总页数"):
        # ...
        if pages_to_process <= 0:
            return self.empty_result(ok=True)

    with self.step(3, "划分任务范围"):
        task_ranges = self.split_task_ranges(pages_to_process, cfg.thread_count, start_index=1)

    with self.step(4, "多线程分页抓取"):
        results = self._run_thread_fetch(cfg, target_url, task_ranges)

    with self.step(5, "汇总结果", end_division=False):
        agg = self.aggregate_thread_results(results)
        total = agg["inserted"] + agg["skipped"] + agg["error"]

    return self.make_result(total, agg["inserted"], agg["skipped"], agg["error"])
```

**步骤编排**：

- 使用 **`with self.step(n, "描述")`**（由 `BaseWorker` 输出 `步骤N:` 与分隔线）
- 最后一步常设 `end_division=False`
- 长方法内可用 `# region` / `# endregion` **仅作 IDE 折叠**，不替代 `self.step()`
- `load_config_safe()`、`require_str()`、`empty_result()`、`make_result()`、`on_step_error()` 来自基类

### 多线程：`_run_thread_fetch` + 静态方法

```python
def _run_thread_fetch(self, cfg, target_url, task_ranges):
    def _submit(executor, idx, rng):
        start, end = rng
        return executor.submit(
            ConsultationWorker._process_page_range,
            start,
            end + 1,
            idx,
            cfg,
            target_url,
            self.logger,
        )

    return self.run_thread_pool(task_ranges, _submit, cfg.thread_count)
```

**`_process_page_range`** **推荐参数顺序**（页码类任务）：

```python
@staticmethod
def _process_page_range(
    start_page: int,      # 起始（含）
    end_page: int,        # 结束（不含）
    thread_id: int,
    cfg,
    target_url: str,
    logger: logging.Logger,
) -> Dict[str, int]:
    ...
```

文件索引类任务可用 `(start_index, end_index, thread_id, cfg, logger, file_list)` 等，但保持项目内同类型 Worker 一致。

**数据库静态辅助**（示例）：

```python
@staticmethod
def _upsert_batch(cfg, records, logger, is_sync=0):
    init_db(db_path=cfg.database_path)
    with get_session_local()() as session:
        repo = SomeRepository(session)
        return repo.upsert_batch(records, is_sync=is_sync)
```

跨库路径用 `session_scope(cfg.other_db_path)`（见 sqlite Skill）。

### 多阶段 Worker（如 chemical\_drug）

每个阶段一个 `_run_xxx_fetch` + 对应 `@staticmethod _process_xxx_range`，均通过 `XxxWorker._method` 提交。

### 浏览器 Worker 的线程隔离

涉及 Playwright / Selenium 的 Worker 必须遵守 **线程级浏览器隔离**：

- 每个线程在 `_process_xxx` 内部独立创建、使用、销毁自己的 browser 实例
- **禁止**跨线程共享 browser 对象 — browser 进程崩溃会导致共享它的所有线程失败
- 线程内可复用 `context` 和 `page`（多个 row 共用同一个 `page`，通过 `page.goto()` 切换 URL）
- browser / context / page 生命周期用 `try/finally` 确保释放

```python
@staticmethod
def _process_range(start_idx, end_idx, thread_id, cfg, logger, ...):
    with sync_playwright() as playwright:
        browser = create_browser(playwright, cfg)
        try:
            context = create_browser_context(browser, cfg)
            try:
                page = create_browser_page(context)
                try:
                    for row in rows:
                        page.goto(url, wait_until="commit", timeout=5000)
                        # 处理页面内容 ...
                finally:
                    page.close()
            finally:
                context.close()
        finally:
            browser.close()
```

**加载策略建议**：若只需 `<title>` 等早期就绪内容，用 `wait_until="commit"` + `timeout=5000` 替代 `domcontentloaded`；对不稳定页面增加 1 次重试。

***

## 六、config.ini

每个 worker 一节，节点名 = `SECTION`：

```ini
[consultation]
name = 沟通交流
enabled = True
log_filename = cde_consultation.log
target_url = https://...
thread_count = 5
```

公共节点：`[main]`、`[log]`、`[database]`、`[browser]`（及应用特有节如 `[chictr]`）。

***

## 七、workers/__init__.py 注册

数字目录名不能 `import 1_scraper`，用 `importlib`：

```python
import sys
from importlib import import_module

_WORKER_DIRS = {"parser": "3_parser", ...}
_WORKER_CLASSES = {"parser": "ParserWorker", ...}


def _get_worker(name: str):
    new_dir = _WORKER_DIRS[name]
    class_name = _WORKER_CLASSES[name]
    pkg = __name__  # 在 apps/chictr 下运行为 "workers"；包安装后为 "apps.chictr.workers"
    module = import_module(f".{new_dir}", package=pkg)
    sys.modules[f"{pkg}.{name}"] = module
    sys.modules[f"{pkg}.{new_dir}"] = module
    return getattr(module, class_name)


ParserWorker = _get_worker("parser")
__all__ = ["ParserWorker", ...]
```

CDE 等从仓库根以包运行时应写 **`package="apps.cde.workers"`**（完整包路径），与当前应用的 `__name__` 保持一致。

新增 worker 必须同步更新 `_WORKER_DIRS`、`_WORKER_CLASSES`、`__all__`。

***

## 八、应用 main.py 编排

```python
import database.models  # noqa: F401 — 注册 ORM 表

from database.base import create_tables, init_db
from workers import ParserWorker, ScraperWorker, ...

_WORKER_CLASSES = [ScraperWorker, ParserWorker, ...]


def main():
    config = load_config(config_path)
    db_cfg = load_database_config(config, logger)
    init_db(db_path=db_cfg.database_path)
    create_tables()

    for worker_cls in _WORKER_CLASSES:
        section = worker_cls.SECTION
        if not config.getboolean(section, "enabled", fallback=True):
            continue
        worker = worker_cls(config, logger)
        result = worker.execute()  # 注意：批量跑用 execute()，不是 main()
```

单独调试某个 worker：在 `apps/<app>` 下 `python -m workers.3_parser` 或 `python workers/3_parser/run.py`。

***

## 九、应用层 `utils/` 辅助模块

纯业务逻辑（解析 HTML、名称清洗、文件处理等）放在 `apps/<app>/utils/`，**不要**放在 worker 目录或 `task.py`。

```python
# apps/region/workers/1_country_code/run.py
from apps.region.utils.parser_country_code import parse_html_to_list

# apps/chictr 下自 apps/chictr 运行时
from utils.parser_details import parse_from_html
```

规则：

- 模块名与 worker 语义对应（`parser_details.py`、`cn_match.py`）
- **不含**线程池、`split_task_ranges`、`with self.step` 编排
- **不含**裸 SQL；数据库走 Repository

***

## 十、抽象边界与代码组织原则

### 10.1 Worker 文件自包含

**原则**：一个 `run.py` 应能让人从头到尾读懂该业务流程的完整实现。所有配置加载、步骤编排、多线程调度、数据写入均在同一文件中可见，避免引入中间基类将逻辑分散到多个层级。

```
✅ 当前正确做法：
  run.py 包含 Config + Worker（含 _execute_steps、_run_thread_fetch、_process_range）

❌ 避免的做法：
  抽取 CategoryCleansingWorker(BaseWorker) → 步骤编排移到基类 → 子类只有 15 行
  抽取 SourceExtractWorker(BaseWorker)     → 子类中看不到完整的读取→处理→写入流程
```

### 10.2 抽象边界判断标准

| 适合抽象                                     | 不适合抽象                       |
| ---------------------------------------- | --------------------------- |
| 纯数据处理函数（输入→输出，无副作用）                      | Worker 中间基类（涉及生命周期、配置、步骤编排） |
| 数据库访问层（Repository）                       | 相似但不完全相同的业务逻辑               |
| 配置基类（`DatabaseConfig`、`BrowserConfig` 等） | 处于验证期的清洗/匹配规则               |
| **已稳定运行 ≥ 3 个版本且未发生结构性变更的逻辑**            | **仍在随验证结果调整的逻辑**            |

### 10.3 分阶段抽象流程

```
阶段 A：各 Worker 独立演进（当前阶段）
  → 每个 Worker 自包含，允许独立修改

阶段 B：识别稳定模式
  → 连续 3 个版本中未发生结构性变更的 Worker 组，标记为"已稳定"

阶段 C：谨慎抽象
  → 仅对"已稳定"的 Worker 组提炼公共能力
  → 抽象后运行全量 Pipeline 验证结果一致
```

### 10.4 当前抽象层级定位

| 层级                       | 内容                                                                             | 状态            |
| ------------------------ | ------------------------------------------------------------------------------ | ------------- |
| `BaseWorker`             | 生命周期、`step()`、`split_task_ranges`、`run_thread_pool`、`aggregate_thread_results` | **已稳定，可继承**   |
| `common/` 工具             | `normalize_name`、`classify_name`、`load_database_config`、`load_browser_config`  | **已稳定，可直接调用** |
| `apps/<app>/utils/`      | 名称清洗、解析、匹配等纯函数                                                                 | **已稳定，可复用**   |
| `database/repositories/` | 表级 CRUD、upsert、批量写入                                                            | **已稳定，可注入**   |

**不新增** `CategoryCleansingWorker`、`SourceExtractWorker` 等中间基类。当前 `BaseWorker` + `utils/` + `Repository` 三层抽象已足够覆盖所有 Worker 的公共能力需求。

### 10.5 代码重复 vs 过度抽象的权衡

当多个 Worker 出现结构相似时，优先保持独立而非立刻抽取基类：

| 场景                       | 做法                                                   |
| ------------------------ | ---------------------------------------------------- |
| 几个 Worker 的清洗函数不同但步骤编排相同 | 保持独立文件；步骤编排的重复是**可接受的**（每个文件独立可读）                    |
| 多个 Worker 用到完全相同的配置加载逻辑  | 已在 `common/config.py` 中提供 `load_database_config` 等复用 |
| 多个 Worker 需要相同的线程池模式     | 已在 `BaseWorker.run_thread_pool` 中提供                  |

***

## 十一、日志与异常

- 步骤详情：`self.logger.info("  ...")`（两空格缩进）
- 单独运行时的启动/汇总/结束：由 `BaseWorker.run()` 统一输出
- 步骤内可预期失败：抛 `ValidationError` / `DatabaseError` / `ScrapeError` 等 `WorkerError` 子类
- `execute()` 捕获 `STEP_ABORT_EXCEPTIONS` 返回 `empty_result()`
- 多线程 future 异常由 `run_thread_pool` 记入 `error` 计数

日志格式沿用 `common.worker` / `BaseWorker` 的现有输出风格；若项目后续新增独立日志 Skill，再在此处补充链接。

### 数据库写入安全

批量写入必须防止因单批异常导致整批数据丢失：

- **分批提交**：将全量记录拆分为小批次（upsert 推荐 500-1000，纯 insert 推荐 200-500），每批独立提交
- **逐条回退**：单批失败时，对该批记录逐条重试，确保仅脏数据丢失而非整批
- **失败追溯**：记录失败条目的关键字段（如 `name`、`source`）到日志，便于人工排查

```python
@staticmethod
def _safe_batch_upsert(repo, records, batch_size=500):
    """分批 upsert，单批失败不影响其他批次。"""
    total_written, total_failed = 0, 0
    failed_records = []

    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        try:
            total_written += repo.batch_upsert(batch)
        except Exception:
            logger.warning("  批次 [%d:%d] 写入失败，回退逐条重试", i, i + len(batch))
            for record in batch:
                try:
                    repo.batch_upsert([record])
                    total_written += 1
                except Exception:
                    total_failed += 1
                    failed_records.append(record.get("name", ""))

    return total_written, total_failed, failed_records
```

**批量大小参考**：

| 场景                | 推荐批量      | 原因                               |
| ----------------- | --------- | -------------------------------- |
| `upsert`（按唯一键）    | 500-1000  | 需 `SELECT` 预加载，过大 batch 导致内存膨胀   |
| `update`（按条件批量同值） | 2000-5000 | 无冲突检测，纯写入；但 SQLite 单事务过大有锁风险     |
| `insert`（纯追加）     | 200-500   | 每条独立，无预加载；`executemany` SQL 长度有限 |
| 涉及 JSON 合并的更新     | 逐条        | 逻辑复杂，批量无收益                       |

***

## 十二、新 Worker 检查清单

| 检查项     | 要求                                                                                 |
| ------- | ---------------------------------------------------------------------------------- |
| 文件      | 仅有 `run.py` + `__init__.py`（可选 `__main__.py`），**无** `task.py`、**无** `main.py`（无特殊情况时）          |
| run.py  | 仅一个 Worker 类 + Config dataclass                                                    |
| 入口      | 无 `def run()`；`run.py` 末尾 `if __name__ == "__main__": XxxWorker.main()`                                      |
| 配置      | `load_config()` 内联，无 `_load_xxx_config`                                            |
| 并发      | `XxxWorker._process_xxx` 静态方法 + `run_thread_pool`                                  |
| 步骤      | `with self.step(n, desc)`                                                          |
| 抽象      | 不引入中间基类（如 `CategoryCleansingWorker`）；公共能力复用 `BaseWorker` + `utils/` + `Repository` |
| 浏览器     | 涉及 Playwright 时，每线程独立创建/销毁 browser；`try/finally` 确保释放                              |
| 写入安全    | 批量写入使用分批提交 + 逐条回退，单批异常不丢整批数据                                                       |
| 中文注释    | docstring、步骤、日志默认中文；`if`/`for`/函数调用必须加 `#` 单行中文注释，说明业务意图                           |
| 返回      | `make_result` / `empty_result`                                                     |
| 数据库     | `database.repositories`，无 `apps/*/database`                                        |
| 注册      | `workers/__init__.py` 映射与 `__all__` 已更新                                            |
| 应用 main | `_WORKER_CLASSES` 已加入新 Worker                                                      |

***

## 适用范围

在 trials-spider 中新增或修改 `apps/*/workers/*`、调整执行顺序、拆分并发逻辑或抽取 `utils` 辅助模块时，应遵循本 Skill，并与 sqlite、python-code-style、logging 等 Skill 配合使用。
