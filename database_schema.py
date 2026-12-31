"""
Complete Database Schema for Datly Supermarket
All tables with proper structure and relationships
"""
import sqlite3
from database import DB_NAME, get_db_connection

def create_complete_schema():
    """Create all database tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # ========== SUPPLIERS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            company_name TEXT NOT NULL,
            trade_name TEXT,
            legal_form TEXT,
            matricule_fiscal TEXT,
            code_tva TEXT,
            registre_commerce TEXT,
            patente TEXT,
            regime_fiscal TEXT,
            address TEXT,
            postal_code TEXT,
            city TEXT,
            state TEXT,
            phone TEXT,
            email TEXT,
            website TEXT,
            contact_person TEXT,
            contact_function TEXT,
            contact_phone TEXT,
            contact_email TEXT,
            bank_name TEXT,
            rib TEXT,
            iban TEXT,
            swift TEXT,
            payment_mode TEXT,
            payment_delay INTEGER DEFAULT 30,
            discount REAL DEFAULT 0,
            credit_limit REAL DEFAULT 0,
            notes TEXT,
            active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # ========== STOCK MOVEMENTS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_type TEXT NOT NULL, -- 'entry', 'exit', 'transfer', 'adjustment'
            product_id INTEGER NOT NULL,
            quantity REAL NOT NULL,
            warehouse_from TEXT,
            warehouse_to TEXT,
            reference TEXT,
            reason TEXT,
            user_id INTEGER,
            movement_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # ========== INVOICES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT UNIQUE NOT NULL,
            invoice_date DATE NOT NULL,
            client_id INTEGER NOT NULL,
            total_ht REAL DEFAULT 0,
            total_tva REAL DEFAULT 0,
            fodec REAL DEFAULT 0,
            timbre REAL DEFAULT 0,
            total_ttc REAL DEFAULT 0,
            retenue REAL DEFAULT 0,
            net_a_payer REAL DEFAULT 0,
            status TEXT DEFAULT 'draft', -- 'draft', 'validated', 'paid', 'cancelled'
            payment_mode TEXT,
            payment_date DATE,
            notes TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients(id)
        )
    ''')
    
    # ========== INVOICE LINES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoice_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            product_id INTEGER,
            product_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            price_ht REAL NOT NULL,
            tva_rate REAL NOT NULL,
            total_ht REAL NOT NULL,
            total_tva REAL NOT NULL,
            total_ttc REAL NOT NULL,
            FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # ========== DEVIS (QUOTES) TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS devis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            devis_number TEXT UNIQUE NOT NULL,
            devis_date DATE NOT NULL,
            validity_days INTEGER DEFAULT 30,
            client_id INTEGER NOT NULL,
            total_ht REAL DEFAULT 0,
            total_tva REAL DEFAULT 0,
            total_ttc REAL DEFAULT 0,
            acompte REAL DEFAULT 0,
            delivery_delay TEXT,
            conditions TEXT,
            status TEXT DEFAULT 'pending', -- 'pending', 'accepted', 'rejected', 'converted'
            converted_to_invoice_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients(id),
            FOREIGN KEY (converted_to_invoice_id) REFERENCES invoices(id)
        )
    ''')
    
    # ========== DEVIS LINES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS devis_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            devis_id INTEGER NOT NULL,
            product_id INTEGER,
            product_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            price_ht REAL NOT NULL,
            tva_rate REAL NOT NULL,
            total_ht REAL NOT NULL,
            total_ttc REAL NOT NULL,
            FOREIGN KEY (devis_id) REFERENCES devis(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # ========== BON DE LIVRAISON TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bon_livraison (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bl_number TEXT UNIQUE NOT NULL,
            bl_date DATE NOT NULL,
            client_id INTEGER NOT NULL,
            delivery_address TEXT,
            order_reference TEXT,
            transporter TEXT,
            vehicle_number TEXT,
            driver_signature TEXT,
            client_signature TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients(id)
        )
    ''')
    
    # ========== BON DE LIVRAISON LINES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bon_livraison_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bl_id INTEGER NOT NULL,
            product_id INTEGER,
            product_code TEXT,
            product_name TEXT NOT NULL,
            quantity_ordered REAL,
            quantity_delivered REAL NOT NULL,
            unit TEXT,
            FOREIGN KEY (bl_id) REFERENCES bon_livraison(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # ========== PURCHASE ORDERS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            po_number TEXT UNIQUE NOT NULL,
            po_date DATE NOT NULL,
            supplier_id INTEGER NOT NULL,
            total_ht REAL DEFAULT 0,
            total_tva REAL DEFAULT 0,
            total_ttc REAL DEFAULT 0,
            status TEXT DEFAULT 'pending', -- 'pending', 'confirmed', 'received', 'cancelled'
            delivery_date DATE,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        )
    ''')
    
    # ========== PURCHASE ORDER LINES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_order_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            po_id INTEGER NOT NULL,
            product_id INTEGER,
            product_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            price_ht REAL NOT NULL,
            tva_rate REAL NOT NULL,
            total_ht REAL NOT NULL,
            total_ttc REAL NOT NULL,
            FOREIGN KEY (po_id) REFERENCES purchase_orders(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # ========== PAYMENTS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_type TEXT NOT NULL, -- 'client', 'supplier'
            entity_id INTEGER NOT NULL,
            invoice_id INTEGER,
            amount REAL NOT NULL,
            payment_mode TEXT NOT NULL,
            payment_date DATE NOT NULL,
            reference TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # ========== EXPENSES TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_date DATE NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_mode TEXT,
            reference TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # ========== USERS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT,
            role TEXT NOT NULL, -- 'admin', 'manager', 'user'
            active INTEGER DEFAULT 1,
            last_login TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # ========== AUDIT LOGS TABLE ==========
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            module TEXT NOT NULL,
            entity_id INTEGER,
            details TEXT,
            ip_address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Create indexes for performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_invoices_client ON invoices(client_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_invoices_date ON invoices(invoice_date)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_stock_movements_product ON stock_movements(product_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_stock_movements_date ON stock_movements(movement_date)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_devis_client ON devis(client_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_po_supplier ON purchase_orders(supplier_id)')
    
    conn.commit()
    conn.close()
    print("✅ Complete database schema created successfully!")

if __name__ == "__main__":
    create_complete_schema()
