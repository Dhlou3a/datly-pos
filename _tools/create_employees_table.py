import sqlite3

conn = sqlite3.connect('datly.db')
cursor = conn.cursor()

# Create employees table
print("Creating employees table...")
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

print("Employees table created successfully!")

# Check if table was created
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='employees'")
result = cursor.fetchone()
if result:
    print("✓ Employees table exists in database")
else:
    print("✗ Failed to create employees table")

conn.commit()
conn.close()
