
import sqlite3
import os
import database

# Use a test database to avoid messing up real data
TEST_DB = "test_treasury.db"
database.DB_NAME = TEST_DB

# NOW import treasury_stats, so it picks up the patched DB_NAME
from treasury_stats import get_treasury_stats

def setup_test_db():
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    
    # Initialize schema using the real init_db (but redirected to test db)
    # We can just run the CREATE statements manually for speed/safety
    conn = sqlite3.connect(TEST_DB)
    c = conn.cursor()
    
    # Create necessary tables
    c.execute("CREATE TABLE stock (barcode TEXT UNIQUE, product_name TEXT, quantity REAL, price REAL, purchase_price REAL, category TEXT)")
    c.execute("CREATE TABLE sales_documents (id INTEGER PRIMARY KEY, status TEXT, total_ttc REAL)")
    c.execute("CREATE TABLE sales_lines (id INTEGER PRIMARY KEY, doc_id INTEGER, product_ref TEXT, quantity REAL, price_unit REAL, remise_percent REAL)")
    c.execute("CREATE TABLE purchase_documents (id INTEGER PRIMARY KEY, status TEXT, total_ttc REAL, amount_remaining REAL)")
    c.execute("CREATE TABLE caisse (id INTEGER PRIMARY KEY, type TEXT, amount REAL, category TEXT)")
    c.execute("CREATE TABLE clients (id INTEGER PRIMARY KEY, solde REAL)")
    c.execute("CREATE TABLE fournisseurs (id INTEGER PRIMARY KEY, solde REAL)")
    
    # Insert Test Data
    # 1. Product: Cost 10, Sell 15. Margin = 5 per unit.
    c.execute("INSERT INTO stock (barcode, product_name, quantity, price, purchase_price) VALUES ('P1', 'Test Widget', 100, 15.0, 10.0)")
    
    # 2. Sale: 10 units. Total Revenue = 150. COGS = 100. Gross Profit Should be 50.
    c.execute("INSERT INTO sales_documents (id, status, total_ttc) VALUES (1, 'Validé', 150.0)")
    c.execute("INSERT INTO sales_lines (doc_id, product_ref, quantity, price_unit, remise_percent) VALUES (1, 'P1', 10, 15.0, 0)")
    
    # 3. Expense: 20 TND Rent.
    c.execute("INSERT INTO caisse (type, amount, category) VALUES ('expense', 20.0, 'Loyer')")
    
    conn.commit()
    conn.close()

def verify():
    setup_test_db()
    
    stats = get_treasury_stats()
    
    print("--- Treasury Verification ---")
    print(f"Revenue (Vente Total): {stats['vente_total']} (Expected: 150.0)")
    print(f"Gross Profit (Bénéfice Brut): {stats['benefice_brut']} (Expected: 50.0 [10 * (15-10)])")
    print(f"Expenses (Dépense): {stats['depense_total']} (Expected: 20.0)")
    print(f"Net Profit (Bénéfice Net): {stats['benefice_net']} (Expected: 30.0 [50 - 20])")
    
    # Assertions
    assert stats['vente_total'] == 150.0, "Revenue Mismatch"
    assert stats['benefice_brut'] == 50.0, "Gross Profit Mismatch"
    assert stats['depense_total'] == 20.0, "Expense Mismatch"
    assert stats['benefice_net'] == 30.0, "Net Profit Mismatch"
    
    print("\n[SUCCESS] Treasury calculations logic Verified!")
    
    # Clean up
    if os.path.exists(TEST_DB):
        try: os.remove(TEST_DB)
        except: pass

if __name__ == "__main__":
    try:
        verify()
    except Exception as e:
        print(f"\n[FAILED] Verification failed: {e}")
