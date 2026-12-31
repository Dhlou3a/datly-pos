"""
Database CRUD Operations for Datly Supermarket
Complete implementation with all business logic
"""
import sqlite3
from database import DB_NAME
from datetime import datetime

# ========== CLIENT OPERATIONS ==========

def save_client(client_data):
    """Save or update a client"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        if 'id' in client_data and client_data['id']:
            # Update existing
            cursor.execute('''
                UPDATE clients SET
                    nom=?, matricule_fiscal=?, code_tva=?, rib=?, iban=?,
                    adresse=?, ville=?, telephone=?, email=?,
                    mode_paiement=?, delai_paiement=?, limite_credit=?,
                    remise=?, type=?, actif=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (
                client_data.get('nom'), client_data.get('matricule_fiscal'),
                client_data.get('code_tva'), client_data.get('rib'),
                client_data.get('iban'), client_data.get('adresse'),
                client_data.get('ville'), client_data.get('telephone'),
                client_data.get('email'), client_data.get('mode_paiement'),
                client_data.get('delai_paiement', 30), client_data.get('limite_credit', 0),
                client_data.get('remise', 0), client_data.get('type', 'Standard'),
                client_data.get('actif', 1), client_data['id']
            ))
            client_id = client_data['id']
        else:
            # Insert new
            cursor.execute('''
                INSERT INTO clients (
                    nom, matricule_fiscal, code_tva, rib, iban,
                    adresse, ville, telephone, email,
                    mode_paiement, delai_paiement, limite_credit,
                    remise, type, actif
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                client_data.get('nom'), client_data.get('matricule_fiscal'),
                client_data.get('code_tva'), client_data.get('rib'),
                client_data.get('iban'), client_data.get('adresse'),
                client_data.get('ville'), client_data.get('telephone'),
                client_data.get('email'), client_data.get('mode_paiement'),
                client_data.get('delai_paiement', 30), client_data.get('limite_credit', 0),
                client_data.get('remise', 0), client_data.get('type', 'Standard'),
                client_data.get('actif', 1)
            ))
            client_id = cursor.lastrowid
        
        conn.commit()
        return client_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_client(client_id):
    """Get a single client by ID"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM clients WHERE id=?', (client_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))
    return None

def get_all_clients(search_term=None):
    """Get all clients with optional search"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    if search_term:
        cursor.execute('''
            SELECT * FROM clients 
            WHERE nom LIKE ? OR matricule_fiscal LIKE ? OR telephone LIKE ?
            ORDER BY nom
        ''', (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%'))
    else:
        cursor.execute('SELECT * FROM clients ORDER BY nom')
    
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    conn.close()
    
    return [dict(zip(columns, row)) for row in rows]

def delete_client(client_id):
    """Delete a client"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM clients WHERE id=?', (client_id,))
    conn.commit()
    conn.close()

# ========== PRODUCT OPERATIONS ==========

def save_product(product_data):
    """Save or update a product"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        if 'id' in product_data and product_data['id']:
            # Update existing
            cursor.execute('''
                UPDATE products SET
                    code=?, designation=?, famille=?, prix_achat=?,
                    marge=?, prix_vente_ht=?, tva_rate=?, prix_vente_ttc=?,
                    stock_actuel=?, stock_min=?, stock_max=?,
                    unite=?, actif=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (
                product_data.get('code'), product_data.get('designation'),
                product_data.get('famille'), product_data.get('prix_achat', 0),
                product_data.get('marge', 0), product_data.get('prix_vente_ht', 0),
                product_data.get('tva_rate', 19), product_data.get('prix_vente_ttc', 0),
                product_data.get('stock_actuel', 0), product_data.get('stock_min', 0),
                product_data.get('stock_max', 0), product_data.get('unite', 'Unité'),
                product_data.get('actif', 1), product_data['id']
            ))
            product_id = product_data['id']
        else:
            # Insert new
            cursor.execute('''
                INSERT INTO products (
                    code, designation, famille, prix_achat,
                    marge, prix_vente_ht, tva_rate, prix_vente_ttc,
                    stock_actuel, stock_min, stock_max, unite, actif
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                product_data.get('code'), product_data.get('designation'),
                product_data.get('famille'), product_data.get('prix_achat', 0),
                product_data.get('marge', 0), product_data.get('prix_vente_ht', 0),
                product_data.get('tva_rate', 19), product_data.get('prix_vente_ttc', 0),
                product_data.get('stock_actuel', 0), product_data.get('stock_min', 0),
                product_data.get('stock_max', 0), product_data.get('unite', 'Unité'),
                product_data.get('actif', 1)
            ))
            product_id = cursor.lastrowid
        
        conn.commit()
        return product_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_product(product_id):
    """Get a single product by ID"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products WHERE id=?', (product_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))
    return None

def get_all_products(search_term=None):
    """Get all products with optional search"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    if search_term:
        cursor.execute('''
            SELECT * FROM products 
            WHERE designation LIKE ? OR code LIKE ?
            ORDER BY designation
        ''', (f'%{search_term}%', f'%{search_term}%'))
    else:
        cursor.execute('SELECT * FROM products ORDER BY designation')
    
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    conn.close()
    
    return [dict(zip(columns, row)) for row in rows]

def delete_product(product_id):
    """Delete a product"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM products WHERE id=?', (product_id,))
    conn.commit()
    conn.close()

# ========== STOCK MOVEMENT OPERATIONS ==========

def add_stock_movement(movement_data):
    """Add a stock movement and update stock levels"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        # Insert movement record
        cursor.execute('''
            INSERT INTO stock_movements (
                movement_type, product_id, quantity, warehouse_from,
                warehouse_to, reference, reason, user_id, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            movement_data.get('movement_type'),
            movement_data.get('product_id'),
            movement_data.get('quantity'),
            movement_data.get('warehouse_from'),
            movement_data.get('warehouse_to'),
            movement_data.get('reference'),
            movement_data.get('reason'),
            movement_data.get('user_id'),
            movement_data.get('notes')
        ))
        
        # Update product stock
        product_id = movement_data.get('product_id')
        quantity = movement_data.get('quantity')
        movement_type = movement_data.get('movement_type')
        
        if movement_type in ['entry', 'adjustment_increase']:
            cursor.execute('''
                UPDATE products 
                SET stock_actuel = stock_actuel + ?
                WHERE id = ?
            ''', (quantity, product_id))
        elif movement_type in ['exit', 'adjustment_decrease']:
            cursor.execute('''
                UPDATE products 
                SET stock_actuel = stock_actuel - ?
                WHERE id = ?
            ''', (quantity, product_id))
        
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_stock_movements(product_id=None, limit=100):
    """Get stock movements"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    if product_id:
        cursor.execute('''
            SELECT sm.*, p.designation as product_name
            FROM stock_movements sm
            LEFT JOIN products p ON sm.product_id = p.id
            WHERE sm.product_id = ?
            ORDER BY sm.movement_date DESC
            LIMIT ?
        ''', (product_id, limit))
    else:
        cursor.execute('''
            SELECT sm.*, p.designation as product_name
            FROM stock_movements sm
            LEFT JOIN products p ON sm.product_id = p.id
            ORDER BY sm.movement_date DESC
            LIMIT ?
        ''', (limit,))
    
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    conn.close()
    
    return [dict(zip(columns, row)) for row in rows]

# ========== INITIALIZE TABLES ==========

def initialize_additional_tables():
    """Create additional tables needed for full functionality"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Stock movements table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_type TEXT NOT NULL,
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
    
    conn.commit()
    conn.close()
    print("✅ Additional tables initialized!")

if __name__ == "__main__":
    initialize_additional_tables()
