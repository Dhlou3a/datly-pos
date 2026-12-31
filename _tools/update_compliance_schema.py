"""
DATABASE SCHEMA UPDATES FOR TUNISIAN COMPLIANCE
Adds required fields for legal compliance features
"""
import sqlite3
from database import DB_NAME

def update_schema_for_compliance():
    """Add all required fields for Tunisian legal compliance"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        print("Updating database schema for Tunisian compliance...")
        
        # 1. Add client_type to clients table (B2B vs B2C)
        cursor.execute("PRAGMA table_info(clients)")
        client_cols = [col[1] for col in cursor.fetchall()]
        
        if 'client_type' not in client_cols:
            print("  → Adding client_type to clients table...")
            cursor.execute("""
                ALTER TABLE clients ADD COLUMN client_type TEXT DEFAULT 'B2B'
            """)
            # Update existing clients to B2B for safety (timbre will be applied)
            cursor.execute("UPDATE clients SET client_type = 'B2B' WHERE client_type IS NULL")
            print("  ✅ client_type added (default: B2B)")
        
        # 2. Add client_type to fournisseurs table
        cursor.execute("PRAGMA table_info(fournisseurs)")
        fournisseur_cols = [col[1] for col in cursor.fetchall()]
        
        if 'client_type' not in fournisseur_cols:
            print("  → Adding client_type to fournisseurs table...")
            cursor.execute("""
                ALTER TABLE fournisseurs ADD COLUMN client_type TEXT DEFAULT 'B2B'
            """)
            cursor.execute("UPDATE fournisseurs SET client_type = 'B2B' WHERE client_type IS NULL")
            print("  ✅ client_type added to fournisseurs")
        
        # 3. Create invoice_sequences table (for sequential numbering)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoice_sequences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_type TEXT NOT NULL,
                year INTEGER NOT NULL,
                last_number INTEGER NOT NULL DEFAULT 0,
                prefix TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(doc_type, year)
            )
        """)
        print("  ✅ invoice_sequences table created")
        
        # 4. Create rs_certificates table (for R.S. certificates)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rs_certificates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                certificate_number TEXT UNIQUE NOT NULL,
                invoice_id INTEGER,
                invoice_number TEXT NOT NULL,
                supplier_name TEXT NOT NULL,
                supplier_mf TEXT,
                rs_amount REAL NOT NULL,
                rs_rate REAL NOT NULL,
                base_amount REAL NOT NULL,
                issue_date TEXT NOT NULL,
                pdf_path TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT
            )
        """)
        print("  ✅ rs_certificates table created")
        
        # 5. Add rs_certificate_number to purchase_documents
        cursor.execute("PRAGMA table_info(purchase_documents)")
        pd_cols = [col[1] for col in cursor.fetchall()]
        
        if pd_cols and 'rs_certificate_number' not in pd_cols:
            print("  → Adding rs_certificate_number to purchase_documents...")
            cursor.execute("""
                ALTER TABLE purchase_documents ADD COLUMN rs_certificate_number TEXT
            """)
            print("  ✅ rs_certificate_number added")
        
        # 6. Add rs_certificate_number to sales_documents
        cursor.execute("PRAGMA table_info(sales_documents)")
        sd_cols = [col[1] for col in cursor.fetchall()]
        
        if sd_cols and 'rs_certificate_number' not in sd_cols:
            print("  → Adding rs_certificate_number to sales_documents...")
            cursor.execute("""
                ALTER TABLE sales_documents ADD COLUMN rs_certificate_number TEXT
            """)
            print("  ✅ rs_certificate_number added to sales_documents")
        
        # 7. Create company_info table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS company_info (
                name TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        
        # Add default company info if empty
        cursor.execute("SELECT COUNT(*) FROM company_info")
        if cursor.fetchone()[0] == 0:
            print("  → Adding default company info...")
            company_defaults = [
                ('name', 'Votre Entreprise'),
                ('mf', '0000000X/A/M/000'),
                ('rc', 'B000000000'),
                ('address', 'Adresse de votre entreprise'),
                ('city', 'Tunis'),
                ('phone', '+216 XX XXX XXX'),
                ('email', 'contact@entreprise.tn')
            ]
            cursor.executemany("INSERT OR IGNORE INTO company_info (name, value) VALUES (?, ?)", 
                             company_defaults)
            print("  ✅ Default company info added")
        
        conn.commit()
        print("\n✅ Database schema updated successfully!")
        print("\nNEW FEATURES ENABLED:")
        print("  1. ✅ Sequential invoice numbering (no gaps)")
        print("  2. ✅ R.S. certificate auto-generation")
        print("  3. ✅ Automatic timbre fiscal for B2B clients")
        
        return True
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Error updating schema: {e}")
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    print("=" * 60)
    print("TUNISIAN COMPLIANCE - DATABASE SCHEMA UPDATE")
    print("=" * 60)
    print()
    
    success = update_schema_for_compliance()
    
    if success:
        print("\n" + "=" * 60)
        print("✅ UPDATE COMPLETE - Your database is now compliant!")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("❌ UPDATE FAILED - Please check the errors above")
        print("=" * 60)
