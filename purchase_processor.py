"""
Purchase Processor Module
Complete purchase workflow: orders, receptions with IMEI registration, supplier invoices, payments
"""

import sqlite3
from datetime import datetime, timedelta
from database import DB_NAME, get_db_connection
from business_operations import record_stock_movement, calculate_tva


def generate_purchase_order_number(year=None):
    """Generate sequential purchase order number"""
    if year is None:
        year = datetime.now().year
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT order_number FROM purchase_orders 
        WHERE order_number LIKE ? 
        ORDER BY id DESC LIMIT 1
    """, (f"BC-{year}-%",))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        last_num = int(result[0].split('-')[-1])
        new_num = last_num + 1
    else:
        new_num = 1
    
    return f"BC-{year}-{new_num:04d}"


def generate_reception_number(year=None):
    """Generate sequential reception number"""
    if year is None:
        year = datetime.now().year
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT reception_number FROM purchase_receptions 
        WHERE reception_number LIKE ? 
        ORDER BY id DESC LIMIT 1
    """, (f"REC-{year}-%",))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        last_num = int(result[0].split('-')[-1])
        new_num = last_num + 1
    else:
        new_num = 1
    
    return f"REC-{year}-{new_num:04d}"


class PurchaseOrderManager:
    """Manage purchase orders"""
    
    def __init__(self):
        self.order_lines = []
    
    def create_order(self, supplier_id, supplier_name, expected_delivery_date=None, notes=""):
        """
        Create new purchase order
        Returns: (success, message, order_id)
        """
        if not self.order_lines:
            return False, "Aucun produit dans la commande", None
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Generate order number
            order_number = generate_purchase_order_number()
            order_date = datetime.now().strftime("%Y-%m-%d")
            
            # Calculate totals
            total_ht = sum(line['total'] for line in self.order_lines)
            tva_calc = calculate_tva(total_ht)
            
            # Create order
            cursor.execute("""
                INSERT INTO purchase_orders 
                (order_number, supplier_id, supplier_name, order_date, expected_delivery_date,
                 status, total_ht, total_tva, total_ttc, notes, created_by)
                VALUES (?, ?, ?, ?, ?, 'DRAFT', ?, ?, ?, ?, 'ADMIN')
            """, (order_number, supplier_id, supplier_name, order_date, expected_delivery_date,
                  tva_calc['ht'], tva_calc['tva'], tva_calc['ttc'], notes))
            
            order_id = cursor.lastrowid
            
            # Add order lines
            for line in self.order_lines:
                cursor.execute("""
                    INSERT INTO purchase_order_lines
                    (order_id, product_id, product_name, quantity_ordered, unit_price, total_line)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (order_id, line['product_id'], line['product_name'], 
                      line['quantity'], line['unit_price'], line['total']))
            
            conn.commit()
            conn.close()
            
            # Clear order lines
            self.order_lines = []
            
            return True, f"Commande {order_number} créée", order_id
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}", None
    
    def add_line(self, product_id, product_name, quantity, unit_price):
        """Add product line to order"""
        total = quantity * unit_price
        
        self.order_lines.append({
            'product_id': product_id,
            'product_name': product_name,
            'quantity': quantity,
            'unit_price': unit_price,
            'total': total
        })
        
        return True
    
    def remove_line(self, index):
        """Remove line from order"""
        if 0 <= index < len(self.order_lines):
            self.order_lines.pop(index)
            return True
        return False
    
    def get_order_total(self):
        """Get order total with TVA"""
        total_ht = sum(line['total'] for line in self.order_lines)
        return calculate_tva(total_ht)
    
    def confirm_order(self, order_id):
        """Confirm order (change status from DRAFT to CONFIRMED)"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE purchase_orders 
                SET status = 'CONFIRMED'
                WHERE id = ? AND status = 'DRAFT'
            """, (order_id,))
            
            if cursor.rowcount == 0:
                conn.close()
                return False, "Commande non trouvée ou déjà confirmée"
            
            conn.commit()
            conn.close()
            return True, "Commande confirmée"
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}"


class ReceptionManager:
    """Manage receptions with IMEI registration"""
    
    def __init__(self):
        self.imeis = []  # List of {product_id, product_name, imei, condition}
    
    def create_reception(self, order_id, supplier_id, quality_check="OK", notes=""):
        """
        Create reception from purchase order
        Returns: (success, message, reception_id)
        """
        if not self.imeis:
            return False, "Aucun IMEI enregistré", None
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get order details
            cursor.execute("""
                SELECT supplier_name, status FROM purchase_orders WHERE id = ?
            """, (order_id,))
            
            order = cursor.fetchone()
            if not order:
                conn.close()
                return False, "Commande non trouvée", None
            
            supplier_name, order_status = order
            
            # Generate reception number
            reception_number = generate_reception_number()
            reception_date = datetime.now().strftime("%Y-%m-%d")
            
            # Create reception
            cursor.execute("""
                INSERT INTO purchase_receptions
                (reception_number, order_id, supplier_id, reception_date, received_by,
                 quality_check, notes)
                VALUES (?, ?, ?, ?, 'ADMIN', ?, ?)
            """, (reception_number, order_id, supplier_id, reception_date, quality_check, notes))
            
            reception_id = cursor.lastrowid
            
            # Register IMEIs
            for imei_data in self.imeis:
                # Add IMEI to reception_imeis table
                cursor.execute("""
                    INSERT INTO reception_imeis
                    (reception_id, product_id, product_name, imei, condition)
                    VALUES (?, ?, ?, ?, ?)
                """, (reception_id, imei_data['product_id'], imei_data['product_name'],
                      imei_data['imei'], imei_data.get('condition', 'NEW')))
                
                # Only add to stock if condition is OK/NEW
                if imei_data.get('condition', 'NEW') in ['NEW', 'OK']:
                    # Check if product exists in stock
                    cursor.execute("SELECT id, quantity FROM stock WHERE id = ?", 
                                 (imei_data['product_id'],))
                    stock_result = cursor.fetchone()
                    
                    if stock_result:
                        # Update existing product - add IMEI to stock
                        cursor.execute("""
                            UPDATE stock 
                            SET quantity = quantity + 1,
                                numero_serie = ?
                            WHERE id = ?
                        """, (imei_data['imei'], imei_data['product_id']))
                    
                    # Record stock movement
                    record_stock_movement(
                        movement_type="ENTRY",
                        product_id=imei_data['product_id'],
                        product_name=imei_data['product_name'],
                        imei=imei_data['imei'],
                        quantity=1,
                        from_location=supplier_name,
                        to_location="Stock Principal",
                        reference_doc=reception_number,
                        unit_price=0,  # Will be set from invoice
                        user="ADMIN",
                        notes=f"Réception {reception_number}"
                    )
            
            # Update order lines received quantities
            for imei_data in self.imeis:
                cursor.execute("""
                    UPDATE purchase_order_lines
                    SET quantity_received = quantity_received + 1
                    WHERE order_id = ? AND product_id = ?
                """, (order_id, imei_data['product_id']))
            
            # Update order status
            cursor.execute("""
                SELECT SUM(quantity_ordered), SUM(quantity_received)
                FROM purchase_order_lines
                WHERE order_id = ?
            """, (order_id,))
            
            ordered, received = cursor.fetchone()
            
            if received >= ordered:
                new_status = "RECEIVED"
            elif received > 0:
                new_status = "PARTIAL"
            else:
                new_status = "CONFIRMED"
            
            cursor.execute("""
                UPDATE purchase_orders
                SET status = ?
                WHERE id = ?
            """, (new_status, order_id))
            
            conn.commit()
            conn.close()
            
            # Clear IMEIs
            self.imeis = []
            
            return True, f"Réception {reception_number} créée ({len(self.imeis)} IMEIs)", reception_id
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}", None
    
    def add_imei(self, product_id, product_name, imei, condition="NEW"):
        """Add IMEI to reception"""
        from business_operations import validate_imei_format, check_imei_blacklist
        
        # Validate IMEI format
        if not validate_imei_format(imei):
            return False, "Format IMEI invalide (15 chiffres requis)"
        
        # Check blacklist
        blacklist_check = check_imei_blacklist(imei)
        if blacklist_check["blacklisted"]:
            return False, f"IMEI blacklisté: {blacklist_check['reason']}"
        
        # Check if IMEI already in this reception
        for existing in self.imeis:
            if existing['imei'] == imei:
                return False, "IMEI déjà dans cette réception"
        
        # Check if IMEI exists in database
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM stock WHERE numero_serie = ?", (imei,))
        if cursor.fetchone():
            conn.close()
            return False, "IMEI déjà enregistré dans le stock"
        conn.close()
        
        self.imeis.append({
            'product_id': product_id,
            'product_name': product_name,
            'imei': imei,
            'condition': condition
        })
        
        return True, f"IMEI ajouté: {imei}"
    
    def remove_imei(self, index):
        """Remove IMEI from reception"""
        if 0 <= index < len(self.imeis):
            self.imeis.pop(index)
            return True
        return False


class SupplierInvoiceManager:
    """Manage supplier invoices"""
    
    def create_invoice(self, supplier_id, order_id, supplier_invoice_number, 
                      invoice_date, payment_terms=30):
        """
        Create supplier invoice from order
        Returns: (success, message, invoice_id)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get order details
            cursor.execute("""
                SELECT total_ht, total_tva, total_ttc, supplier_name
                FROM purchase_orders WHERE id = ?
            """, (order_id,))
            
            order = cursor.fetchone()
            if not order:
                conn.close()
                return False, "Commande non trouvée", None
            
            total_ht, total_tva, total_ttc, supplier_name = order
            
            # Calculate due date
            invoice_dt = datetime.strptime(str(invoice_date)[:10], "%Y-%m-%d")
            due_dt = invoice_dt + timedelta(days=payment_terms)
            due_date = due_dt.strftime("%Y-%m-%d")
            
            # Generate internal invoice number
            invoice_number = f"FINV-{datetime.now().year}-{order_id:04d}"
            
            # Create invoice
            cursor.execute("""
                INSERT INTO supplier_invoices
                (invoice_number, supplier_invoice_number, supplier_id, order_id,
                 invoice_date, due_date, total_ht, total_tva, total_ttc, payment_terms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (invoice_number, supplier_invoice_number, supplier_id, order_id,
                  invoice_date, due_date, total_ht, total_tva, total_ttc, payment_terms))
            
            invoice_id = cursor.lastrowid
            
            # Update supplier encours
            cursor.execute("""
                UPDATE fournisseurs
                SET encours = COALESCE(encours, 0) + ?,
                    last_purchase_date = ?
                WHERE id = ?
            """, (total_ttc, invoice_date, supplier_id))
            
            conn.commit()
            conn.close()
            
            return True, f"Facture {invoice_number} créée", invoice_id
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}", None
    
    def pay_invoice(self, invoice_id, payment_amount, payment_method="bank"):
        """
        Record payment to supplier invoice
        Returns: (success, message)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get invoice details
            cursor.execute("""
                SELECT supplier_id, total_ttc, paid_amount, status
                FROM supplier_invoices WHERE id = ?
            """, (invoice_id,))
            
            invoice = cursor.fetchone()
            if not invoice:
                conn.close()
                return False, "Facture non trouvée"
            
            if payment_amount is None or float(payment_amount) <= 0:
                conn.close()
                return False, "Le montant de paiement doit être strictement positif"
            payment_amount = float(payment_amount)
            supplier_id, total_ttc, paid_amount, status = invoice
            total_ttc = float(total_ttc or 0.0)
            paid_amount = float(paid_amount or 0.0)
            
            # Calculate new paid amount
            new_paid_amount = paid_amount + payment_amount
            
            if new_paid_amount > total_ttc:
                conn.close()
                return False, "Montant de paiement dépasse le total"
            
            # Update invoice
            if new_paid_amount >= total_ttc:
                new_status = "PAID"
            elif new_paid_amount > 0:
                new_status = "PARTIAL"
            else:
                new_status = "UNPAID"
            
            cursor.execute("""
                UPDATE supplier_invoices
                SET paid_amount = ?,
                    status = ?
                WHERE id = ?
            """, (new_paid_amount, new_status, invoice_id))
            
            # Update supplier encours
            cursor.execute("""
                UPDATE fournisseurs
                SET encours = COALESCE(encours, 0) - ?
                WHERE id = ?
            """, (payment_amount, supplier_id))
            
            conn.commit()
            conn.close()
            conn = None

            # Update treasury AFTER committing conn to prevent SQLite nested-connection deadlock
            from business_operations import update_treasury
            update_treasury(
                payment_method.capitalize(),
                payment_amount,
                "SUBTRACT",
                f"Invoice-{invoice_id}",
                f"Paiement fournisseur"
            )
            
            return True, f"Paiement de {payment_amount} TND enregistré"
            
        except Exception as e:
            if conn:
                conn.rollback()
                conn.close()
            return False, f"Erreur: {str(e)}"


# Helper functions

def get_pending_orders():
    """Get all pending purchase orders"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM purchase_orders
        WHERE status IN ('DRAFT', 'CONFIRMED', 'PARTIAL')
        ORDER BY order_date DESC
    """)
    
    orders = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return orders


def get_order_details(order_id):
    """Get order with lines"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM purchase_orders WHERE id = ?", (order_id,))
    row = cursor.fetchone()
    order = dict(row) if row else None
    
    if order:
        cursor.execute("""
            SELECT * FROM purchase_order_lines WHERE order_id = ?
        """, (order_id,))
        order['lines'] = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    return order


def get_supplier_encours(supplier_id):
    """Get supplier encours details"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get unpaid invoices
    cursor.execute("""
        SELECT * FROM supplier_invoices
        WHERE supplier_id = ? AND status != 'PAID'
        ORDER BY due_date
    """, (supplier_id,))
    
    invoices = [dict(row) for row in cursor.fetchall()]
    
    # Get total encours
    cursor.execute("SELECT encours FROM fournisseurs WHERE id = ?", (supplier_id,))
    result = cursor.fetchone()
    total_encours = result['encours'] if result else 0
    
    conn.close()
    
    return {
        'total_encours': total_encours,
        'unpaid_invoices': invoices
    }
