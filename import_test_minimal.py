print("BASIC START")
import sys
print(f"Python version: {sys.version}")
print("Attempting to import main_app...")
print("Importing ctypes...")
import ctypes
print("ctypes imported")

print("Testing database functions...")
from database import init_db, migrate_database
init_db()
print("init_db OK")
migrate_database()
print("migrate_database OK")

print("Testing activity logger...")
from activity_logger import log_activity
log_activity("TEST DEBUG", "Diagnostic run")
print("log_activity OK")

print("Testing LicenseManager...")
from license_manager import LicenseManager
lm = LicenseManager()
print(f"License OK: {lm.is_licensed()}")

print("All tests SUCCESSFUL")
