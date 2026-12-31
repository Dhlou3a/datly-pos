
import sqlite3
from database import DB_NAME

def update_schema():
    print("Updating schema for Purchase Orders...")
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    cols = [
        ("delivery_date", "DATE"),
        ("confirmed_at", "TIMESTAMP")
    ]
    
    for col, dtype in cols:
        try:
            c.execute(f"ALTER TABLE purchase_documents ADD COLUMN {col} {dtype}")
            print(f"Added column {col}")
        except sqlite3.OperationalError:
            print(f"Column {col} already exists")
            
    conn.commit()
    conn.close()
    print("Schema update complete.")

if __name__ == "__main__":
    update_schema()
