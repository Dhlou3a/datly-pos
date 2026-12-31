import sqlite3
from database import get_db_connection
import os

def get_db_path():
    appdata = os.getenv('APPDATA')
    if appdata:
        db_dir = os.path.join(appdata, 'Datly_Supermarket')
        return os.path.join(db_dir, 'datly.db')
    return "datly.db"

DB_NAME = get_db_path()
if os.path.exists("real_db_path.txt"):
    with open("real_db_path.txt", "r") as f:
        DB_NAME = f.read().strip()

def check_db_health():
    print(f"--- Database Health Check: {DB_NAME} ---")
    if not os.path.exists(DB_NAME):
        print(f"CRITICAL: {DB_NAME} not found!")
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Check Tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cursor.fetchall()]
    print(f"Tables found: {len(tables)}")
    
    required_tables = ["stock", "sales", "clients", "fournisseurs", "stock_depots"]
    for table in required_tables:
        if table not in tables:
            print(f"FAULT: Missing required table '{table}'!")
        else:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"  - Table '{table}': {count} rows")

    # 2. Check for Duplicate Barcodes
    if "stock" in tables:
        cursor.execute("SELECT barcode, COUNT(*) FROM stock WHERE barcode IS NOT NULL AND barcode != '' GROUP BY barcode HAVING COUNT(*) > 1")
        dupes = cursor.fetchall()
        if dupes:
            print(f"FAULT: Found {len(dupes)} duplicate barcodes in 'stock'!")
            for d in dupes[:5]:
                print(f"    - Barcode {d[0]} has {d[1]} entries")
        else:
            print("OK: No duplicate barcodes found.")

    # 3. Check for Null Prices
    if "stock" in tables:
        cursor.execute("SELECT COUNT(*) FROM stock WHERE price IS NULL OR price = 0")
        zeros = cursor.fetchone()[0]
        if zeros > 0:
            print(f"WARNING: {zeros} products have zero or null retail price.")

    # 4. Check for Orphaned Sales Lines (if table exists)
    if "sales_lines" in tables:
        cursor.execute("SELECT COUNT(*) FROM sales_lines WHERE sale_id NOT IN (SELECT id FROM sales)")
        orphans = cursor.fetchone()[0]
        if orphans > 0:
            print(f"FAULT: {orphans} orphaned sales_lines found (no parent sale)!")

    # 5. Check License
    print("\n--- Environment Check ---")
    if os.path.exists(".developer_mode"):
        print("INFO: developer_mode detected. License checks will be bypassed.")
    else:
        print("INFO: Non-developer mode. Regular license rules apply.")

    # 6. Check for Error Logs
    if os.path.exists("error_log.txt"):
        print(f"WARNING: 'error_log.txt' exists. Size: {os.path.getsize('error_log.txt')} bytes.")
    if os.path.exists("error.log"):
        print(f"WARNING: 'error.log' exists. Size: {os.path.getsize('error.log')} bytes.")

    conn.close()

if __name__ == "__main__":
    check_db_health()
