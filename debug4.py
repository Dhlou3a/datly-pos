import sqlite3
from database import DB_NAME, get_db_connection

conn = get_db_connection()
c = conn.cursor()
try:
    c.execute("""
                SELECT id, reference, supplier_name, doc_date,
                       COALESCE(revised_deadline, ''), total_ttc,
                       COALESCE(amount_paid, 0), status,
                       COALESCE(timbre_fiscal, 0)
                FROM purchase_documents 
                WHERE doc_type IN ('Facture', 'facture', 'facture_achat', 'Bon de Réception')
                AND status != 'Payé'
    """)
    rows = c.fetchall()
    print("SUCCESS", len(rows), "rows found.")
    for r in rows:
        print(r)
except Exception as e:
    print("ERROR:", e)
