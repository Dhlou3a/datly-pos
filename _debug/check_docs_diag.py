import sqlite3
import os

DB_NAME = r"c:\Users\amin\Desktop\Datly\datly.db"

def check_documents():
    if not os.path.exists(DB_NAME):
        print(f"Error: Database {DB_NAME} not found.")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    results = {}

    # Check Invoices
    try:
        cursor.execute("SELECT COUNT(*) FROM invoices")
        total_invoices = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM invoices WHERE status IN ('draft', 'validated', 'Non payée')")
        unfinished_invoices = cursor.fetchone()[0]
        results['invoices'] = (total_invoices, unfinished_invoices)
    except:
        results['invoices'] = (0, 0)

    # Check Devis
    try:
        cursor.execute("SELECT COUNT(*) FROM devis")
        total_devis = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM devis WHERE status IN ('pending', 'En attente')")
        unfinished_devis = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM devis WHERE converted_to_invoice_id IS NULL")
        unlinked_devis = cursor.fetchone()[0]
        results['devis'] = (total_devis, unfinished_devis, unlinked_devis)
    except:
        results['devis'] = (0, 0, 0)

    # Check BN (Bon Livraison)
    try:
        cursor.execute("SELECT COUNT(*) FROM bon_livraison")
        total_bl = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM bon_livraison WHERE status = 'pending'")
        unfinished_bl = cursor.fetchone()[0]
        results['bl'] = (total_bl, unfinished_bl)
    except:
        results['bl'] = (0, 0)

    conn.close()

    total_docs = sum(r[0] for r in results.values())
    total_unfinished = sum(r[1] for r in results.values())
    
    # Adjust total unlinked for devis (specific type of link)
    total_unlinked = results.get('devis', (0,0,0))[2]

    print(f"Total Documents: {total_docs}")
    print(f"Unfinished Documents: {total_unfinished}")
    print(f"Unlinked Devis: {total_unlinked}")
    
    if total_docs > 0:
        percentage_unfinished = (total_unfinished / total_docs) * 100
        print(f"Percentage Unfinished: {percentage_unfinished:.2f}%")
    else:
        print("No documents found to calculate percentage.")

if __name__ == "__main__":
    check_documents()
