import sqlite3
import os

# Find the local database
db_paths = ['datly.db', 'data/datly.db', os.path.expanduser('~/AppData/Local/Datly/datly.db')]

for db_path in db_paths:
    if os.path.exists(db_path):
        print(f"Found database at: {db_path}")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check for employees table (where admin password might be)
        try:
            cursor.execute("SELECT username, password, role FROM employees WHERE username LIKE '%ami%' OR username LIKE '%admin%'")
            rows = cursor.fetchall()
            if rows:
                print("\nEmployees matching 'ami' or 'admin':")
                for r in rows:
                    print(f"  Username: {r[0]}")
                    print(f"  Password: {r[1]}")
                    print(f"  Role: {r[2]}")
                    print("  ---")
        except Exception as e:
            print(f"Error checking employees: {e}")
        
        conn.close()
        break
else:
    print("Database not found in any expected location")
