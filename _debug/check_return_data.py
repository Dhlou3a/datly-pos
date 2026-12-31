import sqlite3
import os
import platform

def get_db_path():
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly_Supermarket')
    else:
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    return os.path.join(db_dir, 'datly.db')

DB_NAME = get_db_path()

def check_tables():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    print(f"Tables found: {len(tables)}")
    print(" | ".join(tables))
    
    # Check returns_header
    if 'returns_header' in tables:
        cursor.execute("SELECT name FROM PRAGMA_table_info('returns_header')")
        cols = [c[0] for c in cursor.fetchall()]
        print(f"\nColumns in returns_header: {cols}")
        cursor.execute("SELECT * FROM returns_header LIMIT 3")
        rows = cursor.fetchall()
        print("\nReturns Header Sample Rows:")
        for row in rows:
            print(f"  {row}")
            
    # Check for other interesting tables
    for pattern in ['credit', 'avoir', 'ristourne', 'escompte', 'reduc']:
        matches = [t for t in tables if pattern in t.lower()]
        if matches:
            print(f"\nPotential matches for '{pattern}': {matches}")

    conn.close()

if __name__ == "__main__":
    check_tables()
