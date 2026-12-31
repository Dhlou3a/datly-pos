
import sqlite3
from database import DB_NAME

try:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cursor.fetchall()]
    print("ALL TABLES:", tables)
    
    if 'stock' in tables:
        cursor.execute("PRAGMA table_info(stock)")
        cols = [c[1] for c in cursor.fetchall()]
        print("STOCK COLUMNS:", cols)
        
    conn.close()
except Exception as e:
    print("ERROR:", e)
