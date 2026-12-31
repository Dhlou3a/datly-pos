import sqlite3

conn = sqlite3.connect('datly.db')
cursor = conn.cursor()

# Check if table exists
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='fournisseurs'")
table_exists = cursor.fetchone() is not None

print(f"fournisseurs table exists: {table_exists}")

if table_exists:
    cursor.execute("SELECT COUNT(*) FROM fournisseurs")
    count = cursor.fetchone()[0]
    print(f"Number of suppliers: {count}")
    
    if count > 0:
        cursor.execute("SELECT id, raison_sociale, mobile FROM fournisseurs LIMIT 3")
        print("Sample suppliers:")
        for row in cursor.fetchall():
            print(f"  - ID: {row[0]}, Name: {row[1]}, Phone: {row[2]}")
    else:
        print("Table is EMPTY - no suppliers!")
        print("This is why the card view shows blank.")
else:
    print("Table does NOT exist - this is a problem!")

conn.close()
