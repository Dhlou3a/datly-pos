import sqlite3
import os
import time

# Hardcode path to be absolutely sure
appdata = os.getenv('APPDATA')
DB_PATH = os.path.join(appdata, 'Datly', 'datly.db')

def fix():
    print(f"Connecting to {DB_PATH}...")
    if not os.path.exists(DB_PATH):
        print("DATABASE FILE NOT FOUND AT EXPECTED PATH!")
        return

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='repairs'")
        if cursor.fetchone():
            print("Table 'repairs' FOUND. Dropping...")
            cursor.execute("DROP TABLE repairs")
            conn.commit()
            print("DROP command executed.")
        else:
            print("Table 'repairs' NOT FOUND initially.")
            
        # Verify
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='repairs'")
        if cursor.fetchone():
            print("CRITICAL : Table 'repairs' STILL EXISTS!")
        else:
            print("SUCCESS : Table 'repairs' is GONE.")
            
        conn.close()
    except Exception as e:
        print(f"Error: {e}")
        # Try to rename db as fallback? No, too risky.

if __name__ == "__main__":
    # Wait a bit for any previous process to release lock
    time.sleep(1)
    fix()
