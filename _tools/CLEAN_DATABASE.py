import sqlite3
import os
import platform

def get_db_path():
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly')
    else:
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    return os.path.join(db_dir, 'datly.db')

DB_PATH = get_db_path()

def reset_dummy_data():
    if not os.path.exists(DB_PATH):
        print(f"Error: {DB_PATH} not found.")
        return

    print(f"Connecting to: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("--- PURGING DUMMY DATA FROM CORE DB ---")
    
    # 1. Clear expense categories
    cursor.execute("DELETE FROM expense_categories")
    print("[OK] Cleared Expense Categories")
    
    # 2. Clear expense vendors
    cursor.execute("DELETE FROM expense_vendors")
    print("[OK] Cleared Expense Vendors")
    
    # 3. Clear recurring expenses
    cursor.execute("DELETE FROM recurring_expenses")
    print("[OK] Cleared Recurring Expenses")
    
    # 4. Clear caisse (Cash transactions)
    cursor.execute("DELETE FROM caisse")
    print("[OK] Cleared Cash Registry (Caisse)")

    conn.commit()
    conn.close()
    print("--- RESET COMPLETE ---")
    print("The primary database in AppData is now clean.")

if __name__ == "__main__":
    reset_dummy_data()
