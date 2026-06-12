# syn_mysql 项目优化方案

> 分析日期：2026-06-12
> 分析范围：`trials-spider/apps/syn_mysql/` 全部代码文件

---

## 第一部分：项目全面分析

### 1.1 项目定位与整体架构

`syn_mysql` 是一个 **SQLite → MySQL 数据同步应用**，负责将爬虫侧各业务 SQLite 库中的数据同步至 Web 端 MySQL 数据库。采用"多 Worker 串行编排"模式，每个 Worker 对应一个业务领域，按编号顺序依次执行。

**架构分层：**

```
main.py（应用编排）
  └─ workers/（10 个 Worker，按编号顺序执行）
       ├─ 1_syn_region   ─┐
       ├─ 2_syn_cfdi      │  早期 Worker：内联 _check_table_mappings / _log_table_check
       ├─ 3_syn_cde      ─┘
       ├─ 4_syn_cde_trial ─┐
       ├─ 5_syn_chictr     │  后期 Worker：复用 utils/sync_worker.py 公共步骤
       ├─ 6_syn_institution│
       ├─ 7_syn_investigator│
       ├─ 8_syn_ethic      │
       ├─ 9_syn_company   ─┘
       └─ 10_syn_drug
  └─ utils/（共享工具模块）
       ├─ mysql.py    — MySQL 连接、列名加载、去重查询、批量插入
       ├─ sqlite.py   — SQLite 连接、列名加载、分页读取
       ├─ sync.py     — 通用单表同步（sync_one_table）
       └─ sync_worker.py — 多表同步编排（run_sqlite_mysql_table_sync）
```

### 1.2 main.py 编排逻辑

[main.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/main.py) 职责：

1. 加载 `config.ini` 配置
2. 初始化应用级日志
3. 定义 Worker 列表（10 个，按顺序）
4. 依次检查每个 Worker 的 `enabled` 配置，启用则调用 `worker_cls.main()`
5. 输出启动/结束分隔线

**特点：** 未使用 `common/runner.py` 的 `run_standard_pipeline`，而是自行编排；每个 Worker 通过 `main()` 类方法独立运行（内部会 `load_runtime` → 构造实例 → `run()` → `execute()`）。

### 1.3 config.ini 配置结构

| 节点 | 用途 |
|------|------|
| `[main]` | 应用名称、前缀 |
| `[log]` | 日志级别、目录、文件名、编码等 |
| `[database]` | MySQL 连接参数 + 各 SQLite 库路径 + SQLite 连接行为 |
| `[syn_region]` ~ `[syn_drug]` | 各 Worker 专属配置：name、enabled、thread_count、log_filename |

**配置特点：** 所有 SQLite 库路径集中放在 `[database]` 节，各 Worker 通过不同的 key 区分（如 `region_database_path`、`cfdi_database_path`）。

### 1.4 Worker 职责与处理流程

#### 通用流程

所有 Worker 遵循相同的同步模式：

```
步骤1: 加载配置和初始化
  ├─ load_config_safe() → 获取 Config dataclass
  ├─ 检查 enabled
  └─ 检查源 SQLite 文件是否存在

步骤2: 检查目标表是否存在
  ├─ 打开 SQLite + MySQL 连接
  ├─ 遍历表映射列表，检查源表/目标表存在性
  └─ 输出检查日志

步骤3~N: 逐表同步
  ├─ 跳过不存在源/目标表的映射
  ├─ 统计源表行数
  ├─ 调用 sync_one_table() 执行同步
  │   ├─ 分页读取 SQLite（按 id 升序，每批 1000 行）
  │   ├─ 查询 MySQL 中已存在的 sync_guid（去重）
  │   ├─ 检查额外去重列（如 name）
  │   ├─ INSERT IGNORE 批量写入 MySQL
  │   └─ 累计统计
  └─ 输出同步结果

步骤N+1: 汇总结果
```

#### 各 Worker 差异

| Worker | 源库路径键 | 同步表 | 特殊逻辑 |
|--------|-----------|--------|----------|
| 1_syn_region | `region_database_path` | 4 张 region_* 表 | 内联步骤编排 |
| 2_syn_cfdi | `cfdi_database_path` | 4 张 cfdi_* 表 | 内联步骤编排 |
| 3_syn_cde | `cde_database_path` | 18 张 cde_* 表 | 内联步骤编排 |
| 4_syn_cde_trial | `cde_trial_database_path` | 8 张 cde_trial_* 表 | 复用 sync_worker |
| 5_syn_chictr | `ctr_database_path` | 8 张 ctr_* 表 | 复用 sync_worker |
| 6_syn_institution | `trials_institution_database_path` | 3 张 trials_institution* 表 | 复用 sync_worker + name 去重 + similarity 清空 |
| 7_syn_investigator | `trials_investigator_database_path` | 2 张 trials_investigator* 表 | 复用 sync_worker |
| 8_syn_ethic | `trials_ethic_database_path` | 2 张 trials_ethic_* 表 | 复用 sync_worker |
| 9_syn_company | `trials_company_database_path` | 2 张 trials_company* 表 | 复用 sync_worker |
| 10_syn_drug | `trials_drug_database_path` | 2 张 trials_drug* 表 | 复用 sync_worker |

### 1.5 utils/ 工具模块功能

#### mysql.py

| 函数 | 功能 |
|------|------|
| `connect_web_mysql(cfg)` | 按 Config 连接 Web MySQL |
| `load_columns(conn, table_name)` | 读取 MySQL 表列名 |
| `truncate_table(conn, table_name)` | 清空 MySQL 表（DELETE） |
| `table_exists(conn, table_name)` | 判断 MySQL 表是否存在 |
| `build_common_columns(target_cols, source_cols)` | 按目标表顺序构建公共列 |
| `exists_one(cursor, table_name, where_sql, params)` | 判断记录是否存在 |
| `fetch_existing_sync_guids(cursor, table_name, sync_guids)` | 批量查询已存在的 sync_guid |
| `fetch_existing_column_values(cursor, table_name, column, values)` | 批量查询指定列已存在的值 |
| `insert_row(cursor, table_name, col_list, common_cols, row)` | 插入单行 |
| `insert_rows_ignore(cursor, table_name, col_list, common_cols, rows)` | 批量 INSERT IGNORE |
| `insert_rows(cursor, table_name, col_list, common_cols, rows)` | 批量 INSERT |

#### sqlite.py

| 函数 | 功能 |
|------|------|
| `open_sqlite(db_path, busy_timeout_ms, use_wal)` | 打开 SQLite 连接（WAL + busy_timeout） |
| `source_uri(db_path)` | 路径转 ATTACH URI |
| `load_columns(conn, table_name, db_alias)` | 读取 SQLite 表列名 |
| `count_table_rows(conn, table_name, db_alias)` | 统计表行数 |
| `table_exists(conn, table_name, db_alias)` | 判断表是否存在 |
| `fetch_rows(conn, table_name, col_list, offset, limit, db_alias)` | 分页读取行 |

#### sync.py

| 函数 | 功能 |
|------|------|
| `sync_one_table(cfg, source_db_path, source_table, target_table, logger, pbar_desc, ...)` | 通用单表同步：分页读 → 去重 → INSERT IGNORE |
| `count_source_rows(db_path, table_name, cfg, logger)` | 统计源表行数 |

#### sync_worker.py

| 函数/类 | 功能 |
|---------|------|
| `TableCheckResult` | 源/目标存在性检查结果 dataclass |
| `build_same_name_mappings(table_names)` | 表名列表 → 同名映射 |
| `check_table_mappings(cfg, source_db, tables)` | 批量检查源/目标表存在性 |
| `log_table_check(item, logger)` | 输出检查日志 |
| `run_sqlite_mysql_table_sync(worker, cfg, source_db, tables, ...)` | 完整同步编排（步骤2~N+汇总） |

---

## 第二部分：缺陷与问题识别

### 2.1 Worker 开发规范对照检查

#### 🔴 高优先级问题

| # | 问题 | 涉及文件 | 规范要求 | 现状 |
|---|------|---------|---------|------|
| H1 | **Worker 1/2/3 内联重复逻辑，未复用 sync_worker** | [1_syn_region/run.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/workers/1_syn_region/run.py)、[2_syn_cfdi/run.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/workers/2_syn_cfdi/run.py)、[3_syn_cde/run.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/workers/3_syn_cde/run.py) | 公共能力复用 `utils/` 纯函数 | Worker 1/2/3 自行实现了 `_check_table_mappings` 和 `_log_table_check`，与 `sync_worker.py` 中的 `check_table_mappings` / `log_table_check` 功能完全相同 |
| H2 | **thread_count 配置未使用** | 所有 Worker 的 `load_config()` | 多线程应使用 `split_task_ranges` + `run_thread_pool` | 所有 Worker 都读取了 `thread_count` 配置并存入 Config，但 `_execute_steps` 中从未使用多线程，同步逻辑为单线程串行 |
| H3 | **sync_one_table 每批都新建 MySQL 事务但无逐条回退** | [utils/sync.py:91-128](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/sync.py#L91) | 批量写入：分批提交 + 逐条回退 | ✅ 已修复：批量 `INSERT IGNORE` 失败后逐条回退，单条失败计入 error |
| H4 | **main.py 未使用 run_standard_pipeline** | [main.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/main.py) | 应用 main.py 编排应使用标准管道 | 自行编排 Worker 列表，与 `common/runner.py` 提供的 `run_standard_pipeline` 重复 |
| H5 | **Worker 1/2/3 重复定义 `_TableCheckResult`** | 1_syn_region、2_syn_cfdi、3_syn_cde | 不引入重复数据结构 | 三个文件各自定义了完全相同的 `_TableCheckResult` dataclass，而 `sync_worker.py` 已有 `TableCheckResult` |

#### 🟡 中优先级问题

| # | 问题 | 涉及文件 | 规范要求 | 现状 |
|---|------|---------|---------|------|
| M1 | **run.py 中 if/for/函数调用缺少单行中文注释** | 所有 Worker 的 `_execute_steps` | `if`/`for`/函数调用必须加 `#` 单行中文注释 | 大量 `if not item.target_exists`、`for step_idx, item in enumerate(...)` 等无注释 |
| M2 | **load_config() 内定义闭包 `_g` 不符合规范** | 所有 Worker | 配置加载逻辑直接写在 `load_config()` 内，不经过模块级 `_load_xxx_config` | 虽然不是独立函数，但 `load_config()` 内的 `def _g(key, fallback)` 闭包在所有 Worker 中重复出现，应提取为公共工具 |
| M3 | **Config dataclass 未继承 DatabaseConfig** | 所有 Worker 的 Config | Config 应继承 `DatabaseConfig` / `BrowserConfig` 等 | 自定义了 `web_db_*`、`busy_timeout_ms`、`use_wal_mode` 等字段，未复用 `database.types.DatabaseConfig` |
| M4 | **truncate_table 使用 DELETE 而非 TRUNCATE** | [utils/mysql.py:36-40](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/mysql.py#L36) | — | `DELETE FROM` 逐行删除且不重置 AUTO_INCREMENT，对大表效率低；应使用 `TRUNCATE TABLE` |
| M5 | **SQL 注入风险** ✅ 已修复 | [utils/mysql.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/mysql.py)、[utils/sqlite.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/sqlite.py)、[common/mysql.py](file:///d:/projects/trials/trials-spider/common/mysql.py) | 安全最佳实践 | ~~`truncate_table`、`insert_row`、`insert_rows_ignore`、`insert_rows` 等函数的 `table_name` 和 `col_list` 直接拼入 SQL 字符串，未做参数化或白名单校验~~ 已添加 `_safe_identifier()` 和 `_safe_col_list()` 校验函数，所有 `table_name`、`db_alias`、`col_list` 均经校验并反引号包裹 |
| M6 | **sync_one_table 每批都重新查询已存在 guid** | [utils/sync.py:95-96](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/sync.py#L95) | 性能优化 | 每批 1000 行都执行一次 `fetch_existing_sync_guids`，随着同步进行，已插入的 guid 会被重复查询；应一次性加载或增量缓存 |
| M7 | **Worker 6 的 clear_target_tables 每次同步都清空** | [6_syn_institution/run.py:118](file:///d:/projects/trials/trials-spider/apps/syn_mysql/workers/6_syn_institution/run.py#L118) | — | `trials_institution_similarity` 每次同步前全量清空再重写，数据量大时效率低且存在短暂数据空窗 |
| M8 | **fetch_rows 使用 OFFSET 分页** | [utils/sqlite.py:62-71](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/sqlite.py#L62) | 大数据集应使用 keyset 分页 | `LIMIT/OFFSET` 在大偏移量时性能退化，应改为基于 `id > last_id` 的 keyset 分页 |

#### 🟢 低优先级问题

| # | 问题 | 涉及文件 | 规范要求 | 现状 |
|---|------|---------|---------|------|
| L1 | **函数排序未遵循自底向上** | [utils/mysql.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/mysql.py) | 被调用的底层函数放上方，公共函数放文件底部 | `connect_web_mysql`（公共）在顶部，`insert_rows`（底层）在底部，但整体排序较随意 |
| L2 | **部分 docstring 不完整** | [utils/mysql.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/mysql.py) 多处函数 | 每个 public 方法必须加完整 docstring（含 Args/Returns） | `connect_web_mysql`、`load_columns`、`build_common_columns`、`exists_one`、`insert_row` 等缺少 Args/Returns |
| L3 | **`TABLE_MAPPING` 类型别名重复定义** | 1_syn_region、2_syn_cfdi、3_syn_cde 各自定义 | 公共类型应集中定义 | 三个文件各自 `TABLE_MAPPING = tuple[str, str]`，而 `sync_worker.py` 已导出 |
| L4 | **constants.py 仅一个常量** | [constants.py](file:///d:/projects/trials/trials-spider/apps/syn_mysql/constants.py) | — | `APP_NAME` 未被任何文件引用（main.py 直接硬编码），该文件可删除或补充实际使用的常量 |
| L5 | **config.ini 中 syn_cde_trial 的 name 与 syn_cde 重复** | [config.ini:215](file:///d:/projects/trials/trials-spider/apps/syn_mysql/config.ini#L215) | — | `syn_cde_trial` 的 name 为"同步 CDE 数据"，与 `syn_cde` 相同，应为"同步 CDE 临床试验数据" |
| L6 | **Worker 9/10 的 enabled fallback 为 False** | [9_syn_company/run.py:60](file:///d:/projects/trials/trials-spider/apps/syn_mysql/workers/9_syn_company/run.py#L60)、[10_syn_drug/run.py:60](file:///d:/projects/trials/trials-spider/apps/syn_mysql/workers/10_syn_drug/run.py#L60) | — | `enabled` fallback 为 `False`，而 config.ini 中为 `True`；fallback 应与配置文件保持一致，避免配置缺失时意外禁用 |
| L7 | **sync.py 中 `_empty_result` 为私有函数但无 docstring** | [utils/sync.py:23-24](file:///d:/projects/trials/trials-spider/apps/syn_mysql/utils/sync.py#L23) | 私有函数建议遵循相同注释规范 | 仅一行 return，缺少说明 |

### 2.2 代码重复分析

**最大重复源：Worker 1/2/3 的 `_execute_steps` 方法**

三个 Worker 的 `_execute_steps` 方法结构完全相同（约 50 行），仅在数据库名和表列表上有差异。对比 Worker 4~10 已复用 `run_sqlite_mysql_table_sync`，Worker 1/2/3 应同步改造。

**load_config() 重复模式：**

所有 10 个 Worker 的 `load_config()` 方法中，以下代码完全重复（约 20 行）：

```python
def _g(key: str, fallback: str = "") -> str:
    return self.config.get(db_sec, key, fallback=fallback).strip()

web_db_host = _g("web_db_host", "127.0.0.1") or "127.0.0.1"
web_db_port = self.config.getint(db_sec, "web_db_port", fallback=33061)
web_db_user = _g("web_db_user", "root") or "root"
web_db_password = _g("web_db_password", "")
web_db_database = _g("web_db_database", "trials-web-api") or "trials-web-api"

busy_timeout_ms = self.config.getint(db_sec, "busy_timeout_ms", fallback=60000)
use_wal_mode = self.config.getboolean(db_sec, "use_wal_mode", fallback=True)
```

### 2.3 架构设计问题

| 问题 | 说明 |
|------|------|
| 两套编排模式并存 | Worker 1/2/3 内联编排，Worker 4~10 复用 `sync_worker`，增加维护成本 |
| main.py 与 BaseWorker.main() 双层编排 | main.py 调用 `worker_cls.main()`，后者又 `load_runtime` 重新加载配置和日志，导致配置被加载两次 |
| sync_worker.py 职责边界模糊 | 既包含纯数据结构（`TableCheckResult`），又包含编排逻辑（`run_sqlite_mysql_table_sync`），还包含 I/O 操作（打开连接） |

---

## 第三部分：优化提效建议

### 🔴 高优先级

#### 1. 统一 Worker 1/2/3 使用 sync_worker 公共编排

**现状：** Worker 1/2/3 各自内联了 `_check_table_mappings`、`_log_table_check` 和完整的步骤编排逻辑。

**方案：** 将 Worker 1/2/3 改造为与 Worker 4~10 相同的模式，删除内联的 `_TableCheckResult`、`_check_table_mappings`、`_log_table_check`，改用 `run_sqlite_mysql_table_sync`。

**改造前（1_syn_region/run.py）：**

```python
class SynRegionWorker(BaseWorker):
    @staticmethod
    def _check_table_mappings(cfg, source_db, tables): ...  # ~20 行
    @staticmethod
    def _log_table_check(item, logger): ...  # ~8 行

    def _execute_steps(self) -> dict[str, Any]:
        # ~50 行内联编排
        ...
```

**改造后：**

```python
class SynRegionWorker(BaseWorker):
    _TABLES: ClassVar[list[TABLE_MAPPING]] = build_same_name_mappings(
        ("region_country_code", "region_dmfw_mca", "region_standard_flat", "region_xzqh_mca")
    )

    def _execute_steps(self) -> dict[str, Any]:
        with self.step(1, "加载配置和初始化"):
            cfg: SynRegionConfig = self.load_config_safe()
            if not cfg.enabled:
                self.logger.info("  任务已禁用")
                return self.make_result(0, 0, 0, 0)
            source_db = Path(cfg.region_database_path)
            if not source_db.is_file():
                self.logger.error("  region 数据库不存在: {}", source_db)
                return self.make_result(0, 0, 0, 1)

        return run_sqlite_mysql_table_sync(self, cfg, source_db, self._TABLES)
```

**收益：** 删除约 200 行重复代码，统一维护入口。

#### 2. 提取 MySQL 配置加载为公共函数

**方案：** 在 `utils/mysql.py` 或新建 `utils/config.py` 中添加 `load_web_mysql_config` 函数，统一加载 `[database]` 节中的 MySQL 和 SQLite 连接参数。

```python
@dataclass
class WebMySqlConfig:
    """Web MySQL 连接配置 + SQLite 行为参数。"""
    web_db_host: str = "127.0.0.1"
    web_db_port: int = 33061
    web_db_user: str = "root"
    web_db_password: str = ""
    web_db_database: str = "trials-web-api"
    busy_timeout_ms: int = 60000
    use_wal_mode: bool = True


def load_web_mysql_config(config: ConfigParser) -> WebMySqlConfig:
    """从 [database] 节加载 Web MySQL 连接配置。"""
    sec = "database"
    return WebMySqlConfig(
        web_db_host=config.get(sec, "web_db_host", fallback="127.0.0.1").strip() or "127.0.0.1",
        web_db_port=config.getint(sec, "web_db_port", fallback=33061),
        web_db_user=config.get(sec, "web_db_user", fallback="root").strip() or "root",
        web_db_password=config.get(sec, "web_db_password", fallback="").strip(),
        web_db_database=config.get(sec, "web_db_database", fallback="trials-web-api").strip() or "trials-web-api",
        busy_timeout_ms=config.getint(sec, "busy_timeout_ms", fallback=60000),
        use_wal_mode=config.getboolean(sec, "use_wal_mode", fallback=True),
    )
```

各 Worker 的 Config dataclass 可继承 `WebMySqlConfig`，`load_config()` 中仅加载业务特有字段。

**收益：** 消除 10 个 Worker 中约 200 行重复的配置加载代码。

#### 3. sync_one_table 增加逐条回退机制

**现状：** 批量 INSERT IGNORE 失败时整批 rollback，无逐条重试。✅ **已修复**：已新增 `_insert_rows_with_fallback()`，批量写入失败后对当前待插入行逐条重试，只有真实失败的单条计入 `error`。

**方案：** 在 `sync_one_table` 的写入阶段增加 try/except + 逐条回退：

```python
try:
    inserted = insert_rows_ignore(mcur, target_table, col_list, common_cols, to_insert)
except Exception:
    mysql_conn.rollback()
    # 逐条回退：确保仅脏数据丢失
    mysql_conn.begin()
    mcur = mysql_conn.cursor()
    inserted = 0
    for r in to_insert:
        try:
            insert_row(mcur, target_table, col_list, common_cols, r)
            inserted += 1
        except Exception:
            stats["error"] += 1
    mcur.close()
    mysql_conn.commit()
```

**收益：** 单条脏数据不会导致整批 1000 行丢失。

#### 4. 修复 main.py 双层配置加载

**现状：** main.py 已加载配置，但 `worker_cls.main()` 内部又通过 `load_runtime` 重新加载。

**方案 A（推荐）：** 改用 `run_standard_pipeline` 或手动构造 Worker 实例：

```python
for worker_cls, section in workers:
    enabled = config.getboolean(section, "enabled", fallback=False)
    if not enabled:
        logger.info("[{}] 任务已禁用", name)
        continue
    worker_logger = setup_worker_logger(config, section)
    worker = worker_cls(config, worker_logger)
    worker.run(config_path)
```

**方案 B：** 使用 `common/runner.py` 的 `run_standard_pipeline`，但需适配 syn_mysql 的特殊需求（如各 Worker 的源库路径不同）。

**收益：** 避免配置重复加载，减少 I/O 开销，日志初始化更一致。

### 🟡 中优先级

#### 5. sync_one_table 优化去重查询策略

**现状：** 每批 1000 行都查询一次 MySQL 已存在的 sync_guid。

**方案：** 同步开始时一次性加载目标表所有 sync_guid 到内存 set：

```python
# 在 sync_one_table 开始时
all_existing_guids = fetch_existing_sync_guids(mcur, target_table, [])  # 全量加载
# 或使用 SELECT sync_guid FROM target_table 一次性读取

# 后续批次直接用内存 set 判断，无需再查数据库
```

对于大表（百万级），可分批加载或使用服务端游标。

**收益：** 减少数据库查询次数，从 N 次（N=总行数/1000）降为 1 次。

#### 6. fetch_rows 改为 keyset 分页

**现状：** 使用 `LIMIT/OFFSET`，大偏移量时 SQLite 需扫描并跳过前 N 行。

**方案：** 改为基于 `id > last_id` 的 keyset 分页：

```python
def fetch_rows_keyset(
    conn: sqlite3.Connection,
    table_name: str,
    col_list: str,
    last_id: int,
    limit: int,
    db_alias: str = "main",
) -> list[sqlite3.Row]:
    """基于 id 的 keyset 分页读取。"""
    return conn.execute(
        f"SELECT {col_list} FROM {db_alias}.{table_name} WHERE id > ? ORDER BY id LIMIT ?",
        (last_id, limit),
    ).fetchall()
```

**收益：** 大表场景下分页性能从 O(offset) 降为 O(limit)。

#### 7. truncate_table 改用 TRUNCATE

**现状：** 使用 `DELETE FROM`，逐行删除且不重置 AUTO_INCREMENT。

**方案：**

```python
def truncate_table(conn: Any, table_name: str) -> int:
    """清空 MySQL 表所有数据（TRUNCATE）。"""
    with conn.cursor() as cur:
        cur.execute(f"TRUNCATE TABLE {table_name}")
    return 0  # TRUNCATE 不返回 rowcount
```

注意：TRUNCATE 是 DDL 语句，隐式提交，无法回滚。需确认业务上是否需要回滚能力。若需要，可保留 DELETE 但改用批量删除（`DELETE FROM ... LIMIT 10000` 循环）。

#### 8. 补充 run.py 中的单行中文注释

**规范要求：** `if`/`for`/函数调用必须加 `#` 单行中文注释。

**示例改造（_execute_steps）：**

```python
def _execute_steps(self) -> dict[str, Any]:
    with self.step(1, "加载配置和初始化"):
        cfg: SynRegionConfig = self.load_config_safe()
        if not cfg.enabled:                              # 任务已禁用，直接返回
            self.logger.info("  任务已禁用")
            return self.make_result(0, 0, 0, 0)
        source_db = Path(cfg.region_database_path)
        if not source_db.is_file():                      # 源数据库文件不存在，报错退出
            self.logger.error("  region 数据库不存在: {}", source_db)
            return self.make_result(0, 0, 0, 1)

    return run_sqlite_mysql_table_sync(self, cfg, source_db, self._TABLES)
```

#### 9. 修复 config.ini 中 syn_cde_trial 的 name

```ini
; 修改前
[syn_cde_trial]
name = 同步 CDE 数据

; 修改后
[syn_cde_trial]
name = 同步 CDE 临床试验数据
```

#### 10. 统一 enabled fallback 值

Worker 9/10 的 `enabled` fallback 为 `False`，应统一为 `True`（与 config.ini 默认值一致）：

```python
# 修改前
enabled = self.config.getboolean(sec, "enabled", fallback=False)

# 修改后
enabled = self.config.getboolean(sec, "enabled", fallback=True)
```

### 🟢 低优先级

#### 11. 删除或激活 constants.py

`APP_NAME` 常量未被任何文件引用。建议要么在 main.py 中使用它，要么删除该文件。

#### 12. 统一 TABLE_MAPPING 类型别名

删除 Worker 1/2/3 中重复定义的 `TABLE_MAPPING = tuple[str, str]`，统一从 `utils/sync_worker` 导入。

#### 13. 补全 utils/mysql.py 的 docstring

为 `connect_web_mysql`、`load_columns`、`build_common_columns`、`exists_one`、`insert_row` 等函数补充完整的 Args/Returns 文档。

#### 14. sync_worker.py 职责拆分

将 `TableCheckResult` 和 `build_same_name_mappings` 移至独立模块（如 `utils/types.py`），`run_sqlite_mysql_table_sync` 保留在 `sync_worker.py`，使类型定义与编排逻辑分离。

#### 15. 考虑多线程同步的可行性

当前所有 Worker 虽配置了 `thread_count`，但实际为单线程串行。若需提升同步速度，可考虑：

- **表级并行**：多个表同时同步（每个表一个线程）
- **行级并行**：单表内按 ID 范围分片并行同步

但需注意：
- MySQL 连接数限制
- SQLite WAL 模式下的并发读安全
- 同一目标表并发写入的锁竞争

建议先从表级并行入手（不同表可安全并行），行级并行需更细致的锁设计。

---

## 优化实施路线图

| 阶段 | 内容 | 预计工作量 | 状态 |
|------|------|-----------|------|
| **阶段一** | 统一 Worker 1/2/3 使用 sync_worker（H1 + H5） | 0.5 天 | 待处理 |
| **阶段二** | 提取 MySQL 配置加载公共函数（H2 相关） | 0.5 天 | 待处理 |
| **阶段三** | sync_one_table 增加逐条回退（H3） | 0.5 天 | ✅ 已完成 |
| **阶段四** | 修复 main.py 双层配置加载（H4） | 0.5 天 | 待处理 |
| **阶段五** | 补充中文注释 + 修复 config name + fallback（M1/M9/M10） | 0.5 天 | 待处理 |
| **阶段六** | 性能优化：去重查询策略 + keyset 分页 + TRUNCATE（M4/M6/M8） | 1 天 | 待处理（总结 P5 中 syn_mysql 部分未实施） |
| **阶段七** | 低优先级清理：docstring、类型别名、constants.py（L1~L7） | 0.5 天 | 待处理 |

**总计预估：3.5 天**

---

## 附录：文件清单与代码行数

| 文件 | 行数 | 主要内容 |
|------|------|---------|
| main.py | 87 | 应用编排入口 |
| config.ini | 327 | 配置文件 |
| constants.py | 5 | 应用常量（仅 APP_NAME） |
| utils/\_\_init\_\_.py | 1 | 模块声明 |
| utils/mysql.py | 208 | MySQL 辅助函数 |
| utils/sqlite.py | 72 | SQLite 辅助函数 |
| utils/sync.py | 153 | 通用单表同步 |
| utils/sync_worker.py | 169 | 多表同步编排 |
| workers/1_syn_region/run.py | 211 | 区域同步（内联编排） |
| workers/2_syn_cfdi/run.py | 211 | CFDI 同步（内联编排） |
| workers/3_syn_cde/run.py | 221 | CDE 同步（内联编排） |
| workers/4_syn_cde_trial/run.py | 117 | CDE 临床试验同步 |
| workers/5_syn_chictr/run.py | 117 | ChiCTR 同步 |
| workers/6_syn_institution/run.py | 123 | 机构同步 |
| workers/7_syn_investigator/run.py | 111 | 研究者同步 |
| workers/8_syn_ethic/run.py | 111 | 伦理委员会同步 |
| workers/9_syn_company/run.py | 111 | 企业同步 |
| workers/10_syn_drug/run.py | 111 | 药品同步 |
| workers/\_\_init\_\_.py | 86 | Worker 注册 |
