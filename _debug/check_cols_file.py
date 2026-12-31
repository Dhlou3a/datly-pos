import sqlite3
from database import DB_NAME
import os

# Ensure we use absolute path if DB_NAME depends on CWD and we assume it works
# DB_NAME in database.py uses APPDATA usually.

try:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(stock)")
    cols = [row[1] for row in cursor.fetchall()]
    with open("cols.txt", "w") as f:
        f.write(str(cols))
    conn.close()
except Exception as e:
    with open("cols.txt", "w") as f:
        f.write(f"Error: {e}")
