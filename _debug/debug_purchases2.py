import sqlite3
from database import DB_NAME

conn = sqlite3.connect(DB_NAME)
c = conn.cursor()
c.execute("SELECT id, reference, status, total_ttc, amount_paid FROM purchase_documents WHERE supplier_name='Test'")
docs = c.fetchall()
print('All docs for Test:')
for row in docs:
    print(row)

c.execute("SELECT id, date, amount, description FROM caisse WHERE partner='Test'")
payments = c.fetchall()
print('All payments for Test:')
for row in payments:
    print(row)

c.execute("SELECT solde FROM fournisseurs WHERE raison_sociale='Test'")
try:
    print('Supplier Solde:', c.fetchone()[0])
except:
    print('Supplier not found or no solde')
