import sqlite3
from database import get_db_connection
import os

DB_NAME = "datly.db"

def get_schema():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='payments'")
    res = c.fetchone()
    if res:
        print(res[0])
    
    # Also get table info for other related tables
    for table in ['payments', 'checks', 'promissory_notes', 'bank_accounts']:
        print(f"\n--- {table} ---")
        try:
            c.execute(f"PRAGMA table_info({table})")
            for col in c.fetchall():
                print(col)
        except Exception:
            print("Table not found")
            
    conn.close()

if __name__ == "__main__":
    get_schema()
