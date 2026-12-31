import sqlite3
from database import DB_NAME

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()
try:
    cursor.execute("PRAGMA table_info(settings)")
    columns = cursor.fetchall()
    print("Columns in settings table:")
    for col in columns:
        print(col)
except Exception as e:
    print(e)
conn.close()
