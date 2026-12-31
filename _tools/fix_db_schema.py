import sqlite3
from database import DB_NAME

def patch_db():
    print("🔧 Patching Database Schema...")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. Settings Table
    print("   > Creating settings table...")
    cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    
    # Seed default company info
    defaults = [
        ('company_name', 'DATLY TUNIS POS'),
        ('company_mf', '1234567/A/M/000'),
        ('company_tva', 'TN1234567'),
        ('company_address', 'Rue de Jérusalem, Tunis'),
        ('company_tel', '+216 71 000 000'),
        ('company_email', 'contact@datly.tn')
    ]
    for key, val in defaults:
        cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, val))

    # 2. Triggers
    print("   > Applying Triggers...")
    cursor.execute("DROP TRIGGER IF EXISTS trg_prevent_sales_delete")
    cursor.execute("DROP TRIGGER IF EXISTS trg_prevent_sales_update")
    cursor.execute("DROP TRIGGER IF EXISTS trg_prevent_caisse_delete")
    
    cursor.execute("""
        CREATE TRIGGER trg_prevent_sales_delete
        BEFORE DELETE ON sales_documents
        FOR EACH ROW WHEN OLD.status = 'Validé'
        BEGIN SELECT RAISE(ABORT, 'FISCAL_LOCK'); END;
    """)
    cursor.execute("""
        CREATE TRIGGER trg_prevent_sales_update
        BEFORE UPDATE ON sales_documents
        FOR EACH ROW WHEN OLD.status = 'Validé'
        BEGIN SELECT RAISE(ABORT, 'FISCAL_LOCK'); END;
    """)
    cursor.execute("""
        CREATE TRIGGER trg_prevent_caisse_delete
        BEFORE DELETE ON caisse
        FOR EACH ROW WHEN OLD.status IN ('Validé', 'Closed')
        BEGIN SELECT RAISE(ABORT, 'FISCAL_LOCK'); END;
    """)

    # 3. Depot & Movements
    # 3. Depot & Movements
    print("   > Creating Depot Tables...")
    # Check if depots table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='depots'")
    if not cursor.fetchone():
        cursor.execute("""
            CREATE TABLE depots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                location TEXT,
                manager TEXT,
                is_main BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Seed default main depot
        cursor.execute("INSERT OR IGNORE INTO depots (name, location, manager, is_main) VALUES ('Dépôt Principal', 'Siège', 'Admin', 1)")
    else:
        print("     -> Depots table already exists.")
        
    # Extend Depots Schema
    depot_cols = [
        ("code", "TEXT"),
        ("type", "TEXT DEFAULT 'Standard'"),
        ("capacity", "REAL DEFAULT 0"),
        ("status", "TEXT DEFAULT 'Actif'"),
        ("address", "TEXT"),
        ("phone", "TEXT"),
        ("email", "TEXT"),
        ("allow_negative_stock", "BOOLEAN DEFAULT 0"),
        ("latitude", "REAL"),
        ("longitude", "REAL")
    ]
    
    print("   > Checking for schema extensions...")
    for col_name, col_type in depot_cols:
        try:
            cursor.execute(f"ALTER TABLE depots ADD COLUMN {col_name} {col_type}")
            print(f"     + Added {col_name}")
        except:
            pass 
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT UNIQUE, 
            type TEXT, 
            source_depot_id INTEGER,
            dest_depot_id INTEGER, 
            date_created TIMESTAMP,
            created_by TEXT,
            status TEXT, 
            motif TEXT, 
            total_items REAL,
            total_value REAL,
            FOREIGN KEY(source_depot_id) REFERENCES depots(id),
            FOREIGN KEY(dest_depot_id) REFERENCES depots(id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_movement_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_id INTEGER,
            product_barcode TEXT,
            product_name TEXT,
            quantity REAL,
            unit_price REAL,
            total_line REAL,
            FOREIGN KEY(movement_id) REFERENCES stock_movements(id)
        )
    """)
    
    # 4. Stock Depots (Matrix)
    print("   > Creating Stock Depot Matrix...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_depots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_barcode TEXT,
            depot_id INTEGER,
            quantity REAL DEFAULT 0,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(product_barcode) REFERENCES stock(barcode),
            FOREIGN KEY(depot_id) REFERENCES depots(id),
            UNIQUE(product_barcode, depot_id)
        )
    """)
    
    # Migration: If empty, seed from 'stock' assuming Depot 1
    cursor.execute("SELECT count(*) FROM stock_depots")
    if cursor.fetchone()[0] == 0:
        print("   > Seeding stock_depots from global stock...")
        cursor.execute("""
            INSERT INTO stock_depots (product_barcode, depot_id, quantity)
            SELECT barcode, 1, quantity FROM stock
        """)

    # 5. Stock Ledger & Auditing
    print("   > Creating Stock Ledger...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            product_barcode TEXT,
            depot_id INTEGER DEFAULT 1,
            doc_type TEXT, -- VENTE, ACHAT, SORTIE, TRANSFERT, RETOUR
            doc_ref TEXT,
            quantity_change REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(product_barcode) REFERENCES stock(barcode)
        )
    """)
    
    # 6. Triggers for Automatic Auditing
    print("   > Applying Ledger Triggers...")
    
    # VENTE: Log sales as negative quantity
    cursor.execute("DROP TRIGGER IF EXISTS trg_log_sale")
    cursor.execute("""
        CREATE TRIGGER trg_log_sale
        AFTER INSERT ON sales_lines
        BEGIN
            INSERT INTO stock_ledger (transaction_date, product_barcode, depot_id, doc_type, doc_ref, quantity_change)
            SELECT CURRENT_TIMESTAMP, NEW.product_ref, 1, 'VENTE', 
                   (SELECT reference FROM sales_documents WHERE id = NEW.doc_id),
                   -NEW.quantity;
        END;
    """)
    
    # MOVEMENT OUT (SORTIE): Log as negative
    cursor.execute("DROP TRIGGER IF EXISTS trg_log_sortie")
    cursor.execute("""
        CREATE TRIGGER trg_log_sortie
        AFTER INSERT ON stock_movement_lines
        BEGIN
            INSERT INTO stock_ledger (transaction_date, product_barcode, depot_id, doc_type, doc_ref, quantity_change)
            SELECT CURRENT_TIMESTAMP, NEW.product_barcode, 
                   (SELECT source_depot_id FROM stock_movements WHERE id = NEW.movement_id),
                   (SELECT type FROM stock_movements WHERE id = NEW.movement_id),
                   (SELECT reference FROM stock_movements WHERE id = NEW.movement_id),
                   -NEW.quantity;
        END;
    """)

    # 7. Depot Pricing Rules
    print("   > Creating Depot Pricing Rules...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS depot_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            depot_id INTEGER,
            product_barcode TEXT,
            price REAL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(depot_id) REFERENCES depots(id),
            FOREIGN KEY(product_barcode) REFERENCES stock(barcode),
            UNIQUE(depot_id, product_barcode)
        )
    """)

    # 8. Sales linked to Depots
    print("   > Linking Sales to Depots...")
    try:
        cursor.execute("ALTER TABLE sales_documents ADD COLUMN depot_id INTEGER DEFAULT 1")
        print("     + Added depot_id to sales_documents")
    except:
        pass # Already exists
        
    try:
        cursor.execute("ALTER TABLE sales_documents ADD COLUMN mode_reglement TEXT DEFAULT 'Espèce'")
        print("     + Added mode_reglement to sales_documents")
    except:
        pass

    # 9. Stock Movement Reconciliation
    print("   > Preparing Reconciliation Fields...")
    try:
        cursor.execute("ALTER TABLE stock_movement_lines ADD COLUMN received_quantity REAL")
        print("     + Added received_quantity to stock_movement_lines")
    except:
        pass

    # 10. Financials (Reglements)
    print("   > Creating Financial Tables...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reglements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            amount REAL NOT NULL,
            mode TEXT DEFAULT 'Espèce',
            depot_id INTEGER,
            client_id INTEGER,
            doc_id INTEGER,
            notes TEXT,
            FOREIGN KEY(depot_id) REFERENCES depots(id),
            FOREIGN KEY(doc_id) REFERENCES sales_documents(id)
        )
    """)

    # Trigger to auto-create reglement on Sale Validation
    print("   > Applying Financial Triggers...")
    cursor.execute("DROP TRIGGER IF EXISTS trg_auto_create_reglement")
    cursor.execute("""
        CREATE TRIGGER trg_auto_create_reglement
        AFTER UPDATE OF status ON sales_documents
        FOR EACH ROW WHEN NEW.status = 'Validé' AND OLD.status != 'Validé'
        BEGIN
            INSERT INTO reglements (date, amount, mode, depot_id, doc_id, client_name)
            VALUES (CURRENT_TIMESTAMP, NEW.total_ttc, COALESCE(NEW.mode_reglement, 'Espèce'), NEW.depot_id, NEW.id, NEW.client_name);
        END;
    """)
    # Note: Added client_name to trigger logic, but strictly schema has client_id. 
    # Let's check schema above: I defined client_id. 
    # To be safe/simple, I'll add client_name column to reglements too or just ignore ID for now since Sales has name text.
    # User Report needs "Total Encaissé". Names act as filters? 
    # Let's add client_name to reglements for easier text tracking.
    try:
        cursor.execute("ALTER TABLE reglements ADD COLUMN client_name TEXT")
    except: pass

    # Backfill
    print("   > Backfilling Historical Payments...")
    # Only insert if not exists (checked by doc_id)
    cursor.execute("""
        INSERT INTO reglements (date, amount, mode, depot_id, doc_id, client_name)
        SELECT date, total_ttc, COALESCE(mode_reglement, 'Espèce'), depot_id, id, client_name
        FROM sales_documents 
        WHERE status = 'Validé' 
          AND id NOT IN (SELECT doc_id FROM reglements WHERE doc_id IS NOT NULL)
    """)
    print(f"     + Backfilled {cursor.rowcount} payments from history.")

    # 11. Logistics (Tictaac Pro)
    print("   > Preparing Logistics Fields...")
    try:
        cursor.execute("ALTER TABLE stock ADD COLUMN weight REAL DEFAULT 0")
        print("     + Added weight to stock")
    except: pass
    
    try:
        cursor.execute("ALTER TABLE stock ADD COLUMN volume REAL DEFAULT 0")
        print("     + Added volume to stock")
    except: pass

    try:
        cursor.execute("ALTER TABLE sales_documents ADD COLUMN shipping_status TEXT DEFAULT 'Pending'")
        print("     + Added shipping_status to sales_documents")
    except: pass

    try:
        cursor.execute("ALTER TABLE sales_documents ADD COLUMN carrier TEXT")
        print("     + Added carrier to sales_documents")
    except: pass

    # 12. Procurement / Purchase Orders
    print("   > Preparing Procurement Fields...")
    try:
        cursor.execute("ALTER TABLE purchase_orders ADD COLUMN expected_delivery_date DATE")
        print("     + Added expected_delivery_date to purchase_orders")
    except: pass

    conn.commit()
    conn.close()
    print("✅ Patch Complete.")

if __name__ == "__main__":
    patch_db()
