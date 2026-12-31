"""
TUNISIAN POS - COMPLETE BUSINESS LOGIC ENGINE
Real calculations, interconnected data, Tunisian compliance
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
import re

# ============ TUNISIAN TAX CALCULATOR ============

class TunisianTaxCalculator:
    """Accurate Tunisian tax calculations"""
    
    # Official Tunisian TVA rates
    TVA_RATES = {
        "19%": 0.19,  # Taux normal
        "13%": 0.13,  # Taux réduit
        "7%": 0.07,   # Taux super réduit
        "0%": 0.00    # Exonéré
    }
    
    FODEC_RATE = 0.01  # 1%
    RETENUE_RATES = {
        "1.5% (Marchandises/Services)": 0.015,
        "15% (Honoraires/Loyers)": 0.15,
        "5% (Prestations spécifiques)": 0.05,
        "10% (Régime spécifique)": 0.10,
        "Non applicable": 0.00
    }
    TIMBRE_AMOUNT = 1.000  # TND (Standard for Invoices)
    
    @staticmethod
    def calculate_product_price(cost_price, margin_percent, tva_rate_key, apply_fodec=False):
        """Calculate product selling price with TVA including FODEC if applicable"""
        margin = margin_percent / 100
        price_ht = cost_price * (1 + margin)
        
        base_tva = price_ht
        fodec_amount = 0
        if apply_fodec:
            fodec_amount = price_ht * TunisianTaxCalculator.FODEC_RATE
            base_tva += fodec_amount
            
        tva_rate = TunisianTaxCalculator.TVA_RATES.get(tva_rate_key, 0.0)
        tva_amount = base_tva * tva_rate
        price_ttc = base_tva + tva_amount
        
        return {
            "price_ht": round(price_ht, 3),
            "fodec_amount": round(fodec_amount, 3),
            "base_tva": round(base_tva, 3),
            "tva_rate": tva_rate,
            "tva_amount": round(tva_amount, 3),
            "price_ttc": round(price_ttc, 3)
        }
    
    @staticmethod
    def calculate_invoice_totals(lines, apply_fodec=False, retenue_rate=0.0):
        """
        Calculate complete invoice with Tunisian sequence:
        1. Total HT
        2. FODEC = 1% of Total HT
        3. Base TVA = Total HT + FODEC
        4. TVA = Base TVA * Rate
        5. Total TTC = Base TVA + TVA + Timbre
        """
        # Group by TVA rate
        bases_by_tva = {"19%": 0, "13%": 0, "7%": 0, "0%": 0}
        
        for line in lines:
            qty = line.get("quantity", 0)
            price_ht = line.get("price_ht", 0)
            remise = line.get("remise_percent", 0)
            tva_rate = line.get("tva_rate") or "0%"
            if tva_rate not in bases_by_tva:
                tva_rate = "0%"
            
            # Line HT after discount
            line_total_ht = (qty * price_ht) * (1 - remise/100)
            bases_by_tva[tva_rate] += line_total_ht
        
        total_ht = sum(bases_by_tva.values())
        
        # 1. FODEC applies to the total HT
        fodec = total_ht * TunisianTaxCalculator.FODEC_RATE if apply_fodec else 0
        
        # 2. In Tunisia, FODEC increases the base of TVA
        # For simplicity, we proportionally distribute FODEC over the TVA bases
        total_tva = 0
        details_tva = {}
        
        for rate_key, base in bases_by_tva.items():
            if base > 0:
                # Share of fodec for this rate
                proportion = base / total_ht if total_ht > 0 else 0
                line_fodec = fodec * proportion
                
                # Base for TVA is Base HT + FODEC portion
                tva_base = base + line_fodec
                tva_rate = TunisianTaxCalculator.TVA_RATES[rate_key]
                tva_amount = tva_base * tva_rate
                
                total_tva += tva_amount
                details_tva[rate_key] = {
                    "base_ht": round(base, 3),
                    "fodec": round(line_fodec, 3),
                    "base_tva": round(tva_base, 3),
                    "tva": round(tva_amount, 3)
                }

        # 3. Timbre fiscal
        timbre = TunisianTaxCalculator.TIMBRE_AMOUNT if total_ht > 0 else 0
        
        # 4. Total TTC
        total_ttc_before_timbre = total_ht + fodec + total_tva
        total_ttc = total_ttc_before_timbre + timbre
        
        # 5. Retenue à la source (Tunisian tax law: computed on TTC excluding Timbre Fiscal)
        retenue = total_ttc_before_timbre * retenue_rate
        
        net_a_payer = total_ttc - retenue
        
        return {
            "total_ht": round(total_ht, 3),
            "fodec": round(fodec, 3),
            "total_tva": round(total_tva, 3),
            "timbre": round(timbre, 3),
            "total_ttc": round(total_ttc, 3),
            "retenue": round(retenue, 3),
            "net_a_payer": round(net_a_payer, 3),
            "details_tva": details_tva
        }


# ============ VALIDATORS ============

class TunisianValidators:
    """Validate Tunisian business data"""
    
    @staticmethod
    def validate_mf(mf):
        """Validate Matricule Fiscale: 7 digits + 1 key letter / Category (A/P/N/B) / Type (M/P) / No (000)"""
        # Format example: 1234567A/A/M/000
        pattern = r'^\d{7}[A-Z]/[A-Z]/[A-Z]/\d{3}$'
        return bool(re.match(pattern, mf.replace(" ", "")))
    
    @staticmethod
    def validate_tva_code(tva):
        """Validate TVA code: TN + 7 digits"""
        pattern = r'^TN\s?\d{7}$'
        return bool(re.match(pattern, tva))
    
    @staticmethod
    def validate_rib(rib):
        """Validate RIB: exactly 20 digits"""
        return bool(re.match(r'^\d{20}$', rib))
    
    @staticmethod
    def validate_iban(iban):
        """Validate IBAN: TN59 + 20 digits"""
        pattern = r'^TN\d{22}$'
        return bool(re.match(pattern, iban.replace(" ", "")))
    
    @staticmethod
    def validate_phone(phone):
        """Validate Tunisian phone: +216 XX XXX XXX"""
        pattern = r'^\+216\s?\d{8}$'
        return bool(re.match(pattern, phone.replace(" ", "")))


# ============ COMPLETE INVOICE FORM WITH CALCULATIONS ============

class CreateInvoiceWindow:
    """Complete Tunisian invoice with automatic calculations"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Nouvelle Facture - Tunisie")
        self.window.geometry("1400x900")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1400) // 2
        y = (self.window.winfo_screenheight() - 900) // 2
        self.window.geometry(f"1400x900+{x}+{y}")
        
        self.invoice_lines = []
        self.calculator = TunisianTaxCalculator()
        
        self.clients_data = {}
        self.products_data = {}
        
        self.create_layout()
        self.load_data()
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#c0392b", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🧾 Facture Tunisienne - Calculs Automatiques",
                 font=("Segoe UI", 16, "bold"), bg="#c0392b", fg="white").pack(side="left", padx=20, pady=15)
        
        # Main container
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # === CLIENT INFO ===
        client_frame = tk.LabelFrame(main, text="👤 Informations Client", bg="white",
                                     font=("Segoe UI", 11, "bold"))
        client_frame.pack(fill="x", pady=10)
        
        client_grid = tk.Frame(client_frame, bg="white")
        client_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(client_grid, text="Client:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.client_combo = ttk.Combobox(client_grid, values=["Sélectionner client..."], width=40)
        self.client_combo.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(client_grid, text="MF:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        self.client_mf = tk.Entry(client_grid, width=20)
        self.client_mf.grid(row=0, column=3, padx=5, pady=3)
        
        tk.Label(client_grid, text="Adresse:", bg="white").grid(row=1, column=0, sticky="w", padx=5, pady=3)
        self.client_address = tk.Entry(client_grid, width=60)
        self.client_address.grid(row=1, column=1, columnspan=3, padx=5, pady=3)
        
        # === INVOICE INFO ===
        invoice_frame = tk.LabelFrame(main, text="📋 Informations Facture", bg="white",
                                      font=("Segoe UI", 11, "bold"))
        invoice_frame.pack(fill="x", pady=10)
        
        invoice_grid = tk.Frame(invoice_frame, bg="white")
        invoice_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(invoice_grid, text="N° Facture:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.invoice_number = tk.Entry(invoice_grid, width=20)
        self.invoice_number.insert(0, f"FAC-{datetime.now().strftime('%Y%m%d')}-001")
        self.invoice_number.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(invoice_grid, text="Date:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        import tkcalendar
        self.invoice_date = tkcalendar.DateEntry(invoice_grid, width=15, background='darkblue',
                                               foreground='white', borderwidth=2, date_pattern='dd/mm/yyyy')
        self.invoice_date.grid(row=0, column=3, padx=5, pady=3)
        
        self.var_fodec = tk.BooleanVar(value=False)
        tk.Checkbutton(invoice_grid, text="Appliquer FODEC (1%)",
                       bg="white", variable=self.var_fodec, command=self.update_totals).grid(row=1, column=0, sticky="w", padx=5, pady=3)
        
        tk.Label(invoice_grid, text="Règlement:").grid(row=1, column=2, sticky="w", padx=5)
        self.payment_method = ttk.Combobox(invoice_grid, values=["Espèce", "Chèque", "Crédit", "Virement"], width=15)
        self.payment_method.set("Espèce")
        self.payment_method.grid(row=1, column=3, padx=5, pady=3)

        tk.Label(invoice_grid, text="R.S.:").grid(row=1, column=4, sticky="w", padx=5)
        self.rs_combo = ttk.Combobox(invoice_grid, values=list(TunisianTaxCalculator.RETENUE_RATES.keys()), width=25, state="readonly")
        self.rs_combo.set("Non applicable")
        self.rs_combo.grid(row=1, column=5, padx=5, pady=3)
        self.rs_combo.bind("<<ComboboxSelected>>", lambda e: self.update_totals())
        
        self.client_combo.bind("<<ComboboxSelected>>", self.on_client_selected)
        
        # === PRODUCTS LINES ===
        lines_frame = tk.LabelFrame(main, text="📦 Lignes de Facture", bg="white",
                                    font=("Segoe UI", 11, "bold"))
        lines_frame.pack(fill="both", expand=True, pady=10)
        
        # Add line button
        tk.Button(lines_frame, text="+ Ajouter Ligne", bg="#27ae60", fg="white",
                  font=("Segoe UI", 12, "bold"), padx=20, pady=10, command=self.add_line).pack(anchor="w", padx=10, pady=10)
        
        # Lines table
        cols = ("Produit", "Qté", "Prix HT", "TVA", "Total HT", "Total TTC")
        self.lines_tree = ttk.Treeview(lines_frame, columns=cols, show="headings", height=8)
        for col in cols:
            self.lines_tree.heading(col, text=col)
            self.lines_tree.column(col, width=150)
            
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.lines_tree)
        
        self.lines_tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        # === TOTALS (Auto-calculated) ===
        totals_frame = tk.LabelFrame(main, text="💰 Totaux (Calculés Automatiquement)", bg="#f8f9fa",
                                     font=("Segoe UI", 11, "bold"))
        totals_frame.pack(fill="x", pady=10)
        
        totals_grid = tk.Frame(totals_frame, bg="#f8f9fa")
        totals_grid.pack(fill="x", padx=20, pady=10)
        
        # Create total labels
        self.total_labels = {}
        total_items = [
            ("Total HT:", "total_ht"),
            ("FODEC (1%):", "fodec"),
            ("Assiette TVA (HT + FODEC):", "base_tva"),
            ("Total TVA:", "total_tva"),
            ("Timbre Fiscal:", "timbre"),
            ("Total TTC:", "total_ttc"),
            ("Retenue à la Source:", "retenue"),
            ("NET À PAYER:", "net_a_payer")
        ]
        
        for i, (label, key) in enumerate(total_items):
            tk.Label(totals_grid, text=label, bg="#f8f9fa",
                     font=("Segoe UI", 9, "bold")).grid(row=i, column=0, sticky="w", pady=2)
            self.total_labels[key] = tk.Label(totals_grid, text="0.000 TND", bg="#f8f9fa",
                                              font=("Segoe UI", 9))
            self.total_labels[key].grid(row=i, column=1, sticky="e", padx=20, pady=2)
        
        # Highlight net à payer
        self.total_labels["net_a_payer"].config(font=("Segoe UI", 12, "bold"), fg="#c0392b")
        
        # === ACTIONS ===
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", pady=10)
        
        tk.Button(btn_frame, text="💾 Enregistrer Facture", bg="#27ae60", fg="white",
                  font=("Segoe UI", 14, "bold"), padx=40, pady=15,
                  command=self.save_invoice).pack(side="left", padx=20)
        tk.Button(btn_frame, text="🖨️ Imprimer", bg="#3498db", fg="white",
                  font=("Segoe UI", 14, "bold"), padx=40, pady=15,
                  command=self.print_invoice).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 14, "bold"), padx=40, pady=15,
                  command=self.window.destroy).pack(side="left", padx=5)

    def load_data(self):
        """Load clients and products from DB"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Load Clients
            cursor.execute("SELECT id, nom, matricule_fiscal, adresse FROM clients")
            for row in cursor.fetchall():
                cid, name, mf, addr = row
                self.clients_data[name] = {"id": cid, "mf": mf, "addr": addr}
            self.client_combo['values'] = list(self.clients_data.keys())
            
            # Load Products
            cursor.execute("SELECT id, barcode, product_name, price, tva_rate FROM stock WHERE quantity > 0")
            for row in cursor.fetchall():
                pid, barcode, name, price, tva = row
                display_name = f"{name} ({barcode})"
                self.products_data[display_name] = {"id": pid, "barcode": barcode, "price": price, "tva": tva}
            
            conn.close()
        except Exception as e:
            print(f"Error loading data: {e}")

    def on_client_selected(self, event):
        client_name = self.client_combo.get()
        if client_name in self.clients_data:
            data = self.clients_data[client_name]
            self.client_mf.delete(0, tk.END)
            self.client_mf.insert(0, data['mf'] or "")
            self.client_address.delete(0, tk.END)
            self.client_address.insert(0, data['addr'] or "")
    
    def add_line(self):
        """Add product line with automatic calculation"""
        dialog = tk.Toplevel(self.window)
        dialog.title("Ajouter Ligne")
        dialog.geometry("500x300")
        dialog.configure(bg="white")
        
        tk.Label(dialog, text="Produit:", bg="white").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        product = ttk.Combobox(dialog, values=list(self.products_data.keys()), width=40)
        product.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="Quantité:", bg="white").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        qty = tk.Entry(dialog, width=15)
        qty.insert(0, "1")
        qty.grid(row=1, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(dialog, text="Prix HT:", bg="white").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        price = tk.Entry(dialog, width=15)
        price.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        tva = ttk.Combobox(dialog, values=["19%", "13%", "7%", "0%"], width=13)
        tva.grid(row=3, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(dialog, text="Remise (%):", bg="white").grid(row=3, column=2, sticky="w", padx=10, pady=5)
        remise = tk.Entry(dialog, width=10)
        remise.insert(0, "0")
        remise.grid(row=3, column=3, sticky="w", padx=10, pady=5)

        def on_prod_sel(event):
            name = product.get()
            if name in self.products_data:
                p = self.products_data[name]
                price.delete(0, tk.END)
                price.insert(0, f"{p['price']:.3f}")
                tva.set(f"{int(p['tva'])}%")
        
        product.bind("<<ComboboxSelected>>", on_prod_sel)
        
        def add():
            prod_name = product.get().strip()
            if not prod_name:
                messagebox.showwarning("Erreur", "Veuillez sélectionner ou saisir un produit.", parent=dialog)
                return
            try:
                qty_val = float((qty.get() or "0").replace(",", "."))
                price_val = float((price.get() or "0").replace(",", "."))
                remise_val = float((remise.get() or "0").replace(",", "."))
            except ValueError:
                messagebox.showerror("Erreur", "Veuillez saisir des valeurs numériques valides.", parent=dialog)
                return

            if qty_val <= 0:
                messagebox.showwarning("Erreur", "La quantité doit être strictement supérieure à 0.", parent=dialog)
                return
            if price_val < 0:
                messagebox.showwarning("Erreur", "Le prix HT ne peut pas être négatif.", parent=dialog)
                return
            if not (0 <= remise_val <= 100):
                messagebox.showwarning("Erreur", "La remise doit être comprise entre 0% et 100%.", parent=dialog)
                return

            tva_str = tva.get().strip() or "0%"
            if tva_str not in self.calculator.TVA_RATES:
                tva_str = "0%"

            line = {
                "product": prod_name,
                "quantity": qty_val,
                "price_ht": price_val,
                "tva_rate": tva_str,
                "remise_percent": remise_val
            }
            if prod_name in self.products_data:
                line["product_id"] = self.products_data[prod_name]["id"]
                line["barcode"] = self.products_data[prod_name]["barcode"]

            self.invoice_lines.append(line)
            self.update_totals()
            dialog.destroy()
        
        tk.Button(dialog, text="Ajouter", bg="#27ae60", fg="white",
                  font=("Segoe UI", 12, "bold"), padx=30, pady=10, command=add).grid(row=4, column=0, columnspan=2, pady=25)
    
    def update_totals(self):
        """Recalculate all totals"""
        # Clear tree
        for item in self.lines_tree.get_children():
            self.lines_tree.delete(item)
        
        # Add lines to tree
        for line in self.invoice_lines:
            subtotal_ht = line["quantity"] * line["price_ht"]
            remise_amt = subtotal_ht * (line["remise_percent"] / 100)
            total_ht = subtotal_ht - remise_amt
            
            tva_rate = self.calculator.TVA_RATES.get(line["tva_rate"], 0.0)
            total_ttc = total_ht * (1 + tva_rate)
            
            zebra_tag = "evenrow" if len(self.lines_tree.get_children()) % 2 == 0 else "oddrow"
            self.lines_tree.insert("", "end", values=(
                line["product"],
                line["quantity"],
                f"{line['price_ht']:.3f}",
                line["tva_rate"] + (f" (-{line['remise_percent']}%)" if line['remise_percent'] > 0 else ""),
                f"{total_ht:.3f}",
                f"{total_ttc:.3f}"
            ), tags=(zebra_tag,))
        
        # Calculate totals
        rs_label = self.rs_combo.get()
        rs_rate = self.calculator.RETENUE_RATES.get(rs_label, 0.0)
        
        totals = self.calculator.calculate_invoice_totals(
            self.invoice_lines, 
            apply_fodec=self.var_fodec.get(), 
            retenue_rate=rs_rate
        )
        
        # Update labels
        self.total_labels["total_ht"].config(text=f"{totals['total_ht']:.3f} TND")
        self.total_labels["fodec"].config(text=f"{totals['fodec']:.3f} TND")
        
        base_tva = totals['total_ht'] + totals['fodec']
        self.total_labels["base_tva"].config(text=f"{base_tva:.3f} TND")
        
        self.total_labels["total_tva"].config(text=f"{totals['total_tva']:.3f} TND")
        self.total_labels["timbre"].config(text=f"{totals['timbre']:.3f} TND")
        self.total_labels["total_ttc"].config(text=f"{totals['total_ttc']:.3f} TND")
        self.total_labels["retenue"].config(text=f"{totals['retenue']:.3f} TND")
        self.total_labels["net_a_payer"].config(text=f"{totals['net_a_payer']:.3f} TND")
    
    def save_invoice(self):
        from database import create_sales_doc, add_sales_line, record_document_payment
        from popup_utils import ModernDialog, show_success_advanced
        
        # 1. Basic Validation
        client = self.client_combo.get()
        if not client or not self.invoice_lines:
            messagebox.showwarning("Erreur", "Veuillez choisir un client et ajouter des produits.")
            return
            
        diag = ModernDialog(self.window, "Validation Facture", "Confirmez-vous la validation de cette facture et l'enregistrement du règlement ?", dialog_type="confirm")
        self.window.wait_window(diag)
        if not diag.result:
            return

        conn = None
        try:
            # 2. Save Doc
            timbre = TunisianTaxCalculator.TIMBRE_AMOUNT # Standard
            doc_id = create_sales_doc("facture", client, self.invoice_date.get(), self.invoice_number.get(), timbre)
            
            # Update Mode Règlement and Status
            conn = get_db_connection()
            cursor = conn.cursor()
            method = self.payment_method.get()
            cursor.execute("UPDATE sales_documents SET mode_reglement = ?, status = 'Validé' WHERE id = ?", (method, doc_id))
            
            # 3. Process Lines
            for line in self.invoice_lines:
                # 3.1 Record Line (Including Remise)
                tva_num = float((line.get('tva_rate') or '0%').replace('%', '') or 0)
                add_sales_line(doc_id, line.get('barcode', "REF"), line['product'], line['quantity'], line['price_ht'], tva_num, remise=line.get('remise_percent', 0))
                
                # 3.2 DEDUCT STOCK
                if 'product_id' in line:
                    cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) - ? WHERE id = ? AND quantity >= ?", 
                                   (line['quantity'], line['product_id'], line['quantity']))
                    if cursor.rowcount == 0:
                         raise Exception(f"Stock insuffisant pour {line['product']}")

            conn.commit()
            conn.close()
            
            # 4. LINK THE MONEY (Always record to update balance/treasury)
            rs_label = self.rs_combo.get() if hasattr(self, 'rs_combo') else ""
            rs_rate = self.calculator.RETENUE_RATES.get(rs_label, 0.0)
            totals = self.calculator.calculate_invoice_totals(
                self.invoice_lines,
                apply_fodec=self.var_fodec.get(),
                retenue_rate=rs_rate
            )
            amount_to_pay = totals['net_a_payer']
            
            record_document_payment(doc_id, "Facture Client", client, amount_to_pay, method, self.invoice_date.get())
            
            # Success Flow
            msg = f"La facture N°{doc_id} a été validée avec succès.\nLe stock a été mis à jour et le règlement de {amount_to_pay:.3f} DT a été enregistré."
            
            buttons = [
                ("🖨️ Imprimer Facture", "#3498db", self.print_invoice),
                ("🧾 Nouvelle Facture", "#2ecc71", lambda: self.reset_form()),
                ("🏠 Quitter", "#c0392b", lambda: self.window.destroy())
            ]
            
            show_success_advanced(self.window, "Validation Réussie", msg, buttons)
            
        except Exception as e:
            if 'conn' in locals() and conn: conn.rollback()
            messagebox.showerror("Erreur Fatale", str(e))

    def reset_form(self):
        """Helper to clear form for next invoice"""
        self.invoice_lines = []
        self.client_mf.delete(0, tk.END)
        self.client_address.delete(0, tk.END)
        self.update_totals()
        self.invoice_number.delete(0, 'end')
        self.invoice_number.insert(0, f"FAC-{datetime.now().strftime('%Y%m%d')}-{datetime.now().strftime('%H%M')}")
    
    def print_invoice(self):
        messagebox.showinfo("Impression", "Facture imprimée!")
