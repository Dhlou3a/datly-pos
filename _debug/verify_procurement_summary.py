import sqlite3
import os
from database import DB_NAME, init_db
from datetime import datetime

def setup_procurement_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Clean
    cursor.execute("DELETE FROM purchase_documents WHERE reference LIKE 'PROC-TEST%'")
    
    # Create Doc with TVA
    ref = f"PROC-TEST-{datetime.now().strftime('%H%M%S')}"
    # ht=100, tva=19, timbre=1, total=120
    cursor.execute("""
        INSERT INTO purchase_documents (reference, doc_date, supplier_name, doc_type, status, total_ht, total_tva, timbre_fiscal, total_ttc, created_at)
        VALUES (?, ?, 'Test Supplier', 'facture', 'Validé', 100.0, 19.0, 1.0, 120.0, ?)
    """, (ref, datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    
    conn.commit()
    conn.close()
    return ref

def verify_procurement_query():
    print("\n--- Testing Procurement Summary Query (Global) ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Query used in view (simplified)
    query = """
        SELECT 
            SUM(total_ht) as ht,
            SUM(total_tva) as tva_real, 
            SUM(COALESCE(timbre_fiscal, 0)) as timbre,
            SUM(total_ttc) as ttc
        FROM purchase_documents
        WHERE reference LIKE 'PROC-TEST%'
    """
    
    cursor.execute(query)
    row = cursor.fetchone()
    conn.close()
    
    ht, tva, timbre, ttc = row
    
    print(f"HT: {ht}, TVA: {tva}, Timbre: {timbre}, TTC: {ttc}")
    
    if ht == 100.0 and tva == 19.0 and timbre == 1.0 and ttc == 120.0:
        print("[PASS] Procurement Summary Aggregation Correct")
    else:
        print(f"[FAIL] Aggregation Incorrect. Expected 100, 19, 1, 120.")

if __name__ == "__main__":
    init_db()
    ref = setup_procurement_data()
    verify_procurement_query()
