import sqlite3
import os
from database import DB_NAME

def check_sale_totals():
    print("--- Checking Sales Totals (Sum of Lines vs Document Total) ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT sd.id, sd.reference, sd.total_ttc, SUM(sl.total_line) as sum_lines
        FROM sales_documents sd
        JOIN sales_lines sl ON sd.id = sl.doc_id
        GROUP BY sd.id
        HAVING ABS(sd.total_ttc - SUM(sl.total_line)) > 0.01
    """)
    mismatches = cursor.fetchall()
    if mismatches:
        for m in mismatches:
            print(f"Mismatch in Doc ID {m[0]} ({m[1]}): Doc={m[2]:.3f}, LinesSum={m[3]:.3f}, Diff={abs(m[2]-m[3]):.3f}")
    else:
        print("[OK] All sales totals match their lines.")
    conn.close()

def check_orphaned_lines():
    print("\n--- Checking for Orphaned Lines (Lines without Parent Documents) ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT COUNT(*) FROM sales_lines 
        WHERE doc_id NOT IN (SELECT id FROM sales_documents)
    """)
    orphans = cursor.fetchone()[0]
    if orphans > 0:
        print(f"[CRITICAL] Found {orphans} orphaned sales lines!")
    else:
        print("[OK] No orphaned sales lines found.")
        
    cursor.execute("""
        SELECT COUNT(*) FROM purchase_document_lines 
        WHERE doc_id NOT IN (SELECT id FROM purchase_documents)
    """)
    p_orphans = cursor.fetchone()[0]
    if p_orphans > 0:
        print(f"[CRITICAL] Found {p_orphans} orphaned purchase lines!")
    else:
        print("[OK] No orphaned purchase lines found.")
    conn.close()

def check_negative_stock():
    print("\n--- Checking for Negative Stock Levels ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT barcode, product_name, quantity FROM stock WHERE quantity < 0")
    neg = cursor.fetchall()
    if neg:
        for n in neg:
            print(f"Negative Stock: {n[0]} ({n[1]}) = {n[2]}")
    else:
        print("[OK] All stock levels are positive or zero.")
    conn.close()

def check_bank_sync():
    print("\n--- Checking Bank Account Sync (Caisse vs Bank Accounts) ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. Total Bank Balance from accounts table
    cursor.execute("SELECT SUM(solde) FROM comptes_bancaires")
    bank_total = cursor.fetchone()[0] or 0
    
    # 2. Total Virement/Carte movements in caisse
    cursor.execute("""
        SELECT SUM(CASE WHEN type='income' THEN amount ELSE -amount END) 
        FROM caisse 
        WHERE payment_method IN ('Virement', 'Carte')
    """)
    caisse_virement_total = cursor.fetchone()[0] or 0
    
    print(f"Total Bank Account Balances: {bank_total:.3f} DT")
    print(f"Total Non-Cash Caisse Movements: {caisse_virement_total:.3f} DT")
    
    if abs(bank_total - caisse_virement_total) > 0.1:
        print(f"[WARN] Discrepancy detected: {abs(bank_total - caisse_virement_total):.3f} DT")
        print("Note: This is expected if older transactions pre-date the automated sync fix.")
    else:
        print("[OK] Bank balances are in sync with ledger movements.")
    conn.close()

if __name__ == "__main__":
    print("=== DATLY FINANCIAL INTEGRITY AUDIT ===\n")
    check_sale_totals()
    check_orphaned_lines()
    check_negative_stock()
    check_bank_sync()
    print("\n=== AUDIT COMPLETE ===")
