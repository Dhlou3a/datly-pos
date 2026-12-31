import sqlite3

conn = sqlite3.connect('datly.db')
cursor = conn.cursor()

# Check stock table columns
cursor.execute("PRAGMA table_info(stock)")
columns = [col[1] for col in cursor.fetchall()]

print("Current stock table columns:")
for col in columns:
    print(f"  - {col}")

# Add missing columns if needed
missing_columns = []

if 'prix_gros' not in columns:
    missing_columns.append('prix_gros')
    cursor.execute("ALTER TABLE stock ADD COLUMN prix_gros REAL DEFAULT 0")
    print("\n✓ Added prix_gros column")

if 'prix_detail' not in columns:
    missing_columns.append('prix_detail')
    cursor.execute("ALTER TABLE stock ADD COLUMN prix_detail REAL DEFAULT 0")
    print("✓ Added prix_detail column")

if 'prix_revendeur' not in columns:
    missing_columns.append('prix_revendeur')
    cursor.execute("ALTER TABLE stock ADD COLUMN prix_revendeur REAL DEFAULT 0")
    print("✓ Added prix_revendeur column")

if missing_columns:
    conn.commit()
    print(f"\nAdded {len(missing_columns)} missing column(s) to stock table")
else:
    print("\nAll required columns already exist")

# Verify
cursor.execute("PRAGMA table_info(stock)")
columns = [col[1] for col in cursor.fetchall()]
print("\nUpdated stock table columns:")
for col in columns:
    print(f"  - {col}")

conn.close()
