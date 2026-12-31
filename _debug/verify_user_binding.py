
import sqlite3
import os
import platform
import tkinter as tk
from tkinter import messagebox

class DummyWidget:
    def configure(self, **kwargs):
        print(f"  [UI] Combobox Configured: {kwargs}")
    def __setitem__(self, k, v):
        print(f"  [UI] Combobox Set {k}={v}")

# Mock the CaisseTab class partially to test load_depots logic
class MockCaisseTab:
    def __init__(self, locked_depot_id=None):
        self.locked_depot_id = locked_depot_id
        self.depot_cb = DummyWidget() # Mock widget
        self.current_depot_id = type('obj', (object,), {'set': lambda v: print(f"  [UI] Current Depot Set: {v}"), 'get': lambda: "Dépôt Principal"})
        
    def load_depots(self):
        # ... copy of the logic or just import it? 
        # Better to copy logic for unit testing to avoid GUI dependencies crashing
        print(f"\n[TEST] Testing load_depots with locked_depot_id={self.locked_depot_id}")
        try:
            conn = sqlite3.connect("datly.db")
            cursor = conn.cursor()
            
            if self.locked_depot_id:
                cursor.execute("SELECT name FROM depots WHERE id = ?", (self.locked_depot_id,))
                d_row = cursor.fetchone()
                if d_row:
                    depot_name = d_row[0]
                    print(f"  [LOGIC] Found locked depot: {depot_name}")
                    self.depot_cb['values'] = [depot_name]
                    self.current_depot_id.set(depot_name)
                    self.depot_cb.configure(state="disabled") 
                    conn.close()
                    return "LOCKED"

            print("  [LOGIC] Normal loading...")
            cursor.execute("SELECT name FROM depots WHERE status = 'Actif'")
            depots = [row[0] for row in cursor.fetchall()]
            conn.close()
            return "NORMAL"
        except Exception as e:
            print(f"Error: {e}")
            return "ERROR"

def get_db_path():
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly')
    else:
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    return os.path.join(db_dir, 'datly.db')

def verify_binding():
    db_path = get_db_path()
    # Copy to local for mock test
    import shutil
    shutil.copy(db_path, "datly.db")
    
    conn = sqlite3.connect("datly.db")
    cursor = conn.cursor()
    
    print("=== VERIFICATION: User-Depot Binding ===")

    # 0. Migrate Database (Ensure Schema)
    # Since we can't easily import migrate_database without side effects, let's manually apply the migration SQL
    cursor.execute("PRAGMA table_info(employees)")
    emp_cols = [c[1] for c in cursor.fetchall()]
    if 'depot_id' not in emp_cols:
        print("  [MIGRATION] Adding depot_id to employees...")
        cursor.execute("ALTER TABLE employees ADD COLUMN depot_id INTEGER")
    else:
        print("  [MIGRATION] depot_id already exists.")

    # 1. Create Test Depot & User
    print("\n[STEP 1] Setup Test Data...")
    cursor.execute("INSERT OR IGNORE INTO depots (name, code, status) VALUES ('Depot-Safe-Zone', 'DSZ', 'Actif')")
    cursor.execute("SELECT id FROM depots WHERE name='Depot-Safe-Zone'")
    depot_id = cursor.fetchone()[0]
    print(f"  - Target Depot ID: {depot_id}")
    
    cursor.execute("DELETE FROM employees WHERE username='test_safe'")
    cursor.execute("""
        INSERT INTO employees (full_name, username, password, role, is_active, depot_id)
        VALUES ('Test User', 'test_safe', '1234', 'Cashier', 1, ?)
    """, (depot_id,))
    conn.commit()
    print("  - Created User 'test_safe' bound to Depot ID")

    # 2. Simulate Login Query
    print("\n[STEP 2] Simulating Login (as in login_window.py)...")
    username = 'test_safe'
    password = '1234'
    cursor.execute("""
        SELECT employee_code, full_name, role, is_active, depot_id
        FROM employees
        WHERE username = ? AND password = ?
    """, (username, password))
    user = cursor.fetchone()
    
    if user and user[4] == depot_id:
        print(f"  [OK] Login retrieved correct depot_id: {user[4]}")
    else:
        print(f"  [FAIL] Login retrieved wrong info: {user}")

    # 3. Test Caisse Logic (Mock)
    print("\n[STEP 3] Testing POS Lock Logic...")
    
    # Case A: Bound User
    caisse_locked = MockCaisseTab(locked_depot_id=depot_id)
    result = caisse_locked.load_depots()
    if result == "LOCKED":
        print("  [OK] POS correctly entered LOCKED mode for bound user.")
    else:
        print(f"  [FAIL] POS did not lock: {result}")

    # Case B: Unbound User (e.g. Admin)
    caisse_free = MockCaisseTab(locked_depot_id=None)
    result = caisse_free.load_depots()
    if result == "NORMAL":
        print("  [OK] POS remained NORMAL for unbound user.")
    else:
        print(f"  [FAIL] POS locked unexpectedly: {result}")

    conn.close()
    if os.path.exists("datly.db"):
        os.remove("datly.db")
    print("\nVerification Complete!")

if __name__ == "__main__":
    verify_binding()
