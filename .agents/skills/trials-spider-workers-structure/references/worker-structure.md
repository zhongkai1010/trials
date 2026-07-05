# Worker 文件结构与编排

## 目录

- [目录结构](#目录结构)
- [run.py 顺序](#runpy-顺序)
- [命名约定](#命名约定)
- [Config dataclass](#config-dataclass)
- [Worker 核心方法](#worker-核心方法)
- [workers/__init__.py 注册](#workers__init__py-注册)
- [应用 main.py 编排](#应用-mainpy-编排)
- [注释要求](#注释要求)

## 目录结构

```text
apps/<app>/workers/
├── __init__.py
├── 1_country_code/
│   ├── __init__.py
│   ├── __main__.py
│   └── run.py
└── 2_xxx/
```

- `run.py` 包含 Config dataclass、Worker(BaseWorker) 类、单独运行入口。
- 无特殊场景不新增 Worker 级 `main.py`；单独运行使用 `XxxWorker.main()`。
- 多线程逻辑放在 Worker 的 `@staticmethod` 中，不放 `task.py`。

## run.py 顺序

1. imports：`common.*`、`database.*`、应用 `utils`。
2. `@dataclass class XxxConfig`。
3. `class XxxWorker(BaseWorker)`：`SECTION`、`load_config()`、`execute()`、`_execute_steps()`、静态辅助方法。

`run.py` 中只保留一个 Worker 类，不另起 `_XxxPageTask` 等独立类。

## 命名约定

| 目录名 | Worker 类 | Config 类 | SECTION |
| --- | --- | --- | --- |
| `1_country_code` | `CountryCodeWorker` | `CountryCodeConfig` | `"country_code"` |
| `3_parser` | `ParserWorker` | `ParserConfig` | `"parser"` |
| `6_consultation` | `ConsultationWorker` | `ConsultationConfig` | `"consultation"` |

- 目录：`数字_小写下划线`。
- 类名：去掉数字前缀后 PascalCase + `Worker` / `Config`。
- `SECTION` 与 `config.ini` 节点一致。

## Config dataclass

直接继承 `DatabaseConfig`、`BrowserConfig` 等公共配置基类，不做应用级共享 Config 包装。

```python
@dataclass
class ConsultationConfig(BrowserConfig, DatabaseConfig):
    """[consultation] 沟通交流配置。"""

    name: str = ""
    log_filename: str = ""
    enabled: bool = True
    target_url: str = ""
    thread_count: int = 5
```

- 所有字段必须有默认值。
- 标配：`name`、`enabled`、`log_filename`。
- 按需：`target_url`、`thread_count`、`download_dir` 等。

## Worker 核心方法

```python
class ConsultationWorker(BaseWorker):
    """沟通交流 worker。"""

    SECTION: ClassVar[str] = "consultation"

    def load_config(self) -> ConsultationConfig:
        """加载 consultation 节点配置。"""
        db_cfg = load_database_config(self.config, self.logger)
        browser_cfg = load_browser_config(self.config, self.logger)
        sec = self.SECTION
        name = self.config.get(sec, "name", fallback="沟通交流")
        return ConsultationConfig(
            **asdict(db_cfg),
            **asdict(browser_cfg),
            name=name,
        )

    def execute(self) -> Dict[str, Any]:
        """执行全流程。"""
        try:
            return self._execute_steps()
        except STEP_ABORT_EXCEPTIONS:
            return self.empty_result()
```

`_execute_steps()` 使用 `with self.step(n, "描述")` 编排；长方法内 `# region` 仅用于 IDE 折叠，不替代 `self.step()`。

## workers/__init__.py 注册

数字目录名不能直接 `import 1_scraper`，使用 `importlib` 映射：

```python
_WORKER_DIRS = {"parser": "3_parser"}
_WORKER_CLASSES = {"parser": "ParserWorker"}

def _get_worker(name: str):
    new_dir = _WORKER_DIRS[name]
    class_name = _WORKER_CLASSES[name]
    module = import_module(f".{new_dir}", package=__name__)
    return getattr(module, class_name)

ParserWorker = _get_worker("parser")
__all__ = ["ParserWorker"]
```

新增 Worker 必须同步更新 `_WORKER_DIRS`、`_WORKER_CLASSES`、`__all__`。

## 应用 main.py 编排

```python
import database.models  # noqa: F401
from database.base import create_tables, init_db
from workers import ParserWorker, ScraperWorker

_WORKER_CLASSES = [ScraperWorker, ParserWorker]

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
        worker.execute()
```

## 注释要求

`run.py` 的模块 docstring、类 docstring、函数 docstring、步骤描述、日志文本、`# region` 标题和普通注释默认使用简体中文。

**单行注释（与 `.agents/rules/trials-python-style.md` 一致）**：`_execute_steps()` 及 Worker 内 `@staticmethod` 中，除 `if`、`for` 外，**关键函数/方法调用**也必须注释，说明业务意图，不复述代码字面。典型需注释的调用包括：

- 配置加载：`load_config_safe()`、`load_database_config()` 等
- 数据访问：Repository 方法、`session_scope()`、`count_*`、`fetch_*`
- 编排入口：本 Worker 的 `_process_*`、`_sync_*`、`_compare_*` 等静态方法
- 外部 utils：`sync_one_table()`、`parse_from_html()` 等

```python
with self.step(2, "检查目标表是否存在"):
    check_results = self._check_table_mappings(cfg, source_db, self._TABLES)  # 逐表检查源/目标是否存在
    for item in check_results:  # 输出每张表的源/目标状态
        self._log_table_check(item, self.logger)

pending = count_source_rows(str(source_db), item.source_table, cfg, self.logger)  # 统计源表待同步行数
stats = self._sync_one_mapped_table(cfg, source_db, item, self.logger)  # 按表策略执行 SQLite→MySQL 同步
```
