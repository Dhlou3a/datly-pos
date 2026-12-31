import sqlite3

def check():
    conn = sqlite3.connect('datly.db')
    c = conn.cursor()
    
    print("--- TABLES WITH 'pay' ---")
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%pay%'")
    for r in c.fetchall(): print(r)
    
    print("\n--- DESCRIBE purchase_document_payments ---")
    try:
        c.execute("PRAGMA table_info(purchase_document_payments)")
        for r in c.fetchall(): print(r)
    except Exception: print("Not found")

    print("\n--- DESCRIBE payments ---")
    try:
        c.execute("PRAGMA table_info(payments)")
        for r in c.fetchall(): print(r)
    except Exception: print("Not found")

    print("\n--- DESCRIBE expenses ---")
    try:
        c.execute("PRAGMA table_info(expenses)")
        for r in c.fetchall(): print(r)
    except Exception: print("Not found")

    print("\n--- DESCRIBE accounting_payments ---")
    try:
        c.execute("PRAGMA table_info(accounting_payments)")
        for r in c.fetchall(): print(r)
    except Exception: print("Not found")
    
    conn.close()

if __name__ == '__main__':
    check()
