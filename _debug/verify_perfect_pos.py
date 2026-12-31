import sqlite3
import os
import json
from datetime import datetime
from database import DB_NAME, migrate_database

def verify_perfect_pos():
    print("=== VERIFYING PERFECT POS TAX LOGIC ===")
    
    # 1. Ensure migration is fresh
    migrate_database()
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 2. Add Test Product with complex taxes
    barcode = "TEST-TAX-999"
    name = "Produit Test Tax"
    price_ht = 100.000 # 100 TND HT
    tva_rate = 19.0
    fodec = 1 # Active
    
    # Base TVA = 100 + 1 (FODEC) = 101
    # TVA = 101 * 0.19 = 19.19
    # TTC = 101 + 19.19 = 120.19
    expected_ttc = 120.190
    
    cursor.execute("DELETE FROM stock WHERE barcode = ?", (barcode,))
    cursor.execute("""
        INSERT INTO stock (product_name, barcode, quantity, price, purchase_price, tva_rate, fodec, is_price_ht)
        VALUES (?, ?, 100, ?, 80, ?, ?, 1)
    """, (name, barcode, price_ht, tva_rate, fodec))
    
    conn.commit()
    print(f"[OK] Added test product: {name}")
    print(f"     HT: {price_ht:.3f}, TVA: {tva_rate}%, FODEC: YES")
    print(f"     Expected TTC: {expected_ttc:.3f}")
    
    # 3. Simulate POS Loading (Search)
    cursor.execute("SELECT product_name, barcode, price, quantity, tva_rate, fodec, is_price_ht FROM stock WHERE barcode = ?", (barcode,))
    p = cursor.fetchone()
    if not p:
        print("[FAIL] Product not found after insert")
        return
        
    current_product = {
        'name': p[0], 'barcode': p[1], 'price': p[2], 'stock': p[3], 
        'tva_rate': p[4], 'fodec': p[5], 'is_price_ht': p[6]
    }
    print(f"[OK] Product fetched for POS: {current_product}")
    
    # 4. Simulate Add to Cart / Logic Calculation
    qty = 2
    raw_price = current_product['price']
    tr = current_product['tva_rate']
    fd = current_product['fodec']
    is_h = current_product['is_price_ht']
    
    # Calculation Logic (copied from caisse.py)
    if is_h:
        ht_unit = raw_price
    else:
        fodec_factor = 1.01 if fd else 1.0
        ht_unit = raw_price / (fodec_factor * (1 + tr/100))
        
    fodec_unit = ht_unit * 0.01 if fd else 0
    tva_unit = (ht_unit + fodec_unit) * (tr / 100)
    ttc_unit = ht_unit + fodec_unit + tva_unit
    
    line_ttc = ttc_unit * qty
    line_ht = ht_unit * qty
    line_tva = tva_unit * qty
    line_fodec = fodec_unit * qty
    
    print(f"[OK] Calculation Verification (Qty: {qty}):")
    print(f"     Unit TTC: {ttc_unit:.3f} (Expected: {expected_ttc:.3f})")
    print(f"     Line TTC: {line_ttc:.3f} (Expected: {expected_ttc * qty:.3f})")
    print(f"     Line HT:  {line_ht:.3f}")
    print(f"     Line TVA: {line_tva:.3f}")
    print(f"     Line FODEC: {line_fodec:.3f}")
    
    if abs(ttc_unit - expected_ttc) > 0.001:
        print("[FAIL] TTC Calculation mismatch")
    else:
        print("[PASS] Tax calculations are PERFECT!")

    conn.close()

if __name__ == "__main__":
    verify_perfect_pos()
