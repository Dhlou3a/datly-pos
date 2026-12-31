
import sqlite3
from database import DB_NAME

def upgrade_db_final_form():
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # Add new columns if missing
        columns_to_add = [
            ("is_simple_mode", "INTEGER DEFAULT 0"),
            ("last_purchase_price_ttc", "REAL DEFAULT 0")
        ]
        
        cursor.execute("PRAGMA table_info(stock)")
        existing_cols = {row[1] for row in cursor.fetchall()}
        
        for col, dtype in columns_to_add:
            if col not in existing_cols:
                print(f"Adding column: {col}")
                cursor.execute(f"ALTER TABLE stock ADD COLUMN {col} {dtype}")
            else:
                print(f"Column exists: {col}")
                
        conn.commit()
        conn.close()
        print("Database final upgrade complete.")
    except Exception as e:
        print(f"Migration error: {e}")

if __name__ == "__main__":
    upgrade_db_final_form()
