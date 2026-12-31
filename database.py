import os
# def print(*args, **kwargs):
#     pass

import sqlite3
from hashlib import sha256
import hashlib
import hmac
import secrets
import platform
import subprocess
import uuid

try:
    import date_fix
except ImportError:
    pass
import socket
from datetime import datetime, timedelta
import json
import time
import os

# Use user-specific database path (each installation has its own database)
def get_db_path():
    """Get the database path in user-specific folder (Internal storage on Android)"""
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly_Supermarket')
    elif os.environ.get('ANDROID_ARGUMENT') or os.environ.get('ANDROID_PRIVATE'):
        base_dir = os.environ.get('ANDROID_PRIVATE') or os.environ.get('PYTHON_APP_DIR') or os.path.expanduser('~')
        db_dir = os.path.join(base_dir, 'db_storage')
    else:
        # Linux/Mac
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    
    # Create directory if it doesn't exist
    os.makedirs(db_dir, exist_ok=True)
    
    return os.path.join(db_dir, 'datly.db')

DB_NAME = get_db_path()

def save_debug_db_path():
    try:
        debug_path = os.path.join(os.path.dirname(DB_NAME), "real_db_path.txt")
        with open(debug_path, "w") as f:
            f.write(DB_NAME)
    except OSError:
        pass


def get_db_connection():
    """Return a high-performance SQLite connection with 30s timeout, WAL mode, 32MB cache, and memory temp store."""
    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA cache_size=-32000")
    conn.execute("PRAGMA temp_store=MEMORY")
    return conn


# ── Password Hashing Helpers ─────────────────────────────────────────────────

_PBKDF2_ITERATIONS = 260000


def hash_password(password: str) -> str:
    """Hash a password using salted PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        'sha256',
        str(password).encode('utf-8'),
        bytes.fromhex(salt),
        _PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a PBKDF2 hash (with legacy unsalted SHA-256 fallback)."""
    if not stored_hash:
        return False
    if stored_hash.startswith("pbkdf2_sha256$"):
        try:
            _, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
            dk = hashlib.pbkdf2_hmac(
                'sha256',
                str(password).encode('utf-8'),
                bytes.fromhex(salt_hex),
                int(iter_str)
            )
            return hmac.compare_digest(dk.hex(), hash_hex)
        except Exception:
            return False
    # Legacy unsalted SHA-256 fallback for existing accounts
    legacy_hash = sha256(str(password).encode('utf-8')).hexdigest()
    return hmac.compare_digest(legacy_hash, stored_hash)


# ── App Settings Helpers (Unified on `settings` table) ───────────────────────

def _ensure_settings_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            description TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


def get_setting(key: str, default: str = "") -> str:
    """Read a setting value from the settings table. Returns default if not found."""
    conn = None
    try:
        conn = get_db_connection()
        _ensure_settings_table(conn)
        cur = conn.cursor()
        cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cur.fetchone()
        return row[0] if row else default
    except Exception:
        return default
    finally:
        if conn:
            conn.close()


def set_setting(key: str, value: str) -> bool:
    """Write a setting value to the settings table without wiping description."""
    conn = None
    try:
        conn = get_db_connection()
        _ensure_settings_table(conn)
        conn.execute(
            "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP",
            (key, str(value))
        )
        conn.commit()
        try:
            import sys
            bs = sys.modules.get("business_settings")
            if bs and hasattr(bs, "AppConfig") and hasattr(bs.AppConfig, "_cache"):
                bs.AppConfig._cache[key] = str(value)
        except Exception:
            pass
        return True
    except Exception as e:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        print(f"Error setting {key}: {e}")
        return False
    finally:
        if conn:
            conn.close()

# Default business settings seeded on first run
_DEFAULT_SETTINGS = {
    # ── Business identity ─────────────────────────────
    "business_name":        "Mon Commerce",
    "business_address":     "",
    "business_phone":       "",
    "business_mf":          "",          # Matricule Fiscal
    "business_email":       "",
    "store_logo_path":      "",
    # ── Feature toggles ───────────────────────────────
    "mode_pro":             "0",         # 0 = Boutique simple, 1 = Agence/Pro
    "tva_enabled":          "0",
    "fodec_enabled":        "0",
    "timbre_enabled":       "0",
    "withholding_enabled":  "0",
    "multi_depot":          "0",
    "credit_client":        "1",
    "show_purchase_docs":   "1",
    # ── Caisse / ticket ───────────────────────────────
    "ticket_footer":        "Merci de votre visite!",
    "expiry_alert_days":    "30",
}

def init_default_settings():
    """Seed default settings if they don't exist yet (called once at startup)."""
    for key, value in _DEFAULT_SETTINGS.items():
        if get_setting(key, "__MISSING__") == "__MISSING__":
            set_setting(key, value)


def get_hardware_id():
    """Generate a stable, unique hardware ID for this computer using system identifiers"""
    try:
        system_info = platform.uname()
        mac = ':'.join(['{:02x}'.format((uuid.getnode() >> elements) & 0xff)
                        for elements in range(0, 8 * 6, 8)][::-1])

        machine_id = ""
        sys_name = platform.system()
        if sys_name == "Windows":
            try:
                CREATE_NO_WINDOW = 0x08000000
                disk_info = subprocess.check_output(
                    ["wmic", "diskdrive", "get", "serialnumber"],
                    shell=False,
                    stderr=subprocess.DEVNULL,
                    creationflags=CREATE_NO_WINDOW
                ).decode(errors="ignore")
                lines = [l.strip() for l in disk_info.strip().splitlines() if l.strip()]
                if len(lines) > 1:
                    machine_id = lines[1]
            except Exception:
                machine_id = f"{system_info.node}_{uuid.getnode()}"
        elif sys_name == "Darwin":
            try:
                ioreg_out = subprocess.check_output(
                    ["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"],
                    shell=False,
                    text=True,
                    stderr=subprocess.DEVNULL
                )
                for line in ioreg_out.splitlines():
                    if "IOPlatformUUID" in line:
                        machine_id = line.split("=")[-1].strip().strip('"')
                        break
            except Exception:
                pass
            if not machine_id:
                machine_id = f"{system_info.node}_{uuid.getnode()}"
        else:
            # Linux / other POSIX
            for mid_path in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
                try:
                    if os.path.exists(mid_path):
                        with open(mid_path, "r", encoding="utf-8") as mf:
                            val = mf.read().strip()
                            if val:
                                machine_id = val
                                break
                except OSError:
                    pass
            if not machine_id:
                machine_id = f"{system_info.node}_{uuid.getnode()}"

        hardware_string = f"{system_info.node}_{mac}_{machine_id}_{socket.gethostname()}"
        return hashlib.sha256(hardware_string.encode("utf-8")).hexdigest()[:32]
    except Exception:
        fallback = f"{platform.node()}_{uuid.getnode()}"
        return "fallback_id_" + hashlib.sha256(fallback.encode("utf-8")).hexdigest()[:20]

def validate_license_key_format(key):
    """Validate the format of a license key - ACCEPTS BOTH OLD AND NEW FORMAT"""
    if not key:
        return False
        
    # Check it starts with SUP-
    if not key.startswith("SUP-"):
        return False
        
    # Split into parts
    parts = key.split('-')
    
    # Accept both formats: 
    # - Old: SUP-XXXX-XXXX-XXXX (4 parts)
    # - New: SUP-XXXX-XXXX-XXXX-XXXX (5 parts)
    if len(parts) not in [4, 5]:
        return False
        
    # Check each part after SUP has reasonable length
    for part in parts[1:]:
        if not (3 <= len(part) <= 6):   # More flexible length check
            return False
            
    return True

def init_db():
    """Initialize the database and create tables if they don't exist."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'worker' -- Added role column
        )
    """)

    # Generic Settings Table (Key-Value Store)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            description TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Check if 'description' column exists in settings
    cursor.execute("PRAGMA table_info(settings)")
    columns = [info[1] for info in cursor.fetchall()]
    if 'description' not in columns:
        try:
            cursor.execute("ALTER TABLE settings ADD COLUMN description TEXT")
        except Exception as e:
            # Silent error for production
            pass

    # Insert default expiry setting if not exists
    cursor.execute("INSERT OR IGNORE INTO settings (key, value, description) VALUES ('expiry_alert_days', '30', 'Jours avant expiration pour alerte')")

    # Create Bank Accounts table if not exists
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS comptes_bancaires (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT,
        numero TEXT,
        date_creation TEXT,
        banque TEXT,
        proprietaire TEXT,
        solde REAL DEFAULT 0.0
    )
    ''')

    # Create Cheque Books (Souches) table if not exists
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS cheque_books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        account_id INTEGER,
        start_number INTEGER,
        end_number INTEGER,
        current_number INTEGER,
        total_checks INTEGER,
        creation_date TEXT,
        status TEXT DEFAULT 'Open',
        FOREIGN KEY(account_id) REFERENCES comptes_bancaires(id)
    )
    ''')

    # Fournisseurs (suppliers) - Enhanced schema
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fournisseurs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            matricule_fiscal TEXT UNIQUE NOT NULL,
            raison_sociale TEXT NOT NULL,
            adresse TEXT,
            code_tva TEXT,
            categorie TEXT,
            contact TEXT,
            mobile TEXT,
            tel TEXT,
            fax TEXT,
            email TEXT,
            solde REAL DEFAULT 0.0,
            
            -- NEW FIELDS FOR DETAIL
            identifiant_unique TEXT, -- For matricule fiscal decomposition
            etat_registre TEXT, -- En activité, Cessation...
            nom_commerciale TEXT, -- If different from raison sociale
            forme_juridique TEXT, -- SUARL, SARL, SA...
            activite_principal TEXT,
            tej TEXT, -- Registre Commerce
            ville TEXT,
            code_postal TEXT,
            
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Clients table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT DEFAULT 'Particulier', -- Particulier, Entreprise
            nom TEXT NOT NULL,
            matricule_fiscal TEXT,
            telephone TEXT,
            adresse TEXT,
            ville TEXT,
            email TEXT,
            solde REAL DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Caisse (cash/transactions)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS caisse (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            description TEXT,
            amount REAL NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('income','expense')),
            client_id INTEGER, -- Link to clients table
            terminal_id TEXT, -- Multi-POS terminal identification
            category TEXT,
            payment_method TEXT,
            status TEXT DEFAULT 'Validé',
            FOREIGN KEY(client_id) REFERENCES clients(id)
        )
    """)

    # 🛒 CAISSE TABLE MIGRATION
    cursor.execute("PRAGMA table_info(caisse)")
    caisse_cols = [info[1] for info in cursor.fetchall()]

    missing_caisse_cols = {
        'category': 'TEXT',
        'payment_method': 'TEXT',
        'status': "TEXT DEFAULT 'Validé'"
    }

    for col, col_type in missing_caisse_cols.items():
        if col not in caisse_cols:
            try:
                cursor.execute(f"ALTER TABLE caisse ADD COLUMN {col} {col_type}")
                # Migration: Added column {col} to caisse table.
            except Exception as e:
                # Migration Error (caisse.{col}): {e}
                pass

    # Stock table with product_name, barcode, quantity, price, purchase_price, fournisseur, category and seuil
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            barcode TEXT,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            purchase_price REAL NOT NULL DEFAULT 0,
            fournisseur TEXT,
            category TEXT,
            seuil INTEGER
        )
    """)
    
    # 🛒 STOCK TABLE MIGRATION (Ensuring all UI columns exist)
    cursor.execute("PRAGMA table_info(stock)")
    stock_cols = [info[1] for info in cursor.fetchall()]
    
    missing_stock_cols = {
        'rayon': 'TEXT',
        'famille': 'TEXT',
        'sous_famille': 'TEXT',
        'gamme': 'TEXT',
        'marque': 'TEXT',
        'location': 'TEXT',
        'detailed_description': 'TEXT',
        'image_path': 'TEXT',
        'numero_serie': 'TEXT',
        'warranty_months': 'INTEGER',
        'tva_rate': 'REAL DEFAULT 0.0',
        'is_simple_mode': 'INTEGER DEFAULT 0',
        'gamme_id': 'INTEGER'
    }
    
    for col, col_type in missing_stock_cols.items():
        if col not in stock_cols:
            try:
                cursor.execute(f"ALTER TABLE stock ADD COLUMN {col} {col_type}")
                print(f"Migration: Added column {col} to stock table.")
            except Exception as e:
                print(f"Migration Error (stock.{col}): {e}")
    
    # Sales table to track products sold
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_barcode TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            sale_date TEXT NOT NULL,
            terminal_id TEXT, -- Multi-POS terminal identification
            FOREIGN KEY (product_barcode) REFERENCES stock(barcode)
        )
    """)

    # --- PERFORMANCE INDEXES (Audit Fix) ---
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_stock_barcode ON stock(barcode)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_stock_name ON stock(product_name)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_stock_category ON stock(category)")

    # Repairs / SAV table
    # We use a try-catch block here because previous versions might have created a table with different schema
    # We will attempt to migrate or recreate it if needed
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS repairs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT UNIQUE NOT NULL, -- REPAIR-YYYYMM-XXXX
            client_name TEXT,
            client_phone TEXT,
            device_type TEXT, -- Smartphone, Tablet, Laptop
            device_model TEXT, -- iPhone 13, Samsung S21...
            imei_serial TEXT,
            pattern_security TEXT, -- Schéma de verrouillage (code or description)
            problem_description TEXT,
            
            status TEXT DEFAULT 'Reçu', -- Reçu, En cours, Prêt, Livré, Annulé
            technician_notes TEXT,
            
            estimated_cost REAL DEFAULT 0,
            final_price REAL DEFAULT 0,
            deposit_amount REAL DEFAULT 0, -- Avance
            
            date_received TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            date_completed TIMESTAMP,
            date_delivered TIMESTAMP,
            
            created_by TEXT
        )
    """)

    # Check if we have the right columns (Migration Logic)
    cursor.execute("PRAGMA table_info(repairs)")
    repair_cols = [c[1] for c in cursor.fetchall()]

    # If table exists but has old schema (e.g. customer_name instead of client_name), we should fix it
    if 'client_name' not in repair_cols and 'customer_name' in repair_cols:
         # This is the old schema that user somehow has. We will DROP it to force recreation with new schema
         # Since it's a new feature, data loss is acceptable or we should migrate.
         # For simplicity in this dev phase, let's DROP and Recreate if it's the wrong schema
         try:
             cursor.execute("DROP TABLE repairs")
             # Recreate immediately by recursively calling the creation block above (or just copy paste)
             cursor.execute("""
                CREATE TABLE IF NOT EXISTS repairs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT UNIQUE NOT NULL,
                    client_name TEXT,
                    client_phone TEXT,
                    device_type TEXT,
                    device_model TEXT,
                    imei_serial TEXT,
                    pattern_security TEXT,
                    problem_description TEXT,
                    status TEXT DEFAULT 'Reçu',
                    technician_notes TEXT,
                    estimated_cost REAL DEFAULT 0,
                    final_price REAL DEFAULT 0,
                    deposit_amount REAL DEFAULT 0,
                    date_received TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    date_completed TIMESTAMP,
                    date_delivered TIMESTAMP,
                    created_by TEXT
                )
            """)
         except Exception as e:
             print(f"Error dropping/recreating repairs table: {e}")

    # Indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_repairs_client ON repairs(client_name)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_repairs_status ON repairs(status)")

    # Returns table to track product returns
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS returns_header (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT UNIQUE NOT NULL,
            date TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('Retour Client', 'Retour Fournisseur')),
            partner_name TEXT,
            ref_externe TEXT,
            total_ht REAL DEFAULT 0,
            total_tva REAL DEFAULT 0,
            timbre REAL DEFAULT 0,
            total_ttc REAL DEFAULT 0,
            status TEXT DEFAULT 'Brouillon', -- Brouillon, Validé
            created_by TEXT,
            notes TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS returns_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            return_id INTEGER,
            product_ref TEXT,
            designation TEXT,
            quantity REAL,
            unit TEXT,
            price_unit REAL,
            purchase_unit REAL,
            remise_percent REAL DEFAULT 0,
            tva_percent REAL DEFAULT 0,
            total_ht REAL,
            total_ttc REAL,
            FOREIGN KEY(return_id) REFERENCES returns_header(id) ON DELETE CASCADE
        )
    """)
    
    # --- MIGRATION: purchase_unit in returns_lines ---
    cursor.execute("PRAGMA table_info(returns_lines)")
    rl_cols = [c[1] for c in cursor.fetchall()]
    if rl_cols and "purchase_unit" not in rl_cols:
        try:
            cursor.execute("ALTER TABLE returns_lines ADD COLUMN purchase_unit REAL DEFAULT 0")
            print("Migration: Added purchase_unit to returns_lines")
        except Exception as e:
            print(f"Migration Error (returns_lines.purchase_unit): {e}")

    # Stock Transfers
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_transfers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT UNIQUE NOT NULL,
            transfer_date TEXT,
            warehouse_from TEXT,
            warehouse_to TEXT,
            total_ht REAL DEFAULT 0,
            total_ttc REAL DEFAULT 0,
            status TEXT DEFAULT 'Brouillon', -- Brouillon, En Transit, Validé, Annulé
            created_by TEXT,
            received_at TEXT,
            received_by TEXT,
            notes TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_transfer_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transfer_id INTEGER,
            product_ref TEXT,
            designation TEXT,
            quantity REAL,
            price_unit REAL DEFAULT 0,
            amount_ht REAL DEFAULT 0,
            amount_ttc REAL DEFAULT 0,
            FOREIGN KEY(transfer_id) REFERENCES stock_transfers(id) ON DELETE CASCADE
        )
    """)
    
    # Payment Orders
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payment_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            op_number TEXT UNIQUE NOT NULL,
            beneficiary_name TEXT,
            amount REAL DEFAULT 0,
            purpose TEXT,
            rib TEXT,
            bank_name TEXT,
            creation_date TEXT,
            execution_date TEXT,
            status TEXT DEFAULT 'Brouillon', -- Brouillon, En Attente, Validé, Payé, Annulé
            signed_by TEXT,
            signed_at TEXT,
            notes TEXT
        )
    """)

    # Loading Slips (Bon de Chargement)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS loading_slips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT UNIQUE NOT NULL,
            date TEXT NOT NULL,
            store_from TEXT, -- Dépôt Source
            store_to TEXT,   -- Dépôt Destination or Route
            driver TEXT,
            vehicle TEXT,
            total_lines INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Brouillon', -- Brouillon, Validé
            created_by TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS loading_slip_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slip_id INTEGER,
            product_ref TEXT,
            designation TEXT,
            quantity REAL,
            unit TEXT,
            pump REAL DEFAULT 0, -- Prix Achat Moyen Pondéré or Cost
            price_ht REAL DEFAULT 0, -- Selling Price
            total_ht REAL DEFAULT 0,
            FOREIGN KEY(slip_id) REFERENCES loading_slips(id) ON DELETE CASCADE
        )
    """)

    # Inventaires table (New)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventaires (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titre TEXT,
            date_creation TEXT,
            depot_source TEXT,
            base_calcul TEXT,
            observation TEXT,
            total_stock REAL DEFAULT 0,
            total_inv REAL DEFAULT 0,
            total_ecart REAL DEFAULT 0,
            status TEXT DEFAULT 'Brouillon'
        )
    """)

    # Lignes Inventaire table (New)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lignes_inventaire (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            inventaire_id INTEGER,
            code_produit TEXT,
            designation TEXT,
            qte_theorique REAL,
            qte_physique REAL DEFAULT 0,
            prix_unitaire REAL,
            FOREIGN KEY(inventaire_id) REFERENCES inventaires(id)
        )
    """)

    # Stock Logs (New - Audit Protocol)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_barcode TEXT,
            product_name TEXT,
            action_type TEXT, -- Correction, Vente, Achat, Retour, Perte
            quantity_change REAL,
            old_quantity REAL,
            new_quantity REAL,
            user TEXT,
            reason TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Stock Loss Documents (New)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_loss_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT UNIQUE,
            date_creation TEXT,
            type_perte TEXT,
            warehouse TEXT,
            user_id TEXT,
            observation TEXT,
            status TEXT DEFAULT 'Brouillon',
            total_ht REAL DEFAULT 0,
            total_tva REAL DEFAULT 0,
            total_ttc REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_loss_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loss_id INTEGER,
            product_barcode TEXT,
            product_name TEXT,
            quantity REAL,
            unit_price REAL,
            tva_rate REAL,
            total_ht REAL,
            total_ttc REAL,
            cost_center TEXT,
            FOREIGN KEY(loss_id) REFERENCES stock_loss_documents(id)
        )
    """)

    # Enhanced License table with hardware binding
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS license (
            id INTEGER PRIMARY KEY,
            hardware_id TEXT UNIQUE,
            license_key TEXT UNIQUE,
            activated BOOLEAN DEFAULT FALSE,
            activation_date TEXT,
            expiration_date TEXT,
            client_name TEXT,
            last_validation DATE DEFAULT NULL,
            original_hardware_id TEXT NOT NULL
        )
    """)

    # Create a default admin user (username: admin, password: admin, role: owner)
    try:
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                       ("admin", sha256("admin".encode()).hexdigest(), 'owner'))
    except sqlite3.IntegrityError:
        # Update existing admin to ensure they have the 'owner' role if they exist
        cursor.execute("UPDATE users SET role = 'owner' WHERE username = 'admin'")
        
    # Create a default worker user (username: worker, password: worker, role: worker)
    try:
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                       ("worker", sha256("worker".encode()).hexdigest(), 'worker'))
    except sqlite3.IntegrityError:
        pass  # User already exists

    # --- MODERN EMPLOYEES TABLE ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_code TEXT UNIQUE,
            full_name TEXT NOT NULL,
            role TEXT DEFAULT 'Cashier',
            is_active INTEGER DEFAULT 1,
            username TEXT UNIQUE,
            password TEXT,
            permissions TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Seed default admin if empty
    # seed employees
    cursor.execute("SELECT COUNT(*) FROM employees WHERE is_active = 1")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
            INSERT INTO employees 
            (employee_code, full_name, role, username, password, permissions, is_active)
            VALUES ('EMP-0001', 'Administrator', 'Admin', 'admin', 'admin123', 'ALL', 1)
        """)
        
    # --- PRODUCT ATTRIBUTES ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS brands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS families (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS shelves (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # --------------------------

    # Offres de Prix
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS offres_prix (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            libelle TEXT NOT NULL,
            date_expiration TEXT,
            observation TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Product Components (for Packs/Bundles)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS product_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pack_barcode TEXT NOT NULL,
            component_barcode TEXT NOT NULL,
            quantity REAL DEFAULT 1,
            FOREIGN KEY(pack_barcode) REFERENCES stock(barcode),
            FOREIGN KEY(component_barcode) REFERENCES stock(barcode)
        )
    """)

    # Caisse Closings (Z-Reports)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS caisse_closings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            z_number INTEGER UNIQUE,
            billet_50 INTEGER DEFAULT 0, billet_20 INTEGER DEFAULT 0, billet_10 INTEGER DEFAULT 0, billet_5 INTEGER DEFAULT 0,
            piece_2 INTEGER DEFAULT 0, piece_1 INTEGER DEFAULT 0, piece_500 INTEGER DEFAULT 0, piece_200 INTEGER DEFAULT 0,
            piece_100 INTEGER DEFAULT 0, piece_50 INTEGER DEFAULT 0, piece_20 INTEGER DEFAULT 0, piece_10 INTEGER DEFAULT 0,
            software_total REAL, physical_total REAL, difference REAL,
            closed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, closed_by TEXT
        )
    """)

    # --- MULTI-DEPOT SYSTEM ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS depots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE,
            name TEXT NOT NULL UNIQUE,
            type TEXT,
            manager TEXT,
            address TEXT,
            phone TEXT,
            capacity TEXT,
            latitude REAL,
            longitude REAL,
            status TEXT DEFAULT 'Actif',
            allow_negative_stock INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_depots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_barcode TEXT,
            depot_id INTEGER,
            quantity REAL DEFAULT 0,
            FOREIGN KEY(product_barcode) REFERENCES stock(barcode),
            FOREIGN KEY(depot_id) REFERENCES depots(id),
            UNIQUE(product_barcode, depot_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_transfers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT UNIQUE,
            transfer_date TEXT,
            warehouse_from TEXT,
            warehouse_to TEXT,
            total_ht REAL DEFAULT 0,
            total_ttc REAL DEFAULT 0,
            status TEXT DEFAULT 'Brouillon',
            created_by TEXT,
            received_at TEXT,
            received_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_transfer_lines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transfer_id INTEGER,
            product_ref TEXT,
            designation TEXT,
            quantity REAL,
            amount_ttc REAL,
            FOREIGN KEY(transfer_id) REFERENCES stock_transfers(id)
        )
    """)
    # --------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            event_type TEXT NOT NULL,
            table_name TEXT,
            record_id INTEGER,
            user TEXT,
            details TEXT
        )
    """)

    # Expense Categories
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expense_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            color TEXT,
            budget_monthly REAL DEFAULT 0,
            is_tax_deductible INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Recurring Expenses
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recurring_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            category TEXT,
            amount REAL NOT NULL,
            frequency TEXT NOT NULL, -- daily, weekly, monthly, quarterly, yearly
            day_of_month INTEGER,
            payment_method TEXT,
            next_execution TEXT,
            last_generated TEXT,
            is_active INTEGER DEFAULT 1,
            start_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Expense Documents
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expense_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id INTEGER,
            filename TEXT,
            file_path TEXT,
            uploaded_at TEXT,
            FOREIGN KEY(expense_id) REFERENCES caisse(id)
        )
    """)

    conn.commit()
    conn.close()

def create_offer(libelle, date_exp, obs):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO offres_prix (libelle, date_expiration, observation) VALUES (?, ?, ?)",
                       (libelle, date_exp, obs))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_offers():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, libelle, date_expiration, observation FROM offres_prix ORDER BY id DESC")
        return cursor.fetchall()
    finally:
        conn.close()

def delete_offer(offer_id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM offres_prix WHERE id = ?", (offer_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def log_audit(event_type, table_name, record_id, user, details):
    """Log a financial or critical event to the formal audit_logs table"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO audit_logs (event_type, table_name, record_id, user, details)
            VALUES (?, ?, ?, ?, ?)
        """, (event_type, table_name, record_id, user, details))
        conn.commit()
        return True
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Error logging audit: {e}")
        return False
    finally:
        if conn:
            conn.close()
def migrate_database():
    """Migrate the database to add new columns and tables if they don't exist."""
    # Migration log removed for silent launch
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        # Check if original_hardware_id column exists in license table
        cursor.execute("PRAGMA table_info(license)")
        license_columns = [column[1] for column in cursor.fetchall()]
        
        if 'original_hardware_id' not in license_columns and 'id' in license_columns: # simple check if table exists
            cursor.execute("ALTER TABLE license ADD COLUMN original_hardware_id TEXT NOT NULL DEFAULT 'unknown'")
            
            # Migrate existing licenses
        # Check if role column exists in users table
        cursor.execute("PRAGMA table_info(users)")
        user_columns = [column[1] for column in cursor.fetchall()]

        if user_columns and 'role' not in user_columns:
            cursor.execute("UPDATE users SET role = 'owner' WHERE username = 'admin'")

        # Check for employees schema update (Phase 6)
        cursor.execute("PRAGMA table_info(employees)")
        emp_cols = [c[1] for c in cursor.fetchall()]
        if emp_cols:
             if 'depot_id' not in emp_cols:
                 try:
                     cursor.execute("ALTER TABLE employees ADD COLUMN depot_id INTEGER")
                 except Exception: pass
             if 'salary' not in emp_cols:
                 try:
                     cursor.execute("ALTER TABLE employees ADD COLUMN salary REAL DEFAULT 0.0")
                     cursor.execute("ALTER TABLE employees ADD COLUMN phone TEXT")
                     cursor.execute("ALTER TABLE employees ADD COLUMN address TEXT")
                     cursor.execute("ALTER TABLE employees ADD COLUMN cin TEXT")
                     cursor.execute("ALTER TABLE employees ADD COLUMN hire_date TEXT")
                 except Exception: pass

        # --- MULTI-POS TERMINAL TRACKING ---
        cursor.execute("PRAGMA table_info(caisse)")
        caisse_cols = [c[1] for c in cursor.fetchall()]

        cursor.execute("PRAGMA table_info(sales)")
        sales_cols = [c[1] for c in cursor.fetchall()]
        if sales_cols and 'terminal_id' not in sales_cols:
            try:
                cursor.execute("ALTER TABLE sales ADD COLUMN terminal_id TEXT")
            except Exception: pass

        # Check for fournisseurs schema update
        cursor.execute("PRAGMA table_info(fournisseurs)")
        f_columns = [column[1] for column in cursor.fetchall()]
        
        # If table doesn't exist (f_columns empty), just create it.
        # If table exists but lacks matricule_fiscal, recreate it.
        if not f_columns or 'matricule_fiscal' not in f_columns:
            # Drop old table if it exists (to handle the schema mismatch)
            cursor.execute("DROP TABLE IF EXISTS fournisseurs")
            
            # Create new table
            cursor.execute("""
                CREATE TABLE fournisseurs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    matricule_fiscal TEXT UNIQUE NOT NULL,
                    identifiant_unique TEXT,
                    etat_registre TEXT,
                    raison_sociale TEXT NOT NULL,
                    nom_commerciale TEXT,
                    forme_juridique TEXT,
                    activite_principal TEXT,
                    tej TEXT,
                    categorie TEXT,
                    code_tva TEXT,
                    adresse TEXT,
                    ville TEXT,
                    code_postal TEXT,
                    contact TEXT,
                    mobile TEXT,
                    tel TEXT,
                    fax TEXT,
                    email TEXT,
                    rib TEXT,
                    bank_name TEXT,
                    registre_commerce TEXT,
                    code_douane TEXT,
                    tax_retenue_enabled BOOLEAN DEFAULT 0,
                    tax_retenue_rate REAL DEFAULT 0.0,
                    is_societe BOOLEAN DEFAULT 0,
                    mode_reglement TEXT,
                    echeance_jours INTEGER DEFAULT 0,
                    solde REAL DEFAULT 0.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            try:
                cursor.execute("ALTER TABLE fournisseurs ADD COLUMN last_purchase_date TEXT")
            except Exception: pass
            
        # Schema Maintenance for existing databases
        for col, col_type in [
            ("registre_commerce", "TEXT"), ("code_douane", "TEXT"),
            ("tax_retenue_enabled", "BOOLEAN DEFAULT 0"), ("tax_retenue_rate", "REAL DEFAULT 0.0"),
            ("is_societe", "BOOLEAN DEFAULT 0"), ("mode_reglement", "TEXT"),
            ("echeance_jours", "INTEGER DEFAULT 0"), ("rib", "TEXT"), ("bank_name", "TEXT")
        ]:
            if col not in f_columns:
                try: cursor.execute(f"ALTER TABLE fournisseurs ADD COLUMN {col} {col_type}")
                except Exception: pass
        
        # Check for caisse schema update (add category if missing)
        cursor.execute("PRAGMA table_info(caisse)")
        c_columns = [column[1] for column in cursor.fetchall()]
        
        if 'category' not in c_columns:
            print(">> Updating caisse table schema...")
            try:
                cursor.execute("ALTER TABLE caisse ADD COLUMN category TEXT")
                cursor.execute("ALTER TABLE caisse ADD COLUMN payment_method TEXT DEFAULT 'Espèce'")
            except Exception:
                pass # Columns might exist
                print("[OK] Caisse table updated!")

        # === MASTER LEDGER ENHANCEMENTS ===
        # Add partner, reference, author to caisse if missing
        if 'partner' not in c_columns:
            print(">> Enhancing caisse table for Master Ledger...")
            try:
                cursor.execute("ALTER TABLE caisse ADD COLUMN partner TEXT")
                cursor.execute("ALTER TABLE caisse ADD COLUMN reference TEXT")
                cursor.execute("ALTER TABLE caisse ADD COLUMN author TEXT")
                cursor.execute("ALTER TABLE caisse ADD COLUMN status TEXT DEFAULT 'Validé'")
                print("[OK] Caisse table enhanced with Master Ledger columns!")
            except sqlite3.Error as e:
                print(f"[WARN] Caisse columns may already exist: {e}")
        
        if 'client_id' not in c_columns:
            try:
                cursor.execute("ALTER TABLE caisse ADD COLUMN client_id INTEGER")
                print("[OK] client_id added to caisse!")
            except Exception: pass
            
        if 'total_ht' not in c_columns:
            try:
                cursor.execute("ALTER TABLE caisse ADD COLUMN total_ht REAL DEFAULT 0")
                cursor.execute("ALTER TABLE caisse ADD COLUMN total_tva REAL DEFAULT 0")
                cursor.execute("ALTER TABLE caisse ADD COLUMN total_fodec REAL DEFAULT 0")
            except Exception: pass
        
        # --- CLIENTS SOCIAL MEDIA SUPPORT ---
        cursor.execute("PRAGMA table_info(clients)")
        client_cols = [c[1] for c in cursor.fetchall()]
        if 'social_type' not in client_cols:
            try:
                cursor.execute("ALTER TABLE clients ADD COLUMN social_type TEXT")
                cursor.execute("ALTER TABLE clients ADD COLUMN social_handle TEXT")
                print("[OK] Social Media columns added to clients")
            except Exception: pass

        # Ensure expense_documents table exists for Disbursement View
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expense_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expense_id INTEGER,
                filename TEXT,
                file_path TEXT,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (expense_id) REFERENCES caisse(id) ON DELETE CASCADE
            )
        """)
        
        # Ensure caisse_closings has z_number
        cursor.execute("PRAGMA table_info(caisse_closings)")
        cc_cols = [column[1] for column in cursor.fetchall()]
        if cc_cols and 'z_number' not in cc_cols:
            print(">> Adding z_number to caisse_closings...")
            cursor.execute("ALTER TABLE caisse_closings ADD COLUMN z_number INTEGER")
            print("[OK] z_number added!")

        # Check for purchase_documents schema
        cursor.execute("PRAGMA table_info(purchase_documents)")
        pd_columns = [column[1] for column in cursor.fetchall()]
        
        if not pd_columns:
            print(">> Creating purchase_documents tables...")
            cursor.execute("""
                CREATE TABLE purchase_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_type TEXT NOT NULL, -- facture, commande, avoir, reception
                    reference TEXT,
                    date TEXT,
                    doc_date DATE,
                    supplier_name TEXT,
                    status TEXT DEFAULT 'Brouillon', -- Validé, Brouillon, Annulé
                    total_ht REAL DEFAULT 0,
                    total_tva REAL DEFAULT 0,
                    total_ttc REAL DEFAULT 0,
                    amount_paid REAL DEFAULT 0,
                    amount_remaining REAL DEFAULT 0,
                    notes TEXT,
                    timbre_fiscal REAL DEFAULT 0,
                    mode_reglement TEXT,
                    created_by TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

        # Check for expense_categories schema update
        cursor.execute("PRAGMA table_info(expense_categories)")
        ec_cols = [c[1] for c in cursor.fetchall()]
        if not ec_cols:
            print(">> Creating expense_categories table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS expense_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT,
                    color TEXT,
                    budget_monthly REAL DEFAULT 0,
                    is_tax_deductible INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # Promptly insert some defaults if new
            cursor.execute("INSERT OR IGNORE INTO expense_categories (name, color) VALUES (?, ?)", ("Loyer", "#e74c3c"))
            cursor.execute("INSERT OR IGNORE INTO expense_categories (name, color) VALUES (?, ?)", ("Electricité", "#f39c12"))
            cursor.execute("INSERT OR IGNORE INTO expense_categories (name, color) VALUES (?, ?)", ("Salaire", "#27ae60"))
            cursor.execute("INSERT OR IGNORE INTO expense_categories (name, color) VALUES (?, ?)", ("Transport", "#3498db"))
            cursor.execute("INSERT OR IGNORE INTO expense_categories (name, color) VALUES (?, ?)", ("Maintenance", "#9b59b6"))
            cursor.execute("INSERT OR IGNORE INTO expense_categories (name, color) VALUES (?, ?)", ("Autre", "#95a5a6"))

        # Check for recurring_expenses schema update
        cursor.execute("PRAGMA table_info(recurring_expenses)")
        re_cols = [c[1] for c in cursor.fetchall()]
        if not re_cols:
            print(">> Creating recurring_expenses table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS recurring_expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL,
                    category TEXT,
                    amount REAL NOT NULL,
                    frequency TEXT NOT NULL,
                    day_of_month INTEGER,
                    payment_method TEXT,
                    next_execution TEXT,
                    last_generated TEXT,
                    is_active INTEGER DEFAULT 1,
                    start_date TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

        # Check for expense_documents schema update
        cursor.execute("PRAGMA table_info(expense_documents)")
        ed_cols = [c[1] for c in cursor.fetchall()]
        if not ed_cols:
            print(">> Creating expense_documents table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS expense_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    expense_id INTEGER,
                    filename TEXT,
                    file_path TEXT,
                    uploaded_at TEXT,
                    FOREIGN KEY(expense_id) REFERENCES caisse(id)
                )
            """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS purchase_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id INTEGER,
                product_ref TEXT,
                designation TEXT,
                quantity REAL,
                price_unit REAL,
                tva_rate REAL,
                total_line REAL,
                FOREIGN KEY(doc_id) REFERENCES purchase_documents(id)
            )
        """)
            
        # Purchase Document Lines (Variant used by Stock by Invoice)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS purchase_document_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id INTEGER,
                product_ref TEXT,
                designation TEXT,
                quantity REAL,
                price_ht REAL,
                tva_rate REAL,
                amount_ht REAL,
                amount_ttc REAL,
                FOREIGN KEY(doc_id) REFERENCES purchase_documents(id)
            )
        """)
        # Check for payment_allocations table (New for Master Payment Linker)
        cursor.execute("PRAGMA table_info(payment_allocations)")
        pa_columns = [column[1] for column in cursor.fetchall()]
        
        if not pa_columns:
            print(">> Creating payment_allocations table...")
            cursor.execute("""
                CREATE TABLE payment_allocations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    payment_id INTEGER, -- Link to caisse
                    document_id INTEGER, -- Link to purchase_documents
                    amount REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(payment_id) REFERENCES caisse(id),
                    FOREIGN KEY(document_id) REFERENCES purchase_documents(id)
                )
            """)
            print("[OK] Payment allocations table created!")

        # === PURCHASE DOCUMENTS SCHEMA SYNC ===
        cursor.execute("PRAGMA table_info(purchase_documents)")
        pd_cols_existing = [info[1] for info in cursor.fetchall()]
        if pd_cols_existing:
            needed_pd = [
                ('doc_date', 'DATE'),
                ('supplier_name', 'TEXT'),
                ('amount_paid', 'REAL DEFAULT 0'),
                ('amount_remaining', 'REAL DEFAULT 0'),
                ('notes', 'TEXT'),
                ('total_ttc', 'REAL DEFAULT 0')
            ]
            for col, col_type in needed_pd:
                if col not in pd_cols_existing:
                    try:
                        cursor.execute(f"ALTER TABLE purchase_documents ADD COLUMN {col} {col_type}")
                        print(f"Migration: Added {col} to purchase_documents.")
                    except Exception: pass
        
        # Ensure purchase_document_lines exists (used by StockByInvoice)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS purchase_document_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id INTEGER,
                product_ref TEXT,
                designation TEXT,
                quantity REAL,
                price_ht REAL,
                tva_rate REAL,
                amount_ht REAL,
                amount_ttc REAL,
                FOREIGN KEY(doc_id) REFERENCES purchase_documents(id)
            )
        """)

        # Check for sales_lines / purchase_lines extra tax columns
        cursor.execute("PRAGMA table_info(sales_lines)")
        sl_cols = [column[1] for column in cursor.fetchall()]
        if sl_cols and 'fodec_rate' not in sl_cols:
            try:
                cursor.execute("ALTER TABLE sales_lines ADD COLUMN fodec_rate REAL DEFAULT 0.0")
            except Exception: pass
            
        cursor.execute("PRAGMA table_info(purchase_lines)")
        pl_cols = [column[1] for column in cursor.fetchall()]
        if pl_cols and 'fodec_rate' not in pl_cols:
            try:
                cursor.execute("ALTER TABLE purchase_lines ADD COLUMN fodec_rate REAL DEFAULT 0.0")
            except Exception: pass

        # Check for payment_orders table
        cursor.execute("PRAGMA table_info(payment_orders)")
        po_columns = [column[1] for column in cursor.fetchall()]
        
        if not po_columns:
            print(">> Creating payment_orders table...")
            cursor.execute("""
                CREATE TABLE payment_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    op_number TEXT UNIQUE,
                    beneficiary_type TEXT, -- Fournisseur or Employe
                    beneficiary_id INTEGER,
                    beneficiary_name TEXT,
                    creation_date TEXT,
                    target_date TEXT,
                    purpose TEXT,
                    amount REAL DEFAULT 0,
                    amount_text TEXT,
                    rib TEXT,
                    bank_name TEXT,
                    status TEXT DEFAULT 'En Attente',
                    requires_double_sig INTEGER DEFAULT 0,
                    signature_1 TEXT, -- User who signed
                    signature_2 TEXT, 
                    created_by TEXT,
                    attachment_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_locked INTEGER DEFAULT 0
                )
            """)
            print("[OK] Payment orders table created!")
        else:
            if 'requires_double_sig' not in po_columns:
                 try: cursor.execute("ALTER TABLE payment_orders ADD COLUMN requires_double_sig INTEGER DEFAULT 0")
                 except Exception: pass
            if 'is_locked' not in po_columns:
                 try: cursor.execute("ALTER TABLE payment_orders ADD COLUMN is_locked INTEGER DEFAULT 0")
                 except Exception: pass

        # Update purchase_documents to support disputes and delays
        if 'is_disputed' not in pd_columns:
            try:
                cursor.execute("ALTER TABLE purchase_documents ADD COLUMN is_disputed INTEGER DEFAULT 0")
                cursor.execute("ALTER TABLE purchase_documents ADD COLUMN revised_deadline DATE")
            except Exception: pass
        if 'nature' not in pd_columns:
            try:
                cursor.execute("ALTER TABLE purchase_documents ADD COLUMN nature TEXT")
            except Exception: pass

        # --- DEPOT SCHEMA ENHANCEMENT ---
        cursor.execute("PRAGMA table_info(depots)")
        depot_cols = [c[1] for c in cursor.fetchall()]
        if depot_cols and 'code' not in depot_cols:
            print(">> Expanding depots table schema...")
            try:
                cursor.execute("ALTER TABLE depots ADD COLUMN code TEXT")
                cursor.execute("ALTER TABLE depots ADD COLUMN type TEXT")
                cursor.execute("ALTER TABLE depots ADD COLUMN manager TEXT")
                cursor.execute("ALTER TABLE depots ADD COLUMN address TEXT")
                cursor.execute("ALTER TABLE depots ADD COLUMN phone TEXT")
                cursor.execute("ALTER TABLE depots ADD COLUMN capacity TEXT")
                cursor.execute("ALTER TABLE depots ADD COLUMN latitude REAL")
                cursor.execute("ALTER TABLE depots ADD COLUMN longitude REAL")
                cursor.execute("ALTER TABLE depots ADD COLUMN allow_negative_stock INTEGER DEFAULT 0")
                print("[OK] Depots table expanded successfully!")
            except sqlite3.Error as e:
                print(f"[ERROR] Expanding depots table: {e}")

        # Ensure default depot exists if table is new or just expanded
        cursor.execute("SELECT COUNT(*) FROM depots")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO depots (name, code, type, status) VALUES ('Dépôt Principal', 'DP01', 'Magasin Stock', 'Actif')")
            print("[OK] Default depot created!")

        # --- STOCK_MOVEMENTS SYNC ---
        cursor.execute("PRAGMA table_info(stock_movements)")
        sm_cols = [c[1] for c in cursor.fetchall()]
        if sm_cols:
            needed_sm_cols = [('to_location', 'TEXT'), ('reference_doc', 'TEXT'), ('notes', 'TEXT')]
            for col_name, col_type in needed_sm_cols:
                if col_name not in sm_cols:
                    try:
                        cursor.execute(f"ALTER TABLE stock_movements ADD COLUMN {col_name} {col_type}")
                        print(f"[OK] Added {col_name} to stock_movements")
                    except Exception: pass
        if 'created_by' not in pd_columns:
            try:
                cursor.execute("ALTER TABLE purchase_documents ADD COLUMN created_by TEXT")
            except Exception: pass
            
        if 'tiers_name' not in pd_columns:
            try:
                cursor.execute("ALTER TABLE purchase_documents ADD COLUMN tiers_name TEXT")
                print("[OK] tiers_name added to purchase_documents")
            except Exception: pass

        # Check for factures_a_recevoir (Pending Invoices from BR)
        cursor.execute("PRAGMA table_info(factures_a_recevoir)")
        far_columns = [column[1] for column in cursor.fetchall()]
        
        if not far_columns:
            print(">> Creating factures_a_recevoir table...")
            cursor.execute("""
                CREATE TABLE factures_a_recevoir (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reception_id INTEGER,
                    supplier_id INTEGER,
                    amount_ht REAL,
                    amount_ttc REAL,
                    status TEXT DEFAULT 'PENDING', -- PENDING, INVOICED
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(reception_id) REFERENCES purchase_receptions(id)
                )
            """)

        # Check for op_history table
        cursor.execute("PRAGMA table_info(op_history)")
        oph_columns = [column[1] for column in cursor.fetchall()]
        if not oph_columns:
            cursor.execute("""
                CREATE TABLE op_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    op_id INTEGER,
                    action TEXT, -- CREATED, SIGNED, PRINTED
                    user TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
        
        # Check for products/stock PUMP columns if missing
        cursor.execute("PRAGMA table_info(stock)")
        s_cols = [column[1] for column in cursor.fetchall()]
        if 'last_pump' not in s_cols:
             try:
                 cursor.execute("ALTER TABLE stock ADD COLUMN last_pump REAL DEFAULT 0")
                 print("[OK] last_pump added to stock")
             except Exception: pass
             
        if 'tva_rate' not in s_cols:
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN tva_rate REAL DEFAULT 0.0")
                print("[OK] tva_rate added to stock")
            except Exception: pass
        if 'fodec' not in s_cols:
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN fodec REAL DEFAULT 0.0")
                print("[OK] fodec added to stock")
            except Exception: pass
        if 'is_price_ht' not in s_cols:
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN is_price_ht INTEGER DEFAULT 1")
                print("[OK] is_price_ht added to stock")
            except Exception: pass
        # Check for sales_documents table
        cursor.execute("PRAGMA table_info(sales_documents)")
        sd_columns = [column[1] for column in cursor.fetchall()]
        
        if not sd_columns:
            print(">> Creating sales_documents tables...")
            cursor.execute("""
                CREATE TABLE sales_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_type TEXT NOT NULL, -- facture, devis, bl, avoir, ticket, proforma
                    reference TEXT,
                    date TEXT,
                    client_name TEXT,
                    status TEXT DEFAULT 'Brouillon',
                    total_ht REAL DEFAULT 0,
                    total_fodec REAL DEFAULT 0,
                    total_tva REAL DEFAULT 0,
                    timbre_fiscal REAL DEFAULT 0,
                    total_ttc REAL DEFAULT 0,
                    mode_reglement TEXT,
                    created_by TEXT DEFAULT 'ADMIN',
                    terminal_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE sales_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id INTEGER,
                    product_ref TEXT,
                    designation TEXT,
                    quantity REAL,
                    price_unit REAL,
                    purchase_unit REAL,
                    tva_rate REAL, 
                    remise_percent REAL DEFAULT 0,
                    total_line REAL,
                    FOREIGN KEY(doc_id) REFERENCES sales_documents(id)
                )
            """)
            print("[OK] Sales tables ready!")

        # --- MIGRATION: purchase_unit in sales_lines ---
        cursor.execute("PRAGMA table_info(sales_lines)")
        sl_columns = [column[1] for column in cursor.fetchall()]
        if sl_columns and "purchase_unit" not in sl_columns:
            try:
                cursor.execute("ALTER TABLE sales_lines ADD COLUMN purchase_unit REAL DEFAULT 0")
                print("Migration: Added purchase_unit to sales_lines")
            except Exception as e:
                print(f"Migration Error (sales_lines.purchase_unit): {e}")

        # --- MIGRATION: terminal_id in sales_documents ---
        cursor.execute("PRAGMA table_info(sales_documents)")
        sd_columns_mig = [column[1] for column in cursor.fetchall()]
        if sd_columns_mig and "terminal_id" not in sd_columns_mig:
            try:
                cursor.execute("ALTER TABLE sales_documents ADD COLUMN terminal_id TEXT")
                print("Migration: Added terminal_id to sales_documents")
            except Exception as e:
                print(f"Migration Error (sales_documents.terminal_id): {e}")

        # --- MIGRATION: client_id in sales_documents (for encours client) ---
        if sd_columns_mig and "client_id" not in sd_columns_mig:
            try:
                cursor.execute("ALTER TABLE sales_documents ADD COLUMN client_id INTEGER DEFAULT NULL")
                print("Migration: Added client_id to sales_documents")
            except Exception as e:
                print(f"Migration Error (sales_documents.client_id): {e}")

        # --- MIGRATION: amount_paid in sales_documents (for partial payments) ---
        if sd_columns_mig and "amount_paid" not in sd_columns_mig:
            try:
                cursor.execute("ALTER TABLE sales_documents ADD COLUMN amount_paid REAL DEFAULT 0")
                print("Migration: Added amount_paid to sales_documents")
            except Exception as e:
                print(f"Migration Error (sales_documents.amount_paid): {e}")

        # --- MIGRATION: total_remise in sales_documents ---
        if sd_columns_mig and "total_remise" not in sd_columns_mig:
            try:
                cursor.execute("ALTER TABLE sales_documents ADD COLUMN total_remise REAL DEFAULT 0")
                print("Migration: Added total_remise to sales_documents")
            except Exception as e:
                print(f"Migration Error (sales_documents.total_remise): {e}")

        # === TREASURY ENHANCEMENTS ===
        cursor.execute("PRAGMA table_info(cheques)")
        ch_cols = [column[1] for column in cursor.fetchall()]
        if not ch_cols:
            print(">> Creating cheques table...")
            cursor.execute("""
                CREATE TABLE cheques (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT, -- client, fournisseur
                    numero TEXT UNIQUE,
                    banque TEXT,
                    client_name TEXT,
                    montant REAL,
                    date_cheque TEXT,
                    etat TEXT DEFAULT 'En attente', -- En attente, Versé, Payé, Impayé, Retourné
                    detail_etat TEXT,
                    nature TEXT DEFAULT 'Chèque', -- Chèque, Traite
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("[OK] Cheques table ready!")
        else:
            if 'nature' not in ch_cols:
                try:
                    cursor.execute("ALTER TABLE cheques ADD COLUMN nature TEXT DEFAULT 'Chèque'")
                    print("[OK] nature column added to cheques")
                except Exception: pass

        # Check for payments table (Critical for Encours & Credit Management)
        cursor.execute("PRAGMA table_info(payments)")
        pay_cols = [column[1] for column in cursor.fetchall()]
        if not pay_cols:
            print(">> Creating payments table...")
            cursor.execute("""
                CREATE TABLE payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    payment_type TEXT, -- 'client' or 'supplier'
                    entity_id INTEGER, -- client_id or supplier_id
                    amount REAL DEFAULT 0,
                    payment_mode TEXT, -- Espèce, Chèque, Virement, Traite
                    payment_date TEXT,
                    reference TEXT, -- Cheque number or transfer ref
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("[OK] Payments table created!")

        # Settings
        cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        
        # Ensure fiscal triggers and tables exist for existing DBs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS caisse_closings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                z_number INTEGER UNIQUE,
                billet_50 INTEGER DEFAULT 0, billet_20 INTEGER DEFAULT 0, billet_10 INTEGER DEFAULT 0, billet_5 INTEGER DEFAULT 0,
                piece_2 INTEGER DEFAULT 0, piece_1 INTEGER DEFAULT 0, piece_500 INTEGER DEFAULT 0, piece_200 INTEGER DEFAULT 0,
                piece_100 INTEGER DEFAULT 0, piece_50 INTEGER DEFAULT 0, piece_20 INTEGER DEFAULT 0, piece_10 INTEGER DEFAULT 0,
                software_total REAL, physical_total REAL, difference REAL,
                closed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, closed_by TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT, table_name TEXT, record_id INTEGER, user TEXT, details TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Add Z-Numbering column if missing
        try:
            cursor.execute("ALTER TABLE caisse_closings ADD COLUMN z_number INTEGER")
        except Exception: pass

        # Re-apply triggers to ensure they are active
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
            FOR EACH ROW WHEN OLD.status = 'Closed'
            BEGIN SELECT RAISE(ABORT, 'FISCAL_LOCK'); END;
        """)

        # === DEPOT & MOVEMENT ENHANCEMENTS ===
        cursor.execute("PRAGMA table_info(depots)")
        has_depots = cursor.fetchall()
        if not has_depots:
            print(">> Creating depot management tables...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS depots (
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
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT UNIQUE, -- TR-2023-001 or BS-2023-001
                    type TEXT, -- 'SORTIE' or 'TRANSFERT'
                    source_depot_id INTEGER,
                    dest_depot_id INTEGER, -- Null for Sortie
                    date_created TIMESTAMP,
                    created_by TEXT,
                    status TEXT, -- 'En transit', 'Validé', 'Annulé'
                    motif TEXT, -- Reason for sortie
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
            
            # Migration: If stock_depots is empty, seed from 'stock' table assuming Depot 1 (Principal)
            cursor.execute("SELECT count(*) FROM stock_depots")
            if cursor.fetchone()[0] == 0:
                print(">> Seeding stock_depots from global stock...")
                cursor.execute("""
                    INSERT OR IGNORE INTO stock_depots (product_barcode, depot_id, quantity)
                    SELECT barcode, 1, quantity FROM stock
                    WHERE barcode IS NOT NULL AND barcode != ''
                """)
            
            # === CHECK FOR STOCK LEDGER ===
            cursor.execute("PRAGMA table_info(stock_ledger)")
            if not cursor.fetchall():
                print(">> Creating stock ledger...")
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
                # Note: Triggers are complex to manage purely via migration if they depend on application logic 
                # (e.g. Sales lines don't have Date or Ref directly, they link to Header).
                # For robustness, we will insert into ledger from the Python application logic instead of triggers for complex joins.
                # However, for simple direct updates, triggers are fine.
                # Let's rely on Python App Logic for this to ensure we capture the correct Depot and References easily.
                print("[OK] Depot tables ready!")
        
        # Re-initialize basic fiscal tables in migration to be safe
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS caisse_closings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                z_number INTEGER UNIQUE,
                billet_50 INTEGER DEFAULT 0, billet_20 INTEGER DEFAULT 0, billet_10 INTEGER DEFAULT 0, billet_5 INTEGER DEFAULT 0,
                piece_2 INTEGER DEFAULT 0, piece_1 INTEGER DEFAULT 0, piece_500 INTEGER DEFAULT 0, piece_200 INTEGER DEFAULT 0,
                piece_100 INTEGER DEFAULT 0, piece_50 INTEGER DEFAULT 0, piece_20 INTEGER DEFAULT 0, piece_10 INTEGER DEFAULT 0,
                software_total REAL, physical_total REAL, difference REAL,
                closed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, closed_by TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT, table_name TEXT, record_id INTEGER, user TEXT, details TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # === PHONE BUSINESS ENHANCEMENTS ===
        
        # Check for stock table phone-specific columns
        cursor.execute("PRAGMA table_info(stock)")
        stock_columns = [column[1] for column in cursor.fetchall()]
        
        # Add each column individually if missing
        if 'numero_serie' not in stock_columns:
            print(">> Adding numero_serie column to stock table...")
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN numero_serie TEXT")
                # print("[OK] numero_serie column added!")
            except sqlite3.Error as e:
                # print(f"[WARN] numero_serie column may already exist: {e}")
                pass
        
        if 'prix_gros' not in stock_columns:
            # print(">> Adding prix_gros column to stock table...")
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN prix_gros REAL")
                # print("[OK] prix_gros column added!")
            except sqlite3.Error as e:
                # print(f"[WARN] prix_gros column may already exist: {e}")
                pass
        
        if 'warranty_months' not in stock_columns:
            # print(">> Adding warranty_months column to stock table...")
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN warranty_months INTEGER DEFAULT 12")
                print("[OK] warranty_months column added!")
            except sqlite3.Error as e:
                print(f"[WARN] warranty_months column may already exist: {e}")
        
        if 'warranty_start_date' not in stock_columns:
            print(">> Adding warranty_start_date column to stock table...")
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN warranty_start_date TEXT")
                print("[OK] warranty_start_date column added!")
            except sqlite3.Error as e:
                print(f"[WARN] warranty_start_date column may already exist: {e}")
        
        if 'sold_to_customer_id' not in stock_columns:
            print(">> Adding sold_to_customer_id column to stock table...")
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN sold_to_customer_id INTEGER")
            except Exception: pass
        if 'seuil_max' not in stock_columns:
            print(">> Adding seuil_max column to stock table...")
            try:
                cursor.execute("ALTER TABLE stock ADD COLUMN seuil_max INTEGER DEFAULT 50")
                print("[OK] seuil_max added to stock!")
            except Exception: pass
        
        # Check for installments table
        cursor.execute("PRAGMA table_info(installments)")
        inst_columns = [column[1] for column in cursor.fetchall()]
        
        if not inst_columns:
            print(">> Creating installments table...")
            cursor.execute("""
                CREATE TABLE installments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sale_id INTEGER,
                    customer_id INTEGER,
                    customer_name TEXT,
                    total_amount REAL,
                    paid_amount REAL DEFAULT 0,
                    monthly_payment REAL,
                    num_months INTEGER,
                    start_date TEXT,
                    next_payment_date TEXT,
                    status TEXT DEFAULT 'Active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(customer_id) REFERENCES clients(id)
                )
            """)
            print("[OK] Installments table created!")
        
        # Check for repairs table
        cursor.execute("PRAGMA table_info(repairs)")
        repair_columns = [column[1] for column in cursor.fetchall()]
        
        if not repair_columns:
            print(">> Creating repairs table...")
            cursor.execute("""
                CREATE TABLE repairs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_serial TEXT,
                    product_name TEXT,
                    customer_id INTEGER,
                    customer_name TEXT,
                    issue_description TEXT,
                    repair_date TEXT,
                    return_date TEXT,
                    cost REAL DEFAULT 0,
                    status TEXT DEFAULT 'En cours',
                    technician TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(customer_id) REFERENCES clients(id)
                )
            """)
            print("[OK] Repairs table created!")
        
        # Check for IMEI blacklist table
        cursor.execute("PRAGMA table_info(imei_blacklist)")
        blacklist_columns = [column[1] for column in cursor.fetchall()]
        
        if not blacklist_columns:
            print(">> Creating IMEI blacklist table...")
            cursor.execute("""
                CREATE TABLE imei_blacklist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    imei TEXT UNIQUE NOT NULL,
                    reason TEXT,
                    date_added TEXT,
                    source TEXT,
                    added_by TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
            """)
            print("[OK] IMEI blacklist table created!")
        
        # Check for stock_movements table
        cursor.execute("PRAGMA table_info(stock_movements)")
        movements_columns = [column[1] for column in cursor.fetchall()]
        
        if not movements_columns:
            print(">> Creating stock_movements table...")
            cursor.execute("""
                CREATE TABLE stock_movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    movement_type TEXT NOT NULL, -- ENTRY, EXIT, TRANSFER, ADJUSTMENT, RETURN
                    product_id INTEGER,
                    product_name TEXT,
                    imei TEXT,
                    quantity INTEGER,
                    from_location TEXT,
                    to_location TEXT,
                    reference_doc TEXT, -- Invoice/Reception number
                    unit_price REAL,
                    total_value REAL,
                    date TEXT,
                    user TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(product_id) REFERENCES stock(id)
                )
            """)
            print("[OK] Stock movements table created!")
        
        # Check for warranties table
        cursor.execute("PRAGMA table_info(warranties)")
        warranty_columns = [column[1] for column in cursor.fetchall()]
        
        if not warranty_columns:
            print(">> Creating warranties table...")
            cursor.execute("""
                CREATE TABLE warranties (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    imei TEXT UNIQUE NOT NULL,
                    product_id INTEGER,
                    product_name TEXT,
                    customer_id INTEGER,
                    customer_name TEXT,
                    sale_invoice TEXT,
                    sale_date TEXT,
                    warranty_months INTEGER DEFAULT 12,
                    warranty_end_date TEXT,
                    status TEXT DEFAULT 'ACTIVE', -- ACTIVE, EXPIRED, CLAIMED, VOID
                    claim_date TEXT,
                    claim_description TEXT,
                    claim_resolution TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(product_id) REFERENCES stock(id),
                    FOREIGN KEY(customer_id) REFERENCES clients(id)
                )
            """)
            print("[OK] Warranties table created!")
        
        # === PURCHASE WORKFLOW TABLES ===
        
        # Check for purchase_orders table
        cursor.execute("PRAGMA table_info(purchase_orders)")
        po_columns = [column[1] for column in cursor.fetchall()]
        
        if not po_columns:
            print(">> Creating purchase_orders table...")
            cursor.execute("""
                CREATE TABLE purchase_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_number TEXT UNIQUE NOT NULL,
                    supplier_id INTEGER,
                    supplier_name TEXT,
                    order_date TEXT,
                    expected_delivery_date TEXT,
                    status TEXT DEFAULT 'DRAFT',
                    total_ht REAL DEFAULT 0,
                    total_tva REAL DEFAULT 0,
                    total_ttc REAL DEFAULT 0,
                    notes TEXT,
                    created_by TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(supplier_id) REFERENCES fournisseurs(id)
                )
            """)
            print("[OK] Purchase orders table created!")
        
        # Check for purchase_order_lines table
        cursor.execute("PRAGMA table_info(purchase_order_lines)")
        pol_columns = [column[1] for column in cursor.fetchall()]
        
        if not pol_columns:
            print(">> Creating purchase_order_lines table...")
            cursor.execute("""
                CREATE TABLE purchase_order_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    product_id INTEGER,
                    product_name TEXT,
                    quantity_ordered INTEGER,
                    quantity_received INTEGER DEFAULT 0,
                    unit_price REAL,
                    total_line REAL,
                    FOREIGN KEY(order_id) REFERENCES purchase_orders(id),
                    FOREIGN KEY(product_id) REFERENCES stock(id)
                )
            """)
            print("[OK] Purchase order lines table created!")
        
        # Check for purchase_receptions table
        cursor.execute("PRAGMA table_info(purchase_receptions)")
        pr_columns = [column[1] for column in cursor.fetchall()]
        
        if not pr_columns:
            print(">> Creating purchase_receptions table...")
            cursor.execute("""
                CREATE TABLE purchase_receptions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reception_number TEXT UNIQUE NOT NULL,
                    order_id INTEGER,
                    supplier_id INTEGER,
                    reception_date TEXT,
                    received_by TEXT,
                    quality_check TEXT DEFAULT 'OK',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(order_id) REFERENCES purchase_orders(id),
                    FOREIGN KEY(supplier_id) REFERENCES fournisseurs(id)
                )
            """)
        # Check for purchase_reception_lines table
        cursor.execute("PRAGMA table_info(purchase_reception_lines)")
        prl_columns = [column[1] for column in cursor.fetchall()]
        
        if not prl_columns:
            print(">> Creating purchase_reception_lines table...")
            cursor.execute("""
                CREATE TABLE purchase_reception_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reception_id INTEGER,
                    product_id INTEGER,
                    product_ref TEXT,
                    designation TEXT,
                    quantity_ordered REAL,
                    quantity_received REAL NOT NULL,
                    unit_price_ht REAL,
                    expiry_date TEXT,
                    FOREIGN KEY(reception_id) REFERENCES purchase_receptions(id)
                )
            """)
            print("[OK] Purchase reception lines table created!")

        # Check for depot_name in purchase_receptions
        cursor.execute("PRAGMA table_info(purchase_receptions)")
        pr_cols = [column[1] for column in cursor.fetchall()]
        if 'depot_name' not in pr_cols:
             try:
                 cursor.execute("ALTER TABLE purchase_receptions ADD COLUMN depot_name TEXT")
                 print("[OK] depot_name added to purchase_receptions")
             except Exception: pass
        if 'supplier_ref' not in pr_cols:
             try:
                 cursor.execute("ALTER TABLE purchase_receptions ADD COLUMN supplier_ref TEXT") # BL Fournisseur
                 print("[OK] supplier_ref added to purchase_receptions")
             except Exception: pass
        if 'total_ht' not in pr_cols:
             try:
                 cursor.execute("ALTER TABLE purchase_receptions ADD COLUMN total_ht REAL DEFAULT 0")
                 cursor.execute("ALTER TABLE purchase_receptions ADD COLUMN total_ttc REAL DEFAULT 0")
                 print("[OK] Totals added to purchase_receptions")
             except Exception: pass
        # Update purchase_order_lines for tracking (received_quantity)
        cursor.execute("PRAGMA table_info(purchase_order_lines)")
        pol_columns = [column[1] for column in cursor.fetchall()]
        if 'received_quantity' not in pol_columns:
            try:
                cursor.execute("ALTER TABLE purchase_order_lines ADD COLUMN received_quantity REAL DEFAULT 0")
                print("[OK] received_quantity added to purchase_order_lines")
            except Exception: pass

        # Update purchase_orders for depot tracking
        cursor.execute("PRAGMA table_info(purchase_orders)")
        po_columns_info = [column[1] for column in cursor.fetchall()]
        if 'depot_name' not in po_columns_info:
            try:
                cursor.execute("ALTER TABLE purchase_orders ADD COLUMN depot_name TEXT")
                print("[OK] depot_name added to purchase_orders")
            except Exception: pass
        if 'supplier_name' not in po_columns_info:
            try:
                cursor.execute("ALTER TABLE purchase_orders ADD COLUMN supplier_name TEXT")
            except Exception: pass
        
        # Check for purchase_returns table
        cursor.execute("PRAGMA table_info(purchase_returns)")
        rtn_columns = [column[1] for column in cursor.fetchall()]
        if not rtn_columns:
            print(">> Creating purchase_returns table...")
            cursor.execute("""
                CREATE TABLE purchase_returns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    return_number TEXT UNIQUE NOT NULL,
                    supplier_id INTEGER,
                    supplier_name TEXT,
                    date TEXT,
                    depot_name TEXT,
                    linked_doc_id INTEGER,
                    linked_doc_type TEXT,
                    total_amount_ht REAL DEFAULT 0,
                    total_amount_ttc REAL DEFAULT 0,
                    status TEXT DEFAULT 'Validé',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(supplier_id) REFERENCES fournisseurs(id)
                )
            """)
            cursor.execute("""
                CREATE TABLE purchase_return_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    return_id INTEGER,
                    product_id INTEGER,
                    product_ref TEXT,
                    designation TEXT,
                    quantity_bought REAL,
                    quantity_returned REAL,
                    unit_price_ht REAL,
                    reason TEXT,
                    total_line_ht REAL,
                    FOREIGN KEY(return_id) REFERENCES purchase_returns(id)
                )
            """)
            print("[OK] Purchase returns tables created!")

        # === PACKING LISTS (CERTIFICAT DE CONTENU) ===
        cursor.execute("PRAGMA table_info(packing_lists)")
        if not cursor.fetchall():
            print(">> Creating packing lists tables...")
            cursor.execute("""
                CREATE TABLE packing_lists (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    certificat_number TEXT UNIQUE NOT NULL,
                    date_issue TEXT,
                    scelle_number TEXT,
                    source_depot TEXT,
                    destination TEXT,
                    total_weight_gross REAL DEFAULT 0,
                    total_weight_net REAL DEFAULT 0,
                    linked_doc_type TEXT,
                    linked_doc_id INTEGER,
                    status TEXT DEFAULT 'Brouillon',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE packing_list_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pl_id INTEGER,
                    package_type TEXT,
                    dimensions TEXT,
                    weight_gross REAL,
                    weight_net REAL,
                    product_ref TEXT,
                    designation TEXT,
                    lot_number TEXT,
                    hs_code TEXT,
                    quantity REAL,
                    FOREIGN KEY(pl_id) REFERENCES packing_lists(id)
                )
            """)
            print("[OK] Packing lists tables created!")

        # === WITHHOLDING TAX (CERTIFICAT DE RETENUE) ===
        cursor.execute("PRAGMA table_info(withholding_certificates)")
        if not cursor.fetchall():
            print(">> Creating withholding tax tables...")
            cursor.execute("""
                CREATE TABLE withholding_certificates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cert_number TEXT UNIQUE NOT NULL,
                    date_issue TEXT,
                    supplier_id INTEGER,
                    supplier_name TEXT,
                    total_ttc REAL DEFAULT 0,
                    total_withheld REAL DEFAULT 0,
                    tax_rate REAL,
                    status TEXT DEFAULT 'Validé',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE withholding_certificate_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cert_id INTEGER,
                    invoice_ref TEXT,
                    invoice_date TEXT,
                    amount_ttc REAL,
                    base_amount REAL,
                    withheld_amount REAL,
                    FOREIGN KEY(cert_id) REFERENCES withholding_certificates(id)
                )
            """)
            print("[OK] Withholding tax tables created!")

        # === CONTRAT DÉPOSITAIRE (CONSIGNMENT) ===
        cursor.execute("PRAGMA table_info(deposit_contracts)")
        if not cursor.fetchall():
            print(">> Creating deposit contracts tables...")
            cursor.execute("""
                CREATE TABLE deposit_contracts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    contract_ref TEXT UNIQUE NOT NULL,
                    depository_name TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    total_value REAL DEFAULT 0,
                    status TEXT DEFAULT 'Actif',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE deposit_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    contract_id INTEGER,
                    product_ref TEXT,
                    designation TEXT,
                    initial_qty REAL,
                    sold_qty REAL DEFAULT 0,
                    returned_qty REAL DEFAULT 0,
                    price_ht REAL,
                    FOREIGN KEY(contract_id) REFERENCES deposit_contracts(id)
                )
            """)
            print("[OK] Deposit contracts tables created!")

        # Check for reception_imeis table
        cursor.execute("PRAGMA table_info(reception_imeis)")
        ri_columns = [column[1] for column in cursor.fetchall()]
        
        if not ri_columns:
            print(">> Creating reception_imeis table...")
            cursor.execute("""
                CREATE TABLE reception_imeis (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reception_id INTEGER NOT NULL,
                    product_id INTEGER,
                    product_name TEXT,
                    imei TEXT UNIQUE NOT NULL,
                    condition TEXT DEFAULT 'NEW',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(reception_id) REFERENCES purchase_receptions(id),
                    FOREIGN KEY(product_id) REFERENCES stock(id)
                )
            """)
            print("[OK] Reception IMEIs table created!")
        
        # Check for supplier_invoices table
        cursor.execute("PRAGMA table_info(supplier_invoices)")
        si_columns = [column[1] for column in cursor.fetchall()]
        
        if not si_columns:
            print(">> Creating supplier_invoices table...")
            cursor.execute("""
                CREATE TABLE supplier_invoices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_number TEXT UNIQUE,
                    supplier_invoice_number TEXT,
                    supplier_id INTEGER NOT NULL,
                    order_id INTEGER,
                    invoice_date TEXT,
                    due_date TEXT,
                    total_ht REAL,
                    total_tva REAL,
                    total_ttc REAL,
                    paid_amount REAL DEFAULT 0,
                    status TEXT DEFAULT 'UNPAID',
                    payment_terms INTEGER DEFAULT 30,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(supplier_id) REFERENCES fournisseurs(id),
                    FOREIGN KEY(order_id) REFERENCES purchase_orders(id)
                )
            """)
            print("[OK] Supplier invoices table created!")
        
        # === TREASURY MANAGEMENT TABLES ===
        
        # Check for treasury_accounts table
        cursor.execute("PRAGMA table_info(treasury_accounts)")
        ta_columns = [column[1] for column in cursor.fetchall()]
        
        if not ta_columns:
            print(">> Creating treasury_accounts table...")
            cursor.execute("""
                CREATE TABLE treasury_accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_name TEXT UNIQUE NOT NULL,
                    account_type TEXT NOT NULL,
                    opening_balance REAL DEFAULT 0,
                    current_balance REAL DEFAULT 0,
                    currency TEXT DEFAULT 'TND',
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Insert default accounts
            cursor.execute("""
                INSERT INTO treasury_accounts (account_name, account_type, opening_balance, current_balance)
                VALUES 
                ('Caisse Principale', 'CASH', 0, 0),
                ('Banque Principale', 'BANK', 0, 0)
            """)
            print("[OK] Treasury accounts table created with default accounts!")
        
        # Check for cheques table
        cursor.execute("PRAGMA table_info(cheques)")
        cheque_columns = [column[1] for column in cursor.fetchall()]
        
        if not cheque_columns:
            print(">> Creating cheques table...")
            cursor.execute("""
                CREATE TABLE cheques (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    numero TEXT,
                    banque TEXT,
                    montant REAL NOT NULL,
                    date_cheque TEXT,
                    client_name TEXT,
                    client_id INTEGER,
                    supplier_id INTEGER,
                    type TEXT DEFAULT 'client', -- client or fournisseur
                    etat TEXT DEFAULT 'En attente',
                    date_encaissement TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(client_id) REFERENCES clients(id),
                    FOREIGN KEY(supplier_id) REFERENCES fournisseurs(id)
                )
            """)
            print("[OK] Cheques table created!")
        else:
            # Table exists, check for missing columns
            needed_columns = [
                ('numero', 'TEXT'),
                ('banque', 'TEXT'),
                ('montant', 'REAL NOT NULL DEFAULT 0'),
                ('date_cheque', 'TEXT'),
                ('client_name', 'TEXT'),
                ('type', "TEXT DEFAULT 'client'"),
                ('etat', "TEXT DEFAULT 'En attente'"),
                ('date_encaissement', 'TEXT')
            ]
            for col_name, col_type in needed_columns:
                if col_name not in cheque_columns:
                    print(f">> Adding {col_name} column to cheques table...")
                    try:
                        cursor.execute(f"ALTER TABLE cheques ADD COLUMN {col_name} {col_type}")
                        print(f"[OK] {col_name} column added!")
                    except Exception:
                        pass
        
        # Check for bank_reconciliations table
        cursor.execute("PRAGMA table_info(bank_reconciliations)")
        br_columns = [column[1] for column in cursor.fetchall()]
        
        if not br_columns:
            print(">> Creating bank_reconciliations table...")
            cursor.execute("""
                CREATE TABLE bank_reconciliations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id INTEGER NOT NULL,
                    reconciliation_date TEXT,
                    statement_balance REAL,
                    system_balance REAL,
                    difference REAL,
                    status TEXT DEFAULT 'PENDING',
                    reconciled_by TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(account_id) REFERENCES treasury_accounts(id)
                )
            """)
            print("[OK] Bank reconciliations table created!")
            
        # Enhance fournisseurs table
        cursor.execute("PRAGMA table_info(fournisseurs)")
        fournisseur_columns = [column[1] for column in cursor.fetchall()]
        
        if 'encours' not in fournisseur_columns:
            print(">> Enhancing fournisseurs table...")
            try:
                cursor.execute("ALTER TABLE fournisseurs ADD COLUMN encours REAL DEFAULT 0")
                cursor.execute("ALTER TABLE fournisseurs ADD COLUMN credit_limit REAL DEFAULT 0")
                cursor.execute("ALTER TABLE fournisseurs ADD COLUMN payment_terms INTEGER DEFAULT 30")
                cursor.execute("ALTER TABLE fournisseurs ADD COLUMN last_purchase_date TEXT")
                print("[OK] Fournisseurs table enhanced!")
            except sqlite3.Error as e:
                print(f"[WARN] Some fournisseur columns may already exist: {e}")
        
        # === TAX COMPLIANCE TABLES ===
        
        # Check for retenue_certificates table
        cursor.execute("PRAGMA table_info(retenue_certificates)")
        rc_columns = [column[1] for column in cursor.fetchall()]
        
        if not rc_columns:
            print(">> Creating retenue_certificates table...")
            cursor.execute("""
                CREATE TABLE retenue_certificates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    certificate_number TEXT UNIQUE,
                    date TEXT,
                    beneficiary_id INTEGER,
                    beneficiary_name TEXT,
                    beneficiary_mf TEXT,
                    montant_ht REAL,
                    taux_retenue REAL DEFAULT 1.5,
                    montant_retenue REAL,
                    montant_net REAL,
                    payment_date TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("[OK] Retenue certificates table created!")
        
        # === EMPLOYEE MANAGEMENT TABLE ===
        
        # Check for employees table
        cursor.execute("PRAGMA table_info(employees)")
        emp_columns = [column[1] for column in cursor.fetchall()]
        
        if not emp_columns:
            print(">> Creating employees table...")
            cursor.execute("""
                CREATE TABLE employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee_code TEXT UNIQUE,
                    full_name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    address TEXT,
                    role TEXT DEFAULT 'Cashier',
                    department TEXT,
                    hire_date TEXT,
                    salary REAL DEFAULT 0,
                    is_active INTEGER DEFAULT 1,
                    username TEXT UNIQUE,
                    password TEXT,
                    permissions TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Insert default admin employee
            cursor.execute("""
                INSERT INTO employees (employee_code, full_name, role, username, password, permissions, is_active)
                VALUES ('EMP-0001', 'Administrateur', 'Admin', 'admin', 'admin123', 'ALL', 1)
            """)
            print("[OK] Employees table created with default admin!")
            
        # === EXPENSE MANAGEMENT TABLES ===
        
        # Expense Categories
        cursor.execute("PRAGMA table_info(expense_categories)")
        ec_columns = [column[1] for column in cursor.fetchall()]
        
        if not ec_columns:
            print(">> Creating expense_categories table...")
            cursor.execute("""
                CREATE TABLE expense_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    parent_id INTEGER,
                    description TEXT,
                    is_tax_deductible INTEGER DEFAULT 1,
                    budget_monthly REAL DEFAULT 0,
                    color TEXT DEFAULT '#95a5a6',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(parent_id) REFERENCES expense_categories(id)
                )
            """)
            
            # default category table is and should remain empty on initialization
            print("[OK] Expense categories table created!")
        
        # Expense Vendors/Payees
        cursor.execute("PRAGMA table_info(expense_vendors)")
        ev_columns = [column[1] for column in cursor.fetchall()]
        
        if not ev_columns:
            print(">> Creating expense_vendors table...")
            cursor.execute("""
                CREATE TABLE expense_vendors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    contact_person TEXT,
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    tax_id TEXT,
                    location TEXT DEFAULT 'Tunisie',
                    payment_terms INTEGER DEFAULT 30,
                    total_paid REAL DEFAULT 0,
                    last_payment_date TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("[OK] Expense vendors table created!")
        else:
            # Add location column if missing
            if 'location' not in ev_columns:
                cursor.execute("ALTER TABLE expense_vendors ADD COLUMN location TEXT DEFAULT 'Tunisie'")
                print("[MIGRATION] Added 'location' column to expense_vendors")

        
        # Expense Budgets
        cursor.execute("PRAGMA table_info(expense_budgets)")
        eb_columns = [column[1] for column in cursor.fetchall()]
        
        if not eb_columns:
            print(">> Creating expense_budgets table...")
            cursor.execute("""
                CREATE TABLE expense_budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    period_type TEXT DEFAULT 'monthly',
                    period_start TEXT,
                    period_end TEXT,
                    budget_amount REAL NOT NULL,
                    spent_amount REAL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(category_id) REFERENCES expense_categories(id)
                )
            """)
            print("[OK] Expense budgets table created!")
        
        # Expense Documents/Receipts
        cursor.execute("PRAGMA table_info(expense_documents)")
        ed_columns = [column[1] for column in cursor.fetchall()]
        
        if not ed_columns:
            print(">> Creating expense_documents table...")
            cursor.execute("""
                CREATE TABLE expense_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    expense_id INTEGER,
                    filename TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_type TEXT,
                    file_size INTEGER,
                    uploaded_by TEXT,
                    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(expense_id) REFERENCES caisse(id)
                )
            """)
            print("[OK] Expense documents table created!")
        
        # Recurring Expenses
        cursor.execute("PRAGMA table_info(recurring_expenses)")
        re_columns = [column[1] for column in cursor.fetchall()]
        
        if not re_columns:
            print(">> Creating recurring_expenses table...")
            cursor.execute("""
                CREATE TABLE recurring_expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL,
                    category TEXT,
                    vendor TEXT,
                    amount REAL NOT NULL,
                    frequency TEXT DEFAULT 'monthly',
                    day_of_month INTEGER DEFAULT 1,
                    payment_method TEXT DEFAULT 'Espèce',
                    next_execution TEXT,
                    last_generated TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("[OK] Recurring expenses table created!")
        else:
            # Add missing columns if table exists
            if 'category' not in re_columns:
                cursor.execute("ALTER TABLE recurring_expenses ADD COLUMN category TEXT")
                print("[MIGRATION] Added 'category' column to recurring_expenses")
            
            if 'vendor' not in re_columns:
                cursor.execute("ALTER TABLE recurring_expenses ADD COLUMN vendor TEXT")
                print("[MIGRATION] Added 'vendor' column to recurring_expenses")
            
            if 'next_execution' not in re_columns:
                cursor.execute("ALTER TABLE recurring_expenses ADD COLUMN next_execution TEXT")
                print("[MIGRATION] Added 'next_execution' column to recurring_expenses")

        
        # Expense Approvals
        cursor.execute("PRAGMA table_info(expense_approvals)")
        ea_columns = [column[1] for column in cursor.fetchall()]
        
        if not ea_columns:
            print(">> Creating expense_approvals table...")
            cursor.execute("""
                CREATE TABLE expense_approvals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    expense_id INTEGER NOT NULL,
                    submitted_by TEXT,
                    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    approved_by TEXT,
                    approved_at TIMESTAMP,
                    status TEXT DEFAULT 'pending',
                    notes TEXT,
                    FOREIGN KEY(expense_id) REFERENCES caisse(id)
                )
            """)
            print("[OK] Expense approvals table created!")

        # === INTERNAL CONSUMPTION TABLES ===
        
        # Check for internal_consumption_documents table
        cursor.execute("PRAGMA table_info(internal_consumption_documents)")
        icd_columns = [column[1] for column in cursor.fetchall()]
        
        if not icd_columns:
            print(">> Creating internal_consumption_documents table...")
            cursor.execute("""
                CREATE TABLE internal_consumption_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT UNIQUE,
                    date_creation TEXT,
                    beneficiary TEXT,
                    motif TEXT,
                    status TEXT DEFAULT 'Validé',
                    total_value REAL DEFAULT 0,
                    user_id TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("[OK] Internal consumption documents table created!")
            
        # Check for internal_consumption_lines table
        cursor.execute("PRAGMA table_info(internal_consumption_lines)")
        icl_columns = [column[1] for column in cursor.fetchall()]
        
        if not icl_columns:
            print(">> Creating internal_consumption_lines table...")
            cursor.execute("""
                CREATE TABLE internal_consumption_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id INTEGER,
                    product_barcode TEXT,
                    product_name TEXT,
                    quantity REAL,
                    pump REAL,
                    total_line REAL,
                    FOREIGN KEY(doc_id) REFERENCES internal_consumption_documents(id)
                )
            """)
            print("[OK] Internal consumption lines table created!")

        # Unconditionally ensure critical tables/columns exist even on pre-seeded DBs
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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reglements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                amount REAL,
                mode TEXT,
                depot_id INTEGER,
                doc_id INTEGER,
                client_name TEXT
            )
        """)
        # Ensure secondary module tables exist so no module crashes with 'no such table'
        for tbl_sql in (
            """CREATE TABLE IF NOT EXISTS caisse_sorties (
                id INTEGER PRIMARY KEY AUTOINCREMENT, reference TEXT UNIQUE, date_sortie TEXT,
                beneficiary TEXT, nature TEXT, total_ht REAL DEFAULT 0, total_tva REAL DEFAULT 0,
                total_ttc REAL DEFAULT 0, net_paye REAL DEFAULT 0, payment_mode TEXT,
                status TEXT DEFAULT 'Brouillon', notes TEXT, created_by TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
            """CREATE TABLE IF NOT EXISTS caisse_sortie_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT, sortie_id INTEGER, designation TEXT,
                quantity REAL DEFAULT 1, unit_price REAL DEFAULT 0, tva_rate REAL DEFAULT 0,
                total_ht REAL DEFAULT 0, total_ttc REAL DEFAULT 0)""",
            """CREATE TABLE IF NOT EXISTS recurring_disbursements (
                id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT, amount REAL DEFAULT 0,
                nature TEXT, day_of_month INTEGER DEFAULT 1, last_triggered_date TEXT,
                is_active INTEGER DEFAULT 1)""",
            """CREATE TABLE IF NOT EXISTS depot_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT, depot_id INTEGER, product_barcode TEXT,
                price REAL DEFAULT 0, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(depot_id, product_barcode))""",
            """CREATE TABLE IF NOT EXISTS hr_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id INTEGER, employee_name TEXT,
                type TEXT, amount REAL DEFAULT 0, date TEXT, notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
            """CREATE TABLE IF NOT EXISTS company_info (
                name TEXT PRIMARY KEY, value TEXT)""",
            """CREATE TABLE IF NOT EXISTS company_setup (
                key TEXT PRIMARY KEY, value TEXT)""",
            """CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY, value TEXT)""",
            """CREATE TABLE IF NOT EXISTS trade_ins (
                id INTEGER PRIMARY KEY AUTOINCREMENT, reference TEXT, date TEXT, client_name TEXT,
                client_cin TEXT, client_phone TEXT, product_name TEXT, device_model TEXT,
                imei TEXT, imei_serial TEXT, condition_grade TEXT, accessories TEXT,
                estimated_value REAL DEFAULT 0, purchase_price REAL DEFAULT 0, estimated_sale_price REAL DEFAULT 0,
                status TEXT DEFAULT 'Reçu', notes TEXT, created_by TEXT, date_received TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
            """CREATE TABLE IF NOT EXISTS product_imeis (
                id INTEGER PRIMARY KEY AUTOINCREMENT, product_barcode TEXT, product_id INTEGER,
                imei TEXT UNIQUE, status TEXT DEFAULT 'IN_STOCK', purchase_date TEXT, sale_date TEXT,
                client_id INTEGER, notes TEXT)""",
            """CREATE TABLE IF NOT EXISTS sub_families (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, family_id INTEGER)""",
            """CREATE TABLE IF NOT EXISTS gammes (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)""",
            """CREATE TABLE IF NOT EXISTS pending_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, action TEXT, details TEXT, synced INTEGER DEFAULT 0)""",
            """CREATE TABLE IF NOT EXISTS size_grids (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, sizes TEXT)""",
            """CREATE TABLE IF NOT EXISTS colors (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, hex_code TEXT)""",
            """CREATE TABLE IF NOT EXISTS loyalty_cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT, card_number TEXT UNIQUE, client_name TEXT,
                points INTEGER DEFAULT 0, level TEXT DEFAULT 'Bronze', created_date TEXT, status TEXT DEFAULT 'Actif')""",
            """CREATE TABLE IF NOT EXISTS promotions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, discount_percent REAL DEFAULT 0,
                start_date TEXT, end_date TEXT, active INTEGER DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
            """CREATE TABLE IF NOT EXISTS rs_certificates (
                id INTEGER PRIMARY KEY AUTOINCREMENT, certificate_number TEXT UNIQUE, issue_date TEXT,
                supplier_name TEXT, supplier_mf TEXT, invoice_ref TEXT, gross_amount REAL DEFAULT 0,
                rs_rate REAL DEFAULT 0, rs_amount REAL DEFAULT 0, net_amount REAL DEFAULT 0,
                pdf_path TEXT, status TEXT DEFAULT 'Validé', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
            """CREATE TABLE IF NOT EXISTS devis (
                id INTEGER PRIMARY KEY AUTOINCREMENT, reference TEXT, date TEXT, client_name TEXT,
                total_ht REAL DEFAULT 0, total_tva REAL DEFAULT 0, total_ttc REAL DEFAULT 0,
                status TEXT DEFAULT 'En attente', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
            """CREATE TABLE IF NOT EXISTS serial_numbers (
                id INTEGER PRIMARY KEY AUTOINCREMENT, serial_number TEXT UNIQUE, product_id INTEGER,
                product_name TEXT, status TEXT DEFAULT 'in_stock', purchase_date TEXT, sale_date TEXT,
                customer_id INTEGER, warranty_start_date TEXT, warranty_end_date TEXT, notes TEXT)""",
            """CREATE TABLE IF NOT EXISTS purchase_document_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id INTEGER, payment_date TEXT,
                payment_mode TEXT, reference_payment TEXT, amount REAL DEFAULT 0, notes TEXT)""",
            """CREATE TABLE IF NOT EXISTS purchase_invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT, reference TEXT, date TEXT, supplier_name TEXT,
                total_ht REAL DEFAULT 0, total_tva REAL DEFAULT 0, total_ttc REAL DEFAULT 0, status TEXT DEFAULT 'Validé')""",
            """CREATE TABLE IF NOT EXISTS returns (
                id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, product_ref TEXT, product_name TEXT,
                quantity REAL DEFAULT 0, price REAL DEFAULT 0, total REAL DEFAULT 0, reason TEXT, user TEXT)""",
            """CREATE TABLE IF NOT EXISTS supplier_returns (
                id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, supplier TEXT, reason TEXT, amount REAL DEFAULT 0)""",
            """CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, category TEXT, description TEXT, amount REAL DEFAULT 0)""",
            """CREATE TABLE IF NOT EXISTS discounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, type TEXT, value REAL DEFAULT 0, active INTEGER DEFAULT 1)""",
            """CREATE TABLE IF NOT EXISTS locations (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, address TEXT, manager TEXT, status TEXT DEFAULT 'Actif')""",
            """CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, time TEXT, client_name TEXT,
                type TEXT, status TEXT DEFAULT 'Confirmé', notes TEXT)""",
        ):
            try:
                cursor.execute(tbl_sql)
            except sqlite3.OperationalError:
                pass

        for alter_sql in (
            "ALTER TABLE stock ADD COLUMN last_purchase_price_ttc REAL DEFAULT 0",
            "ALTER TABLE stock ADD COLUMN code_article TEXT",
            "ALTER TABLE stock ADD COLUMN last_inventory_date TEXT",
            "ALTER TABLE stock ADD COLUMN inventory_status TEXT DEFAULT 'active'",
            "ALTER TABLE stock ADD COLUMN unit TEXT DEFAULT 'U'",
            "ALTER TABLE stock ADD COLUMN min_stock REAL DEFAULT 0",
            "ALTER TABLE stock ADD COLUMN is_imei_product INTEGER DEFAULT 0",
            "ALTER TABLE sales_lines ADD COLUMN fodec_rate REAL DEFAULT 0",
            "ALTER TABLE purchase_document_lines ADD COLUMN remise_percent REAL DEFAULT 0",
            "ALTER TABLE purchase_documents ADD COLUMN total_remise REAL DEFAULT 0",
            "ALTER TABLE purchase_documents ADD COLUMN supplier_ref TEXT",
            "ALTER TABLE purchase_documents ADD COLUMN paid_amount REAL DEFAULT 0",
            "ALTER TABLE expense_documents ADD COLUMN file_type TEXT",
            "ALTER TABLE hr_transactions ADD COLUMN emp_id INTEGER",
            "ALTER TABLE purchase_order_lines ADD COLUMN unit_price_ht REAL DEFAULT 0",
            "ALTER TABLE stock_movements ADD COLUMN status TEXT DEFAULT 'Validé'",
            "ALTER TABLE stock_movements ADD COLUMN warehouse_from TEXT",
            "ALTER TABLE stock_movements ADD COLUMN warehouse_to TEXT",
            "ALTER TABLE stock_movements ADD COLUMN reference TEXT",
            "ALTER TABLE stock_movements ADD COLUMN reason TEXT",
            "ALTER TABLE stock_movements ADD COLUMN user_id TEXT",
            "ALTER TABLE stock_transfers ADD COLUMN user_id TEXT",
            "ALTER TABLE stock_transfers ADD COLUMN internal_ref TEXT",
            "ALTER TABLE stock_transfers ADD COLUMN total_tva REAL DEFAULT 0",
            "ALTER TABLE stock_transfer_lines ADD COLUMN unit TEXT DEFAULT 'U'",
            "ALTER TABLE stock_transfer_lines ADD COLUMN price_ht REAL DEFAULT 0",
            "ALTER TABLE stock_transfer_lines ADD COLUMN tva_rate REAL DEFAULT 0",
            "ALTER TABLE audit_logs ADD COLUMN action TEXT",
            "ALTER TABLE audit_logs ADD COLUMN detail TEXT",
            "ALTER TABLE returns_header ADD COLUMN date_retour TEXT",
            "ALTER TABLE returns_header ADD COLUMN type_retour TEXT",
            "ALTER TABLE returns_header ADD COLUMN tier_name TEXT",
            "ALTER TABLE returns_lines ADD COLUMN unit_price REAL DEFAULT 0",
            "ALTER TABLE returns_lines ADD COLUMN tva_rate REAL DEFAULT 0",
            "ALTER TABLE returns_lines ADD COLUMN center TEXT",
            "ALTER TABLE caisse_sorties ADD COLUMN caisse_type TEXT",
            "ALTER TABLE caisse_sorties ADD COLUMN user_id TEXT",
            "ALTER TABLE caisse_sorties ADD COLUMN beneficiary_type TEXT",
            "ALTER TABLE caisse_sorties ADD COLUMN timbre REAL DEFAULT 0",
            "ALTER TABLE caisse_sorties ADD COLUMN retenue REAL DEFAULT 0",
            "ALTER TABLE caisse_sorties ADD COLUMN cheque_number TEXT",
            "ALTER TABLE caisse_sorties ADD COLUMN account_audit TEXT",
            "ALTER TABLE caisse_sortie_lines ADD COLUMN account_code TEXT",
            "ALTER TABLE caisse_sortie_lines ADD COLUMN description TEXT",
            "ALTER TABLE caisse_sortie_lines ADD COLUMN amount_ht REAL DEFAULT 0",
            "ALTER TABLE caisse_sortie_lines ADD COLUMN tva_amount REAL DEFAULT 0",
            "ALTER TABLE caisse_sortie_lines ADD COLUMN amount_ttc REAL DEFAULT 0",
            "ALTER TABLE caisse_sortie_lines ADD COLUMN cost_center TEXT",
            "ALTER TABLE cheques ADD COLUMN client_id INTEGER",
            "ALTER TABLE cheques ADD COLUMN supplier_id INTEGER",
            "ALTER TABLE cheques ADD COLUMN cheque_type TEXT",
            "ALTER TABLE cheques ADD COLUMN cheque_number TEXT",
            "ALTER TABLE cheques ADD COLUMN amount REAL DEFAULT 0",
            "ALTER TABLE cheques ADD COLUMN issue_date TEXT",
            "ALTER TABLE cheques ADD COLUMN due_date TEXT",
            "ALTER TABLE cheques ADD COLUMN beneficiary TEXT",
            "ALTER TABLE cheques ADD COLUMN bank_name TEXT",
            "ALTER TABLE cheques ADD COLUMN status TEXT DEFAULT 'PENDING'",
            "ALTER TABLE cheques ADD COLUMN notes TEXT",
            "ALTER TABLE cheques ADD COLUMN encashment_date TEXT",
            "ALTER TABLE cheques ADD COLUMN rejection_reason TEXT",
            "ALTER TABLE trade_ins ADD COLUMN client_cin TEXT",
            "ALTER TABLE trade_ins ADD COLUMN client_phone TEXT",
            "ALTER TABLE trade_ins ADD COLUMN device_model TEXT",
            "ALTER TABLE trade_ins ADD COLUMN imei_serial TEXT",
            "ALTER TABLE trade_ins ADD COLUMN condition_grade TEXT",
            "ALTER TABLE trade_ins ADD COLUMN accessories TEXT",
            "ALTER TABLE trade_ins ADD COLUMN purchase_price REAL DEFAULT 0",
            "ALTER TABLE trade_ins ADD COLUMN estimated_sale_price REAL DEFAULT 0",
            "ALTER TABLE trade_ins ADD COLUMN created_by TEXT",
            "ALTER TABLE product_imeis ADD COLUMN imei_number TEXT",
            "ALTER TABLE stock_depots ADD COLUMN last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
            "ALTER TABLE depots ADD COLUMN location TEXT",
            "ALTER TABLE depots ADD COLUMN is_main BOOLEAN DEFAULT 0",
            "ALTER TABLE depots ADD COLUMN client_name TEXT",
            "ALTER TABLE depots ADD COLUMN license_key TEXT",
            "ALTER TABLE depots ADD COLUMN expires_at TEXT",
            "ALTER TABLE depots ADD COLUMN client_contact TEXT",
            "ALTER TABLE depots ADD COLUMN max_users INTEGER DEFAULT 5",
            "ALTER TABLE depots ADD COLUMN notes TEXT",
            "ALTER TABLE payments ADD COLUMN status TEXT DEFAULT 'Validé'",
            "ALTER TABLE purchase_orders ADD COLUMN delivery_date TEXT",
            "ALTER TABLE purchase_orders ADD COLUMN po_number TEXT",
            "ALTER TABLE purchase_order_lines ADD COLUMN product_ref TEXT",
            "ALTER TABLE purchase_order_lines ADD COLUMN designation TEXT",
            "ALTER TABLE purchase_order_lines ADD COLUMN quantity REAL DEFAULT 0",
            "ALTER TABLE sales_documents ADD COLUMN shipping_status TEXT DEFAULT 'Pending'",
            "ALTER TABLE stock ADD COLUMN expiry_date TEXT",
            "ALTER TABLE clients ADD COLUMN client_type TEXT DEFAULT 'Particulier'",
            "ALTER TABLE fournisseurs ADD COLUMN client_type TEXT DEFAULT 'Entreprise'",
            "ALTER TABLE stock_movements ADD COLUMN dest_depot_id INTEGER",
            "ALTER TABLE stock_movements ADD COLUMN source_depot_id INTEGER",
            "ALTER TABLE stock_movements ADD COLUMN date_created TIMESTAMP",
            "ALTER TABLE stock_movements ADD COLUMN created_by TEXT",
            "ALTER TABLE stock_movements ADD COLUMN motif TEXT",
            "ALTER TABLE stock_movements ADD COLUMN total_items REAL DEFAULT 0",
            "ALTER TABLE stock_movements ADD COLUMN total_value REAL DEFAULT 0",
            "ALTER TABLE stock_movements ADD COLUMN type TEXT",
            "ALTER TABLE warranties ADD COLUMN client_name TEXT",
            "ALTER TABLE warranties ADD COLUMN purchase_date TEXT",
            "ALTER TABLE warranties ADD COLUMN expiry_date TEXT",
            "ALTER TABLE clients ADD COLUMN code_tva TEXT",
            "ALTER TABLE clients ADD COLUMN rib TEXT",
            "ALTER TABLE clients ADD COLUMN iban TEXT",
            "ALTER TABLE clients ADD COLUMN mode_paiement TEXT DEFAULT 'Espèce'",
            "ALTER TABLE clients ADD COLUMN delai_paiement INTEGER DEFAULT 0",
            "ALTER TABLE clients ADD COLUMN limite_credit REAL DEFAULT 0",
            "ALTER TABLE clients ADD COLUMN remise REAL DEFAULT 0",
            "ALTER TABLE clients ADD COLUMN actif INTEGER DEFAULT 1",
            "ALTER TABLE clients ADD COLUMN updated_at TIMESTAMP",
            "ALTER TABLE purchase_orders ADD COLUMN date TEXT",
            "ALTER TABLE purchase_orders ADD COLUMN supplier TEXT",
            "ALTER TABLE purchase_orders ADD COLUMN amount_ht REAL DEFAULT 0",
            "ALTER TABLE purchase_orders ADD COLUMN tva REAL DEFAULT 0",
            "ALTER TABLE purchase_orders ADD COLUMN ttc REAL DEFAULT 0",
            "ALTER TABLE purchase_order_lines ADD COLUMN po_id INTEGER",
            "ALTER TABLE hr_transactions ADD COLUMN status TEXT DEFAULT 'Validé'",
            "ALTER TABLE sales_documents ADD COLUMN depot_id INTEGER DEFAULT 1",
            "ALTER TABLE stock ADD COLUMN capacity TEXT",
            "ALTER TABLE stock ADD COLUMN color TEXT",
            "ALTER TABLE stock ADD COLUMN weight REAL DEFAULT 0",
            "ALTER TABLE stock ADD COLUMN volume REAL DEFAULT 0",
            "ALTER TABLE stock ADD COLUMN model TEXT",
            "ALTER TABLE stock ADD COLUMN capacity TEXT",
            "ALTER TABLE product_imeis ADD COLUMN model TEXT",
            "ALTER TABLE product_imeis ADD COLUMN capacity TEXT",
        ):
            try:
                cursor.execute(alter_sql)
            except sqlite3.OperationalError:
                pass

        # High-volume performance indexes for 50k+ products & 500k+ sales/caisse rows
        for idx_sql in (
            "CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date)",
            "CREATE INDEX IF NOT EXISTS idx_sales_barcode ON sales(product_barcode)",
            "CREATE INDEX IF NOT EXISTS idx_sales_docs_date ON sales_documents(date)",
            "CREATE INDEX IF NOT EXISTS idx_sales_docs_status_date ON sales_documents(status, date)",
            "CREATE INDEX IF NOT EXISTS idx_sales_docs_client ON sales_documents(client_name)",
            "CREATE INDEX IF NOT EXISTS idx_sales_docs_client_nocase ON sales_documents(client_name COLLATE NOCASE)",
            "CREATE INDEX IF NOT EXISTS idx_sales_docs_ref ON sales_documents(reference)",
            "CREATE INDEX IF NOT EXISTS idx_sales_lines_doc ON sales_lines(doc_id)",
            "CREATE INDEX IF NOT EXISTS idx_sales_lines_barcode ON sales_lines(product_barcode)",
            "CREATE INDEX IF NOT EXISTS idx_caisse_date ON caisse(date)",
            "CREATE INDEX IF NOT EXISTS idx_caisse_type_date ON caisse(type, date)",
            "CREATE INDEX IF NOT EXISTS idx_caisse_partner ON caisse(partner)",
            "CREATE INDEX IF NOT EXISTS idx_caisse_partner_nocase ON caisse(partner COLLATE NOCASE)",
            "CREATE INDEX IF NOT EXISTS idx_caisse_status ON caisse(status)",
            "CREATE INDEX IF NOT EXISTS idx_purchase_docs_date ON purchase_documents(doc_date)",
            "CREATE INDEX IF NOT EXISTS idx_purchase_docs_supplier ON purchase_documents(supplier_name)",
            "CREATE INDEX IF NOT EXISTS idx_purchase_docs_supplier_nocase ON purchase_documents(supplier_name COLLATE NOCASE)",
            "CREATE INDEX IF NOT EXISTS idx_purchase_docs_status ON purchase_documents(status)",
            "CREATE INDEX IF NOT EXISTS idx_purchase_doc_lines_doc ON purchase_document_lines(doc_id)",
            "CREATE INDEX IF NOT EXISTS idx_purchase_lines_doc ON purchase_lines(doc_id)",
            "CREATE INDEX IF NOT EXISTS idx_stock_logs_barcode ON stock_logs(product_barcode)",
            "CREATE INDEX IF NOT EXISTS idx_stock_expiry ON stock(expiry_date)",
            "CREATE INDEX IF NOT EXISTS idx_stock_seuil ON stock(quantity, seuil)",
            "CREATE INDEX IF NOT EXISTS idx_payments_entity ON payments(entity_id, payment_type)",
            "CREATE INDEX IF NOT EXISTS idx_cheques_etat ON cheques(etat)",
            "CREATE INDEX IF NOT EXISTS idx_product_components_pack ON product_components(pack_barcode)",
            "CREATE INDEX IF NOT EXISTS idx_serial_imei ON serial_numbers(imei)",
            "CREATE INDEX IF NOT EXISTS idx_serial_imei2 ON serial_numbers(imei2)",
            "CREATE INDEX IF NOT EXISTS idx_serial_number ON serial_numbers(serial_number)",
            "CREATE INDEX IF NOT EXISTS idx_serial_prod_status ON serial_numbers(product_id, status)",
            "CREATE INDEX IF NOT EXISTS idx_serial_status ON serial_numbers(status)",
            "CREATE INDEX IF NOT EXISTS idx_stock_movements_date ON stock_movements(movement_date)",
            "CREATE INDEX IF NOT EXISTS idx_activity_logs_ts ON activity_logs(timestamp)",
        ):
            try:
                cursor.execute(idx_sql)
            except sqlite3.OperationalError:
                pass

        conn.commit()
    except sqlite3.Error as e:
        print(f"[ERROR] Error during migration: {e}")
        conn.rollback()
    finally:
        conn.close()


def run_self_maintenance(log_keep_days=180):
    """Zero-maintenance background DB hygiene run safely on startup:
    1. Quick integrity check (detects sudden power-cut corruption early).
    2. WAL checkpoint (TRUNCATE) so datly.db-wal never bloats over years.
    3. PRAGMA optimize so SQLite query plans stay fast at 200,000+ rows.
    4. Prunes old activity_logs (>180 days); never touches sales/stock/IMEI/finance data.
    Returns (is_healthy: bool, detail: str).
    """
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        qc = cur.execute("PRAGMA quick_check").fetchone()
        if not qc or str(qc[0]).lower() != "ok":
            return False, str(qc[0] if qc else "quick_check failed")
        try:
            cur.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            pass
        try:
            cur.execute("PRAGMA optimize")
        except Exception:
            pass
        try:
            cur.execute(
                "DELETE FROM activity_logs WHERE timestamp < datetime('now', ?)",
                (f"-{int(log_keep_days)} days",),
            )
            conn.commit()
        except Exception:
            pass
        return True, "ok"
    except Exception as e:
        return False, str(e)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

def add_transaction(date, description, amount, type, category="", payment_method="Espèce", partner="", reference="", status="Validé"):
    """Add a new transaction to the caisse with advanced tracking."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO caisse (date, description, amount, type, category, payment_method, partner, reference, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (date, description, amount, type, category, payment_method, partner, reference, status))
        trans_id = cursor.lastrowid
        conn.commit()
        return trans_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def record_document_payment(doc_id, doc_type_label, partner_name, amount, method, date=None):
    """
    Automated Linker: Ties a Sales/Purchase document to a physical payment entry.
    Handles Caisse, Cheques, and Credit (Balances) atomically on a single connection.
    """
    if not date: date = datetime.now().strftime("%Y-%m-%d")
    
    is_income = any(x in doc_type_label.lower() for x in ['client', 'ticket', 'vente'])
    trans_type = "income" if is_income else "expense"
    category = "Vente" if is_income else "Achat"
    
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        result = "OK"
        
        if method in ["Espèce", "Virement", "Carte", "Carte Bancaire"]:
            desc = f"Paiement {doc_type_label} N° {doc_id} ({method})"
            cursor.execute("""
                INSERT INTO caisse (date, description, amount, type, category, payment_method, partner, reference, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Validé')
            """, (date, desc, amount, trans_type, category, method, partner_name, str(doc_id)))
            trans_id = cursor.lastrowid
            
            try:
                cursor.execute("""
                    INSERT INTO reglements (date, amount, mode, depot_id, doc_id, client_name)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (date, amount, method, 1, doc_id, partner_name))
            except Exception as e:
                print(f"[DASHBOARD SYNC ERROR] {e}")

            cursor.execute("INSERT INTO payment_allocations (payment_id, document_id, amount) VALUES (?, ?, ?)", 
                           (trans_id, doc_id, amount))
            
            if method in ["Virement", "Carte", "Carte Bancaire"]:
                try:
                    cursor.execute("SELECT value FROM settings WHERE key = 'default_bank_account_id'")
                    row = cursor.fetchone()
                    if row and row[0]:
                        acc_id = row[0]
                        delta = float(amount or 0) if trans_type == 'income' else -float(amount or 0)
                        cursor.execute("UPDATE comptes_bancaires SET solde = COALESCE(solde, 0) + ? WHERE id = ?", (delta, acc_id))
                        print(f"[SYNC] Updated bank account {acc_id} balance by {delta:+.3f}")
                except Exception as e:
                    print(f"[SYNC ERROR] Could not update bank balance: {e}")
            
            conn.commit()
            return trans_id
        
        elif method == "Chèque":
            cursor.execute("""
                INSERT INTO cheques (type, numero, banque, client_name, montant, date_cheque, etat, detail_etat)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, ("client" if is_income else "fournisseur", f"CHK-GEN-{doc_id}", "A préciser", partner_name, amount, date, "En attente", f"Ref Doc: {doc_id}"))
            result = "CHEQUE-SAVED"
            
        elif method == "Crédit":
            if is_income:
                cursor.execute("UPDATE clients SET solde = COALESCE(solde, 0) + ? WHERE nom = ?", (amount, partner_name))
            else:
                cursor.execute("UPDATE fournisseurs SET solde = COALESCE(solde, 0) + ? WHERE raison_sociale = ?", (amount, partner_name))
            result = "CREDIT-RECORDED"

        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def record_account_settlement(partner_type, partner_name, amount, method, description=""):
    """
    Records a payment made by a client or to a supplier to settle their debt (solde).
    Executes atomically on a single connection (no nested-connection SQLite deadlock).
    """
    date = datetime.now().strftime("%Y-%m-%d")
    is_client = (partner_type.lower() == "client")
    
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # 1. Update Solde (Decrease debt, NULL-safe)
        table = "clients" if is_client else "fournisseurs"
        name_col = "nom" if is_client else "raison_sociale"
        cursor.execute(f"UPDATE {table} SET solde = COALESCE(solde, 0) - ? WHERE {name_col} = ?", (amount, partner_name))
        
        # 2. Add Transaction to Caisse on the SAME connection
        trans_type = "income" if is_client else "expense"
        cat = "Règlement Client" if is_client else "Règlement Fournisseur"
        desc = description if description else f"Règlement compte: {partner_name}"
        cursor.execute("""
            INSERT INTO caisse (date, description, amount, type, category, payment_method, partner, reference, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'REGLEMENT', 'Validé')
        """, (date, desc, amount, trans_type, cat, method, partner_name))
        
        # 3. If check, add to checks table with collision-free reference
        if method == "Chèque":
            chk_ref = f"CHK-REG-{int(time.time())}-{uuid.uuid4().hex[:6]}"
            cursor.execute("""
                INSERT INTO cheques (type, numero, banque, client_name, montant, date_cheque, etat, detail_etat)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, ("client" if is_client else "fournisseur", chk_ref, "A préciser", partner_name, amount, date, "En attente", "Règlement de compte"))
        
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR] record_account_settlement failed: {e}")
        return False
    finally:
        conn.close()

def get_all_transactions(limit=500):
    """Fetch recent transactions sorted by date desc (bounded for high-volume safety)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM caisse ORDER BY date DESC LIMIT ?", (int(limit),))
        return cursor.fetchall()
    finally:
        conn.close()


def create_purchase_doc(doc_type, tiers, date, ref=""):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO purchase_documents (doc_type, tiers_name, date, reference) VALUES (?, ?, ?, ?)",
                       (doc_type, tiers, date, ref))
        doc_id = cursor.lastrowid
        conn.commit()
        return doc_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def add_purchase_line(doc_id, ref, name, qty, price, tva):
    total = qty * price * (1 + tva/100)
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO purchase_lines (doc_id, product_ref, designation, quantity, price_unit, tva_rate, total_line)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (doc_id, ref, name, qty, price, tva, total))
        
        # Update doc total (NULL-safe)
        cursor.execute("UPDATE purchase_documents SET total_ttc = COALESCE(total_ttc, 0) + ? WHERE id = ?", (total, doc_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_purchase_docs(doc_type=None, limit=500):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if doc_type:
            cursor.execute("SELECT * FROM purchase_documents WHERE doc_type=? ORDER BY id DESC LIMIT ?", (doc_type, int(limit)))
        else:
            cursor.execute("SELECT * FROM purchase_documents ORDER BY id DESC LIMIT ?", (int(limit),))
        return cursor.fetchall()
    finally:
        conn.close()

def get_purchase_lines(doc_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM purchase_lines WHERE doc_id=?", (doc_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def count_purchase_docs(status):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM purchase_documents WHERE status=?", (status,))
    count = cursor.fetchone()[0]
    conn.close()
    return count

# --- SALES HELPERS ---
def create_sales_doc(doc_type, client, date, ref="", timbre=0, remise=0):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sales_documents (doc_type, client_name, date, reference, timbre_fiscal, total_remise, total_ttc) 
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (doc_type, client, date, ref, timbre, remise, timbre)) # Initialize Total TTC with Timbre
        doc_id = cursor.lastrowid
        conn.commit()
        return doc_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def add_sales_line(doc_id, ref, name, qty, price, tva, remise=0, fodec=0, purchase_unit=0):
    # Calc logic: BaseHT = Price * Qty * (1 - Remise)
    # FODEC = BaseHT * (Fodec/100); TVA = (BaseHT + FODEC) * (TVA/100)
    base_ht = qty * price * (1 - remise/100)
    fodec_amt = base_ht * (fodec/100)
    tva_amt = (base_ht + fodec_amt) * (tva/100)
    total_line = base_ht + fodec_amt + tva_amt
    
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sales_lines (doc_id, product_ref, designation, quantity, price_unit, purchase_unit, tva_rate, fodec_rate, remise_percent, total_line)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (doc_id, ref, name, qty, price, purchase_unit, tva, fodec, remise, total_line))
        
        # Update all fiscal doc totals (HT, FODEC, TVA, TTC, Remise)
        remise_amt = qty * price * (remise/100)
        cursor.execute("""
            UPDATE sales_documents 
            SET total_ttc = COALESCE(total_ttc, 0) + ?, 
                total_ht = COALESCE(total_ht, 0) + ?,
                total_tva = COALESCE(total_tva, 0) + ?,
                total_fodec = COALESCE(total_fodec, 0) + ?,
                total_remise = COALESCE(total_remise, 0) + ?
            WHERE id = ?
        """, (total_line, base_ht, tva_amt, fodec_amt, remise_amt, doc_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def get_sales_docs(doc_type=None, limit=500):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if doc_type:
            cursor.execute("SELECT * FROM sales_documents WHERE doc_type=? ORDER BY id DESC LIMIT ?", (doc_type, int(limit)))
        else:
            cursor.execute("SELECT * FROM sales_documents ORDER BY id DESC LIMIT ?", (int(limit),))
        return cursor.fetchall()
    finally:
        conn.close()

def check_license():
    """Check if the software is properly licensed and hardware matches"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    current_hardware_id = get_hardware_id()
    cursor.execute("""
        SELECT activated, activation_date, original_hardware_id FROM license 
        WHERE hardware_id = ? AND activated = TRUE
    """, (current_hardware_id,))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        activated, activation_date, original_hardware_id = result
        
        # Check if the current hardware matches the original activation hardware
        if current_hardware_id != original_hardware_id:
            return False
            
        # Check if activation is older than 365 days (1 year)
        if activation_date:
            try:
                activation_dt = datetime.strptime(activation_date, '%Y-%m-%d %H:%M:%S')
                if (datetime.now() - activation_dt).days > 365:
                    return False
            except Exception:
                pass
        return activated
    return False

def activate_license(activation_key, client_name=""):
    """Activate the software with hardware binding"""
    if not validate_license_key_format(activation_key):
        print("[ERROR] Invalid license key format")
        return False
        
    current_hardware_id = get_hardware_id()
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Check if this key is already registered to different hardware
    cursor.execute("""
        SELECT original_hardware_id FROM license 
        WHERE license_key = ? AND original_hardware_id != ?
    """, (activation_key, current_hardware_id))
    
    existing_activation = cursor.fetchone()
    if existing_activation:
        print("[ERROR] License key already activated on different hardware!")
        conn.close()
        return False
    
    # Insert or update license with hardware binding
    cursor.execute("""
        INSERT OR REPLACE INTO license 
        (hardware_id, license_key, activated, activation_date, client_name, original_hardware_id)
        VALUES (?, ?, TRUE, datetime('now'), ?, ?)
    """, (current_hardware_id, activation_key, client_name, current_hardware_id))
    
    conn.commit()
    conn.close()
    print(f"[OK] License activated for {client_name} on hardware {current_hardware_id[:8]}...")
    return True

def get_license_info():
    """Get information about the current license"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    current_hardware_id = get_hardware_id()
    cursor.execute("""
        SELECT activated, activation_date, expiration_date, client_name, license_key 
        FROM license WHERE hardware_id = ?
    """, (current_hardware_id,))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return {
            'activated': result[0],
            'activation_date': result[1],
            'expiration_date': result[2],
            'client_name': result[3],
            'license_key': result[4]
        }
    return None

def verify_login(username, password):
    """Verify if a username and password are correct and return the role."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT role, password FROM users WHERE username=?", (username,))
        user = cursor.fetchone()
        if user and verify_password(password, user[1]):
            return user[0]
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

def change_password(username, new_password):
    """Update a user's password using PBKDF2-HMAC-SHA256."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        hashed_password = hash_password(new_password)
        cursor.execute("UPDATE users SET password = ? WHERE username = ?", (hashed_password, username))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.Error as e:
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
        print(f"Database error during password change: {e}")
        return False
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

def get_low_stock_notifications():
    """Fetch products with quantity below seuil (low stock)."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT product_name, quantity, seuil FROM stock WHERE seuil IS NOT NULL AND seuil > 0 AND quantity <= seuil")
        return cursor.fetchall()
    except Exception as e:
        print(f"Error fetching low stock notifications: {e}")
        return []
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

def get_payment_notifications(limit=10):
    """Fetch recent payments (expenses) from caisse."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT date, description, amount 
            FROM caisse 
            WHERE type IN ('expense', 'OUT')
            ORDER BY date DESC
            LIMIT ?
        """, (limit,))
        return cursor.fetchall()
    except Exception as e:
        print(f"Error fetching payment notifications: {e}")
        return []
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

def check_license_abuse():
    """Check for potential license abuse - multiple hardware IDs using same key"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Check if the same license key is used on multiple hardware IDs
    cursor.execute("""
        SELECT license_key, COUNT(DISTINCT hardware_id) as installations
        FROM license 
        WHERE activated = TRUE
        GROUP BY license_key 
        HAVING installations > 1
    """)
    
    abuse_cases = cursor.fetchall()
    conn.close()
    
    if abuse_cases:
        print(f"[WARN]  License abuse detected: {abuse_cases}")
        return True
    
    return False

def periodic_license_check():
    """Periodically check license validity with hardware verification"""
    return check_license()  # Now includes hardware verification

def get_supplier_by_mf(matricule_fiscal):
    """Search for a supplier by Matricule Fiscal"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM fournisseurs WHERE matricule_fiscal = ?", (matricule_fiscal,))
    result = cursor.fetchone()
    conn.close()
    return dict(result) if result else None

def save_supplier(data):
    """Save or Update a supplier"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        exists_id = data.get('id')
        
        # If we didn't get an explicit ID, check if this full MF already exists (and isn't empty)
        if not exists_id and data.get('matricule_fiscal'):
            cursor.execute("SELECT id FROM fournisseurs WHERE matricule_fiscal = ?", (data['matricule_fiscal'],))
            exists_row = cursor.fetchone()
            if exists_row:
                exists_id = exists_row[0]
        
        if exists_id:
            # Update
            cursor.execute("""
                UPDATE fournisseurs SET
                matricule_fiscal = ?, identifiant_unique = ?, etat_registre = ?, raison_sociale = ?, nom_commerciale = ?,
                forme_juridique = ?, activite_principal = ?, tej = ?, categorie = ?, code_tva = ?,
                adresse = ?, ville = ?, code_postal = ?,
                contact = ?, mobile = ?, tel = ?, fax = ?, email = ?, 
                rib = ?, bank_name = ?, registre_commerce = ?, code_douane = ?,
                tax_retenue_enabled = ?, tax_retenue_rate = ?, is_societe = ?,
                mode_reglement = ?, echeance_jours = ?, solde = ?
                WHERE id = ?
            """, (
                data['matricule_fiscal'], data.get('identifiant_unique'), data.get('etat_registre'), data['raison_sociale'], data.get('nom_commerciale'),
                data.get('forme_juridique'), data.get('activite_principal'), data.get('tej'), data.get('categorie'), data.get('code_tva'),
                data.get('adresse'), data.get('ville'), data.get('code_postal'),
                data.get('contact'), data.get('mobile'), data.get('tel'), data.get('fax'),
                data.get('email'), data.get('rib'), data.get('bank_name'), 
                data.get('registre_commerce'), data.get('code_douane'),
                data.get('tax_retenue_enabled', 0), data.get('tax_retenue_rate', 0.0),
                data.get('is_societe', 0), data.get('mode_reglement'),
                data.get('echeance_jours', 0), data.get('solde', 0.0), exists_id
            ))
        else:
            # Insert
            cursor.execute("""
                INSERT INTO fournisseurs (
                    matricule_fiscal, identifiant_unique, etat_registre, raison_sociale, nom_commerciale,
                    forme_juridique, activite_principal, tej, categorie, code_tva,
                    adresse, ville, code_postal, contact, mobile, tel, fax, email,
                    rib, bank_name, registre_commerce, code_douane,
                    tax_retenue_enabled, tax_retenue_rate, is_societe,
                    mode_reglement, echeance_jours, solde
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data['matricule_fiscal'], data.get('identifiant_unique'), data.get('etat_registre'), data['raison_sociale'], data.get('nom_commerciale'),
                data.get('forme_juridique'), data.get('activite_principal'), data.get('tej'), data.get('categorie'), data.get('code_tva'),
                data.get('adresse'), data.get('ville'), data.get('code_postal'),
                data.get('contact'), data.get('mobile'), data.get('tel'), data.get('fax'),
                data.get('email'), data.get('rib'), data.get('bank_name'),
                data.get('registre_commerce'), data.get('code_douane'),
                data.get('tax_retenue_enabled', 0), data.get('tax_retenue_rate', 0.0),
                data.get('is_societe', 0), data.get('mode_reglement'),
                data.get('echeance_jours', 0), data.get('solde', 0.0)
            ))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Database error saving supplier: {e}")
        return False
    finally:
        conn.close()

def get_all_suppliers(limit=2000):
    """Fetch suppliers (bounded for high-volume safety)."""
    conn = get_db_connection()
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fournisseurs ORDER BY id DESC LIMIT ?", (int(limit),))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

# ==================== CHEQUE MANAGEMENT FUNCTIONS ====================

def save_cheque(cheque_data):
    """
    Save a new cheque to the database
    
    Args:
        cheque_data: dict with keys: numero, client_name, banque, montant, date_cheque, client_id (optional), type (optional)
    
    Returns:
        int: ID of the saved cheque, or None if error
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO cheques (numero, client_id, client_name, banque, montant, date_cheque, type, etat)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            cheque_data.get('numero', ''),
            cheque_data.get('client_id'),
            cheque_data.get('client_name', ''),
            cheque_data.get('banque', ''),
            cheque_data.get('montant', 0.0),
            cheque_data.get('date_cheque', ''),
            cheque_data.get('type', 'client'),
            'En attente'  # Default status
        ))
        
        cheque_id = cursor.lastrowid
        conn.commit()
        conn.close()
        print(f"[OK] Cheque saved successfully with ID: {cheque_id}")
        return cheque_id
    except Exception as e:
        print(f"[ERROR] Error saving cheque: {e}")
        return None

def get_cheques(type='client', etat=None):
    """
    Get cheques filtered by type and optionally by status
    
    Args:
        type: 'client' or 'fournisseur'
        etat: Status filter (En attente, En remise, Validé, Préavisé, Impayé) or None for all
    
    Returns:
        list: List of cheque dictionaries
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if etat:
            cursor.execute("""
                SELECT * FROM cheques 
                WHERE type = ? AND etat = ?
                ORDER BY created_at DESC
            """, (type, etat))
        else:
            cursor.execute("""
                SELECT * FROM cheques 
                WHERE type = ?
                ORDER BY created_at DESC
            """, (type,))
        
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    except Exception as e:
        print(f"[ERROR] Error getting cheques: {e}")
        return []

def get_cheque_statistics(type='client'):
    """
    Get statistics for cheques dashboard
    
    Args:
        type: 'client' or 'fournisseur'
    
    Returns:
        dict: Statistics with counts and totals for each status
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        stats = {
            'valides': {'count': 0, 'total': 0.0},
            'en_attente': {'count': 0, 'total': 0.0},
            'en_remise': {'count': 0, 'total': 0.0},
            'preavis': {'count': 0, 'total': 0.0},
            'impayes': {'count': 0, 'total': 0.0}
        }
        
        # Get counts and totals for each status
        cursor.execute("""
            SELECT etat, COUNT(*) as count, SUM(montant) as total
            FROM cheques
            WHERE type = ?
            GROUP BY etat
        """, (type,))
        
        for row in cursor.fetchall():
            etat, count, total = row
            if etat == 'Validé':
                stats['valides'] = {'count': count, 'total': total or 0.0}
            elif etat == 'En attente':
                stats['en_attente'] = {'count': count, 'total': total or 0.0}
            elif etat == 'En remise':
                stats['en_remise'] = {'count': count, 'total': total or 0.0}
            elif etat == 'Préavisé':
                stats['preavis'] = {'count': count, 'total': total or 0.0}
            elif etat == 'Impayé':
                stats['impayes'] = {'count': count, 'total': total or 0.0}
        
        conn.close()
        return stats
    except Exception as e:
        print(f"[ERROR] Error getting cheque statistics: {e}")
        return {
            'valides': {'count': 0, 'total': 0.0},
            'en_attente': {'count': 0, 'total': 0.0},
            'en_remise': {'count': 0, 'total': 0.0},
            'preavis': {'count': 0, 'total': 0.0},
            'impayes': {'count': 0, 'total': 0.0}
        }

def update_cheque_status(cheque_id, new_status, date_encaissement=None, account_id=None):
    """
    Update the status of a cheque and optionally update bank balance
    
    Args:
        cheque_id: ID of the cheque
        new_status: New status (Validé, En remise, Préavisé, Impayé, etc.)
        date_encaissement: Optional deposit date
        account_id: Optional bank account ID to update balance if status is Validé
    
    Returns:
        bool: True if successful, False otherwise
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Get cheque info first
        cursor.execute("SELECT type, montant, etat FROM cheques WHERE id = ?", (cheque_id,))
        cheque = cursor.fetchone()
        if not cheque:
            conn.close()
            return False
            
        c_type, amount, old_status = cheque
        
        # 2. Update status
        if date_encaissement:
            cursor.execute("""
                UPDATE cheques 
                SET etat = ?, date_encaissement = ?
                WHERE id = ?
            """, (new_status, date_encaissement, cheque_id))
        else:
            cursor.execute("""
                UPDATE cheques 
                SET etat = ?
                WHERE id = ?
            """, (new_status, cheque_id))
        
        # 3. Update Bank Balance if Validated and Account specified
        if new_status == 'Validé' and old_status != 'Validé' and account_id:
            # If Client Cheque: Increase Bank Balance
            # If Supplier Cheque: Decrease Bank Balance
            delta = amount if c_type == 'client' else -amount
            cursor.execute("UPDATE comptes_bancaires SET solde = COALESCE(solde, 0) + ? WHERE id = ?", (delta, account_id))
            
            # Log transaction in caisse if needed
            desc = f"Encaissement Chèque #{cheque_id}" if c_type == 'client' else f"Décaissement Chèque #{cheque_id}"
            cursor.execute("""
                INSERT INTO caisse (date, description, amount, type)
                VALUES (?, ?, ?, ?)
            """, (date_encaissement or datetime.now().strftime("%Y-%m-%d"), desc, amount, 'income' if c_type == 'client' else 'expense'))

        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Error updating cheque status: {e}")
        return False
    finally:
        conn.close()

# --- INTERNAL CONSUMPTION HELPERS ---

def get_next_consumption_ref():
    """Get the next sequential Consumption Reference"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(id) FROM internal_consumption_documents")
        max_id = cursor.fetchone()[0]
        next_id = (max_id or 0) + 1
        return f"CONS-{datetime.now().strftime('%Y%m')}-{next_id:04d}"
    finally:
        if conn:
            try: conn.close()
            except Exception: pass

def save_consumption_draft(beneficiary, motif, items, user_id="ADMIN"):
    """Save consumption document and lines (Draft or Validated)"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(id) FROM internal_consumption_documents")
        next_id = (cursor.fetchone()[0] or 0) + 1
        ref = f"CONS-{datetime.now().strftime('%Y%m')}-{next_id:04d}"
        date = datetime.now().strftime("%Y-%m-%d")
        total_val = sum(float(item['qty']) * float(item['pump']) for item in items)

        cursor.execute("""
            INSERT INTO internal_consumption_documents (reference, date_creation, beneficiary, motif, status, total_value, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (ref, date, beneficiary, motif, 'Brouillon', total_val, user_id))
        doc_id = cursor.lastrowid
        
        for item in items:
            t_line = float(item['qty']) * float(item['pump'])
            cursor.execute("""
                INSERT INTO internal_consumption_lines (doc_id, product_barcode, product_name, quantity, pump, total_line)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (doc_id, item['barcode'], item['name'], float(item['qty']), float(item['pump']), t_line))
            
        conn.commit()
        return doc_id
    except Exception as e:
        if conn:
            try: conn.rollback()
            except Exception: pass
        print(f"Error saving consumption: {e}")
        return None
    finally:
        if conn:
            try: conn.close()
            except Exception: pass

def validate_consumption(doc_id):
    """Validate document and update stock"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # 1. Update status atomically to prevent double deduction
        cursor.execute("UPDATE internal_consumption_documents SET status = 'Validé' WHERE id = ? AND COALESCE(status, '') != 'Validé'", (doc_id,))
        if cursor.rowcount != 1:
            conn.rollback()
            return False
        
        # 2. Get lines to update stock
        cursor.execute("SELECT product_barcode, product_name, quantity FROM internal_consumption_lines WHERE doc_id = ?", (doc_id,))
        lines = cursor.fetchall()
        
        for barcode, name, qty in lines:
            cursor.execute("SELECT id, quantity FROM stock WHERE barcode = ?", (barcode,))
            prod = cursor.fetchone()
            if prod:
                pid, old_q = prod
                old_q = float(old_q or 0)
                new_q = max(0.0, old_q - float(qty or 0))
                cursor.execute("UPDATE stock SET quantity = MAX(0, COALESCE(quantity, 0) - ?) WHERE id = ?", (float(qty or 0), pid))
                
                cursor.execute("""
                    INSERT INTO stock_logs (product_barcode, product_name, action_type, quantity_change, old_quantity, new_quantity, user, reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (barcode, name, "Consommation Interne", -float(qty or 0), old_q, new_q, "ADMIN", f"Doc ID: {doc_id}"))
        
        conn.commit()
        return True
    except Exception as e:
        if conn:
            try: conn.rollback()
            except Exception: pass
        print(f"Error validating consumption: {e}")
        return False
    finally:
        if conn:
            try: conn.close()
            except Exception: pass

def log_audit_event(event_type, table_name, record_id, user, details):
    """Log security and fiscal events (uses WAL-mode connection to prevent locking)"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO audit_logs (event_type, table_name, record_id, user, details) VALUES (?, ?, ?, ?, ?)",
                       (event_type, table_name, record_id, user, details))
        conn.commit()
    except Exception as e:
        print(f"Audit log error (non-fatal): {e}")
    finally:
        if conn:
            conn.close()

def get_settings():
    """Fetch all settings from the unified settings table as a dictionary."""
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        _ensure_settings_table(conn)
        cur.execute("SELECT key, value FROM settings")
        return {row[0]: row[1] for row in cur.fetchall()}
    except Exception as e:
        print(f"get_settings error: {e}")
        return {}
    finally:
        if conn:
            conn.close()


def add_bank_account(type_compte, numero, banque, proprietaire, solde=0.0):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO comptes_bancaires (type, numero, date_creation, banque, proprietaire, solde)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (type_compte, numero, datetime.now().strftime("%Y-%m-%d"), banque, proprietaire, solde))
        conn.commit()
        return True
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Error adding bank account: {e}")
        return False
    finally:
        if conn:
            conn.close()

def add_cheque_book(account_id, start_num, count):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        start_num = int(start_num)
        count = int(count)
        end_num = start_num + count - 1
        cursor.execute("""
            INSERT INTO cheque_books (account_id, start_number, end_number, current_number, total_checks, creation_date, status)
            VALUES (?, ?, ?, ?, ?, ?, 'Open')
        """, (account_id, start_num, end_num, start_num, count, datetime.now().strftime("%Y-%m-%d")))
        conn.commit()
        return True
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Error adding cheque book: {e}")
        return False
    finally:
        if conn:
            conn.close()

# Duplicate definitions removed to prevent conflicts

def get_next_z_number():
    """Get the next sequential Z-report number for fiscal compliance"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(z_number) FROM caisse_closings")
        res = cursor.fetchone()
        conn.close()
        if res and res[0]:
            return res[0] + 1
        return 1
    except Exception:
        return 1

def auto_backup_database(keep_days=14):
    """Create one safe online SQLite backup per day in <db_dir>/backups/ and prune old ones.

    Uses SQLite's built-in online backup API so WAL-mode writes are captured atomically
    without risking a half-written copy. Runs in a few milliseconds and never blocks startup.
    """
    src_conn = None
    dst_conn = None
    try:
        if not DB_NAME or not os.path.exists(DB_NAME):
            return None
        backup_dir = os.path.join(os.path.dirname(os.path.abspath(DB_NAME)), "backups")
        os.makedirs(backup_dir, exist_ok=True)
        today_str = datetime.now().strftime("%Y-%m-%d")
        dest_path = os.path.join(backup_dir, f"datly_backup_{today_str}.db")
        if not os.path.exists(dest_path):
            tmp_path = dest_path + ".tmp"
            src_conn = get_db_connection()
            dst_conn = sqlite3.connect(tmp_path)
            src_conn.backup(dst_conn)
            dst_conn.close()
            dst_conn = None
            src_conn.close()
            src_conn = None
            os.replace(tmp_path, dest_path)

        # Prune backups older than keep_days (keep at most keep_days most recent files)
        backups = sorted(
            f for f in os.listdir(backup_dir)
            if f.startswith("datly_backup_") and f.endswith(".db")
        )
        if len(backups) > keep_days:
            for old_file in backups[:-keep_days]:
                try:
                    os.remove(os.path.join(backup_dir, old_file))
                except OSError:
                    pass
        return dest_path
    except Exception as e:
        print(f"[BACKUP WARN] Auto-backup failed: {e}")
        return None
    finally:
        for c in (dst_conn, src_conn):
            if c:
                try:
                    c.close()
                except Exception:
                    pass


if __name__ == "__main__":
    # Run migration when this module is executed directly
    migrate_database()
