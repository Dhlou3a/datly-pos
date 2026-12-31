print("Testing database functions...")
from database import init_db, migrate_database
init_db()
print("init_db OK")
migrate_database()
print("migrate_database OK")

print("Testing tkinter...")
import tkinter as tk
from table_styling import apply_global_style
root = tk.Tk()
print("tk.Tk OK")
apply_global_style(root)
print("apply_global_style OK")
from login_window import LoginWindow
login = LoginWindow(root)
print("LoginWindow instantiated OK")
root.destroy()
print("tk.destroy OK")

print("Testing main_app sub-modules...")

print("Importing dashboard...")
import dashboard
print("dashboard OK")

print("Importing fournisseurs...")
import fournisseurs
print("fournisseurs OK")

print("Importing caisse...")
import caisse
print("caisse OK")

print("Importing stock...")
import stock
print("stock OK")

print("Importing homepage...")
import homepage
print("homepage OK")

print("Importing notification_window...")
import notification_window
print("notification_window OK")

print("All tests SUCCESSFUL")
