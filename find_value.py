import sqlite3
from database import DB_NAME, get_db_connection

def find_value():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    
    targets = [2622, 2169]
    print(f"Searching for values {targets} in {DB_NAME}...")
    
    for table in tables:
        try:
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [c[1] for c in cursor.fetchall()]
            
            for col in columns:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} = ?", (2622,))
                    if cursor.fetchone()[0] > 0:
                        print(f"FOUND 2622 in {table}.{col}")
                    
                    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} = ?", (2169,))
                    if cursor.fetchone()[0] > 0:
                        print(f"FOUND 2169 in {table}.{col}")
                        
                    # Also check sums
                    cursor.execute(f"SELECT SUM({col}) FROM {table}")
                    s = cursor.fetchone()[0]
                    if s in [2622, 2169]:
                        print(f"FOUND SUM {s} in {table}.{col}")
                except Exception as _db_err:
                    print(f"[DB WARN] find_value.py:34: {_db_err}")
        except Exception as _db_err:
            print(f"[DB WARN] find_value.py:36: {_db_err}")
            
    conn.close()

if __name__ == "__main__":
    find_value()
