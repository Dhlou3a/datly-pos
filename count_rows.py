import sqlite3
from database import get_db_connection
import os

DB_NAME = "datly.db"

def count_all():
    if not os.path.exists(DB_NAME):
        print(f"{DB_NAME} not found.")
        return
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    
    print(f"--- Table Row Counts for {DB_NAME} ---")
    for table in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"{table}: {count}")
        except Exception as e:
            print(f"Error counting {table}: {e}")
    conn.close()

if __name__ == "__main__":
    count_all()
