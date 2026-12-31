import sqlite3
import os

DB_PATH = r'C:/Users/amin/AppData/Roaming/Datly_Supermarket/datly.db'

def migrate():
    print(f"Connecting to database at {DB_PATH}...")
    if not os.path.exists(DB_PATH):
        print("Error: Database file not found!")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Columns to add to 'stock' table
    columns_to_add = [
        ('last_purchase_price_ttc', 'REAL DEFAULT 0'),
        ('unit', 'TEXT'),
        ('size', 'TEXT'),
        ('color', 'TEXT'),
        ('sub_family_id', 'INTEGER')
    ]

    cursor.execute("PRAGMA table_info(stock)")
    existing_cols = [row[1] for row in cursor.fetchall()]

    for col_name, col_type in columns_to_add:
        if col_name not in existing_cols:
            print(f"Adding column {col_name} to stock table...")
            try:
                cursor.execute(f"ALTER TABLE stock ADD COLUMN {col_name} {col_type}")
                print(f"Successfully added {col_name}.")
            except Exception as e:
                print(f"Error adding {col_name}: {e}")
        else:
            print(f"Column {col_name} already exists.")

    conn.commit()
    conn.close()
    print("Migration completed.")

if __name__ == "__main__":
    migrate()
