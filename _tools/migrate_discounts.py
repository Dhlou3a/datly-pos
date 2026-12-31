import sqlite3
import os

# Get DB_NAME from database.py logic
import platform
def get_db_path():
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly_Supermarket')
    else:
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    return os.path.join(db_dir, 'datly.db')

DB_NAME = get_db_path()

def run_migration():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. Update purchase_documents
    cursor.execute("PRAGMA table_info(purchase_documents)")
    cols = [c[1] for c in cursor.fetchall()]
    if 'total_remise' not in cols:
        print("Adding total_remise to purchase_documents")
        cursor.execute("ALTER TABLE purchase_documents ADD COLUMN total_remise REAL DEFAULT 0")
        
    # 2. Update sales_documents
    cursor.execute("PRAGMA table_info(sales_documents)")
    cols = [c[1] for c in cursor.fetchall()]
    if 'total_remise' not in cols:
        print("Adding total_remise to sales_documents")
        cursor.execute("ALTER TABLE sales_documents ADD COLUMN total_remise REAL DEFAULT 0")
        
    # 3. Update purchase_document_lines
    cursor.execute("PRAGMA table_info(purchase_document_lines)")
    cols = [c[1] for c in cursor.fetchall()]
    if 'remise_percent' not in cols:
        print("Adding remise_percent to purchase_document_lines")
        cursor.execute("ALTER TABLE purchase_document_lines ADD COLUMN remise_percent REAL DEFAULT 0")
        
    conn.commit()
    conn.close()
    print("Migration finished successfully.")

if __name__ == "__main__":
    run_migration()
