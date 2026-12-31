"""
Quick test to see if main.py runs properly
"""
import sys
sys.path.insert(0, r'C:\Users\amin\Desktop\Datly')

print("Testing main.py startup...")

try:
    # Test imports
    print("Testing imports...")
    from database import init_db, migrate_database
    print("  - database module OK")
    
    from main_app import MainApp
    print("  - main_app module OK")
    
    from login_window import LoginWindow
    print("  - login_window module OK")
    
    from license_manager import LicenseManager
    print("  - license_manager module OK")
    
    # Test database init
    print("\nTesting database initialization...")
    init_db()
    print("  - init_db() OK")
    
    migrate_database()
    print("  - migrate_database() OK")
    
    # Test license manager
    print("\nTesting license manager...")
    lm = LicenseManager()
    print(f"  - Is developer: {lm.is_developer()}")
    print(f"  - Is licensed: {lm.is_licensed()}")
    
    print("\n*** ALL STARTUP CHECKS PASSED ***")
    print("Main.py should be able to start successfully")
    
except Exception as e:
    print(f"\n*** ERROR DURING STARTUP ***")
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
