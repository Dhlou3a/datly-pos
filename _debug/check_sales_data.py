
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

try:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    print(f"Checking DB: {DB_NAME}")
    
    for table in ['sales_documents', 'sales_lines']:
        cursor.execute(f"PRAGMA table_info({table})")
        cols = [c[1] for c in cursor.fetchall()]
        print(f"\nColumns in {table}:")
        print(cols)
    
    # Check for recent sales
    print("\nRecent Sales Headers (last 5):")
    cursor.execute("SELECT id, date, total_ttc, total_remise FROM sales_documents ORDER BY id DESC LIMIT 5")
    for row in cursor.fetchall():
        print(row)
        
    print("\nRecent Sales Lines (last 5):")
    cursor.execute("SELECT doc_id, designation, quantity, remise_percent, total_line FROM sales_lines ORDER BY id DESC LIMIT 5")
    for row in cursor.fetchall():
        print(row)

    conn.close()
except Exception as e:
    print("ERROR:", e)
