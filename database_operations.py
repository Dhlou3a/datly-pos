"""
Database CRUD Operations for Datly Supermarket
Complete implementation with all business logic
"""
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime


def _has_table(cursor, table_name):
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,)
    )
    return cursor.fetchone() is not None


# ========== CLIENT OPERATIONS ==========

def save_client(client_data):
    """Save or update a client"""
    conn = get_db_connection()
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
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM clients WHERE id=?', (client_id,))
        row = cursor.fetchone()
        if row:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, row))
        return None
    finally:
        conn.close()


def get_all_clients(search_term=None):
    """Get all clients with optional search"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if search_term:
            cursor.execute('''
                SELECT * FROM clients 
                WHERE nom LIKE ? OR matricule_fiscal LIKE ? OR telephone LIKE ?
                ORDER BY nom
                LIMIT 2000
            ''', (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%'))
        else:
            cursor.execute('SELECT * FROM clients ORDER BY nom LIMIT 2000')
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    finally:
        conn.close()


def delete_client(client_id):
    """Delete a client (blocks if client has unpaid balance)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('SELECT COALESCE(solde, 0) FROM clients WHERE id=?', (client_id,))
        row = cursor.fetchone()
        if row and abs(float(row[0] or 0)) > 0.001:
            raise ValueError(f"Impossible de supprimer ce client : solde impayé ({float(row[0]):.3f} DT).")
        cursor.execute('DELETE FROM clients WHERE id=?', (client_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ========== PRODUCT OPERATIONS ==========

def save_product(product_data):
    """Save or update a product (maps to stock table if products table does not exist)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        if _has_table(cursor, 'products'):
            if 'id' in product_data and product_data['id']:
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
        else:
            # Fallback to stock table
            if 'id' in product_data and product_data['id']:
                cursor.execute('''
                    UPDATE stock SET
                        barcode=?, product_name=?, category=?, purchase_price=?,
                        tva_rate=?, price=?, quantity=?, seuil=?
                    WHERE id=?
                ''', (
                    product_data.get('code') or product_data.get('barcode'),
                    product_data.get('designation') or product_data.get('product_name', ''),
                    product_data.get('famille') or product_data.get('category'),
                    product_data.get('prix_achat', 0),
                    product_data.get('tva_rate', 19),
                    product_data.get('prix_vente_ttc', product_data.get('price', 0)),
                    product_data.get('stock_actuel', product_data.get('quantity', 0)),
                    product_data.get('stock_min', product_data.get('seuil', 0)),
                    product_data['id']
                ))
                product_id = product_data['id']
            else:
                cursor.execute('''
                    INSERT INTO stock (
                        barcode, product_name, category, purchase_price,
                        tva_rate, price, quantity, seuil
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    product_data.get('code') or product_data.get('barcode'),
                    product_data.get('designation') or product_data.get('product_name', ''),
                    product_data.get('famille') or product_data.get('category'),
                    product_data.get('prix_achat', 0),
                    product_data.get('tva_rate', 19),
                    product_data.get('prix_vente_ttc', product_data.get('price', 0)),
                    product_data.get('stock_actuel', product_data.get('quantity', 0)),
                    product_data.get('stock_min', product_data.get('seuil', 0))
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
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if _has_table(cursor, 'products'):
            cursor.execute('SELECT * FROM products WHERE id=?', (product_id,))
        else:
            cursor.execute('''
                SELECT id, barcode as code, product_name as designation,
                       category as famille, purchase_price as prix_achat,
                       tva_rate, price as prix_vente_ttc,
                       quantity as stock_actuel, seuil as stock_min
                FROM stock WHERE id=?
            ''', (product_id,))
        row = cursor.fetchone()
        if row:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, row))
        return None
    finally:
        conn.close()


def get_all_products(search_term=None):
    """Get all products with optional search"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if _has_table(cursor, 'products'):
            if search_term:
                cursor.execute('''
                    SELECT * FROM products 
                    WHERE designation LIKE ? OR code LIKE ?
                    ORDER BY designation
                ''', (f'%{search_term}%', f'%{search_term}%'))
            else:
                cursor.execute('SELECT * FROM products ORDER BY designation')
        else:
            if search_term:
                cursor.execute('''
                    SELECT id, barcode as code, product_name as designation,
                           category as famille, purchase_price as prix_achat,
                           tva_rate, price as prix_vente_ttc,
                           quantity as stock_actuel, seuil as stock_min
                    FROM stock
                    WHERE product_name LIKE ? OR barcode LIKE ?
                    ORDER BY product_name
                ''', (f'%{search_term}%', f'%{search_term}%'))
            else:
                cursor.execute('''
                    SELECT id, barcode as code, product_name as designation,
                           category as famille, purchase_price as prix_achat,
                           tva_rate, price as prix_vente_ttc,
                           quantity as stock_actuel, seuil as stock_min
                    FROM stock
                    ORDER BY product_name
                ''')
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    finally:
        conn.close()


def delete_product(product_id):
    """Delete a product"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        table = 'products' if _has_table(cursor, 'products') else 'stock'
        cursor.execute(f'DELETE FROM {table} WHERE id=?', (product_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ========== STOCK MOVEMENT OPERATIONS ==========

def add_stock_movement(movement_data):
    """Add a stock movement and update stock levels atomically."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        product_id = movement_data.get('product_id')
        quantity = movement_data.get('quantity')
        movement_type = movement_data.get('movement_type')
        warehouse_from = movement_data.get('warehouse_from')
        warehouse_to = movement_data.get('warehouse_to')

        if quantity is None or float(quantity) <= 0:
            raise ValueError("La quantité du mouvement doit être strictement positive.")
        quantity = float(quantity)

        has_products = _has_table(cursor, 'products')
        table_name = 'products' if has_products else 'stock'
        qty_col = 'stock_actuel' if has_products else 'quantity'

        # Validate product existence and non-negative resulting stock before inserting
        if movement_type in ['exit', 'adjustment_decrease']:
            cursor.execute(f'SELECT {qty_col} FROM {table_name} WHERE id = ?', (product_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError(f"Produit introuvable (id={product_id}).")
            current_qty = float(row[0] or 0)
            if current_qty - quantity < 0:
                raise ValueError(
                    f"Stock insuffisant ({current_qty} disponible, {quantity} demandé)."
                )
        elif movement_type == 'transfer':
            if not warehouse_from or not warehouse_to or warehouse_from == warehouse_to:
                raise ValueError("Le transfert nécessite deux dépôts distincts (source et destination).")

        # Insert movement record and capture its ID immediately
        cursor.execute('''
            INSERT INTO stock_movements (
                movement_type, product_id, quantity, warehouse_from,
                warehouse_to, reference, reason, user_id, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            movement_type,
            product_id,
            quantity,
            warehouse_from,
            warehouse_to,
            movement_data.get('reference'),
            movement_data.get('reason'),
            movement_data.get('user_id'),
            movement_data.get('notes')
        ))
        movement_id = cursor.lastrowid
        
        # Update product stock
        if movement_type in ['entry', 'adjustment_increase']:
            cursor.execute(f'''
                UPDATE {table_name}
                SET {qty_col} = {qty_col} + ?
                WHERE id = ?
            ''', (quantity, product_id))
        elif movement_type in ['exit', 'adjustment_decrease']:
            cursor.execute(f'''
                UPDATE {table_name}
                SET {qty_col} = {qty_col} - ?
                WHERE id = ?
            ''', (quantity, product_id))
        elif movement_type == 'transfer':
            # Update depot-level quantities if depots/stock_depots exist and product has a barcode
            if _has_table(cursor, 'depots') and _has_table(cursor, 'stock_depots') and not has_products:
                cursor.execute('SELECT barcode FROM stock WHERE id = ?', (product_id,))
                prow = cursor.fetchone()
                barcode = prow[0] if prow else None
                if barcode:
                    cursor.execute('SELECT id FROM depots WHERE name = ? OR code = ?', (warehouse_from, warehouse_from))
                    src = cursor.fetchone()
                    cursor.execute('SELECT id FROM depots WHERE name = ? OR code = ?', (warehouse_to, warehouse_to))
                    dst = cursor.fetchone()
                    if src and dst:
                        cursor.execute(
                            'SELECT quantity FROM stock_depots WHERE product_barcode = ? AND depot_id = ?',
                            (barcode, src[0])
                        )
                        srow = cursor.fetchone()
                        src_qty = float(srow[0] or 0) if srow else 0.0
                        if src_qty - quantity < 0:
                            raise ValueError(
                                f"Stock insuffisant dans le dépôt source ({src_qty} disponible, {quantity} demandé)."
                            )
                        cursor.execute(
                            'UPDATE stock_depots SET quantity = COALESCE(quantity, 0) - ? WHERE product_barcode = ? AND depot_id = ?',
                            (quantity, barcode, src[0])
                        )
                        cursor.execute('''
                            INSERT INTO stock_depots (product_barcode, depot_id, quantity)
                            VALUES (?, ?, ?)
                            ON CONFLICT(product_barcode, depot_id)
                            DO UPDATE SET quantity = quantity + excluded.quantity
                        ''', (barcode, dst[0], quantity))
        
        conn.commit()
        return movement_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def get_stock_movements(product_id=None, limit=100):
    """Get stock movements"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        has_products = _has_table(cursor, 'products')
        if has_products:
            join_sql = "LEFT JOIN products p ON sm.product_id = p.id"
            name_expr = "p.designation as product_name"
        else:
            join_sql = "LEFT JOIN stock p ON sm.product_id = p.id"
            name_expr = "p.product_name as product_name"

        if product_id:
            cursor.execute(f'''
                SELECT sm.*, {name_expr}
                FROM stock_movements sm
                {join_sql}
                WHERE sm.product_id = ?
                ORDER BY sm.movement_date DESC
                LIMIT ?
            ''', (product_id, limit))
        else:
            cursor.execute(f'''
                SELECT sm.*, {name_expr}
                FROM stock_movements sm
                {join_sql}
                ORDER BY sm.movement_date DESC
                LIMIT ?
            ''', (limit,))
        
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in rows]
    finally:
        conn.close()


# ========== INITIALIZE TABLES ==========

def initialize_additional_tables():
    """Create additional tables needed for full functionality"""
    conn = get_db_connection()
    try:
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
                notes TEXT
            )
        ''')
        
        conn.commit()
        print("✅ Additional tables initialized!")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    initialize_additional_tables()
