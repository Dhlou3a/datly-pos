"""
Create fournisseurs table and add sample data
"""
import sqlite3

conn = sqlite3.connect('datly.db')
cursor = conn.cursor()

# Create fournisseurs table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS fournisseurs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        matricule_fiscal TEXT,
        raison_sociale TEXT NOT NULL,
        mobile TEXT,
        tel TEXT,
        fax TEXT,
        email TEXT,
        adresse TEXT,
        ville TEXT,
        pays TEXT DEFAULT 'Tunisie',
        solde REAL DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
""")

print("fournisseurs table created successfully!")

# Check if empty and add sample data
cursor.execute("SELECT COUNT(*) FROM fournisseurs")
if cursor.fetchone()[0] == 0:
    print("Adding sample suppliers...")
    
    sample_suppliers = [
        ('1234567/A/M/000', 'TechnoPlus SARL', '98765432', '71123456', 'Ariana', 0),
        ('7654321/B/M/000', 'ElectroMarket', '22334455', '71234567', 'Tunis', 0),
        ('9876543/C/M/000', 'Distributeur Central', '55667788', '71345678', 'Sfax', 0),
    ]
    
    cursor.executemany("""
        INSERT INTO fournisseurs (matricule_fiscal, raison_sociale, mobile, tel, ville, solde)
        VALUES (?, ?, ?, ?, ?, ?)
    """, sample_suppliers)
    
    print(f"Added {len(sample_suppliers)} sample suppliers")

conn.commit()
conn.close()

print("\n*** SUCCESS - fournisseurs table is ready! ***")
print("Restart the app and the supplier list should now display.")
