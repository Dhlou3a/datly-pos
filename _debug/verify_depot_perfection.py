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

def verify():
    db_path = get_db_path()
    print(f"Testing database: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Check Tables
    needed_tables = ['depots', 'stock_depots', 'stock_transfers', 'stock_transfer_lines', 'audit_logs']
    print("\n[STEP 1] Checking Tables...")
    for table in needed_tables:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
        if cursor.fetchone():
            print(f"  [OK] Table '{table}' exists.")
        else:
            print(f"  [FAIL] Table '{table}' MISSING.")

    # 2. Check Depot Columns
    print("\n[STEP 2] Checking 'depots' Columns...")
    cursor.execute("PRAGMA table_info(depots)")
    cols = [c[1] for c in cursor.fetchall()]
    needed_cols = ['code', 'manager', 'address', 'allow_negative_stock']
    for col in needed_cols:
        if col in cols:
            print(f"  [OK] Column '{col}' exists in depots.")
        else:
            print(f"  [FAIL] Column '{col}' MISSING in depots.")

    # 3. Functional Test: Create Depot
    print("\n[STEP 3] Testing Depot Creation...")
    try:
        cursor.execute("INSERT OR REPLACE INTO depots (id, name, code, manager, status) VALUES (99, 'Test Depot', 'T01', 'Tester', 'Actif')")
        print("  [OK] Depot created.")
    except Exception as e:
        print(f"  [FAIL] Depot creation failed: {e}")

    # 4. Functional Test: Stock Mapping
    print("\n[STEP 4] Testing Stock Mapping...")
    try:
        # Mock a product in stock if none exists or just use a known one
        cursor.execute("SELECT barcode FROM stock LIMIT 1")
        product = cursor.fetchone()
        if product:
            barcode = product[0]
            cursor.execute("INSERT OR REPLACE INTO stock_depots (product_barcode, depot_id, quantity) VALUES (?, 99, 10.5)", (barcode,))
            print(f"  [OK] Stock mapping for {barcode} in Depot 99 successful.")
        else:
            print("  [SKIP] No products in stock to test mapping.")
    except Exception as e:
        print(f"  [FAIL] Stock mapping failed: {e}")

    # 5. Functional Test: Transfer
    print("\n[STEP 5] Testing Transfer Record...")
    try:
        cursor.execute("""
            INSERT INTO stock_transfers (reference, transfer_date, warehouse_from, warehouse_to, status)
            VALUES ('TRF-TEST-001', '2026-02-12', 'Dépôt Principal', 'Test Depot', 'Brouillon')
        """)
        trf_id = cursor.lastrowid
        cursor.execute("""
            INSERT INTO stock_transfer_lines (transfer_id, product_ref, designation, quantity)
            VALUES (?, 'TEST-REF', 'TEST PRODUCT', 5.0)
        """, (trf_id,))
        print("  [OK] Transfer and lines recorded.")
    except Exception as e:
        print(f"  [FAIL] Transfer record failed: {e}")

    conn.commit()
    conn.close()
    print("\nVerification Complete!")

if __name__ == "__main__":
    verify()
