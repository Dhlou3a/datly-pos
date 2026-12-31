import tkinter as tk
from database import init_db, migrate_database
from main_app import MainApp
from login_window import LoginWindow
from license_manager import LicenseManager
from license_activation import LicenseActivationWindow
from activity_logger import log_activity
from table_styling import apply_global_style
import sys

print("Step 1: Init DB")
init_db()
print("Step 2: Migrate DB")
migrate_database()
print("Step 3: Log Activity")
log_activity("Démarrage de l'application", "L'application a été lancée sur cet ordinateur.")

print("Step 4: License Manager")
lm = LicenseManager()

print("Step 5: Check License")
if lm.is_developer():
    print("Developer mode detected")
elif not lm.is_licensed():
    print("Not licensed, showing activation")
    # simplified test skip for now or just run it
else:
    print("Licensed OK")

print("Step 6: Root Window")
root = tk.Tk()
root.title("Datly Debug")
apply_global_style(root)

print("Step 7: Login Window")
login_window = LoginWindow(root)
print("Step 8: Mainloop")
# root.mainloop() # skip for automated test or run it
print("Debug finished")
