# syn_sqlite 项目优化方案

> 创建日期：2026-06-15
> 分析范围：`trials-spider/apps/syn_sqlite/` 全部代码文件

---

## 第一部分：项目定位与整体架构
`syn_sqlite` 是一个 **MySQL → SQLite 数据同步应用**，负责将 Web 端 MySQL 数据库中的数据同步至爬虫侧各业务 SQLite 库。采用"多 Worker 串行编排"模式，每个 Worker 对应一个业务领域，按编号顺序依次执行。

**架构分层：**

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

### 数据流
```
Web MySQL ──分页读取──→ 按 sync_guid 检查 SQLite 已存在 ──INSERT OR IGNORE──→ 目标 SQLite
```

### 与 syn_mysql 关系
`syn_sqlite` 是 `syn_mysql` 的反向同步应用：
| 对比维度 | syn_mysql | syn_sqlite |
|---------|-----------|------------|
| 方向 | SQLite → MySQL | MySQL → SQLite |
| 源端 | 各业务 SQLite | Web MySQL |
| 目标端 | Web MySQL | 各业务 SQLite |
| 写入方式 | INSERT IGNORE | INSERT OR IGNORE |
| 表映射 | 同名 | 同名 |

### main.py 编排逻辑
1. 加载 `config.ini` 配置
2. 初始化应用级日志
3. 定义 Worker 列表（10 个，按顺序）
4. 依次检查每个 Worker 的 `enabled` 配置，启用则调用 `worker_cls.main()`

### 设计特点
- 所有 Worker 统一使用 `sync_worker.py` 的 `run_mysql_sqlite_table_sync`（遵循优化建议，从一开始就采用统一编排模式）
- 批量写入失败时逐条回退，避免单条脏数据导致整批丢失
- 使用 `INSERT OR IGNORE` 依赖目标表唯一约束去重

---

## 第二部分：Worker 职责与配置

### Worker 一览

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

### 通用同步流程

```
步骤1: 加载配置和初始化
   ├── load_config_safe() → 获取 Config dataclass
   ├── 检查 enabled
   └── 检查目标 SQLite 父目录是否存在

步骤2: 检查源目标表是否存在
   ├── 打开 MySQL + SQLite 连接
   ├── 遍历表映射列表，检查源表/目标表存在性
   └── 输出检查日志

步骤3~N: 逐表同步
   ├── 跳过不存在源/目标表的映射
   ├── 统计源表行数
   ├── 调用 sync_one_table() 执行同步
   │   ├── 分页读取 MySQL（按 id 升序，每批 1000 行）
   │   ├── 查询 SQLite 中已存在的 sync_guid（去重）
   │   ├── 检查额外去重列（如 name）
   │   ├── INSERT OR IGNORE 批量写入 SQLite
   │   └── 汇总统计
   └── 输出同步结果

步骤N+1: 汇总结果
```

---

## 第三部分：需求与技术方案
### 核心需求
1. 将 Web MySQL 数据按 `sync_guid` 去重同步至各业务 SQLite
2. 支持批量写入失败时逐条回退
3. 遵循 `trials-spider` Worker 开发规范（BaseWorker、Config dataclass、step 编排）
4. 10 个 Worker 覆盖所有业务领域

### 已实现方案

#### 1. 批量写入 + 逐条回退
`utils/sync.py` 的 `_insert_rows_with_fallback()`：
```python
try:
    inserted = insert_rows_ignore(sqlite_conn, target_table, common_cols, rows)
    return inserted, 0
except Exception as exc:
    # 逐条回退：确保仅脏数据丢失而非整批
    for row in rows:
        try:
            insert_rows_ignore(sqlite_conn, target_table, common_cols, [row])
            inserted += 1
        except Exception:
            errors += 1
```

#### 2. 安全标识符校验
所有 SQL 操作都经过 `_safe_identifier()` 和 `_safe_col_list()` 校验，防止 SQL 注入。

#### 3. 统一的 sync_worker 编排
所有 10 个 Worker 均通过 `run_mysql_sqlite_table_sync()` 共享编排逻辑。

#### 4. 额外去重列支持
`6_syn_institution` 的 `trials_institution` 表按 `name` 列额外去重。

---

## 第四部分：文件清单与代码行数

| 文件 | 行数 | 主要内容 |
|------|------|---------|
| main.py | 87 | 应用编排入口 |
| config.ini | 300+ | 配置文件 |
| constants.py | 5 | 应用常量 |
| utils/__init__.py | 1 | 模块声明 |
| utils/mysql.py | 180+ | MySQL 读取辅助函数 |
| utils/sqlite.py | 120+ | SQLite 写入辅助函数 |
| utils/sync.py | 200+ | 通用单表同步 |
| utils/sync_worker.py | 180+ | 多表同步编排 |
| workers/1_syn_region/run.py | 130+ | 区域同步 |
| workers/2_syn_cfdi/run.py | 130+ | CFDI 同步 |
| workers/3_syn_cde/run.py | 150+ | CDE 同步 |
| workers/4_syn_cde_trial/run.py | 135+ | CDE 临床试验同步 |
| workers/5_syn_chictr/run.py | 135+ | ChiCTR 同步 |
| workers/6_syn_institution/run.py | 140+ | 机构同步（含 name 去重） |
| workers/7_syn_investigator/run.py | 135+ | 研究者同步 |
| workers/8_syn_ethic/run.py | 135+ | 伦理委员会同步 |
| workers/9_syn_company/run.py | 135+ | 企业同步 |
| workers/10_syn_drug/run.py | 135+ | 药品同步 |
| workers/__init__.py | 100+ | Worker 注册 |

### 与 syn_mysql 对比优势

| 对比维度 | syn_mysql | syn_sqlite（新应用） |
|---------|-----------|-------------------|
| Worker 编排 | 1/2/3 内联，4~10 复用 sync_worker | 全部统一使用 sync_worker |
| SQL 安全 | 后补 `_safe_identifier` | 从始至终使用 |
| 批量回退 | 后补 `_insert_rows_with_fallback` | 从一开始就有 |
| Config 模式 | 各自手动解析 | 统一的 Config dataclass 模式 |
| 目标库创建 | 无 | 自动创建目标目录 |
