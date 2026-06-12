---
name: trials-spider-sqlite
description: trials-spider 数据库操作规范。涵盖 MCP SQLite 调试、Session 管理、Worker 中通过 database 包访问数据库。设计表或编写数据库相关代码时应先参考此技能与 rules/trials-spider 下的 Model/Repository 规范。
---

# trials-spider 数据库操作规范

本项目使用 **SQLAlchemy ORM + Repository 模式**，所有业务代码通过 **`database/`** 包操作数据库。

开发调试时优先使用 **MCP SQLite** 工具；正式业务逻辑一律走 **Model + Repository**，禁止在 Worker 中写裸 SQL 或维护 `apps/*/database/` 模块。

> 表字段顺序与 Python 结构化规范已提取为 Rules，见：
> - `.trae/rules/trials-spider/database-models.md`
> - `.trae/rules/trials-spider/database-repositories.md`
> - `.trae/rules/trials-spider/python-code-style.md`

---

## Quick start

| 场景 | 做法 |
|------|------|
| 临时查表、改字段、验证 SQL | MCP：`list_tables` / `describe_table` / `read_query` / `write_query` |
| 应用主库读写 | `init_db` + `get_session_local()()` 或 `session_scope` + `XxxRepository` |
| 新建表 | `database/models/` 建 Model → `database/repositories/` 建 Repository → `main.py` 中 `create_tables()` |
| 已废弃 | `apps/*/database/`、`common.sqlite.SQLiteClient`、`create_database_connection` 等旧接口 |

---

## 一、MCP SQLite 工具（调试优先）

需要**实时查看/修改库表、临时查询**时，优先 MCP，不要写一次性脚本。

### 可用的 MCP 服务（按数据源）

| MCP 服务 | 用途 |
|----------|------|
| `mcp-sqlite-spider-cde` | CDE 药品审评库 |
| `mcp-sqlite-spider-cde-trial` | CDE 临床试验详情库 |
| `mcp-sqlite-spider-cfdi` | CFDI 库 |
| `mcp-sqlite-spider-ctr` | ChiCTR 库 |
| `mcp-sqlite-spider-region` | 行政区划库 |
| `mcp-sqlite-trials-spider-institution` | 机构库 |
| `mcp-sqlite-trials-spider-investigator` | 研究者库 |
| `mcp-sqlite-trials-spider-drug` | 药品库 |
| `mcp-sqlite-trials-spider-company` | 企业库 |
| `mcp-sqlite-trials-spider-ethic-committee` | 伦理委员会库 |

SQLite 文件位于 monorepo 根目录 `data/`（见 `.agents/mcp.json`）。

### 常用方法

| 方法 | 说明 |
|------|------|
| `list_tables` | 列出所有表 |
| `describe_table(table_name)` | 查看表结构 |
| `read_query(query)` | 执行 `SELECT` |
| `write_query(query)` | 执行 `INSERT` / `UPDATE` / `DELETE` |
| `create_table(query)` | 执行 `CREATE TABLE` |

### 示例

```
describe_table("ctr_trials")
read_query("SELECT registration_number, is_download FROM ctr_trials LIMIT 10")
write_query("UPDATE ctr_trials SET is_download = 1 WHERE id = 1")
```

**规则**：

- 临时查询/改数 → MCP
- 业务流程内持久化 → Repository
- MCP 上的 DDL/DML 是临时的；表结构最终须同步到 `database/models/`

---

## 二、目录结构（`database/`）

```
database/
├── model.py            # BaseModel 声明式基类
├── base.py             # init_db、get_session_local、session_scope、create_tables
├── model_registry.py   # 库文件 basename → models 子模块；create_tables 仅建对应表
├── models/             # ORM Model，按数据源分文件（region.py、cde.py、chictr.py …）
│   └── __init__.py     # 统一导出 Model（业务 import 用）
└── repositories/       # 一表一文件，封装查询与写入
    ├── base.py         # BaseRepository 泛型基类
    └── __init__.py     # 导出各 Repository
```

**禁止**在 `apps/<app>/database/` 新增或恢复 CRUD；已迁移的应用只保留 `database` 层。

---

## 三、库文件与 models 模块映射

`init_db(db_path=...)` + `create_tables()` 只会创建**当前库**对应 models 文件中的表，不会在 `spider-ctr.db` 里误建 CDE/region 表。

| 库文件 | models 模块 |
|--------|-------------|
| `spider-region.db` | `region` |
| `spider-ctr.db` | `chictr` |
| `spider-cfdi.db` | `cfdi` |
| `spider-cde.db` | `cde` |
| `spider-cde-trial.db` | `cde_trial` |
| `trials-spider.db` | `institution`, `investigator` |

---

## 四、Session 管理

### 应用主库（单库、Worker 主流程）

```python
from database.base import init_db, get_session_local, create_tables

# main.py
init_db(db_path=db_cfg.database_path)
create_tables()

# Worker / 线程任务内
init_db(db_path=cfg.database_path)
with get_session_local()() as session:
    repo = CTRTrialsRepository(session)
    inserted, updated = repo.upsert_many(rows)
    session.commit()  # 若 Repository 内未 commit
```

**不要**在模块顶层 `from database.base import SessionLocal` 后直接使用——须用 **`get_session_local()()`** 在运行时获取（避免未 `init_db` 时为 `None`）。

### 多库 / 外部库路径（CDE、CTR 等）

使用 **`session_scope(db_path)`**：为指定路径创建独立引擎与会话，不污染全局 `init_db` 状态，适合 investigator 等跨库读写。

```python
from database.base import session_scope

with session_scope(cfg.ctr_db_path) as session:
    repo = CTRTrialsInvestigatorsRepository(session)
    rows = repo.list_unprocessed(...)
```

`session_scope` 退出时自动 `commit`；异常时 `rollback`。

### 测试

```python
init_db(db_path=":memory:")
import database.models  # noqa: F401
from database.base import create_tables

create_tables()
with get_session_local()() as session:
    repo = RegionCountryCodeRepository(session)
    ...
```

---

## 五、Worker 中的标准用法

```python
from common.exceptions import DatabaseError
from database.base import init_db, get_session_local
from database.repositories.ctr_trials import CTRTrialsRepository


def _upsert_rows(self, cfg, rows: list) -> tuple[int, int, int]:
    try:
        init_db(db_path=cfg.database_path)
        with get_session_local()() as session:
            repo = CTRTrialsRepository(session)
            inserted, updated = repo.upsert_many(rows)
            return inserted, updated, 0
    except DatabaseError:
        raise
    except Exception as exc:
        raise DatabaseError(
            "写入数据库失败",
            context={"section": self.SECTION},
            cause=exc,
        ) from exc
```

**规则**：

- 数据库操作抽到 `_upsert_rows`、`_load_pending` 等私有方法
- `_execute_steps` 里用 `try/except DatabaseError` + `self.on_step_error(exc)` 或步骤内处理
- **禁止**在 Worker 中写 `SELECT`/`INSERT` 字符串；**禁止**引用 `apps/*/database/*`
- 写操作失败抛异常，由上层记 `error` 计数，不要用 `(bool, msg)` 表示成败

---

## 六、修改表结构检查清单

1. MCP：`describe_table` / `read_query` 验证
2. `database/models/<source>.py` 更新 `Column`（遵循 `database-models.md` Rule）
3. `database/repositories/<table>.py` 补充查询/写入方法（遵循 `database-repositories.md` Rule）
4. `database/models/__init__.py`、`repositories/__init__.py` 注册导出
5. 相关应用 `main.py` 确认 `import database.models` + `create_tables()`

---

## 七、关键禁止项

| 禁止 | 应使用 |
|------|--------|
| `apps/*/database/db.py` 及表级 CRUD 模块 | `database/repositories/*` |
| `common.sqlite.SQLiteClient`（新业务） | `init_db` + Repository |
| Worker 内裸 SQL | Repository 方法 |
| 模块级绑定 `SessionLocal` | `get_session_local()()` 或 `session_scope` |
| 返回 `bool` 表示写入成败 | 抛异常，上层 `try/except` 统计 |

---

## 适用范围

在 trials-spider 中涉及以下任务时启用本 Skill：

- 调试 SQLite 数据（MCP）
- Session 管理与多库访问
- Worker 中的数据库读写模式
- 表结构修改流程

表字段顺序参考 `.agents/rules/trials-spider-sqlite-fields.mdc`；Python 结构化与函数拆分参考 `.agents/rules/trials-spider-python-style.mdc`。
