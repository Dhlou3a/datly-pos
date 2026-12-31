import sqlite3
from database import DB_NAME, get_db_connection

def initialize_admin():
    print(f"Connecting to database: {DB_NAME}...")
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='employees'")
        if not cursor.fetchone():
            print("Error: 'employees' table does not exist. Please run migration first.")
            conn.close()
            return

        # Check if any admin already exists
        cursor.execute("SELECT COUNT(*) FROM employees WHERE role = 'Admin'")
        count = cursor.fetchone()[0]
        
        if count > 0:
            print("An administrator account already exists. Skipping initialization.")
        else:
            # Insert the admin account
            # employee_code, full_name, role, username, password, permissions, is_active
            cursor.execute("""
                INSERT INTO employees 
                (employee_code, full_name, role, username, password, permissions, is_active)
                VALUES ('EMP-0001', 'Administrator', 'Admin', 'admin', 'admin123', 'ALL', 1)
            """)
            conn.commit()
            print("Successfully created admin account: admin / admin123")
            
        conn.close()
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    initialize_admin()
