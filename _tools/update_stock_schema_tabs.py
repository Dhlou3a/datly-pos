import sqlite3
from database import DB_NAME

def add_column_if_not_exists(cursor, table, column, definition):
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        print(f"Added column {column} to {table}")
    except sqlite3.OperationalError as e:
        if "duplicate column" in str(e):
            print(f"Column {column} already exists in {table}")
        else:
            print(f"Error adding {column}: {e}")

try:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    add_column_if_not_exists(cursor, "stock", "location", "TEXT")
    add_column_if_not_exists(cursor, "detailed_description", "TEXT")
    add_column_if_not_exists(cursor, "image_path", "TEXT")
    
    conn.commit()
    conn.close()
    print("Schema update complete.")
except Exception as e:
    print(f"Migration failed: {e}")
