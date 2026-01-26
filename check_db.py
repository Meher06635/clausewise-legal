import sqlite3
import os

db_path = "instance/clausewise.db"
if not os.path.exists(db_path):
    print(f"Database not found at {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
c = conn.cursor()
c.execute("SELECT id, filename, clause, created_at FROM history ORDER BY id DESC LIMIT 5")
rows = c.fetchall()
for row in rows:
    print(f"ID: {row[0]} | File: {row[1]} | Clause Preview: {str(row[2])[:50]}... | Date: {row[3]}")
conn.close()
