"""确保所有 trials_* 表存在 sync_guid 唯一索引。

trials_standard_* → trials_* 表重命名后，SQLite 不会自动更新 auto-generated
唯一索引名。此脚本扫描各库中所有 trials_* 表，缺失 sync_guid 索引则自动创建。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

# 需要处理的数据库（若文件不存在则跳过）
_DB_NAMES = [
    "trials-spider-institution.db",
    "trials-spider-company.db",
    "trials-spider-drug.db",
    "trials-spider-ethic-committee.db",
    "trials-spider-investigator.db",
]


def _ensure_sync_guid_index(conn: sqlite3.Connection, table_name: str) -> bool:
    """确保指定表存在 uq_{table}_sync_guid 索引，不存在则创建。"""
    idx_name = f"uq_{table_name}_sync_guid"
    existing = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name=?",
        (idx_name,),
    ).fetchone()
    if existing:
        return False

    try:
        conn.execute(
            f"CREATE UNIQUE INDEX IF NOT EXISTS {idx_name} ON {table_name} (sync_guid)"
        )
        conn.commit()
        print(f"    [新建] {idx_name}")
        return True
    except Exception as exc:
        print(f"    [错误] 创建 {idx_name} 失败: {exc}")
        return False


def migrate_db(db_path: Path) -> bool:
    """确保数据库中所有 trials_* 表都有 sync_guid 索引。"""
    conn = sqlite3.connect(str(db_path))
    changed = False
    try:
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'trials_%'"
        ).fetchall()
        if not tables:
            print(f"  无 trials_* 表")
            return False

        for (table_name,) in tables:
            if _ensure_sync_guid_index(conn, table_name):
                changed = True
            else:
                idx = f"uq_{table_name}_sync_guid"
                print(f"    [OK] {table_name}: {idx} 已就绪")
    finally:
        conn.close()
    return changed


def main() -> int:
    data_dir = Path(__file__).resolve().parents[2] / "data"
    any_changed = False

    for db_name in _DB_NAMES:
        db_path = data_dir / db_name
        print(f"\n处理 {db_name}:")
        if not db_path.is_file():
            print(f"  [跳过] 文件不存在")
            continue
        if migrate_db(db_path):
            any_changed = True

    if any_changed:
        print("\n完成，索引已更新。")
    else:
        print("\n无变更。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
