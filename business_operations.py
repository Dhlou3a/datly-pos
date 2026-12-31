"""
Business Operations Module
Core business logic for sales, purchases, stock, and treasury operations
Ensures data integrity and proper workflow execution
"""

import sqlite3
from datetime import datetime, timedelta
from database import DB_NAME, get_db_connection

# ==================== STOCK OPERATIONS ====================

def record_stock_movement(movement_type, product_id, product_name, imei=None, quantity=1, 
                         from_location="", to_location="", reference_doc="", 
                         unit_price=0, user="SYSTEM", notes=""):
    """
    Record a stock movement for complete traceability
    movement_type: ENTRY, EXIT, TRANSFER, ADJUSTMENT, RETURN
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        total_value = quantity * unit_price
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        cursor.execute("""
            INSERT INTO stock_movements 
            (movement_type, product_id, product_name, imei, quantity, from_location, 
             to_location, reference_doc, unit_price, total_value, date, user, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (movement_type, product_id, product_name, imei, quantity, from_location,
              to_location, reference_doc, unit_price, total_value, date, user, notes))
        
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_available_imeis(product_id):
    """Get list of available (unsold) IMEIs for a product"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all IMEIs for this product that are not sold
    cursor.execute("""
        SELECT numero_serie FROM stock 
        WHERE id = ? AND numero_serie IS NOT NULL 
        AND sold_to_customer_id IS NULL
    """, (product_id,))
    
    imeis = [row[0] for row in cursor.fetchall()]
    conn.close()
    return imeis


def mark_imei_sold(imei, customer_id, invoice_number):
    """Mark an IMEI as sold and link to customer"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        sale_date = datetime.now().strftime("%Y-%m-%d")
        
        cursor.execute("""
            UPDATE stock 
            SET sold_to_customer_id = ?,
                warranty_start_date = ?
            WHERE numero_serie = ?
        """, (customer_id, sale_date, imei))
        
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_imei_blacklist(imei):
    """Check if IMEI is blacklisted"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT reason, source FROM imei_blacklist WHERE imei = ?", (imei,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return {"blacklisted": True, "reason": result[0], "source": result[1]}
    return {"blacklisted": False}


# ==================== WARRANTY OPERATIONS ====================

def activate_warranty(imei, product_id, product_name, customer_id, customer_name, 
                     sale_invoice, warranty_months=12):
    """Activate warranty for a sold phone"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    sale_date = datetime.now().strftime("%Y-%m-%d")
    warranty_end = (datetime.now() + timedelta(days=warranty_months*30)).strftime("%Y-%m-%d")
    
    try:
        cursor.execute("""
            INSERT INTO warranties 
            (imei, product_id, product_name, customer_id, customer_name, 
             sale_invoice, sale_date, warranty_months, warranty_end_date, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE')
        """, (imei, product_id, product_name, customer_id, customer_name,
              sale_invoice, sale_date, warranty_months, warranty_end))
        
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        # Warranty already exists for this IMEI
        return False
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_warranty_info(imei):
    """Get warranty information for an IMEI"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM warranties WHERE imei = ?
    """, (imei,))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return dict(result)
    return None


# ==================== SALES OPERATIONS ====================

def calculate_tva(montant_ht, tva_rate=0.0):
    """Calculate TVA (Tunisian VAT)"""
    tva = montant_ht * tva_rate
    ttc = montant_ht + tva
    return {
        "ht": round(montant_ht, 3),
        "tva": round(tva, 3),
        "ttc": round(ttc, 3),
        "tva_rate": tva_rate
    }


def calculate_retenue_source(montant_ttc, rate=0.015):
    """Calculate retenue à la source (Tunisian withholding tax)"""
    retenue = montant_ttc * rate
    net_a_payer = montant_ttc - retenue
    return {
        "montant_brut": round(montant_ttc, 3),
        "retenue": round(retenue, 3),
        "net_a_payer": round(net_a_payer, 3),
        "rate": rate
    }


def add_timbre_fiscal(montant_ttc):
    """Add Tunisian fiscal stamp (1.000 TND) to all invoices with montant_ttc > 0"""
    if montant_ttc > 0:
        return montant_ttc + 1.0
    return montant_ttc


def generate_invoice_number(year=None):
    """Generate sequential invoice number"""
    if year is None:
        year = datetime.now().year
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get last invoice number for this year
    cursor.execute("""
        SELECT reference FROM sales_documents 
        WHERE reference LIKE ? 
        ORDER BY id DESC LIMIT 1
    """, (f"FAC-{year}-%",))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        # Extract number and increment
        last_num = int(result[0].split('-')[-1])
        new_num = last_num + 1
    else:
        new_num = 1
    
    return f"FAC-{year}-{new_num:04d}"


# ==================== CLIENT OPERATIONS ====================

def update_client_balance(client_id, amount, operation="ADD"):
    """Update client balance (encours)"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        if operation == "ADD":
            cursor.execute("UPDATE clients SET solde = COALESCE(solde, 0) + ? WHERE id = ?", (amount, client_id))
        else:  # SUBTRACT
            cursor.execute("UPDATE clients SET solde = COALESCE(solde, 0) - ? WHERE id = ?", (amount, client_id))
        
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_client_credit_limit(client_id, new_amount):
    """Check if client can take more credit"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT COALESCE(solde, 0), credit_limit FROM clients WHERE id = ?", (client_id,))
        result = cursor.fetchone()
    except sqlite3.OperationalError:
        cursor.execute("SELECT COALESCE(solde, 0), NULL FROM clients WHERE id = ?", (client_id,))
        result = cursor.fetchone()
    conn.close()
    
    if result:
        current_balance = result[0] or 0.0
        credit_limit = result[1] if result[1] is not None else 10000.0
        if credit_limit > 0 and (current_balance + new_amount) > credit_limit:
            return False
    return True


# ==================== TREASURY OPERATIONS ====================

def update_treasury(account_type, amount, operation="ADD", reference="", notes=""):
    """Update treasury balance (caisse or bank)"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        trans_type = "income" if operation == "ADD" else "expense"
        
        cursor.execute("""
            INSERT INTO caisse (date, description, amount, type, category, payment_method)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (date, notes or reference, amount, trans_type, account_type, account_type))
        
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ==================== PRICE OPERATIONS ====================

def get_product_price(product_id, client_type="retail"):
    """Get product price based on client type"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT price, prix_gros FROM stock WHERE id = ?", (product_id,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        retail_price = result[0]
        wholesale_price = result[1] or retail_price
        
        if client_type == "wholesale":
            return wholesale_price
        return retail_price
    return 0


# ==================== VALIDATION FUNCTIONS ====================

def validate_imei_format(imei):
    """Validate IMEI format (15 digits)"""
    if not imei:
        return False
    # Remove spaces and dashes
    imei_clean = imei.replace(" ", "").replace("-", "")
    return len(imei_clean) == 15 and imei_clean.isdigit()


def validate_matricule_fiscal(matricule):
    """Validate Tunisian matricule fiscal format"""
    if not matricule:
        return False
    # Tunisian MF format: 7 digits / letter / 3 letters / 3 digits
    # Example: 1234567A/B/C/123
    parts = matricule.split('/')
    if len(parts) != 4:
        return False
    
    # Basic validation
    return (len(parts[0]) == 7 and parts[0].isdigit() and
            len(parts[1]) == 1 and parts[1].isalpha() and
            len(parts[2]) == 3 and parts[2].isalpha() and
            len(parts[3]) == 3 and parts[3].isdigit())


def transfer_stock(product_barcode, from_depot_id, to_depot_id, quantity, reference="", notes=""):
    """Atomically transfer stock between two depots in stock_depots."""
    qty = float(quantity or 0)
    if qty <= 0 or from_depot_id == to_depot_id:
        return False, "Quantité invalide ou dépôts identiques"
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(quantity, 0) FROM stock_depots WHERE product_barcode = ? AND depot_id = ?", (product_barcode, from_depot_id))
        row = cursor.fetchone()
        avail = float(row[0] or 0) if row else 0.0
        if avail < qty:
            return False, f"Stock insuffisant dans le dépôt source ({avail} disponible)"
        cursor.execute("UPDATE stock_depots SET quantity = COALESCE(quantity, 0) - ? WHERE product_barcode = ? AND depot_id = ?", (qty, product_barcode, from_depot_id))
        cursor.execute("INSERT OR IGNORE INTO stock_depots (product_barcode, depot_id, quantity) VALUES (?, ?, 0)", (product_barcode, to_depot_id))
        cursor.execute("UPDATE stock_depots SET quantity = COALESCE(quantity, 0) + ? WHERE product_barcode = ? AND depot_id = ?", (qty, product_barcode, to_depot_id))
        conn.commit()
        return True, "Transfert effectué"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()
