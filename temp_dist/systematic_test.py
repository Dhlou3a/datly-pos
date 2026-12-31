print("1. Testing tkinter...")
import tkinter as tk
print("OK")

print("2. Testing database imports...")
from database import init_db, migrate_database
print("OK")

print("3. Testing activity_logger...")
from activity_logger import log_activity
print("OK")

print("4. Testing license_manager...")
from license_manager import LicenseManager
print("OK")

print("5. Testing main_app...")
import main_app
print("OK")

print("6. Testing login_window...")
import login_window
print("OK")

print("7. Testing table_styling...")
import table_styling
print("OK")

print("8. Testing init_db...")
init_db()
print("OK")

print("9. Testing migrate_database...")
migrate_database()
print("OK")

print("10. Testing log_activity...")
log_activity("DEBUG RUN", "Testing startup flow")
print("OK")

print("11. Testing LicenseManager...")
lm = LicenseManager()
print(f"Is Licensed: {lm.is_licensed()}")
print("OK")

print("12. Testing tk.Tk and styling...")
root = tk.Tk()
from table_styling import apply_global_style
apply_global_style(root)
print("OK")

print("13. Testing LoginWindow instantiation...")
from login_window import LoginWindow
login = LoginWindow(root)
print("OK")

root.destroy()
print("ALL TESTS PASSED")
