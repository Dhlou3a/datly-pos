import sqlite3
from database import DB_NAME
try:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(stock)")
    cols = [row[1] for row in cursor.fetchall()]
    print("Stock Columns:", cols)
    conn.close()
except Exception as e:
    print(e)
