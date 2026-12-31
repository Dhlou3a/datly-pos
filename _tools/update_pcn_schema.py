
import sqlite3
from database import DB_NAME

def update_schema():
    print("Updating schema for Purchase Credit Notes...")
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    cols = [
        ("fodec", "REAL DEFAULT 0"),
        ("timbre", "REAL DEFAULT 0"),
        ("net_ht", "REAL DEFAULT 0"),
        ("linked_doc_id", "INTEGER")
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
