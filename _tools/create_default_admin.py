import sqlite3

conn = sqlite3.connect('datly.db')
cursor = conn.cursor()

# Check if any employees exist
cursor.execute("SELECT COUNT(*) FROM employees WHERE is_active = 1")
count = cursor.fetchone()[0]

if count == 0:
    print("No active employees found. Creating default admin...")
    cursor.execute("""
        INSERT INTO employees (employee_code, full_name, role, username, password, permissions, is_active)
        VALUES ('EMP-0001', 'admin', 'Admin', 'admin', 'admin', 'ALL', 1)
    """)
    conn.commit()
    print("Default admin created!")
    print("Username: admin")
    print("Password: admin")
else:
    print(f"Found {count} active employee(s) in database")
    cursor.execute("SELECT username, role FROM employees WHERE is_active = 1")
    for user in cursor.fetchall():
        print(f"  - {user[0]} ({user[1]})")

conn.close()
