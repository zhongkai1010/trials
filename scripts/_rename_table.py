import sqlite3

conn = sqlite3.connect("d:/projects/trials/data/trials-spider.db")
cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%institution%'")
tables = [r[0] for r in cursor.fetchall()]
print("相关表:", tables)

if "trials_institution_name" in tables:
    cursor.execute("ALTER TABLE trials_institution_name RENAME TO trials_institution_project")
    conn.commit()
    print("已重命名: trials_institution_name -> trials_institution_project")
else:
    print("未找到 trials_institution_name 表")

cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%institution_project%'")
print("重命名后:", [r[0] for r in cursor.fetchall()])
conn.close()