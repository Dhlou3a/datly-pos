import sqlite3
from database import get_db_connection
import os

DB_NAME = "datly.db"

def fix_schema():
    print(">> Starting schema repair...")
    if not os.path.exists(DB_NAME):
        print(f"[ERROR] Database {DB_NAME} not found!")
        return

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Ensure 'employees' table exists (it's critical for login)
    print(">> Verifying 'employees' table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_code TEXT UNIQUE,
            full_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            address TEXT,
            role TEXT DEFAULT 'Cashier',
            department TEXT,
            hire_date TEXT,
            salary REAL DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            username TEXT UNIQUE,
            password TEXT,
            permissions TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 2. Add missing columns to 'stock'
    print(">> Checking 'stock' columns...")
    cursor.execute("PRAGMA table_info(stock)")
    cols = [c[1] for c in cursor.fetchall()]
    
    for col, definition in [
        ('prix_gros', 'REAL DEFAULT 0'),
        ('prix_detail', 'REAL DEFAULT 0'),
        ('prix_revendeur', 'REAL DEFAULT 0'),
        ('numero_serie', 'TEXT'),
        ('warranty_months', 'INTEGER DEFAULT 12'),
        ('last_pump', 'REAL DEFAULT 0')
    ]:
        if col not in cols:
            print(f"   + Adding '{col}'...")
            try:
                cursor.execute(f"ALTER TABLE stock ADD COLUMN {col} {definition}")
            except Exception as e:
                print(f"     [WARN] Error adding {col}: {e}")

    # 3. Restore admin account
    print(">> Restoring admin account...")
    cursor.execute("SELECT id FROM employees WHERE username = 'admin'")
    if cursor.fetchone():
        cursor.execute("UPDATE employees SET password = 'admin123' WHERE username = 'admin'")
    else:
        cursor.execute("""
            INSERT INTO employees (employee_code, full_name, role, username, password, permissions, is_active)
            VALUES ('EMP-001', 'Admin', 'Admin', 'admin', 'admin123', 'ALL', 1)
        """)
    
    conn.commit()
    conn.close()
    print(">> Schema repair completed successfully.")

if __name__ == "__main__":
    fix_schema()

