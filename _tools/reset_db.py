import sqlite3
import os
from database import DB_NAME, init_db, migrate_database

def reset_database():
    print("--- Datly Database Reset Tool ---")
    if not os.path.exists(DB_NAME):
        print(f"Error: {DB_NAME} not found.")
        return

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]

        # Tables to KEEP
        # We MUST keep the license and settings
        keep_tables = ['license', 'settings', 'sqlite_sequence']
        
        print(f"Found {len(tables)} tables. Starting reset...")

        for table in tables:
            if table in keep_tables:
                print(f"  [SKIP] {table}")
                continue
            
            print(f"  [CLEAR] {table}")
            try:
                cursor.execute(f"DELETE FROM {table}")
            except sqlite3.Error as e:
                print(f"    Error clearing {table}: {e}")

        conn.commit()
        conn.close()
        print("Database cleared successfully.")

        # Re-run initialization to restore default users and check schema
        print("Restoring default structures and users...")
        init_db()
        migrate_database()
        
        print("\n--- RESET COMPLETE ---")
        print("All business data has been removed.")
        print("License and activation status preserved.")

    except Exception as e:
        print(f"An error occurred during reset: {e}")

if __name__ == "__main__":
    confirm = input("Are you sure you want to reset ALL data? (yes/no): ")
    if confirm.lower() == 'yes':
        reset_database()
    else:
        print("Reset cancelled.")
