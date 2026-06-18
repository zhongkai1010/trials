import sqlite3

conn = sqlite3.connect("d:/projects/trials/data/trials-spider-institution.db")
cursor = conn.execute("ALTER TABLE trials_institution_name RENAME TO trials_institution_project")
conn.commit()
print("trials-spider-institution.db: trials_institution_name -> trials_institution_project")
conn.close()