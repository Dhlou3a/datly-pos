"""
Debug script to test supplier list rendering
"""
import sys
sys.path.insert(0, r'C:\Users\amin\Desktop\Datly')

from database import DB_NAME
import sqlite3

print("=" * 60)
print("SUPPLIER LIST DEBUG")
print("=" * 60)

# 1. Check database
conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

cursor.execute("""
    SELECT id, matricule_fiscal, raison_sociale, mobile, tel, 
           COALESCE(ville, adresse) as adresse, solde
    FROM fournisseurs
    ORDER BY raison_sociale
""")

rows = cursor.fetchall()
print(f"\n[1] Database query returned {len(rows)} suppliers:")
for row in rows:
    print(f"  - {row}")

# 2. Simulate the data transformation that gestion_achats.py does
fournisseurs_data = []
for row in rows:
    fournisseurs_data.append({
        "code": f"F{row[0]:03d}",
        "raison": row[2],
        "mf": row[1],
        "mobile": row[3] or "",
        "tel": row[4] or "",
        "fax": "",
        "email": "",
        "adresse": row[5] or "",
        "solde": f"{row[6]:,.3f}" if row[6] else "0,000"
    })

print(f"\n[2] Transformed data ({len(fournisseurs_data)} items):")
for i, data in enumerate(fournisseurs_data):
    print(f"  {i}. {data}")

# 3. Check if data structure matches what draw_supplier_card expects
print("\n[3] Data structure check:")
if fournisseurs_data:
    sample = fournisseurs_data[0]
    required_keys = ["code", "raison", "mf", "mobile", "tel", "adresse", "solde"]
    for key in required_keys:
        exists = key in sample
        print(f"  - '{key}': {'✓' if exists else '✗ MISSING'}")

conn.close()

print("\n" + "=" * 60)
print("CONCLUSION:")
if len(fournisseurs_data) > 0:
    print("✓ Data exists and is properly formatted")
    print("✗ Issue is likely in the card rendering (draw_supplier_card)")
    print("  or canvas configuration")
else:
    print("✗ No data found - database issue")
print("=" * 60)
