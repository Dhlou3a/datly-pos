import sqlite3

def check_employees():
    conn = sqlite3.connect('datly.db')
    cursor = conn.cursor()
    
    # Check if table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='employees'")
    table_exists = cursor.fetchone() is not None
    print(f"Table 'employees' exists: {table_exists}")
    
    if table_exists:
        # Check total count
        cursor.execute("SELECT COUNT(*) FROM employees")
        total = cursor.fetchone()[0]
        print(f"Total employees: {total}")
        
        # Check active count
        cursor.execute("SELECT COUNT(*) FROM employees WHERE is_active = 1")
        active = cursor.fetchone()[0]
        print(f"Active employees: {active}")
        
        # List all employees (excluding sensitive info if needed, but here it's for debugging)
        cursor.execute("SELECT employee_code, full_name, role, username, is_active FROM employees")
        employees = cursor.fetchall()
        print("Employee list:")
        for emp in employees:
            print(emp)
    
    conn.close()

if __name__ == '__main__':
    check_employees()
