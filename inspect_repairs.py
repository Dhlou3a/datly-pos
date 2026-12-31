import sqlite3
from database import DB_NAME, get_db_connection

def inspect():
    print(f"Connecting to {DB_NAME}...")
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        print("Checking tables...")
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='repairs'")
        table = cursor.fetchone()
        
        if table:
            print("Table 'repairs' exists.")
            print("Columns:")
            cursor.execute("PRAGMA table_info(repairs)")
            columns = cursor.fetchall()
            for col in columns:
                print(col)
        else:
            print("Table 'repairs' does NOT exist.")
            
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect()
