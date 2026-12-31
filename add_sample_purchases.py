"""
Add sample purchase documents to demonstrate the reports
"""
import sqlite3
from datetime import datetime, timedelta
import random

conn = sqlite3.connect('datly.db')
cursor = conn.cursor()

# Check if purchase_documents table exists
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='purchase_documents'")
if not cursor.fetchone():
    print("Creating purchase_documents table...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS purchase_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_number TEXT,
            doc_date TEXT,
            supplier_id INTEGER,
            supplier_name TEXT,
            status TEXT DEFAULT 'En attente',
            total_ht REAL DEFAULT 0,
            total_tva REAL DEFAULT 0,
            total_ttc REAL DEFAULT 0,
            paid_amount REAL DEFAULT 0,
            depot_id INTEGER,
            doc_type TEXT DEFAULT 'facture',
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    print("OK Table created")

# Check if we already have data
cursor.execute("SELECT COUNT(*) FROM purchase_documents")
existing_count = cursor.fetchone()[0]

if existing_count > 0:
    print(f"Already have {existing_count} purchase documents")
    choice = input("Add more sample data? (y/n): ")
    if choice.lower() != 'y':
        conn.close()
        exit()

# Get suppliers
cursor.execute("SELECT id, raison_sociale FROM fournisseurs ORDER BY id LIMIT 3")
suppliers = cursor.fetchall()

if not suppliers:
    print("No suppliers found! Create suppliers first.")
    conn.close()
    exit()

print(f"\nAdding sample purchase documents for {len(suppliers)} suppliers...")

# Generate sample documents
sample_docs = []
doc_types = ['facture', 'avoir', 'facture', 'facture']  # More invoices than credit notes
statuses = ['Payé', 'Partiellement payé', 'En attente', 'En attente']

for i in range(12):  # Create 12 sample documents
    supplier = random.choice(suppliers)
    doc_type = random.choice(doc_types)
    
    # Random date in last 90 days
    days_ago = random.randint(1, 90)
    doc_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    
    # Random amounts
    ht = round(random.uniform(500, 5000), 3)
    tva = round(ht * 0.19, 3)  # 19% TVA
    ttc = round(ht + tva, 3)
    
    # Random payment status
    status = random.choice(statuses)
    if status == "Payé":
        paid = ttc
    elif status == "Partiellement payé":
        paid = round(ttc * random.uniform(0.3, 0.7), 3)
    else:
        paid = 0
    
    doc_num = f"FA{2024}{i+1:04d}" if doc_type == 'facture' else f"AV{2024}{i+1:04d}"
    
    sample_docs.append((
        doc_num,
        doc_date,
        supplier[0],  # supplier_id
        supplier[1],  # supplier_name
        status,
        ht,
        tva,
        ttc,
        paid,
        1,  # depot_id
        doc_type,
        f"Document de test #{i+1}"
    ))

cursor.executemany("""
    INSERT INTO purchase_documents 
    (doc_number, doc_date, supplier_id, supplier_name, status, total_ht, total_tva, 
     total_ttc, paid_amount, depot_id, doc_type, notes)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
""", sample_docs)

conn.commit()
print(f"OK Added {len(sample_docs)} sample purchase documents")

# Show summary
cursor.execute("SELECT doc_type, COUNT(*), SUM(total_ttc) FROM purchase_documents GROUP BY doc_type")
summary = cursor.fetchall()
print("\nSummary:")
for doc_type, count, total in summary:
    print(f"  - {doc_type}: {count} documents, {total:,.3f} DT")

conn.close()
print("\n*** Sample data ready! Restart the app to see the beautiful reports! ***")
