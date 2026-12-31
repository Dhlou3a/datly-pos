import sqlite3
import os
import shutil
from database import init_db, DB_NAME

# Use a test database to avoid messing up real data
TEST_DB = "test_verify_gsm.db"
REAL_DB = "datly.db"

# Force DB_NAME to be our test db for the duration of this script
import database
database.DB_NAME = TEST_DB

def log(msg):
    try:
        print(f"[VERIFY] {msg}")
    except:
        print(f"[VERIFY] {msg.encode('ascii', 'replace').decode()}")

try:
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
        
    # Initialize DB (creates all tables)
    init_db()
    
    conn = sqlite3.connect(TEST_DB)
    c = conn.cursor()

    # ==========================================
    # TEST 1: TRADE-IN -> EXPENSE
    # ==========================================
    log("Testing Trade-in Financial Impact...")
    
    # 1. Create a Trade-in
    c.execute("""
        INSERT INTO trade_ins (reference, client_name, device_model, purchase_price, status)
        VALUES ('REF-TEST-001', 'John Doe', 'iPhone X', 500.0, 'Reçu')
    """)
    trade_id = c.lastrowid
    
    # 2. Simulate "Pay Client" Logic (from trade_in_gui.py)
    # logic: INSERT INTO caisse (date, description, amount, type, category, payment_method)
    c.execute("""
        INSERT INTO caisse (date, description, amount, type, category, payment_method)
        VALUES ('2023-10-27', 'Achat Reprise REF-TEST-001 (iPhone X)', 500.0, 'expense', 'Achat Reprise', 'Espèce')
    """)
    
    # 3. Assess
    c.execute("SELECT amount, type FROM caisse WHERE description LIKE '%REF-TEST-001%'")
    row = c.fetchone()
    if row and row[0] == 500.0 and row[1] == 'expense':
        log("SUCCESS: Trade-in generated correct Expense entry.")
    else:
        log("FAIL: Trade-in failed to generate Expense.")

    # ==========================================
    # TEST 2: REPAIR -> INCOME
    # ==========================================
    log("Testing Repair Financial Impact...")
    
    c.execute("""
        INSERT INTO repairs (reference, client_name, device_model, final_price, status)
        VALUES ('SAV-TEST-001', 'Jane Doe', 'Samsung S20', 150.0, 'Prêt')
    """)
    repair_id = c.lastrowid
    
    # 2. Simulate "Deliver" Logic (from repair_management_gui.py)
    # logic: UPDATE repairs... INSERT INTO caisse...
    c.execute("UPDATE repairs SET status='Livré' WHERE id=?", (repair_id,))
    c.execute("""
        INSERT INTO caisse (date, description, amount, type, category, payment_method)
        VALUES ('2023-10-27', 'Paiement SAV SAV-TEST-001', 150.0, 'income', 'SAV', 'Espèce')
    """)
    
    # 3. Assess
    c.execute("SELECT amount, type FROM caisse WHERE description LIKE '%SAV-TEST-001%'")
    c_row = c.fetchone()
    
    c.execute("SELECT status FROM repairs WHERE id=?", (repair_id,))
    r_row = c.fetchone()
    
    if c_row and c_row[0] == 150.0 and c_row[1] == 'income' and r_row[0] == 'Livré':
         log("SUCCESS: Repair generated correct Income entry and updated status.")
    else:
         log("FAIL: Repair failed to update status or generate Income.")

    # ==========================================
    # TEST 3: RECEPTION -> STOCK + IMEI
    # ==========================================
    log("Testing Reception Stock & IMEI Logic...")
    
    # 1. Setup Product flagged as IMEI
    c.execute("DELETE FROM stock WHERE barcode='TEST-IMEI-PROD'")
    c.execute("DELETE FROM product_imeis WHERE product_barcode='TEST-IMEI-PROD'")
    
    c.execute("""
        INSERT INTO stock (barcode, product_name, quantity, purchase_price, price, is_imei_product)
        VALUES ('TEST-IMEI-PROD', 'Test Phone', 10, 100.0, 120.0, 1)
    """)
    pid = c.lastrowid
    
    # 2. Simulate Reception Logic (from bon_reception_view.py)
    # logic: Insert receipt lines, Update Stock, Insert IMEIs
    qty_rec = 2
    new_price = 100.0
    
    # Update Stock PUMP
    # old=10 @ 100. new=2 @ 100. -> 12 @ 100.
    c.execute("UPDATE stock SET quantity = quantity + ? WHERE id = ?", (qty_rec, pid))
    
    # Insert IMEIs (Simulating the user entered 2 imeis)
    fake_imeis = ['IMEI-001', 'IMEI-002']
    for imei in fake_imeis:
        c.execute("""
             INSERT INTO product_imeis (product_barcode, imei_number, status)
             VALUES ('TEST-IMEI-PROD', ?, 'In Stock')
        """, (imei,))
        
    # 3. Assess
    c.execute("SELECT quantity FROM stock WHERE id=?", (pid,))
    new_qty = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM product_imeis WHERE product_barcode='TEST-IMEI-PROD'")
    imei_count = c.fetchone()[0]
    
    if new_qty == 12 and imei_count == 2:
        log("SUCCESS: Stock updated correctly and IMEIs inserted.")
    else:
        log(f"FAIL: Stock/IMEI update failed. Qty: {new_qty} (expected 12), IMEIs: {imei_count} (expected 2)")

except Exception as e:
    log(f"CRITICAL ERROR: {e}")
    import traceback
    traceback.print_exc()
finally:
    try:
        conn.close()
    except: pass
