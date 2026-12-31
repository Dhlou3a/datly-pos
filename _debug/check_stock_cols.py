import sqlite3
from database import DB_NAME

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()
cursor.execute("PRAGMA table_info(stock)")
columns = cursor.fetchall()
conn.close()

for col in columns:
    print(col)
