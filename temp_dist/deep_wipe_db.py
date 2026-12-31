import sqlite3
import os
from database import DB_NAME

def deep_wipe():
    print(f"Opening database: {DB_NAME}")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Disable foreign keys to allow deletion in any order
    cursor.execute("PRAGMA foreign_keys = OFF")
    
    # Drop triggers that might prevent deletion
    print("Dropping triggers...")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='trigger'")
    triggers = [row[0] for row in cursor.fetchall()]
    for trigger in triggers:
        print(f"Dropping trigger: {trigger}")
        cursor.execute(f"DROP TRIGGER IF EXISTS {trigger}")
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall() if not row[0].startswith('sqlite_')]
    
    # Preserve users and employees for login
    preserve = ['users', 'employees', 'settings', 'depots', 'license']
    
    print(f"Found {len(tables)} tables.")
    
    for table in tables:
        if table in preserve:
            print(f"Preserving table: {table}")
            continue
        
        print(f"Wiping table: {table}")
        cursor.execute(f"DELETE FROM {table}")
        
    # Reset sequences
    cursor.execute("DELETE FROM sqlite_sequence")
    
    conn.commit()
    conn.close()
    
    # Delete journal files if they exist
    for ext in ['-wal', '-shm', '-journal']:
        path = DB_NAME + ext
        if os.path.exists(path):
            print(f"Deleting journal file: {path}")
            try:
                os.remove(path)
            except Exception as e:
                print(f"Could not delete {path}: {e}")

    print("Deep wipe completed successfully.")

if __name__ == "__main__":
    deep_wipe()
