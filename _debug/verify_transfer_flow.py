import sqlite3
import os
from database import DB_NAME, init_db
from datetime import datetime

def setup_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. Clean up relevant tables
    cursor.execute("DELETE FROM stock_transfers WHERE reference LIKE 'TRF-TEST%'")
    cursor.execute("DELETE FROM stock WHERE barcode = 'TRF-PROD-01'")
    
    # 2. Init Stock
    cursor.execute("INSERT INTO stock (barcode, product_name, quantity, price) VALUES (?, ?, ?, ?)",
                   ("TRF-PROD-01", "Transfer Test Item", 50, 10.0))
    initial_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    return "TRF-PROD-01"

def test_create_transfer(barcode):
    print("\n--- Testing Create Transfer ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    qty_to_transfer = 10
    src = "Dépôt Principal"
    dest = "Dépôt Secondaire"
    ref = f"TRF-TEST-{datetime.now().strftime('%H%M%S')}"
    
    # 1. Insert Header
    cursor.execute("""
        INSERT INTO stock_transfers (reference, transfer_date, warehouse_from, warehouse_to, total_ht, status)
        VALUES (?, ?, ?, ?, ?, 'En Transit')
    """, (ref, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), src, dest, qty_to_transfer * 10.0))
    trf_id = cursor.lastrowid
    
    # 2. Insert Lines
    cursor.execute("""
        INSERT INTO stock_transfer_lines (transfer_id, product_ref, designation, quantity, price_unit, amount_ht)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (trf_id, barcode, "Transfer Test Item", qty_to_transfer, 10.0, 100.0))
    
    # 3. Decrement Source (Logically same as GUI refactor)
    # Get Source ID
    cursor.execute("SELECT id FROM depots WHERE name=?", (src,))
    src_id = cursor.fetchone()[0]
    
    cursor.execute("UPDATE stock_depots SET quantity = quantity - ? WHERE product_barcode=? AND depot_id=?", (qty_to_transfer, barcode, src_id))
    
    # Decrement Global
    cursor.execute("UPDATE stock SET quantity = quantity - ? WHERE barcode=?", (qty_to_transfer, barcode))
    
    # 4. Log Movement
    cursor.execute("""
        INSERT INTO stock_movements (movement_type, product_id, quantity, to_location, reference_doc)
        VALUES ('OUT', (SELECT id FROM stock WHERE barcode=?), ?, ?, ?)
    """, (barcode, qty_to_transfer, src, ref))
    
    conn.commit()
    
    # VERIFY
    cursor.execute("SELECT quantity FROM stock WHERE barcode=?", (barcode,))
    curr_qty = cursor.fetchone()[0]
    
    cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode=? AND depot_id=?", (barcode, src_id))
    src_qty = cursor.fetchone()[0]
    
    if curr_qty == 40 and src_qty == 40:
        print(f"[PASS] Source Stock Decremented: Global 50->40, Source Depot 50->40")
    else:
        print(f"[FAIL] Source Stock Decrement Failed: Global={curr_qty}, SourceDepot={src_qty}")
        
    conn.close()
    return trf_id, ref

def test_receive_transfer(trf_id, ref, barcode):
    print("\n--- Testing Receive Transfer ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Simulate Reception Logic from GUI
    
    # 1. Update Status
    cursor.execute("UPDATE stock_transfers SET status='Validé' WHERE id=?", (trf_id,))
    
    # 2. Increment Destination
    qty_received = 10
    dest = "Dépôt Secondaire"
    cursor.execute("SELECT id FROM depots WHERE name=?", (dest,))
    dest_id = cursor.fetchone()[0]
    
    cursor.execute("""
        INSERT INTO stock_depots (product_barcode, depot_id, quantity)
        VALUES (?, ?, ?)
        ON CONFLICT(product_barcode, depot_id)
        DO UPDATE SET quantity = quantity + ?
    """, (barcode, dest_id, qty_received, qty_received))
    
    # Update Global
    cursor.execute("UPDATE stock SET quantity = quantity + ? WHERE barcode=?", (qty_received, barcode))
    
    # 3. Log Movement IN
    cursor.execute("""
        INSERT INTO stock_movements (movement_type, product_id, quantity, to_location, reference_doc)
        VALUES ('IN', (SELECT id FROM stock WHERE barcode=?), ?, ?, ?)
    """, (barcode, qty_received, dest, ref))
    
    conn.commit()
    
    # VERIFY
    # Check Global
    cursor.execute("SELECT quantity FROM stock WHERE barcode=?", (barcode,))
    final_qty = cursor.fetchone()[0]
    
    # Check Destination Depot
    cursor.execute("SELECT id FROM depots WHERE name=?", (dest,))
    dest_id = cursor.fetchone()[0]
    
    cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode=? AND depot_id=?", (barcode, dest_id))
    row = cursor.fetchone()
    dest_qty = row[0] if row else 0
    
    if final_qty == 50 and dest_qty == 10:
        print(f"[PASS] Stock Restored (Received): Global 40->50, Dest Depot has {dest_qty}")
    else:
        print(f"[FAIL] Stock Error: Global={final_qty}, Dest={dest_qty}")
        
    conn.close()

def setup_depots():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # Ensure depots exist
    cursor.execute("INSERT OR IGNORE INTO depots (name, code, type) VALUES ('Dépôt Principal', 'DP', 'Magasin Stock')")
    cursor.execute("INSERT OR IGNORE INTO depots (name, code, type) VALUES ('Dépôt Secondaire', 'DS', 'Magasin Stock')")
    
    # Seed Source Depot Stock
    cursor.execute("SELECT id FROM depots WHERE name='Dépôt Principal'")
    src_id = cursor.fetchone()[0]
    
    # Seed stock_depots for source
    cursor.execute("INSERT OR REPLACE INTO stock_depots (product_barcode, depot_id, quantity) VALUES ('TRF-PROD-01', ?, 50)", (src_id,))
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    bc = setup_data()
    setup_depots()
    tid, ref = test_create_transfer(bc)
    test_receive_transfer(tid, ref, bc)
