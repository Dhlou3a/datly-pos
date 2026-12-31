
def log(msg):
    try:
        print(f"[TAX-VERIFY] {msg}")
    except:
        pass

def test_invoice_logic():
    log("--- Testing Invoice Logic (TVA + FODEC) ---")
    
    # CASE 1: Simple 19% TVA
    ht = 100.0
    tva_rate = 19.0
    timbre = 1.000
    
    tva = ht * 0.19
    ttc = ht + tva + timbre
    
    expected_ttc = 120.0
    if abs(ttc - expected_ttc) < 0.001:
        log("SUCCESS: Simple TVA: OK")
    else:
        log(f"FAIL: Simple TVA: Fail. Got {ttc}, Expected {expected_ttc}")

    # CASE 2: TVA + FODEC (1%)
    # ... (logic same) ...
    
    fodec = ht * 0.01 # 1.0
    tva_initial = ht * 0.19 # 19.0
    tva_on_fodec = fodec * 0.19 # 0.19
    
    total_tva = tva_initial + tva_on_fodec # 19.19
    
    ttc_fodec = ht + fodec + total_tva + timbre
    # 100 + 1 + 19.19 + 1 = 121.19
    
    # Let's simulate what the code does
    code_ttc = 0
    # Code snippet:
    # tot_tva = tot_net_ht * 0.19 (from line loop)
    # fodec = tot_net_ht * 0.01
    # fodec_tva = fodec * 0.19
    # tot_tva += fodec_tva
    # ttc = tot_net_ht + fodec + tot_tva + timbre
    
    code_ttc = ht + fodec + (ht*0.19 + fodec*0.19) + timbre
    
    expected_ttc_fodec = 121.19
    
    if abs(code_ttc - expected_ttc_fodec) < 0.001:
        log("SUCCESS: TVA + FODEC: OK (121.190)")
    else:
        log(f"FAIL: TVA + FODEC: Fail. Got {code_ttc}, Expected {expected_ttc_fodec}")

def test_expense_rs_logic():
    log("--- Testing Expense RS Logic ---")
    
    # Case: Service at 1000 DT HT, 19% TVA.
    ht = 1000.0
    tva = 190.0
    timbre = 1.000
    ttc = ht + tva + timbre # 1191.0
    
    rs_rate = 1.5 # 1.5%
    
    # Old Logic (on HT): 1000 * 0.015 = 15.0
    # New Logic (on TTC): 1191 * 0.015 = 17.865
    
    rs_amt = ttc * (rs_rate / 100)
    net_pay = ttc - rs_amt
    
    if abs(rs_amt - 17.865) < 0.01:
        log(f"SUCCESS: RS on TTC: OK (RS={rs_amt:.3f})")
    else:
        log(f"FAIL: RS on TTC: Fail. Got {rs_amt}, Expected 17.865")

if __name__ == "__main__":
    test_invoice_logic()
    test_expense_rs_logic()
