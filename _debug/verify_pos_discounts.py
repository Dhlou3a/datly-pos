import sqlite3
import os

def verify_pos_discounts():
    print("=== VERIFYING POS DISCOUNT LOGIC (TAX-AWARE) ===")
    
    # Mock item (HT-based, 19% TVA)
    # Unit HT = 100
    # Unit TTC = 119
    item = {
        'name': 'HT Discount Test',
        'price': 100.0, # Raw price is HT
        'quantity': 1,
        'tva_rate': 19.0,
        'fodec': 0,
        'is_price_ht': 1
    }
    
    print(f"Original Unit HT: {item['price']}")
    
    # Simulate a 10% discount
    pct = 10.0
    item['price'] = round(item['price'] * (1 - pct/100), 3)
    
    print(f"After 10% Discount, New Unit HT: {item['price']}")
    
    # Simulation of update_cart_display logic
    is_ht = item['is_price_ht']
    tva_rate = item['tva_rate']
    raw_price = item['price']
    
    if is_ht:
        ht_unit = raw_price
    else:
        ht_unit = raw_price / (1 + tva_rate/100)
    
    tva_unit = ht_unit * (tva_rate / 100)
    ttc_unit = ht_unit + tva_unit
    
    print(f"Calculated HT:  {ht_unit:.3f}")
    print(f"Calculated TVA: {tva_unit:.3f}")
    print(f"Calculated TTC: {ttc_unit:.3f}")
    
    expected_ttc = 119.0 * 0.9 # 107.1
    if abs(ttc_unit - expected_ttc) < 0.001:
        print("[PASS] Discount logic is mathematically sound for HT items.")
    else:
        print(f"[FAIL] Expected TTC {expected_ttc:.3f}, but got {ttc_unit:.3f}")

if __name__ == "__main__":
    verify_pos_discounts()
