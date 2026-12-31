import sqlite3
import sys

sys.path.insert(0, r'C:\Users\amin\Desktop\Datly')
from database import DB_NAME, get_db_connection

def manual_migration():
    """Manually add missing GSM columns"""
    print("Manual GSM Column Migration")
    print("=" * 60)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check current columns
    cursor.execute("PRAGMA table_info(stock)")
    existing_cols = [row[1] for row in cursor.fetchall()]
    
    print(f"Existing columns: {len(existing_cols)}")
    
    # Add missing columns
    missing_columns = {
        'model': 'TEXT',
        'capacity':' TEXT'
    }
    
    for col, col_type in missing_columns.items():
        if col not in existing_cols:
            try:
                cursor.execute(f"ALTER TABLE stock ADD COLUMN {col} {col_type}")
                conn.commit()
                print(f"OK Added column: {col} ({col_type})")
            except Exception as e:
                print(f"Error adding {col}: {e}")
        else:
            print(f"SKIP Column already exists: {col}")
    
    # Verify
    print("\nVerification:")
    cursor.execute("PRAGMA table_info(stock)")
    cols_after = {row[1]: row[2] for row in cursor.fetchall()}
    
    for col in ['model', 'capacity', 'color', 'size']:
        if col in cols_after:
            print(f"  OK {col}: {cols_after[col]}")
        else:
            print(f"  MISSING: {col}")
    
    conn.close()
    print("\nMigration complete!")

if __name__ == "__main__":
    manual_migration()
