
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection
from gui_utils import add_placeholder_rows, clear_treeview
from database_operations import add_stock_movement
# Tunisian Compliance Features
from tunisian_compliance_helper import TunisianComplianceHelper
from rs_certificate_generator import RSCertificateViewerWindow

class PurchaseInvoiceWindow:
    def __init__(self, parent, doc_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Facture Achat (Tunisie Standards)")
        self.window.geometry("1500x950")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa") # Professional light gray
        self.doc_id = doc_id
        
        # Initialize compliance helper
        self.compliance = TunisianComplianceHelper()
        self.rs_certificate_number = None
        self.imported_bl_refs = set()
        self.imported_bl_total = 0.0
        
        self.setup_styles()
        self.create_layout()
        
        if doc_id:
            self.load_data(doc_id)
        else:
            self.init_new()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        # Custom styles for badges
        style = ttk.Style(self.window)
        style.configure("Paid.TLabel", background="#27ae60", foreground="white", padding=5)
        style.configure("Unpaid.TLabel", background="#c0392b", foreground="white", padding=5)

    def create_layout(self):
        from table_styling import create_styled_table
        
        # === 1. TOP HEADER ===
        header_frame = tk.Frame(self.window, bg="white", padx=20, pady=15, relief="raised", bd=1)
        header_frame.pack(side="top", fill="x")

        # === 2. BOTTOM ACTION BAR ===
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        
        btn_style = {"bg": "#95a5a6", "fg": "white", "font": ("Segoe UI", 9, "bold"), "relief": "flat", "padx": 15, "pady": 5}
        tk.Button(action_bar, text="Fermer", command=self.window.destroy, **btn_style).pack(side="right", padx=10, pady=10)
        
        btn_style['bg'] = "#8e44ad"
        tk.Button(action_bar, text="📒 Comptabiliser", command=self.comptabiliser, **btn_style).pack(side="right", padx=10)
        
        self.btn_validate = tk.Button(action_bar, text="✅ Valider Facture", command=self.validate_doc, bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=15, pady=5)
        self.btn_validate.pack(side="right", padx=10)
        
        btn_style['bg'] = "#7f8c8d"
        tk.Button(action_bar, text="🖨 Certificat R.S.", command=self.print_rs_certificate, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#f39c12"
        tk.Button(action_bar, text="📜 Imprimer", command=lambda: messagebox.showinfo("Info","Impression...", parent=self.window), **btn_style).pack(side="right", padx=10)

        # === 3. MAIN CONTAINER ===
        main_frame = tk.Frame(self.window, bg="#f5f6fa")
        main_frame.pack(fill="both", expand=True)

        # Header Content
        tk.Label(header_frame, text="🧾 FACTURE ACHAT", font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0,10))
        
        fields = [
            ("N° Interne:", "reference", 1, 0),
            ("N° Facture Frs:", "supplier_ref", 1, 2),
            ("Fournisseur:", "supplier", 1, 4),
            ("Date Facture:", "date", 2, 0),
            ("Échéance:", "deadline", 2, 2),
            ("Mode Paiement:", "payment_method", 2, 4)
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=5, padx=(0,5))
            
            if key == "supplier":
                self.cb_supplier = ttk.Combobox(header_frame, width=30, state="readonly") 
                conn = None
                try:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale")
                    suppliers = [row[0] for row in cursor.fetchall()]
                    self.cb_supplier['values'] = suppliers
                    conn.close()
                except Exception:
                    self.cb_supplier['values'] = []
                finally:
                    if conn:
                        try: conn.close()
                        except Exception: pass
                self.cb_supplier.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "payment_method":
                self.cb_pay_method = ttk.Combobox(header_frame, values=["Espèce", "Chèque", "Virement", "Traite"], width=20, state="readonly")
                self.cb_pay_method.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key in ["date", "deadline"]:
                entry = tkcalendar.DateEntry(header_frame, width=18, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1, width=20)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry

        # Status Badge
        self.lbl_status = tk.Label(header_frame, text="BROUILLON", font=("Segoe UI", 10, "bold"), bg="#f1c40f", fg="white", padx=10, pady=2)
        self.lbl_status.place(relx=0.95, rely=0.1, anchor="ne")

        # TOOLBAR
        toolbar = tk.Frame(main_frame, bg="#f5f6fa", pady=5)
        toolbar.pack(fill="x", padx=10)
        
        tk.Button(toolbar, text="📥 Importer BLs", bg="#3498db", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=15, command=self.import_bl_dialog).pack(side="left")
        tk.Button(toolbar, text="➕ Ajouter Ligne", bg="#bdc3c7", fg="black", relief="flat", padx=10, command=self.add_line_dialog).pack(side="left", padx=10)
        tk.Button(toolbar, text="❌ Supprimer", bg="#e74c3c", fg="white", relief="flat", padx=10, command=self.delete_line).pack(side="left", padx=5)

        # GRID
        grid_frame = tk.Frame(main_frame, bg="white", padx=10, pady=10)
        grid_frame.pack(fill="both", expand=True, padx=10)
        
        cols = ("Ref", "Désignation", "Qté", "P.U. HT", "Remise %", "Montant HT", "TVA %", "Montant TVA", "Total TTC")
        widths = [100, 300, 60, 80, 70, 90, 60, 90, 100]
        
        self.tree, vsb, hsb, container = create_styled_table(grid_frame, cols, widths)
        container.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self.on_item_double_click)

        # FOOTER
        footer_frame = tk.Frame(main_frame, bg="white", padx=20, pady=15, relief="raised")
        footer_frame.pack(side="bottom", fill="x")
        
        # Financial Details
        left_foot = tk.LabelFrame(footer_frame, text="Paramètres Fiscaux", bg="white", font=("Segoe UI", 9, "bold"), padx=10, pady=5)
        left_foot.pack(side="left", fill="y", padx=(0,20))
        
        self.var_fodec = tk.BooleanVar()
        tk.Checkbutton(left_foot, text="Appliquer FODEC (1%)", variable=self.var_fodec, bg="white", command=self.recalculate_totals).pack(anchor="w")
        
        self.var_rs = tk.BooleanVar()
        tk.Checkbutton(left_foot, text="Retenue à la Source (R.S)", variable=self.var_rs, bg="white", command=self.recalculate_totals).pack(anchor="w")
        
        self.ent_rs_rate = tk.Entry(left_foot, width=5)
        self.ent_rs_rate.insert(0, "1.5")
        self.ent_rs_rate.pack(anchor="w", padx=20)
        self.ent_rs_rate.bind("<FocusOut>", lambda e: self.recalculate_totals())

        mid_foot = tk.LabelFrame(footer_frame, text="Répartition TVA", bg="white", padx=10, pady=5)
        mid_foot.pack(side="left", fill="y", padx=20)
        
        tva_cols = ("Taux", "Base", "Impôt")
        tva_widths = [50, 80, 80]
        self.tree_tva, vsb_tva, hsb_tva, tva_container = create_styled_table(mid_foot, tva_cols, tva_widths, height=4)
        tva_container.pack(fill="both", expand=True)

        # Totals
        right_foot = tk.Frame(footer_frame, bg="white")
        right_foot.pack(side="right")
        
        self.lbl_tot_brut = self.add_summary_row(right_foot, "Total Brut HT:", "0.000", 0)
        self.lbl_tot_rem = self.add_summary_row(right_foot, "Total Remise:", "0.000", 1)
        self.lbl_net_ht = self.add_summary_row(right_foot, "TOTAL NET HT:", "0.000", 2, font_size=11, color="black")
        self.lbl_fodec = self.add_summary_row(right_foot, "Fodec (1%):", "0.000", 3)
        self.lbl_tot_tva = self.add_summary_row(right_foot, "Total TVA:", "0.000", 4)
        self.lbl_timbre = self.add_summary_row(right_foot, "Timbre Fiscal:", "1.000", 5)
        tk.Frame(right_foot, height=1, bg="#bdc3c7").grid(row=6, column=0, columnspan=2, sticky="ew", pady=5)
        self.lbl_ttc = self.add_summary_row(right_foot, "TOTAL TTC:", "0.000", 7, "#2980b9", 12)
        self.lbl_rs_amount = self.add_summary_row(right_foot, "R.S (-):", "0.000", 8, "#e74c3c")
        tk.Frame(right_foot, height=2, bg="#27ae60").grid(row=9, column=0, columnspan=2, sticky="ew", pady=5)
        self.lbl_net_payer = self.add_summary_row(right_foot, "NET À PAYER:", "0.000", 10, "#27ae60", 16)

        if self.doc_id:
             self.add_audit_tab()

    def add_audit_tab(self):
         pass

    def add_summary_row(self, parent, label, value, r, color="#2c3e50", font_size=10):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white", fg="#7f8c8d").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=f"{value} DT", font=("Segoe UI", font_size, "bold"), bg="white", fg=color)
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def on_item_double_click(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        item = sel[0]
        values = list(self.tree.item(item, "values"))
        
        d = tk.Toplevel(self.window)
        d.title("Modifier Ligne")
        d.geometry("400x320")
        
        tk.Label(d, text="P.U. HT:").pack(pady=5)
        ent_price = tk.Entry(d)
        ent_price.insert(0, values[3])
        ent_price.pack()
        
        tk.Label(d, text="Remise %:").pack(pady=5)
        ent_rem = tk.Entry(d)
        ent_rem.insert(0, values[4])
        ent_rem.pack()
        
        tk.Label(d, text="TVA %:").pack(pady=5)
        cb_tva = ttk.Combobox(d, values=["0.0", "7.0", "13.0", "19.0"])
        cb_tva.set(values[6])
        cb_tva.pack()
        
        def save():
            qty = float(values[2] or 0)
            pu = float((ent_price.get() or "0").strip().replace(",", "."))
            rem_pct = float((ent_rem.get() or "0").strip().replace(",", "."))
            tva_pct = float((cb_tva.get() or "0").strip().replace(",", "."))
            brut = qty * pu
            net_ht = brut - (brut * (rem_pct / 100.0))
            tva_val = net_ht * (tva_pct / 100.0)
            ttc_val = net_ht + tva_val

            values[3] = f"{pu:.3f}"
            values[4] = f"{rem_pct:g}"
            values[5] = f"{net_ht:.3f}"
            values[6] = f"{tva_pct:g}"
            values[7] = f"{tva_val:.3f}"
            values[8] = f"{ttc_val:.3f}"
            self.tree.item(item, values=values)
            self.recalculate_totals()
            d.destroy()
            
        tk.Button(d, text="Valider", command=save, bg="#27ae60", fg="white", padx=20).pack(pady=15)

    def init_new(self):
        try:
            from invoice_numbering import get_next_invoice_number
            invoice_number = get_next_invoice_number("facture_achat")
            self.entries['reference'].insert(0, invoice_number)
        except Exception:
            self.entries['reference'].insert(0, f"FC-{datetime.now().strftime('%Y%m%d-%H%M')}")

    def import_bl_dialog(self):
        d = tk.Toplevel(self.window)
        d.title("Importer Bons de Livraison")
        d.geometry("800x500")
        
        supplier = self.cb_supplier.get()
        cols = ("Date", "Référence", "Total TTC")
        tree = ttk.Treeview(d, columns=cols, show="headings", selectmode="extended")
        for c in cols: 
            tree.heading(c, text=c)
            tree.column(c, width=150 if c != "Référence" else 300)
        tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        conn = get_db_connection()
        c = conn.cursor()
        # Use more flexible patterns to match 'Réception' and 'Livraison' with/without accents
        query = """
            SELECT doc_date, reference, total_ttc FROM purchase_documents 
            WHERE (doc_type LIKE '%R%ception%' OR doc_type LIKE '%Livraison%')
        """
        params = ()
        if supplier:
            query += " AND supplier_name=?"
            params = (supplier,)
        query += " ORDER BY doc_date DESC"
        c.execute(query, params)
        for r in c.fetchall():
            tree.insert("", "end", values=r)
        conn.close()
        
        def import_selected():
            conn = None
            try:
                selection = tree.selection()
                if not selection: 
                    messagebox.showwarning("Attention", "Veuillez sélectionner au moins un document.", parent=d)
                    return
                    
                conn = get_db_connection()
                c = conn.cursor()
                
                # We append to existing lines or clear? 
                # User usually wants to combine multiple BLs into one Facture.
                # Let's NOT clear, so they can import multiple times.
                
                for item_id in selection:
                    row_vals = tree.item(item_id, "values")
                    ref = row_vals[1]
                    
                    # Get doc id and supplier safely
                    c.execute("SELECT id, supplier_name, total_ttc FROM purchase_documents WHERE reference=?", (ref,))
                    doc_row = c.fetchone()
                    if not doc_row: continue
                    doc_id, bl_supplier, bl_total_ttc = doc_row[0], doc_row[1], float(doc_row[2] or 0)
                    if ref in self.imported_bl_refs:
                        continue
                    self.imported_bl_refs.add(ref)
                    self.imported_bl_total += bl_total_ttc
                    
                    # Auto-set supplier if not set
                    if not self.cb_supplier.get() and bl_supplier:
                         self.cb_supplier.set(bl_supplier)
                    
                    # Get lines
                    c.execute("SELECT product_ref, designation, quantity, price_ht, tva_rate FROM purchase_document_lines WHERE doc_id=?", (doc_id,))
                    lines = c.fetchall()
                    
                    for i, r in enumerate(lines):
                        try:
                            # Safely convert to float, defaulting to 0 if invalid
                            qty_val = r[2] if r[2] is not None else 0
                            pu_val = r[3] if r[3] is not None else 0
                            tva_rate_val = r[4] if r[4] is not None else 0
                            
                            qty = float(qty_val)
                            pu = float(pu_val)
                            tva_rate = float(tva_rate_val)
                            
                            ht = qty * pu
                            tva_val = ht * (tva_rate/100)
                            ttc = ht + tva_val
                            
                            idx = len(self.tree.get_children())
                            tag = "evenrow" if idx % 2 == 0 else "oddrow"
                            
                            self.tree.insert("", "end", values=(
                                str(r[0]), str(r[1]), f"{qty}", f"{pu:.3f}", "0", 
                                f"{ht:.3f}", f"{tva_rate}", f"{tva_val:.3f}", f"{ttc:.3f}"
                            ), tags=(tag,))
                        except Exception as line_err:
                            print(f"Error importing line {r}: {line_err}")
                            continue
                            
                conn.close()
                self.recalculate_totals()
                d.destroy()
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur d'importation", f"Une erreur est survenue lors de l'importation: {str(e)}", parent=d)
                if 'conn' in locals(): conn.close()
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        tk.Button(d, text="📥 Importer", bg="#27ae60", fg="white", command=import_selected).pack(pady=10)

    def add_line_dialog(self):
        d = tk.Toplevel(self.window)
        d.title("Ajouter Article")
        d.geometry("500x400")
        tk.Label(d, text="Rechercher (Nom ou Code):").pack(pady=5)
        ent_search = tk.Entry(d)
        ent_search.pack(fill="x", padx=20)
        listbox = tk.Listbox(d)
        listbox.pack(fill="both", expand=True, padx=20, pady=5)
        
        def search(e=None):
            listbox.delete(0, tk.END)
            conn = get_db_connection()
            cursor = conn.cursor()
            q = f"%{ent_search.get()}%"
            cursor.execute("SELECT barcode, product_name, purchase_price, tva_rate FROM stock WHERE product_name LIKE ? OR barcode LIKE ?", (q, q))
            for r in cursor.fetchall():
                listbox.insert("end", f"{r[0]} | {r[1]} | {r[2]} | {r[3]}%")
            conn.close()
        
        ent_search.bind("<KeyRelease>", search)
        
        def add():
            sel = listbox.curselection()
            if not sel: return
            text = listbox.get(sel[0])
            ref, name, price, tva = [x.strip().replace("%","") for x in text.split("|")]
            pu = float(price or 0)
            tva_rate = float(tva or 0)
            ht = pu
            tva_val = ht * (tva_rate / 100.0)
            ttc = ht + tva_val
            self.tree.insert("", "end", values=(
                ref, name, "1", f"{pu:.3f}", "0",
                f"{ht:.3f}", f"{tva_rate:g}", f"{tva_val:.3f}", f"{ttc:.3f}"
            ))
            self.recalculate_totals()
            d.destroy()
            
        tk.Button(d, text="Ajouter", command=add, bg="#2ecc71", fg="white").pack(pady=10)
        search()

    def delete_line(self):
        s = self.tree.selection()
        for x in s: self.tree.delete(x)
        self.recalculate_totals()

    def recalculate_totals(self):
        tot_ht, tot_rem, tot_tva = 0, 0, 0
        tva_analysis = {}
        for item in self.tree.get_children():
            v = self.tree.item(item, "values")
            qty, pu, rem_pct, tva_pct = float(v[2]), float(v[3]), float(v[4]), float(v[6])
            brut = qty * pu
            rem_val = brut * (rem_pct/100)
            net = brut - rem_val
            tva_val = net * (tva_pct/100)
            tot_ht += net
            tot_rem += rem_val
            tot_tva += tva_val
            if tva_pct not in tva_analysis: tva_analysis[tva_pct] = 0
            tva_analysis[tva_pct] += net

        fodec = tot_ht * 0.01 if self.var_fodec.get() else 0
        try:
            from database import get_setting
            timbre = float(get_setting('timbre_fiscal', 1.000) or 1.000)
        except Exception:
            timbre = 1.000
        ttc = tot_ht + tot_tva + fodec + timbre
        try:
            rs_rate = float((self.ent_rs_rate.get() or "0").strip().replace(',', '.'))
        except ValueError:
            rs_rate = 0.0
        rs_val = ttc * (rs_rate / 100.0) if self.var_rs.get() else 0.0
        net_payer = ttc - rs_val

        self.lbl_tot_brut.config(text=f"{tot_ht+tot_rem:.3f} DT")
        self.lbl_tot_rem.config(text=f"{tot_rem:.3f} DT")
        self.lbl_net_ht.config(text=f"{tot_ht:.3f} DT")
        self.lbl_fodec.config(text=f"{fodec:.3f} DT")
        self.lbl_tot_tva.config(text=f"{tot_tva:.3f} DT")
        self.lbl_timbre.config(text=f"{timbre:.3f} DT")
        self.lbl_ttc.config(text=f"{ttc:.3f} DT")
        self.lbl_rs_amount.config(text=f"{rs_val:.3f} DT")
        self.lbl_net_payer.config(text=f"{net_payer:.3f} DT")
        
        clear_treeview(self.tree_tva)
        for i, (rate, base) in enumerate(tva_analysis.items()):
            self.tree_tva.insert("", "end", values=(f"{rate}%", f"{base:.3f}", f"{base*(rate/100):.3f}"))

    def validate_doc(self):
        supplier = self.cb_supplier.get()
        if not supplier: 
             messagebox.showerror("Fournisseur Manquant", "Veuillez sélectionner un fournisseur avant de valider la facture.", parent=self.window)
             return
             
        # Check if there are items
        if not self.tree.get_children():
             messagebox.showwarning("Facture Vide", "Vous ne pouvez pas valider une facture sans articles.", parent=self.window)
             return
             
        net_pay = float(self.lbl_net_payer.cget("text").split(" ")[0])
        ref = self.entries['reference'].get()
        doc_date = self.entries['date'].get_date().strftime("%Y-%m-%d")
        
        conn = None
        try:
             conn = get_db_connection()
             c = conn.cursor()
             
             # 1. Save Document Header
             c.execute("""
                INSERT INTO purchase_documents (
                    doc_type, reference, doc_date, supplier_name, status, 
                    total_ht, total_tva, total_ttc, amount_paid, amount_remaining, 
                    mode_reglement, created_by, created_at, tiers_name
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
             """, (
                'Facture', ref, doc_date, supplier, 'Validé',
                float(self.lbl_net_ht.cget("text").split(" ")[0]),
                float(self.lbl_tot_tva.cget("text").split(" ")[0]),
                float(self.lbl_ttc.cget("text").split(" ")[0]),
                0, net_pay, # amount_paid, amount_remaining
                self.cb_pay_method.get(), 'Admin', datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                supplier
             ))
             
             doc_id = c.lastrowid
             
             # 2. Save Document Lines
             for item in self.tree.get_children():
                 vals = self.tree.item(item, "values")
                 # cols: ("Ref", "Désignation", "Qté", "P.U. HT", "Remise %", "Montant HT", "TVA %", "Montant TVA", "Total TTC")
                 c.execute("""
                    INSERT INTO purchase_document_lines (
                        doc_id, product_ref, designation, quantity, price_ht, 
                        tva_rate, amount_ht, amount_ttc, remise_percent
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                 """, (
                    doc_id, vals[0], vals[1], float(str(vals[2] or 0).replace(",", ".").replace("DT", "").strip() or 0), float(str(vals[3] or 0).replace(",", ".").replace("DT", "").strip() or 0),
                    float(str(vals[6] or 0).replace(",", ".").replace("DT", "").strip() or 0), float(str(vals[5] or 0).replace(",", ".").replace("DT", "").strip() or 0), float(str(vals[8] or 0).replace(",", ".").replace("DT", "").strip() or 0), float(str(vals[4] or 0).replace(",", ".").replace("DT", "").strip() or 0)
                 ))
             
             # 3. Update balance (avoid double-counting amounts already booked via imported BLs)
             solde_delta = max(0.0, net_pay - self.imported_bl_total) if self.imported_bl_refs else net_pay
             if solde_delta > 0:
                 c.execute("UPDATE fournisseurs SET solde = COALESCE(solde, 0) + ? WHERE raison_sociale=?", (solde_delta, supplier))
             
             conn.commit()
             
             self.lbl_status.config(text="VALIDÉE", bg="#27ae60", fg="white")
             self.btn_validate.config(state="disabled") # Prevent double validation
             
             messagebox.showinfo("Facture Validée", f"La facture {ref} a été validée avec succès.\n\nLe montant de {solde_delta:.3f} DT a été ajouté au solde du fournisseur {supplier}.", parent=self.window)
             
        except Exception as e:
            if conn:
                try:
                    conn.rollback()
                except Exception as _err:
                    print(f"[WARN] purchase_invoice_gui.py:516: {_err}")
            messagebox.showerror("Erreur de Validation", f"Une erreur est survenue lors de la validation:\n{str(e)}", parent=self.window)
        finally:
            if conn:
                conn.close()
        
        # Ensure focus stays on this window
        self.window.lift()
        self.window.focus_force()

    def comptabiliser(self):
        messagebox.showinfo("Comptabilité", "Facture comptabilisée.", parent=self.window)
        self.lbl_status.config(text="COMPTABILISÉE", bg="#8e44ad")

    def print_rs_certificate(self):
        messagebox.showinfo("R.S.", "Impression du certificat...", parent=self.window)

    def load_data(self, doc_id):
        pass
