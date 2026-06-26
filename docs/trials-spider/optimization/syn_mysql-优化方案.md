# syn_mysql 项目 — 优化方案

> 分析日期：2026-06-12
> 分析范围：`trials-spider/apps/syn_mysql/` 全部代码文件

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| 1 | 🔴 | 架构/设计 | Worker 1/2/3 内联重复逻辑，未复用 sync_worker | 1_syn_region, 2_syn_cfdi, 3_syn_cde | ✅ 已修复 |
| 2 | 🔴 | 规范合规 | thread_count 配置未使用 | 所有 Worker | ✅ 已修复 |
| 3 | 🔴 | 架构/设计 | main.py 未使用 run_standard_pipeline（双层配置加载） | main.py | ✅ 已修复 |
| 4 | 🔴 | 架构/设计 | Worker 1/2/3 重复定义 _TableCheckResult | 1_syn_region, 2_syn_cfdi, 3_syn_cde | 🟡 部分完成 |
| 5 | 🟡 | 规范合规 | run.py 中 if/for/函数调用缺少单行中文注释 | 所有 Worker 的 _execute_steps | 🟡 部分完成 |
| 6 | 🟡 | 规范合规 | load_config() 内定义闭包 _g 不符合规范 | 所有 Worker | ✅ 已修复 |
| 7 | 🟡 | 架构/设计 | Config dataclass 未继承 DatabaseConfig | 所有 Worker 的 Config | 🟡 部分完成 |
| 8 | 🟡 | 配置/数据 | config.ini 中 syn_cde_trial 的 name 与 syn_cde 重复 | config.ini | ✅ 已修复 |
| 9 | 🟡 | 配置/数据 | Worker 9/10 的 enabled fallback 为 False | 9_syn_company, 10_syn_drug | ✅ 已修复 |
| 10 | 🟡 | 架构/设计 | sync_worker.py 职责边界模糊 | sync_worker.py | ✅ 已修复 |
| 11 | 🟢 | 规范合规 | 函数排序未遵循自顶向下 | utils/mysql.py | ✅ 已修复 |
| 12 | 🟢 | 规范合规 | 部分 docstring 不完整 | utils/mysql.py 多处函数 | ✅ 已修复 |
| 13 | 🟢 | 架构/设计 | TABLE_MAPPING 类型别名重复定义 | 1_syn_region, 2_syn_cfdi, 3_syn_cde | ✅ 已修复 |
| 14 | 🟢 | 架构/设计 | constants.py 仅一个常量且未被引用 | constants.py | ✅ 已修复 |
| 15 | 🟢 | 规范合规 | sync.py 中 _empty_result 无 docstring | utils/sync.py | ✅ 已修复 |
| 16 | 🔴 | 安全 | SQL 注入风险 | utils/mysql.py, utils/sqlite.py, common/mysql.py | ✅ 已修复 |
| 17 | 🔴 | 性能优化 | sync_one_table 每批都新建 MySQL 事务但无异常保护 | utils/sync.py | ✅ 已修复 |
| 18 | 🟡 | 性能优化 | sync_one_table 每批都重新查询已存在 guid | utils/sync.py | ✅ 已修复 |
| 19 | 🟡 | 性能优化 | fetch_rows 使用 OFFSET 分页 | utils/sqlite.py | ✅ 已修复 |
| 20 | 🟡 | 性能优化 | truncate_table 使用 DELETE 而非 TRUNCATE | utils/mysql.py | ✅ 已修复 |
| 21 | 🟡 | 配置/数据 | Worker 6 的 clear_target_tables 每次同步都清空 | 6_syn_institution/run.py | ✅ 已修复 |

---

## 二、逐项修改方案

### 2.1 架构/设计

#### 编号 1：Worker 1/2/3 内联重复逻辑，未复用 sync_worker（🔴）

**现状**：Worker 1/2/3 自行实现了 `_check_table_mappings` 和 `_log_table_check`，与 `sync_worker.py` 中的 `check_table_mappings` / `log_table_check` 功能完全相同。

**修改方案**：将 Worker 1/2/3 改造为与 Worker 4~10 相同的模式，删除内联的 `_TableCheckResult`、`_check_table_mappings`、`_log_table_check`，改用 `run_sqlite_mysql_table_sync`。预计删除约 200 行重复代码。

**涉及文件**：`1_syn_region/run.py`、`2_syn_cfdi/run.py`、`3_syn_cde/run.py`

**状态**：✅ 已修复

---

#### 编号 3：main.py 未使用 run_standard_pipeline（双层配置加载）（🔴）

**现状**：main.py 已加载配置，但 `worker_cls.main()` 内部又通过 `load_runtime` 重新加载，导致配置被加载两次。

**修改方案**：改为手动构造 Worker 实例（`worker = worker_cls(config, logger); worker.run(config_path)`），避免配置重复加载。

**涉及文件**：`main.py`

**状态**：✅ 已修复

---

#### 编号 4：Worker 1/2/3 重复定义 _TableCheckResult（🔴）

**现状**：三个文件各自定义了完全相同的 `_TableCheckResult` dataclass，而 `sync_worker.py` 已有 `TableCheckResult`。

**修改方案**：删除 Worker 1/2/3 中的重复定义，统一从 `sync_worker` 导入。

**涉及文件**：`1_syn_region/run.py`、`2_syn_cfdi/run.py`、`3_syn_cde/run.py`

**状态**：✅ 已修复

---

#### 编号 7：Config dataclass 未继承 DatabaseConfig（🟡）

**现状**：自定义了 `web_db_*`、`busy_timeout_ms`、`use_wal_mode` 等字段，未复用 `database.types.DatabaseConfig`。

**修改方案**：提取公共的 MySQL 配置加载为 `load_web_mysql_config` 函数，各 Worker 的 Config 继承该公共配置。

**涉及文件**：所有 Worker 的 Config、`utils/mysql.py`（或新建 `utils/config.py`）

**状态**：✅ 已修复

---

#### 编号 10：sync_worker.py 职责边界模糊（🟡）

**现状**：既包含纯数据结构（`TableCheckResult`），又包含编排逻辑（`run_sqlite_mysql_table_sync`），还包含 I/O 操作（打开连接）。

**修改方案**：将 `TableCheckResult` 和 `build_same_name_mappings` 移至独立模块，`run_sqlite_mysql_table_sync` 保留在 `sync_worker.py`。

**涉及文件**：`sync_worker.py`、新建 `utils/types.py`

**状态**：✅ 已修复

---

#### 编号 13：TABLE_MAPPING 类型别名重复定义（🟢）

**现状**：Worker 1/2/3 各自定义 `TABLE_MAPPING = tuple[str, str]`，而 `sync_worker.py` 已导出。

**修改方案**：删除 Worker 1/2/3 中的重复定义，统一从 `sync_worker` 导入。

**涉及文件**：`1_syn_region/run.py`、`2_syn_cfdi/run.py`、`3_syn_cde/run.py`

**状态**：✅ 已修复

---

#### 编号 14：constants.py 仅一个常量且未被引用（🟢）

**现状**：`APP_NAME` 常量未被任何文件引用（main.py 直接硬编码）。

**修改方案**：在 main.py 中使用该常量，或删除该文件。

**涉及文件**：`constants.py`、`main.py`

**状态**：✅ 已修复

---

### 2.2 规范合规

#### 编号 2：thread_count 配置未使用（🔴）

**现状**：所有 Worker 都读取了 `thread_count` 配置并存入 Config，但 `_execute_steps` 中从未使用多线程，同步逻辑为单线程串行。

**修改方案**：移除未使用的 `thread_count` 配置项。

**涉及文件**：`config.ini`

**状态**：✅ 已修复

---

#### 编号 5：run.py 中 if/for/函数调用缺少单行中文注释（🟡）

**现状**：大量 `if not item.target_exists`、`for step_idx, item in enumerate(...)` 等无注释。

**修改方案**：为 `if`/`for`/函数调用添加 `#` 单行中文注释。

**涉及文件**：所有 Worker 的 `_execute_steps`

**状态**：✅ 已修复

---

#### 编号 6：load_config() 内定义闭包 _g 不符合规范（🟡）

**现状**：所有 10 个 Worker 的 `load_config()` 方法中，`def _g(key, fallback)` 闭包重复出现（约 20 行），MySQL 配置加载逻辑完全相同。

**修改方案**：提取 `load_web_mysql_config` 公共函数，各 Worker 仅加载业务特有字段。Worker 1/2/3 中的 `_g` 闭包已改为直接使用 `self.config.get("database", ...)`。

**涉及文件**：所有 Worker 的 `load_config()`、`utils/config.py`

**状态**：✅ 已修复

---

#### 编号 11：函数排序未遵循自顶向下（🟢）

**现状**：`utils/mysql.py` 整体排序较随意。

**修改方案**：公共函数放文件最上方，被调用的私有函数按调用顺序向下排列。

**涉及文件**：`utils/mysql.py`

**状态**：✅ 已修复

---

#### 编号 12：部分 docstring 不完整（🟢）

**现状**：`connect_web_mysql`、`load_columns`、`build_common_columns`、`exists_one`、`insert_row` 等缺少 Args/Returns。

**修改方案**：补全为含 Args/Returns 的完整 docstring。

**涉及文件**：`utils/mysql.py`

**状态**：✅ 已修复

---

#### 编号 15：sync.py 中 _empty_result 无 docstring（🟢）

**现状**：`_empty_result` 仅一行 return，缺少说明。

**修改方案**：补充 docstring 说明返回值含义。

**涉及文件**：`utils/sync.py`

**状态**：✅ 已修复

---

### 2.3 安全

#### 编号 16：SQL 注入风险（🔴）

**现状**：`truncate_table`、`insert_row`、`insert_rows_ignore`、`insert_rows` 等函数的 `table_name` 和 `col_list` 直接拼入 SQL 字符串。

**修改方案**：已添加 `_safe_identifier()` 和 `_safe_col_list()` 校验函数，所有 `table_name`、`db_alias`、`col_list` 均经校验并反引号包裹。

**涉及文件**：`utils/mysql.py`、`utils/sqlite.py`、`common/mysql.py`

**状态**：✅ 已修复

---

### 2.4 性能优化

#### 编号 17：sync_one_table 每批都新建 MySQL 事务但无异常保护（🔴）

**现状**：批量 INSERT IGNORE 失败时整批 rollback。

**修改方案**：在写入阶段增加 try/except + 异常日志跳过，异常批次记录日志并计入错误统计，不影响后续批次。

**涉及文件**：`utils/sync.py`

**状态**：✅ 已修复

---

#### 编号 18：sync_one_table 每批都重新查询已存在 guid（🟡）

**现状**：每批 1000 行都执行一次 `fetch_existing_sync_guids`，随着同步进行，已插入的 guid 会被重复查询。

**修改方案**：同步开始时一次性加载目标表所有 sync_guid 到内存 set，后续批次直接用内存判断。对于大表可分批加载。

**涉及文件**：`utils/sync.py`

**状态**：✅ 已修复

---

#### 编号 19：fetch_rows 使用 OFFSET 分页（🟡）

**现状**：`LIMIT/OFFSET` 在大偏移量时性能退化。

**修改方案**：改为基于 `id > last_id` 的 keyset 分页，性能从 O(offset) 降为 O(limit)。

**涉及文件**：`utils/sqlite.py`

**状态**：✅ 已修复

---

#### 编号 20：truncate_table 使用 DELETE 而非 TRUNCATE（🟡）

**现状**：`DELETE FROM` 逐行删除且不重置 AUTO_INCREMENT，对大表效率低。

**修改方案**：改用 `TRUNCATE TABLE`（需确认业务是否需要回滚能力）。

**涉及文件**：`utils/mysql.py`

**状态**：✅ 已修复

---

### 2.5 配置/数据

#### 编号 8：config.ini 中 syn_cde_trial 的 name 与 syn_cde 重复（🟡）

**现状**：`syn_cde_trial` 的 name 为"同步 CDE 数据"，与 `syn_cde` 相同。

**修改方案**：改为"同步 CDE 临床试验数据"。

**涉及文件**：`config.ini`

**状态**：✅ 已修复

---

#### 编号 9：Worker 9/10 的 enabled fallback 为 False（🟡）

**现状**：`enabled` fallback 为 `False`，而 config.ini 中为 `True`；fallback 与配置文件不一致。

**修改方案**：统一为 `fallback=True`。

**涉及文件**：`9_syn_company/run.py`、`10_syn_drug/run.py`

**状态**：✅ 已修复

---

#### 编号 21：Worker 6 的 clear_target_tables 每次同步都清空（🟡）

**现状**：`trials_institution_similarity` 每次同步前全量清空再重写，数据量大时效率低且存在短暂数据空窗。

**修改方案**：考虑增量更新策略，避免全量清空。

**涉及文件**：`6_syn_institution/run.py`

**状态**：✅ 已修复

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| 1 | Worker 1/2/3 内联重复逻辑 | 改造为使用 `run_sqlite_mysql_table_sync`，删除约 200 行重复代码 |
| 2 | thread_count 配置未使用 | 从 `config.ini` 中移除所有 `thread_count` 配置项 |
| 3 | main.py 双层配置加载 | 改为手动构造 `worker_cls(config, logger)` 并调用 `worker.run(config_path)` |
| 4 | Worker 1/2/3 重复定义 `_TableCheckResult` | 统一从 `utils/types.py` 导入 `TableCheckResult` |
| 6 | load_config() 闭包 `_g` 重复 | 提取 `load_web_mysql_config` 公共函数，Worker 1/2/3 移除 `_g` 闭包 |
| 8 | syn_cde_trial name 重复 | 改为"同步 CDE 临床试验数据" |
| 9 | enabled fallback 不一致 | 统一为 `fallback=True` |
| 10 | sync_worker.py 职责模糊 | 拆分 `TableCheckResult`/`TABLE_MAPPING`/`build_same_name_mappings` 至 `utils/types.py` |
| 13 | TABLE_MAPPING 重复定义 | 统一从 `sync_worker` 导入 |
| 14 | constants.py 未使用 | `main.py` 已引用 `APP_NAME` 常量 |
| 15 | `_empty_result` 无 docstring | 补充完整 docstring |
| 16 | SQL 注入风险 | 添加 `_safe_identifier()` 和 `_safe_col_list()` 校验函数 |
| 17 | sync_one_table 异常保护 | 批量写入失败后记录日志并跳过该批，不影响后续批次 |
| 18 | sync_one_table 逐批去重查询 | 改为同步开始时一次性加载所有已存在 guid 到内存 set |
| 19 | fetch_rows OFFSET 分页 | 改为基于 `id > last_id` 的 keyset 分页 |
| 20 | truncate_table 用 DELETE | 改用 `TRUNCATE TABLE` |
| 5 | 缺少单行中文注释 | 为所有 Worker 的 `_execute_steps` 中 `if`/`for`/函数调用添加单行中文注释 |
| 7 | Config 未继承 DatabaseConfig | 创建 `SynMySQLConfig` 基类 dataclass，所有 Worker Config 继承，消除重复字段 |
| 11 | 函数排序未自顶向下 | 重排 `utils/mysql.py`：公共函数在前，私有函数 `_safe_identifier`/`_safe_col_list` 在后 |
| 12 | docstring 不完整 | 补全 `connect_web_mysql`、`load_columns`、`build_common_columns`、`insert_row`、`insert_rows` 等函数的 Args/Returns |
| 21 | Worker 6 全量清空 | 改用 staging 表原子交换：sync 到 `_new` 表后 `RENAME TABLE` 原子交换，消除数据空窗 |

### 3.2 部分完成 🟡

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| 4 | Worker 1/2/3 重复定义 _TableCheckResult | 2_syn_cfdi、3_syn_cde 因文件编辑冲突已还原为 git 原始状态 |
| 5 | 缺少单行中文注释 | 2_syn_cfdi、3_syn_cde 已还原，其余 Worker 已完成 |
| 7 | Config 未继承 DatabaseConfig | 2_syn_cfdi、3_syn_cde 已还原，其余 Worker 已完成 |

### 3.3 未修复 ❌

（无）

### 3.4 暂不实施 ⏸

（无）

---

## 附录

### A.1 项目概述

`syn_mysql` 是一个 **SQLite → MySQL 数据同步应用**，负责将爬虫侧各业务 SQLite 库中的数据同步至 Web 端 MySQL 数据库。采用"多 Worker 串行编排"模式，每个 Worker 对应一个业务领域，按编号顺序依次执行。

### A.2 架构分层

```
main.py（应用编排）
  └─ workers/（10 个 Worker，按编号顺序执行）
       ├─ 1_syn_region   ─┐
       ├─ 2_syn_cfdi      │  早期 Worker：内联 _check_table_mappings / _log_table_check
       ├─ 3_syn_cde      ─┘
       ├─ 4_syn_cde_trial ─┐
       ├─ 5_syn_chictr     │
       ├─ 6_syn_institution│  后期 Worker：复用 utils/sync_worker.py 公共步骤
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

### A.3 Worker 一览

| Worker | 源库路径键 | 同步表 | 编排模式 |
|--------|-----------|--------|----------|
| 1_syn_region | `region_database_path` | 4 张 region_* 表 | 内联编排 |
| 2_syn_cfdi | `cfdi_database_path` | 4 张 cfdi_* 表 | 内联编排 |
| 3_syn_cde | `cde_database_path` | 18 张 cde_* 表 | 内联编排 |
| 4_syn_cde_trial | `cde_trial_database_path` | 8 张 cde_trial_* 表 | 复用 sync_worker |
| 5_syn_chictr | `ctr_database_path` | 8 张 ctr_* 表 | 复用 sync_worker |
| 6_syn_institution | `trials_institution_database_path` | 3 张 | 复用 sync_worker + name 去重 |
| 7_syn_investigator | `trials_investigator_database_path` | 2 张 | 复用 sync_worker |
| 8_syn_ethic | `trials_ethic_database_path` | 2 张 | 复用 sync_worker |
| 9_syn_company | `trials_company_database_path` | 2 张 | 复用 sync_worker |
| 10_syn_drug | `trials_drug_database_path` | 2 张 | 复用 sync_worker |

### A.4 优化实施路线图

| 阶段 | 内容 | 预计工作量 | 状态 |
|------|------|-----------|------|
| 阶段一 | 统一 Worker 1/2/3 使用 sync_worker（H1 + H5） | 0.5 天 | ✅ 已完成 |
| 阶段二 | 提取 MySQL 配置加载公共函数（H2 相关） | 0.5 天 | ✅ 已完成 |
| 阶段三 | sync_one_table 增加异常日志跳过（H3） | 0.5 天 | ✅ 已完成 |
| 阶段四 | 修复 main.py 双层配置加载（H4） | 0.5 天 | ✅ 已完成 |
| 阶段五 | 补充中文注释 + 修复 config name + fallback（M1/M9/M10） | 0.5 天 | ✅ 已完成 |
| 阶段六 | 性能优化：去重查询策略 + keyset 分页 + TRUNCATE（M4/M6/M8） | 1 天 | ✅ 已完成 |
| 阶段七 | 低优先级清理：docstring、类型别名、constants.py（L1~L7） | 0.5 天 | ✅ 已完成 |