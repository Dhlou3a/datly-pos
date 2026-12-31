import sqlite3
import time
from database import DB_NAME, get_db_connection

def force_init():
    print(f"Attempting to force initialize admin in {DB_NAME}...")
    
    max_retries = 5
    for i in range(max_retries):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Ensure table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee_code TEXT UNIQUE,
                    full_name TEXT NOT NULL,
                    role TEXT DEFAULT 'Cashier',
                    is_active INTEGER DEFAULT 1,
                    username TEXT UNIQUE,
                    password TEXT,
                    permissions TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Check if exists
            cursor.execute("SELECT COUNT(*) FROM employees WHERE username='admin'")
            if cursor.fetchone()[0] == 0:
                cursor.execute("""
                    INSERT INTO employees 
                    (employee_code, full_name, role, username, password, permissions, is_active)
                    VALUES ('EMP-0001', 'Administrator', 'Admin', 'admin', 'admin123', 'ALL', 1)
                """)
                conn.commit()
                print("SUCCESS: Admin account created (admin / admin123)")
            else:
                print("INFO: Admin already exists.")
            
            conn.close()
            return True
            
        except sqlite3.OperationalError as e:
            if "locked" in str(e).lower():
                print(f"Database is locked (attempt {i+1}/{max_retries}). PLEASE CLOSE THE APP!")
                time.sleep(2)
            else:
                print(f"Error: {e}")
                return False
    
    print("FAILED: Could not unlock database. Please make sure main.py is NOT running.")
    return False

if __name__ == "__main__":
    force_init()
