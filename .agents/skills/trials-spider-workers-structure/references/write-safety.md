# 数据库写入安全

批量写入必须防止因单批异常导致整批数据丢失。Worker 中的数据库访问还应同时遵循 [trials-spider-sqlite](../../trials-spider-sqlite/SKILL.md)。

## Repository 与 Worker 职责边界

| 层级 | 职责 | 禁止 |
| --- | --- | --- |
| **Repository** | 分批提交、单批失败逐条回退；存在失败行时抛出结构化异常（携带 `inserted`、`errors`、`cause`） | 使用 `logger` / `loguru` 记录业务失败；静默 `except` 后仅返回错误计数而不抛异常 |
| **Worker / utils** | 调用 Repository；捕获写库异常；记录失败条数、首条原因、可操作的修复提示；汇总 `make_result` | 裸写 SQL；在 Repository 调用处传入 `logger` 让其写日志 |

原则：**数据层抛异常，编排层记日志。**

## 基本策略

- 分批提交：将全量记录拆分为小批次，每批独立提交。
- 逐条回退：单批失败时，对该批记录逐条重试。
- 异常上抛：写操作存在失败行时，Repository 抛出结构化异常，不要用 `(bool, msg)` 表示成败。
- 日志兜底：Worker 或 `apps/<app>/utils/` 辅助函数捕获异常后，再记录失败条数、原因与修复建议。

## 批量大小

| 场景 | 推荐批量 | 原因 |
| --- | --- | --- |
| `upsert`（按唯一键） | 500-1000 | 需 `SELECT` 预加载，过大 batch 易导致内存膨胀 |
| `update`（按条件批量同值） | 2000-5000 | 纯写入，但 SQLite 单事务过大有锁风险 |
| `insert`（纯追加） | 200-500 | 每条独立，`executemany` SQL 长度有限 |
| 涉及 JSON 合并的更新 | 逐条 | 逻辑复杂，批量收益低 |

## Repository 示例

参考 `database/repositories/statistic_row_insert.py`：

```python
class StatisticInsertError(Exception):
    """统计表批量写入存在失败行。"""

    def __init__(self, *, inserted: int, errors: int, cause: Exception | None = None) -> None:
        self.inserted = inserted
        self.errors = errors
        self.cause = cause
        super().__init__(f"统计写入失败: 成功 {inserted} 条, 失败 {errors} 条")


def insert_statistic_rows_in_batches(...) -> tuple[int, int]:
  """分批写入；存在失败行时抛出 StatisticInsertError，不写日志。"""
  ...
  if errors:
      raise StatisticInsertError(inserted=inserted, errors=errors, cause=first_exc)
  return inserted, 0
```

要点：

- Repository 内只做批量/逐条回退，不引入 `logger` 参数。
- 保留首条底层异常到 `cause`，供 Worker 输出可读原因。
- 成功时返回 `(inserted, 0)`；存在失败行时抛异常，不把错误计数藏在返回值里让调用方猜。

## Worker / utils 兜底示例

参考 `apps/cde_trial/utils/statistic_insert.py` 与 `apps/company/workers/13_cde_trial_sponsor_statistics/run.py`：

```python
# utils：捕获 Repository 异常并记日志
def replace_statistic_rows(repo, stats, *, batch_size, logger) -> tuple[int, int]:
    try:
        return repo.replace_all(stats, batch_size=batch_size)
    except StatisticInsertError as exc:
        logger.warning("  写入失败条数: {}", exc.errors)
        if exc.cause is not None:
            logger.error("  写入失败原因: {}", exc.cause)
        if stats and exc.errors >= len(stats):
            logger.error("  全部写入失败，常见原因：数据库表结构与 ORM 不一致，请执行 scripts/init_databases.bat 同步")
        return exc.inserted, exc.errors


# Worker：步骤内调用辅助函数，不在 Repository 传 logger
with self.step(5, "写入统计表", end_division=False):
    with get_session_local()() as session:
        repo = CDETrialSponsorStatisticRepository(session)
        inserted, errors = replace_statistic_rows(
            repo, stats, batch_size=cfg.batch_size, logger=self.logger
        )
```

多个相似 Worker 可共用同一 `utils` 兜底函数，避免在三个 `run.py` 中重复 `try/except` 与日志文案。

## 禁止项

- Worker 内裸写 `SELECT` / `INSERT` / `UPDATE` 字符串。
- 引用 `apps/*/database/*`。
- 模块顶层绑定 `SessionLocal`。
- 单批异常直接丢弃整批数据。
- Repository 内记录业务失败日志或吞掉异常仅返回错误计数。
- 向 Repository 方法传入 `logger` 参数用于写失败日志。
