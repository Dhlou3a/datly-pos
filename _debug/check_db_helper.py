import sqlite3
import os

db_path = r'C:\Users\amin\AppData\Roaming\Datly_Supermarket\datly.db'
conn = sqlite3.connect(db_path)
c = conn.cursor()

supplier = "bhjnk,"

c.execute("SELECT reference, total_ttc, status, created_at FROM purchase_documents WHERE supplier_name=?", (supplier,))
rows = c.fetchall()
print(f"--- Purchase Documents for: {supplier} ---")
for r in rows:
    print(r)

c.execute("SELECT date, type, partner, amount, description FROM caisse WHERE LOWER(partner)=?", (supplier.lower(),))
rows = c.fetchall()
print(f"\n--- Caisse Payments for: {supplier} ---")
for r in rows:
    print(r)

conn.close()
