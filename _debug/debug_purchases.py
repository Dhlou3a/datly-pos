import sqlite3
from database import DB_NAME

def check():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, reference, status, total_ttc, amount_paid FROM purchase_documents WHERE supplier_name='Test'")
    docs = c.fetchall()
    print("Docs pour 'Test':")
    for d in docs: print(d)
    
    c.execute("SELECT id, description, amount, date FROM caisse WHERE partner='Test'")
    payments = c.fetchall()
    print("Paiements pour 'Test':")
    for p in payments: print(p)

    c.execute("SELECT id, raison_sociale, solde FROM fournisseurs WHERE raison_sociale='Test'")
    frn = c.fetchall()
    print("Fournisseur 'Test':")
    for f in frn: print(f)

if __name__ == "__main__":
    check()
