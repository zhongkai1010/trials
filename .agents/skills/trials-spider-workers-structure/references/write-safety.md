# 数据库写入安全

批量写入必须防止因单批异常导致整批数据丢失。Worker 中的数据库访问还应同时遵循 [trials-spider-sqlite](../../trials-spider-sqlite/SKILL.md)。

## 基本策略

- 分批提交：将全量记录拆分为小批次，每批独立提交。
- 逐条回退：单批失败时，对该批记录逐条重试。
- 失败追溯：记录失败条目的关键字段（如 `name`、`source`）到日志。
- 异常上抛：写操作失败抛出异常，由上层统计 `error`，不要用 `(bool, msg)` 表示成败。

## 批量大小

| 场景 | 推荐批量 | 原因 |
| --- | --- | --- |
| `upsert`（按唯一键） | 500-1000 | 需 `SELECT` 预加载，过大 batch 易导致内存膨胀 |
| `update`（按条件批量同值） | 2000-5000 | 纯写入，但 SQLite 单事务过大有锁风险 |
| `insert`（纯追加） | 200-500 | 每条独立，`executemany` SQL 长度有限 |
| 涉及 JSON 合并的更新 | 逐条 | 逻辑复杂，批量收益低 |

## 示例

```python
@staticmethod
def _safe_batch_upsert(repo, records, logger, batch_size=500):
    """分批 upsert，单批失败时回退逐条写入。"""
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

## 禁止项

- Worker 内裸写 `SELECT` / `INSERT` / `UPDATE` 字符串。
- 引用 `apps/*/database/*`。
- 模块顶层绑定 `SessionLocal`。
- 单批异常直接丢弃整批数据。
