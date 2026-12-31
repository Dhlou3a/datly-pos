import sqlite3
import os

print("=== Searching for 'ami' account in all databases ===\n")

# Check backend database
print("1. Backend Database (saas_master.db):")
try:
    conn = sqlite3.connect('backend_server/saas_master.db')
    cursor = conn.cursor()
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    print(f"   Tables: {[t[0] for t in tables]}")
    
    # Try ClientLicense table
    for table in tables:
        table_name = table[0]
        try:
            cursor.execute(f"SELECT * FROM {table_name} WHERE client_name LIKE '%ami%' OR email LIKE '%ami%'")
            rows = cursor.fetchall()
            if rows:
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = [col[1] for col in cursor.fetchall()]
                print(f"\n   Found in table '{table_name}':")
                for row in rows:
                    for i, col in enumerate(columns):
                        print(f"     {col}: {row[i]}")
                    print("     ---")
        except Exception as _db_err:
            print(f"[DB WARN] search_ami_account.py:31: {_db_err}")
    conn.close()
except Exception as e:
    print(f"   Error: {e}")

# Check local database
print("\n2. Local Database (datly.db):")
try:
    conn = sqlite3.connect('datly.db')
    cursor = conn.cursor()
    
    # Check all tables for 'ami'
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    
    for table in tables:
        table_name = table[0]
        try:
            cursor.execute(f"SELECT * FROM {table_name}")
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            for row in rows:
                row_str = str(row).lower()
                if 'ami' in row_str:
                    print(f"\n   Found in table '{table_name}':")
                    for i, col in enumerate(columns):
                        print(f"     {col}: {row[i]}")
                    print("     ---")
        except Exception as _db_err:
            print(f"[DB WARN] search_ami_account.py:61: {_db_err}")
    conn.close()
except Exception as e:
    print(f"   Error: {e}")

print("\n=== Search complete ===")
