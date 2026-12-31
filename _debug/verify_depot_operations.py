
import sqlite3
import os
import platform

def get_db_path():
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly')
    else:
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    return os.path.join(db_dir, 'datly.db')

def verify_depot_ops():
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print(f"Testing database: {db_path}")

    # Setup Test Data
    print("\n[SETUP] Creating Test Data...")
    cursor.execute("INSERT OR IGNORE INTO depots (name, code, status) VALUES ('Depot-Test-Ops', 'DTO', 'Actif')")
    cursor.execute("SELECT id FROM depots WHERE name='Depot-Test-Ops'")
    depot_id = cursor.fetchone()[0]
    
    cursor.execute("INSERT OR IGNORE INTO stock (barcode, product_name, quantity, price, purchase_price) VALUES ('OPS-001', 'Test Ops Product', 0, 10.0, 5.0)")
    # Ensure empty start
    cursor.execute("DELETE FROM stock_depots WHERE product_barcode='OPS-001' AND depot_id=?", (depot_id,))
    
    # 1. Simulate Reception (Add Stock)
    print("\n[STEP 1] Simulating Reception (+100)...")
    qty_rec = 100
    
    # Logic extracted from bon_reception_view.py
    cursor.execute("""
        INSERT INTO stock_depots (product_barcode, depot_id, quantity) 
        VALUES ('OPS-001', ?, ?)
        ON CONFLICT(product_barcode, depot_id)
        DO UPDATE SET quantity = quantity + EXCLUDED.quantity
    """, (depot_id, qty_rec))
    
    conn.commit()
    
    # Check
    cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode='OPS-001' AND depot_id=?", (depot_id,))
    res = cursor.fetchone()
    qty_1 = res[0] if res else 0
    if qty_1 == 100:
        print(f"  [OK] Reception worked. Stock: {qty_1}")
    else:
        print(f"  [FAIL] Reception failed. Stock: {qty_1} (Expected 100)")

    # 2. Simulate Return (Remove Stock)
    print("\n[STEP 2] Simulating Return (-10)...")
    qty_ret = 10
    
    # Logic extracted from supplier_return_view.py
    cursor.execute("""
        INSERT INTO stock_depots (product_barcode, depot_id, quantity) 
        VALUES ('OPS-001', ?, ?)
        ON CONFLICT(product_barcode, depot_id)
        DO UPDATE SET quantity = quantity - ?
    """, (depot_id, -qty_ret, qty_ret))
    
    conn.commit()
    
    # Check
    cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode='OPS-001' AND depot_id=?", (depot_id,))
    res = cursor.fetchone()
    qty_2 = res[0] if res else 0
    if qty_2 == 90:
        print(f"  [OK] Return worked. Stock: {qty_2}")
    else:
        print(f"  [FAIL] Return failed. Stock: {qty_2} (Expected 90)")
        
    conn.close()
    print("\nVerification Complete!")

if __name__ == "__main__":
    verify_depot_ops()
