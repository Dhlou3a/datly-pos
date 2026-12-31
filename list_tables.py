import sqlite3
from database import DB_NAME, get_db_connection

conn = get_db_connection()
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("Tables in DB:")
for t in tables:
    print(f"- {t[0]}")
conn.close()
