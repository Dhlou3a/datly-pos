import sqlite3

conn = sqlite3.connect('datly.db')
cursor = conn.cursor()

# Check all employees
cursor.execute("SELECT id, username, password, role, is_active FROM employees")
employees = cursor.fetchall()

print("Current employees in database:")
for emp in employees:
    print(f"  ID: {emp[0]}, Username: {emp[1]}, Password: {emp[2]}, Role: {emp[3]}, Active: {emp[4]}")

# Update the admin password to admin123
print("\nUpdating admin password to 'admin123'...")
cursor.execute("UPDATE employees SET password = 'admin123' WHERE username = 'admin'")
conn.commit()

print("Password updated! You can now login with:")
print("  Username: admin")
print("  Password: admin123")

conn.close()
