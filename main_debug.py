# Debug main.pyw
import tkinter as tk
import os
import sys

# Path setup
sys.path.append(os.path.dirname(__file__))

print("[DEBUG] Root creation")
root = tk.Tk()
root.title("Debug Datly")
root.geometry("600x400")

print("[DEBUG] Importing app modules")
try:
    from database import init_db, migrate_database
    from login_window import LoginWindow
    from license_manager import LicenseManager
    from table_styling import apply_global_style
    print("[DEBUG] Modules imported")
except Exception as e:
    import traceback
    print(f"[DEBUG] Import error: {e}")
    print(traceback.format_exc())
    sys.exit(1)

print("[DEBUG] Init DB")
init_db()
migrate_database()

print("[DEBUG] Setup Layout")
bg_color = "#f0f0f0"
root.configure(bg=bg_color)
apply_global_style(root)

print("[DEBUG] Showing LoginWindow")
login = LoginWindow(root)

print("[DEBUG] Starting mainloop")
root.mainloop()
print("[DEBUG] Mainloop exited")
