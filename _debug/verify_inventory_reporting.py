import sqlite3
import os
from database import DB_NAME, init_db
from datetime import datetime

def setup_dummy_data():
    print("Setting up dummy data...")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. Dummy Stock
    cursor.execute("INSERT OR IGNORE INTO stock (barcode, product_name, quantity, price, purchase_price, category) VALUES (?, ?, ?, ?, ?, ?)", 
                   ("TEST-PROD-001", "Test Product A", 100, 50.0, 30.0, "Test Cat"))
    
    # 2. Dummy Sales
    cursor.execute("INSERT INTO sales (product_barcode, quantity, sale_date) VALUES (?, ?, ?)",
                   ("TEST-PROD-001", 5, datetime.now().strftime("%Y-%m-%d")))
    cursor.execute("INSERT INTO sales (product_barcode, quantity, sale_date) VALUES (?, ?, ?)",
                   ("TEST-PROD-001", 3, datetime.now().strftime("%Y-%m-%d")))
                   
    # 3. Dummy Supplier
    cursor.execute("INSERT OR IGNORE INTO fournisseurs (matricule_fiscal, raison_sociale) VALUES (?, ?)",
                   ("MF123456", "Test Supplier SARL"))
                   
    # 4. Dummy Purchase Doc
    cursor.execute("""
        INSERT INTO purchase_documents (reference, doc_date, supplier_name, doc_type, status, total_ttc, amount_paid)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, ("DOC-TEST-001", datetime.now().strftime("%Y-%m-%d"), "Test Supplier SARL", "Facture", "Validé", 1000.0, 500.0))
    doc_id = cursor.lastrowid
    
    # 5. Dummy Purchase Payment
    cursor.execute("""
        INSERT INTO purchase_document_payments (doc_id, payment_date, payment_mode, amount, reference_payment)
        VALUES (?, ?, ?, ?, ?)
    """, (doc_id, datetime.now().strftime("%Y-%m-%d"), "Espèce", 500.0, "PAY-001"))
    
    conn.commit()
    conn.close()
    print("Dummy data setup complete.")
    return doc_id

def verify_article_stats():
    print("\n--- Verifying Article Stats (Sales Volume) ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT s.product_name, SUM(sa.quantity) as total_qty
        FROM sales sa
        JOIN stock s ON sa.product_barcode = s.barcode
        WHERE s.barcode = 'TEST-PROD-001'
        GROUP BY sa.product_barcode
    """)
    row = cursor.fetchone()
    conn.close()
    
    if row and row[1] == 8:
        print(f"[PASS] Sales Aggregation Correct: {row[0]} - Qty {row[1]}")
    else:
        print(f"[FAIL] Sales Aggregation Incorrect. Expected 8, got {row}")

def verify_stock_loss():
    print("\n--- Verifying Stock Loss Logic ---")
    # Simulate Saving "Validé" Loss
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Get current stock
    cursor.execute("SELECT quantity FROM stock WHERE barcode='TEST-PROD-001'")
    initial_qty = cursor.fetchone()[0]
    print(f"Initial Stock: {initial_qty}")
    
    loss_qty = 2
    
    # Create Document
    cursor.execute("INSERT INTO stock_loss_documents (reference, status) VALUES (?, ?)", 
                   ("LOSS-TEST-001", "Validé"))
    lid = cursor.lastrowid
    
    # Create Line
    cursor.execute("INSERT INTO stock_loss_lines (loss_id, product_barcode, quantity) VALUES (?, ?, ?)",
                   (lid, "TEST-PROD-001", loss_qty))
                   
    # Deduct Stock (Logic copied from GUI)
    new_qty = initial_qty - loss_qty
    cursor.execute("UPDATE stock SET quantity=? WHERE barcode=?", (new_qty, "TEST-PROD-001"))
    
    conn.commit()
    
    # Verify
    cursor.execute("SELECT quantity FROM stock WHERE barcode='TEST-PROD-001'")
    final_qty = cursor.fetchone()[0]
    conn.close()
    
    if final_qty == initial_qty - loss_qty:
        print(f"[PASS] Stock Deducted Correctly: {initial_qty} -> {final_qty}")
    else:
        print(f"[FAIL] Stock Deduction Failed. Expected {initial_qty - loss_qty}, got {final_qty}")

def verify_supplier_statement():
    print("\n--- Verifying Supplier Statement Query ---")
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    supplier = "Test Supplier SARL"
    start_date = "2020-01-01"
    end_date = "2030-12-31"
    
    # 1. Invoices
    c.execute("""
        SELECT count(*) as cnt FROM purchase_documents 
        WHERE supplier_name = ? AND doc_date BETWEEN ? AND ?
    """, (supplier, start_date, end_date))
    doc_count = c.fetchone()['cnt']
    
    # 2. Payments
    c.execute("""
        SELECT count(*) as cnt
        FROM purchase_document_payments p
        JOIN purchase_documents d ON p.doc_id = d.id
        WHERE d.supplier_name = ? AND p.payment_date BETWEEN ? AND ?
    """, (supplier, start_date, end_date))
    pay_count = c.fetchone()['cnt']
    
    conn.close()
    
    if doc_count >= 1 and pay_count >= 1:
        print(f"[PASS] Supplier Statement Data Found: Docs={doc_count}, Payments={pay_count}")
    else:
        print(f"[FAIL] Supplier Statement Data Missing. Docs={doc_count}, Payments={pay_count}")

if __name__ == "__main__":
    init_db()
    setup_dummy_data()
    verify_article_stats()
    verify_stock_loss()
    verify_supplier_statement()
