"""
Enhanced Sales Processing Module
Production-ready sales workflow with IMEI tracking, price tiers, and complete business logic
"""

import sqlite3
from datetime import datetime
from tkinter import messagebox
from database import DB_NAME, get_db_connection
from business_operations import (
    get_available_imeis, mark_imei_sold, activate_warranty,
    record_stock_movement, calculate_tva, calculate_retenue_source,
    add_timbre_fiscal, generate_invoice_number, update_client_balance,
    check_client_credit_limit, update_treasury, get_product_price
)


class SalesProcessor:
    """Handle complete sales workflow with all business rules"""
    
    def __init__(self):
        self.cart_items = []
        self.client_id = None
        self.client_name = None
        self.client_type = "retail"  # retail or wholesale
        self.payment_method = "cash"  # cash, bank, cheque, credit
        
    def add_item_to_cart(self, product_id, product_name, barcode, quantity, 
                        imei=None, client_type="retail"):
        """
        Add item to cart with IMEI tracking and price tier selection
        Returns: (success: bool, message: str)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get product details
            cursor.execute("""
                SELECT price, prix_gros, purchase_price, quantity, warranty_months, category 
                FROM stock WHERE id = ?
            """, (product_id,))
            
            result = cursor.fetchone()
            if not result:
                return False, "Produit non trouvé"
            
            # Unpack with default for category if missing in old schemas
            if len(result) == 6:
                retail_price, wholesale_price, purchase_price, stock_qty, warranty_months, category = result
            else:
                retail_price, wholesale_price, purchase_price, stock_qty, warranty_months = result
                category = "Standard"
            
            # Select price based on client type
            unit_price = wholesale_price if client_type == "wholesale" and wholesale_price else retail_price
            
            # Stock Check Logic
            if category == 'PACK':
                # For Packs, check components availability
                cursor.execute("SELECT component_barcode, quantity FROM product_components WHERE pack_barcode = ?", (barcode,))
                components = cursor.fetchall()
                if not components:
                    # If empty pack definition, treat as normal product
                    if quantity > stock_qty: return False, f"Stock Pack insuffisant (Qty: {stock_qty})"
                else:
                    for comp_barcode, comp_qty_needed in components:
                        total_needed = comp_qty_needed * quantity
                        cursor.execute("SELECT product_name, quantity FROM stock WHERE barcode = ?", (comp_barcode,))
                        comp_res = cursor.fetchone()
                        if not comp_res: return False, f"Composant introuvable: {comp_barcode}"
                        c_name, c_qty = comp_res
                        if total_needed > c_qty:
                            return False, f"Stock insuffisant pour composant '{c_name}' (Requis: {total_needed}, Dispo: {c_qty})"
            else:
                # Standard Product
                if quantity > stock_qty:
                    return False, f"Stock insuffisant. Disponible: {stock_qty}"
            
            # For phones, check IMEI availability
            if imei:
                available_imeis = get_available_imeis(product_id)
                if imei not in available_imeis:
                    return False, f"IMEI {imei} non disponible ou déjà vendu"
            
            # Check if item already in cart
            for item in self.cart_items:
                if item['product_id'] == product_id and item.get('imei') == imei:
                    return False, "Produit déjà dans le panier"
            
            # Add to cart
            self.cart_items.append({
                'product_id': product_id,
                'product_name': product_name,
                'barcode': barcode,
                'imei': imei,
                'quantity': quantity,
                'unit_price': unit_price,
                'purchase_price': purchase_price,
                'total': unit_price * quantity,
                'warranty_months': warranty_months,
                'category': category
            })
            
            return True, f"Ajouté: {product_name}" + (f" (IMEI: {imei})" if imei else "")
            
        except Exception as e:
            return False, f"Erreur: {str(e)}"
        finally:
            conn.close()
    
    def remove_item_from_cart(self, index):
        """Remove item from cart by index"""
        if 0 <= index < len(self.cart_items):
            self.cart_items.pop(index)
            return True
        return False
    
    def clear_cart(self):
        """Clear all items from cart"""
        self.cart_items = []
    
    def get_cart_total(self):
        """Calculate cart total"""
        return sum(item['total'] for item in self.cart_items)
    
    def get_cart_summary(self):
        """Get cart summary with TVA"""
        subtotal_ht = self.get_cart_total()
        tva_calc = calculate_tva(subtotal_ht)
        
        return {
            'subtotal_ht': tva_calc['ht'],
            'tva': tva_calc['tva'],
            'subtotal_ttc': tva_calc['ttc'],
            'timbre_fiscal': 1.0 if tva_calc['ttc'] > 1000 else 0.0,
            'total_final': add_timbre_fiscal(tva_calc['ttc'])
        }
    
    def process_sale(self, client_id=None, client_name="Client Passant", 
                    client_type="retail", payment_method="cash",
                    is_b2b=False):
        """
        Process complete sale with all business logic
        Returns: (success: bool, message: str, invoice_number: str)
        """
        if not self.cart_items:
            return False, "Panier vide", None
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Calculate totals
            summary = self.get_cart_summary()
            total_ttc = summary['total_final']
            
            # Check credit limit if credit sale
            if payment_method == "credit" and client_id:
                if not check_client_credit_limit(client_id, total_ttc):
                    return False, "Limite de crédit dépassée", None
            
            # Generate invoice number
            invoice_number = generate_invoice_number()
            sale_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Calculate retenue à la source if B2B
            retenue_info = None
            if is_b2b:
                retenue_info = calculate_retenue_source(total_ttc)
                total_ttc = retenue_info['net_a_payer']
            
            # 1. Create the structured document (Ticket Vente)
            cursor.execute("""
                INSERT INTO sales_documents (doc_type, reference, date, client_name, status, total_ht, total_ttc, mode_reglement, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, ("ticket", invoice_number, sale_date, client_name, "Validé", summary['subtotal_ht'], total_ttc, payment_method, "CAISSE"))
            doc_id = cursor.lastrowid

            # Process each item
            for item in self.cart_items:
                # 2. Insert into sales_lines (FREEZING THE PRICE)
                cursor.execute("""
                    INSERT INTO sales_lines (doc_id, product_ref, designation, quantity, price_unit, purchase_unit, total_line)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (doc_id, item['barcode'], item['product_name'], item['quantity'], item['unit_price'], item['purchase_price'], item['total']))

                # Pack Logic
                if item.get('category') == 'PACK':
                    # Deduct components
                    cursor.execute("SELECT component_barcode, quantity FROM product_components WHERE pack_barcode = ?", (item['barcode'],))
                    components = cursor.fetchall()
                    if components:
                        for c_bar, c_qty in components:
                            needed = c_qty * item['quantity']
                            cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) - ? WHERE barcode = ?", (needed, c_bar))
                    else:
                        # Fallback if empty definition
                        cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) - ? WHERE id = ?", (item['quantity'], item['product_id']))
                else:
                    # Standard Deduction
                    cursor.execute("""
                        UPDATE stock 
                        SET quantity = COALESCE(quantity, 0) - ? 
                        WHERE id = ? AND quantity >= ?
                    """, (item['quantity'], item['product_id'], item['quantity']))
                    
                    if cursor.rowcount == 0:
                        raise Exception(f"Stock insuffisant pour {item['product_name']}")
                
                # Mark IMEI as sold if applicable
                if item.get('imei'):
                    mark_imei_sold(item['imei'], client_id or 0, invoice_number)
                    
                    # Activate warranty
                    if client_id:
                        activate_warranty(
                            imei=item['imei'],
                            product_id=item['product_id'],
                            product_name=item['product_name'],
                            customer_id=client_id,
                            customer_name=client_name,
                            sale_invoice=invoice_number,
                            warranty_months=item['warranty_months']
                        )
                
                # Record stock movement
                record_stock_movement(
                    movement_type="EXIT",
                    product_id=item['product_id'],
                    product_name=item['product_name'],
                    imei=item.get('imei'),
                    quantity=item['quantity'],
                    from_location="Stock Principal",
                    to_location="Vendu",
                    reference_doc=invoice_number,
                    unit_price=item['purchase_price'],
                    user="CAISSE",
                    notes=f"Vente à {client_name}"
                )
                
                # Record sale (legacy compatibility)
                cursor.execute("""
                    INSERT INTO sales (product_barcode, quantity, sale_date)
                    VALUES (?, ?, ?)
                """, (item['barcode'], item['quantity'], sale_date))
            
            # Update treasury based on payment method
            if payment_method == "cash":
                update_treasury("Caisse", total_ttc, "ADD", 
                              invoice_number, f"Vente {invoice_number}")
            elif payment_method == "bank":
                update_treasury("Banque", total_ttc, "ADD",
                              invoice_number, f"Vente {invoice_number}")
            elif payment_method == "credit":
                # Update client balance
                if client_id:
                    update_client_balance(client_id, total_ttc, "ADD")
            
            # Record in caisse table
            cursor.execute("""
                INSERT INTO caisse (date, description, amount, type, payment_method, status)
                VALUES (?, ?, ?, 'income', ?, 'Validé')
            """, (sale_date, f"Vente {invoice_number} - {client_name}", 
                  total_ttc, payment_method))
            
            conn.commit()
            conn.close()
            
            # Clear cart
            self.clear_cart()
            
            return True, f"Vente réussie! Facture: {invoice_number}", invoice_number
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}", None


def get_products_with_imei():
    """Get all products with their available IMEIs"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, product_name, barcode, quantity, price, prix_gros, 
               purchase_price, category, numero_serie
        FROM stock 
        WHERE quantity > 0
        ORDER BY product_name
    """)
    
    products = []
    for row in cursor.fetchall():
        product = dict(row)
        # Get available IMEIs for this product
        if product['numero_serie']:
            product['available_imeis'] = get_available_imeis(product['id'])
        else:
            product['available_imeis'] = []
        products.append(product)
    
    conn.close()
    return products


def search_product_by_barcode(barcode):
    """Search product by barcode with IMEI info"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, product_name, barcode, quantity, price, prix_gros,
               purchase_price, category, numero_serie, warranty_months
        FROM stock 
        WHERE barcode = ? AND quantity > 0
    """, (barcode,))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        product = dict(result)
        if product['numero_serie']:
            product['available_imeis'] = get_available_imeis(product['id'])
        else:
            product['available_imeis'] = []
        return product
    return None


def search_products_by_name(name):
    """Search products by name with IMEI info"""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, product_name, barcode, quantity, price, prix_gros,
               purchase_price, category, numero_serie, warranty_months
        FROM stock 
        WHERE product_name LIKE ? AND quantity > 0
        ORDER BY product_name
    """, (f"%{name}%",))
    
    products = []
    for row in cursor.fetchall():
        product = dict(row)
        if product['numero_serie']:
            product['available_imeis'] = get_available_imeis(product['id'])
        else:
            product['available_imeis'] = []
        products.append(product)
    
    conn.close()
    return products
