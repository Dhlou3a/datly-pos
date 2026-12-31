
import sqlite3
import os
import platform
import socket

def get_db_path():
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly')
    else:
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    return os.path.join(db_dir, 'datly.db')

def verify_multi_pos():
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print(f"Testing database: {db_path}")
    terminal_id = socket.gethostname()
    print(f"Current Terminal ID: {terminal_id}")
    
    # 1. Check Schema
    print("\n[STEP 1] Checking Schema for 'terminal_id'...")
    tables_to_check = ['sales', 'caisse']
    all_ok = True
    for table in tables_to_check:
        cursor.execute(f"PRAGMA table_info({table})")
        cols = [c[1] for c in cursor.fetchall()]
        if 'terminal_id' in cols:
            print(f"  [OK] '{table}' has 'terminal_id'.")
        else:
            print(f"  [FAIL] '{table}' MISSING 'terminal_id'.")
            all_ok = False
            
    if not all_ok:
        print("Schema verification failed. Run migration first.")
        return

    # 2. Simulate Sale
    print("\n[STEP 2] Simulating Multi-POS Sale...")
    try:
        # Create a test product if needed
        cursor.execute("INSERT OR IGNORE INTO stock (barcode, product_name, quantity, price, purchase_price) VALUES ('MPOS-001', 'Multi-POS Test Item', 100, 10.0, 5.0)")
        
        # Create a test depot
        cursor.execute("INSERT OR IGNORE INTO depots (name, code, status) VALUES ('Depot-Test-Multi', 'DTM', 'Actif')")
        cursor.execute("SELECT id FROM depots WHERE name='Depot-Test-Multi'")
        depot_id = cursor.fetchone()[0]
        
        # Ensure stock in depot
        cursor.execute("INSERT OR REPLACE INTO stock_depots (product_barcode, depot_id, quantity) VALUES ('MPOS-001', ?, 50)", (depot_id,))
        
        # Simulate Sale Logic (similar to caisse.py)
        sale_qty = 2
        
        # A. Update Stock Depot
        cursor.execute("""
            INSERT INTO stock_depots (product_barcode, depot_id, quantity)
            VALUES ('MPOS-001', ?, ?)
            ON CONFLICT(product_barcode, depot_id) 
            DO UPDATE SET quantity = quantity + EXCLUDED.quantity
        """, (depot_id, -sale_qty))
        
        # B. Record Sale with Terminal ID
        cursor.execute("""
            INSERT INTO sales (product_barcode, quantity, sale_date, terminal_id)
            VALUES ('MPOS-001', ?,datetime('now'), ?)
        """, (sale_qty, terminal_id))
        
        # C. Record Transaction
        cursor.execute("""
            INSERT INTO caisse (date, description, amount, type, terminal_id)
            VALUES (datetime('now'), 'Vente Test Multi-POS', 20.0, 'income', ?)
        """, (terminal_id,))
        
        conn.commit()
        
        # 3. Verify Results
        print("\n[STEP 3] Verifying Results...")
        
        # Check Stock Depot
        cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode='MPOS-001' AND depot_id=?", (depot_id,))
        new_qty = cursor.fetchone()[0]
        if new_qty == 48:
            print(f"  [OK] Stock in Depot-Test-Multi correctly deducted (50 - 2 = {new_qty}).")
        else:
             print(f"  [FAIL] Stock deduction incorrect. Expected 48, got {new_qty}.")
             
        # Check Terminal ID in Sales
        cursor.execute("SELECT terminal_id FROM sales WHERE product_barcode='MPOS-001' ORDER BY id DESC LIMIT 1")
        sale_tid = cursor.fetchone()[0]
        if sale_tid == terminal_id:
            print(f"  [OK] Sale recorded with correct terminal_id: {sale_tid}")
        else:
            print(f"  [FAIL] Sale terminal_id mismatch. Expected {terminal_id}, got {sale_tid}")

        # Check Terminal ID in Caisse
        cursor.execute("SELECT terminal_id FROM caisse WHERE description='Vente Test Multi-POS' ORDER BY id DESC LIMIT 1")
        caisse_tid = cursor.fetchone()[0]
        if caisse_tid == terminal_id:
             print(f"  [OK] Transaction recorded with correct terminal_id: {caisse_tid}")
        else:
             print(f"  [FAIL] Transaction terminal_id mismatch. Expected {terminal_id}, got {caisse_tid}")

    except Exception as e:
        print(f"  [FAIL] Simulation error: {e}")
        
    conn.close()
    print("\nVerification Complete!")

if __name__ == "__main__":
    verify_multi_pos()
