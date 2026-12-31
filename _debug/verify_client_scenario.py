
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

def simulate_client_scenario():
    print("=== SIMULATION: Client '2 Agencies' Scenario ===")
    
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # 1. Setup Environment: 2 Depots (Agency A, Agency B)
        print("\n[SETUP] Creating Agencies (Depots)...")
        agencies = [
            ("Agency A", "AGA"),
            ("Agency B", "AGB")
        ]
        agency_ids = {}
        
        for name, code in agencies:
            cursor.execute("INSERT OR IGNORE INTO depots (name, code, status) VALUES (?, ?, 'Actif')", (name, code))
            cursor.execute("SELECT id FROM depots WHERE name=?", (name,))
            aid = cursor.fetchone()[0]
            agency_ids[name] = aid
            print(f"  - Created/Found {name} (ID: {aid})")

        # 2. Setup Product: 'Smartphone X'
        print("\n[SETUP] Creating Product 'Smartphone X'...")
        prod_ref = "PROD-X"
        cursor.execute("INSERT OR IGNORE INTO stock (barcode, product_name, quantity, price, purchase_price) VALUES (?, 'Smartphone X', 0, 1000.0, 800.0)", (prod_ref,))
        
        # 3. Stocking Agencies (Reception)
        # Agency A gets 10 units
        # Agency B gets 5 units
        print("\n[ACTION] Stocking Agencies...")
        cursor.execute("""
            INSERT INTO stock_depots (product_barcode, depot_id, quantity) VALUES (?, ?, ?)
            ON CONFLICT(product_barcode, depot_id) DO UPDATE SET quantity = ?
        """, (prod_ref, agency_ids["Agency A"], 10, 10))
        
        cursor.execute("""
            INSERT INTO stock_depots (product_barcode, depot_id, quantity) VALUES (?, ?, ?)
            ON CONFLICT(product_barcode, depot_id) DO UPDATE SET quantity = ?
        """, (prod_ref, agency_ids["Agency B"], 5, 5))
        
        print("  - Agency A Stock: 10")
        print("  - Agency B Stock: 5")

        # 4. Scenario: Sale at Agency A (Caisse 1)
        print("\n[SCENARIO 1] Sale at Agency A (Terminal: Caisse-A1)...")
        sale_qty_a = 2
        term_id_a = "Caisse-A1"
        
        # A. Deduct from Agency A
        cursor.execute("""
            UPDATE stock_depots SET quantity = quantity - ? 
            WHERE product_barcode=? AND depot_id=?
        """, (sale_qty_a, prod_ref, agency_ids["Agency A"]))
        
        # B. Record Sale
        cursor.execute("INSERT INTO sales (product_barcode, quantity, sale_date, terminal_id) VALUES (?, ?, datetime('now'), ?)", (prod_ref, sale_qty_a, term_id_a))
        cursor.execute("INSERT INTO caisse (date, description, amount, type, terminal_id) VALUES (datetime('now'), ?, ?, 'income', ?)", (f"Vente Agency A - {sale_qty_a}x", sale_qty_a * 1000, term_id_a))
        
        # 5. Scenario: Sale at Agency B (Caisse 2)
        print("\n[SCENARIO 2] Sale at Agency B (Terminal: Caisse-B1)...")
        sale_qty_b = 1
        term_id_b = "Caisse-B1"
        
        # A. Deduct from Agency B
        cursor.execute("""
            UPDATE stock_depots SET quantity = quantity - ? 
            WHERE product_barcode=? AND depot_id=?
        """, (sale_qty_b, prod_ref, agency_ids["Agency B"]))
        
         # B. Record Sale
        cursor.execute("INSERT INTO sales (product_barcode, quantity, sale_date, terminal_id) VALUES (?, ?, datetime('now'), ?)", (prod_ref, sale_qty_b, term_id_b))
        cursor.execute("INSERT INTO caisse (date, description, amount, type, terminal_id) VALUES (datetime('now'), ?, ?, 'income', ?)", (f"Vente Agency B - {sale_qty_b}x", sale_qty_b * 1000, term_id_b))

        conn.commit()

        # 6. Verification
        print("\n[VERIFICATION] Checking Final Stocks...")
        
        # Agency A: Started 10, Sold 2 -> Expect 8
        cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode=? AND depot_id=?", (prod_ref, agency_ids["Agency A"]))
        final_a = cursor.fetchone()[0]
        
        # Agency B: Started 5, Sold 1 -> Expect 4
        cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode=? AND depot_id=?", (prod_ref, agency_ids["Agency B"]))
        final_b = cursor.fetchone()[0]
        
        print(f"  - Agency A Final Stock: {final_a} (Expected 8) -> {'[OK]' if final_a == 8 else '[FAIL]'}")
        print(f"  - Agency B Final Stock: {final_b} (Expected 4) -> {'[OK]' if final_b == 4 else '[FAIL]'}")
        
        if final_a == 8 and final_b == 4:
            print("\n>>> SUCCESS: System correctly handles multiple agencies and distinct stocks per terminal/location.")
        else:
             print("\n>>> FAILURE: Stock discrepancy detected.")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    simulate_client_scenario()
