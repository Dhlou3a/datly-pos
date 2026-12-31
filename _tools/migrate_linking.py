import sqlite3
from database import DB_NAME

def migrate():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    print("Checking/Creating 'sub_families' table...")
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sub_families (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        family_id INTEGER,
        FOREIGN KEY(family_id) REFERENCES families(id)
    )
    """)
    
    print("Checking/Creating 'gammes' table...")
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gammes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    )
    """)
    
    # Check if columns exist in stock
    cursor.execute("PRAGMA table_info(stock)")
    columns = [row[1] for row in cursor.fetchall()]
    
    if 'sub_family_id' not in columns:
        print("Adding 'sub_family_id' to stock...")
        cursor.execute("ALTER TABLE stock ADD COLUMN sub_family_id INTEGER")
        
    if 'gamme_id' not in columns:
        print("Adding 'gamme_id' to stock...")
        cursor.execute("ALTER TABLE stock ADD COLUMN gamme_id INTEGER")
        
    conn.commit()
    conn.close()
    print("Migration complete.")

if __name__ == "__main__":
    try:
        migrate()
    except Exception as e:
        print(f"Error: {e}")
