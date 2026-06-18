import sqlite3
import os

dbs = [
    "trials-spider-institution.db",
    "trials-spider-investigator.db",
    "trials-spider-company.db",
    "trials-spider-drug.db",
    "trials-spider-ethic-committee.db",
]

base = "d:/projects/trials/data"
for db_name in dbs:
    path = os.path.join(base, db_name)
    if not os.path.exists(path):
        continue
    conn = sqlite3.connect(path)
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%institution_name%'")
    tables = [r[0] for r in cursor.fetchall()]
    if tables:
        print(f"{db_name}: {tables}")
    conn.close()

print("检查完成")