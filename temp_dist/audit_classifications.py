import sqlite3
import os

db_path = r'C:\Users\amin\AppData\Roaming\Datly_Supermarket\datly.db'
if not os.path.exists(db_path):
    # Try local one if appdata not found (backup check)
    if os.path.exists('database.db'):
        db_path = 'database.db'
    print(f"Database not found at {db_path}")
    exit(1)

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print("Current Stock Classifications Audit:")
cursor.execute("SELECT id, product_name, category, rayon, famille, location FROM stock")
rows = cursor.fetchall()
for row in rows:
    print(dict(row))

print("\nShelves (Rayons) List:")
cursor.execute("SELECT id, name FROM shelves")
print([dict(r) for r in cursor.fetchall()])

print("\nFamilies List:")
cursor.execute("SELECT id, name FROM families")
print([dict(r) for r in cursor.fetchall()])

conn.close()
