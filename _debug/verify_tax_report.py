
import sqlite3
import os

# Test Database
TEST_DB = "test_tax.db"

def setup_test_db():
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    
    conn = sqlite3.connect(TEST_DB)
    c = conn.cursor()
    
    # Schema subset needed for tax views
    c.execute("CREATE TABLE purchase_documents (id INTEGER PRIMARY KEY, reference TEXT, date TEXT, status TEXT, tiers_name TEXT, timbre_fiscal REAL, total_ht REAL, total_ttc REAL)")
    c.execute("CREATE TABLE purchase_lines (id INTEGER PRIMARY KEY, doc_id INTEGER, price_unit REAL, quantity REAL, tva_rate REAL, fodec_rate REAL)")
    
    # Insert Test Data
    # Doc 1: "Facture Mixte"
    # Line 1: 100 TND @ 19% TVA
    # Line 2: 100 TND @ 7% TVA
    c.execute("INSERT INTO purchase_documents (id, reference, date, status, tiers_name, timbre_fiscal, total_ht, total_ttc) VALUES (1, 'F2024-001', '2024-05-20', 'Validé', 'Fournisseur Test', 1.000, 200.0, 227.0)")
    
    c.execute("INSERT INTO purchase_lines (doc_id, price_unit, quantity, tva_rate, fodec_rate) VALUES (1, 100.0, 1, 19.0, 0)")
    c.execute("INSERT INTO purchase_lines (doc_id, price_unit, quantity, tva_rate, fodec_rate) VALUES (1, 100.0, 1, 7.0, 0)")
    
    conn.commit()
    conn.close()

def simulate_tax_audit_logic():
    print("--- Simulating Tax Audit Logic ---")
    conn = sqlite3.connect(TEST_DB)
    cursor = conn.cursor()
    
    query = """
        SELECT 
            D.reference, 
            L.tva_rate,
            SUM(L.quantity * L.price_unit) as base_ht,
            SUM(L.quantity * L.price_unit * L.tva_rate / 100) as tva_amount
        FROM purchase_lines L
        JOIN purchase_documents D ON L.doc_id = D.id
        WHERE D.status = 'Validé'
        GROUP BY D.id, L.tva_rate
        ORDER BY L.tva_rate
    """
    
    cursor.execute(query)
    rows = cursor.fetchall()
    
    for r in rows:
        print(f"Ref: {r[0]} | Rate: {r[1]}% | Base: {r[2]} | TVA: {r[3]}")
        
    conn.close()
    
    # Verification
    # We expect 2 rows for the same document
    rates = [r[1] for r in rows]
    if 19.0 in rates and 7.0 in rates:
        print("[SUCCESS] Found both 19% and 7% rates for the same document.")
    else:
        print("[FAILED] Did not find separate rates.")

if __name__ == "__main__":
    setup_test_db()
    simulate_tax_audit_logic()
    # Cleanup
    try: os.remove(TEST_DB)
    except: pass
