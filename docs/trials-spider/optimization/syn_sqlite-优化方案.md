# syn_sqlite 项目 — 优化方案

> 创建日期：2026-06-15
> 分析范围：`trials-spider/apps/syn_sqlite/` 全部代码文件

---

## 一、优化项总览

本项目为已完成的技术方案，在开发过程中已充分吸收 `syn_mysql` 的经验教训，从一开始就采用统一编排模式和安全最佳实践，**无待优化项**。

---

## 二、逐项修改方案

本项目为已完成的技术方案，所有 Worker 统一使用 `sync_worker.py` 的 `run_mysql_sqlite_table_sync`，无需额外修改。

---

## 三、执行状态总结

### 3.1 全部已实现

| 设计要点 | 说明 |
|----------|------|
| 统一 sync_worker 编排 | 所有 10 个 Worker 均通过 `run_mysql_sqlite_table_sync()` 共享编排逻辑 |
| 批量写入异常跳过 | `_insert_rows_with_fallback()` 在批量写入失败时记录日志并跳过该批 |
| SQL 安全校验 | 所有 SQL 操作都经过 `_safe_identifier()` 和 `_safe_col_list()` 校验 |
| 额外去重列支持 | `6_syn_institution` 的 `trials_institution` 表按 `name` 列额外去重 |
| 自动创建目标目录 | 目标库父目录不存在时自动创建 |

### 3.2 部分完成

（无）

### 3.3 未修复

（无）

### 3.4 暂不实施

（无）

---

## 附录

### A.1 项目定位

`syn_sqlite` 是一个 **MySQL → SQLite 数据同步应用**，负责将 Web 端 MySQL 数据库中的数据同步至爬虫侧各业务 SQLite 库。采用"多 Worker 串行编排"模式，每个 Worker 对应一个业务领域，按编号顺序依次执行。

### A.2 架构分层

```
main.py（应用编排）
   └── workers/（10 个 Worker，按编号顺序执行）
        ├── 1_syn_region
        ├── 2_syn_cfdi
        ├── 3_syn_cde
        ├── 4_syn_cde_trial
        ├── 5_syn_chictr
        ├── 6_syn_institution      — 按 name 列额外去重
        ├── 7_syn_investigator
        ├── 8_syn_ethic
        ├── 9_syn_company
        └── 10_syn_drug
   └── utils/（共享工具模块）
        ├── mysql.py     — MySQL 连接、列名加载、分页读取
        ├── sqlite.py    — SQLite 连接、INSERT OR IGNORE 批量写入
        ├── sync.py      — 通用单表同步（sync_one_table）
        └── sync_worker.py — 多表同步编排（run_mysql_sqlite_table_sync）
```

### A.3 数据流

```
Web MySQL ──分页读取──→ 按 sync_guid 检查 SQLite 已存在 ──INSERT OR IGNORE──→ 目标 SQLite
```

### A.4 与 syn_mysql 对比

| 对比维度 | syn_mysql | syn_sqlite |
|---------|-----------|------------|
| 方向 | SQLite → MySQL | MySQL → SQLite |
| 源端 | 各业务 SQLite | Web MySQL |
| 目标端 | Web MySQL | 各业务 SQLite |
| 写入方式 | INSERT IGNORE | INSERT OR IGNORE |
| Worker 编排 | 1/2/3 内联，4~10 复用 sync_worker | 全部统一使用 sync_worker |
| SQL 安全 | 后补 `_safe_identifier` | 从始至终使用 |
| 异常跳过 | 后补 `_insert_rows_with_fallback` | 从一开始就有 |
| Config 模式 | 各自手动解析 | 统一的 Config dataclass 模式 |
| 目标库创建 | 无 | 自动创建目标目录 |

### A.5 Worker 一览

| Worker | 目标库路径键 | 同步表 | 特殊逻辑 |
|--------|-----------|--------|----------|
| 1_syn_region | `region_database_path` | 4 张 region_* 表 | — |
| 2_syn_cfdi | `cfdi_database_path` | 4 张 cfdi_* 表 | — |
| 3_syn_cde | `cde_database_path` | 18 张 cde_* 表 | — |
| 4_syn_cde_trial | `cde_trial_database_path` | 8 张 cde_trial_* 表 | — |
| 5_syn_chictr | `ctr_database_path` | 8 张 ctr_* 表 | — |
| 6_syn_institution | `trials_institution_database_path` | 3 张 trials_institution* 表 | name 列额外去重 |
| 7_syn_investigator | `trials_investigator_database_path` | 2 张 trials_investigator* 表 | — |
| 8_syn_ethic | `trials_ethic_database_path` | 2 张 trials_ethic_* 表 | — |
| 9_syn_company | `trials_company_database_path` | 2 张 trials_company* 表 | — |
| 10_syn_drug | `trials_drug_database_path` | 2 张 trials_drug* 表 | — |