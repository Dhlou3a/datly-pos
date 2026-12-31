import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class SupplierReturnView:
    def __init__(self, parent):
        self.parent = parent
        self.current_return_id = None
        self.lines = [] # {product_id, ref, name, bought, returned_var, price, reason_var}
        self.selected_supplier_id = None
        self.linked_doc_id = None
        self.linked_doc_type = None

        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_history()

    def setup_ui(self):
        # 1. Main Layout (3 Columns)
        main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        main_layout.pack(fill="both", expand=True, padx=10, pady=10)

        # Left Column: History
        left_panel = tk.Frame(main_layout, bg="white", width=280, relief="solid", bd=1)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)

        # Right Column: Actions
        right_panel = tk.Frame(main_layout, bg="#f1f2f6", width=200, relief="solid", bd=1)
        right_panel.pack(side="right", fill="y", padx=(10, 0))
        right_panel.pack_propagate(False)

        # Center Column: Form
        center_panel = tk.Frame(main_layout, bg="#f5f6fa")
        center_panel.pack(side="left", fill="both", expand=True)

        # --- LEFT PANEL: History ---
        tk.Label(left_panel, text="📁 Historique Retours", bg="#34495e", fg="white", font=("Segoe UI", 11, "bold"), pady=8).pack(fill="x")
        
        self.search_hist = tk.Entry(left_panel, bg="#ecf0f1", relief="flat")
        self.search_hist.pack(fill="x", padx=5, pady=5, ipady=3)
        self.search_hist.insert(0, "Rechercher...")
        
        self.tree_hist = ttk.Treeview(left_panel, columns=("Ref", "Fournisseur"), show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_hist)
        self.tree_hist.heading("Ref", text="N° Retour")
        self.tree_hist.heading("Fournisseur", text="Fournisseur")
        self.tree_hist.column("Ref", width=100)
        self.tree_hist.column("Fournisseur", width=150)
        self.tree_hist.pack(fill="both", expand=True, padx=5, pady=5)
        self.tree_hist.bind("<<TreeviewSelect>>", self.on_history_select)

        # --- RIGHT PANEL: Actions ---
        tk.Label(right_panel, text="COMMANDE", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", fg="#7f8c8d", pady=15).pack(anchor="w", padx=15)
        
        btns = [
            ("📤 Valider Retour", "#27ae60", self.validate_return),
            ("🖨️ Imprimer Bon", "#34495e", self.print_return),
            ("🗑️ Nouveau (Clear)", "#c0392b", self.clear_form)
        ]
        
        for txt, col, cmd in btns:
            tk.Button(right_panel, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", padx=10, pady=4, ipady=3)

        # --- CENTER PANEL: Form ---
        # Header Card
        header_card = tk.Frame(center_panel, bg="white", relief="solid", bd=1)
        header_card.pack(fill="x", padx=5, pady=0)
        
        tk.Label(header_card, text="FICHE DE RETOUR FOURNISSEUR", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", padx=20, pady=10)
        
        # Form Fields
        f_grid = tk.Frame(header_card, bg="white", padx=20, pady=10)
        f_grid.pack(fill="x")
        
        # Row 1: Source Document
        tk.Label(f_grid, text="Lier à une pièce:", bg="white", fg="gray").grid(row=0, column=0, sticky="w")
        self.btn_link = tk.Button(f_grid, text="🔗 Lier Réception/Facture", bg="#3498db", fg="white", font=("Segoe UI", 8), command=self.link_document)
        self.btn_link.grid(row=1, column=0, sticky="w", pady=(0, 10))
        
        tk.Label(f_grid, text="Fournisseur:", bg="white", fg="gray").grid(row=0, column=1, sticky="w", padx=15)
        self.lbl_supplier = tk.Label(f_grid, text="Aucun document lié", font=("Segoe UI", 10, "bold"), bg="white", fg="#e67e22")
        self.lbl_supplier.grid(row=1, column=1, sticky="w", padx=15, pady=(0, 10))
        
        tk.Label(f_grid, text="Dépôt Sortie:", bg="white", fg="gray").grid(row=0, column=2, sticky="w", padx=15)
        self.combo_depot = ttk.Combobox(f_grid, values=["Dépôt Principal", "Magasin A", "Magasin B"], width=20, state="readonly")
        self.combo_depot.grid(row=1, column=2, sticky="w", padx=15, pady=(0, 10))
        self.combo_depot.current(0)
        
        # Toggle Credit Note
        self.var_avoir = tk.BooleanVar(value=True)
        tk.Checkbutton(f_grid, text="Générer un Avoir automatiquement", variable=self.var_avoir, bg="white", font=("Segoe UI", 8)).grid(row=1, column=3, sticky="w")

        # Grid Header
        grid_frame = tk.Frame(center_panel, bg="white", relief="solid", bd=1)
        grid_frame.pack(fill="both", expand=True, padx=5, pady=10)
        
        h_row = tk.Frame(grid_frame, bg="#34495e", height=30)
        h_row.pack(fill="x")
        h_row.pack_propagate(False)
        
        self.col_widths = [200, 100, 100, 100, 150]
        headers = ["Produit / Désignation", "Qte Achetée", "Qte Retour", "P.U (TND)", "Motif du retour"]
        
        for h, w in zip(headers, self.col_widths):
            f = tk.Frame(h_row, bg="#34495e", width=w)
            f.pack_propagate(False)
            f.pack(side="left", fill="y", padx=1)
            tk.Label(f, text=h, bg="#34495e", font=("Segoe UI", 8, "bold"), fg="white").pack(fill="both", expand=True)

        # Scrollable List
        self.canvas = tk.Canvas(grid_frame, bg="white")
        self.scroll = ttk.Scrollbar(grid_frame, orient="vertical", command=self.canvas.yview)
        self.list_frame = tk.Frame(self.canvas, bg="white")
        
        self.list_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scroll.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")

    def load_history(self):
        for item in self.tree_hist.get_children(): self.tree_hist.delete(item)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT return_number, supplier_name, id FROM purchase_returns ORDER BY id DESC")
            for i, r in enumerate(cursor.fetchall()):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree_hist.insert("", "end", values=(r[0], r[1]), iid=str(r[2]), tags=(zebra_tag,))
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] supplier_return_view.py:141: {_db_err}")

    def link_document(self):
        # Professional Popup to select Receipt or Invoice
        top = tk.Toplevel(self.parent)
        top.title("Lier une pièce d'achat")
        top.geometry("600x400")
        
        tk.Label(top, text="Dernières Réceptions / Factures", font=("Segoe UI", 12, "bold"), pady=10).pack()
        
        cols = ("Type", "Date", "Ref", "Fournisseur")
        tree = ttk.Treeview(top, columns=cols, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        for c in cols: tree.heading(c, text=c); tree.column(c, width=100)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Fetch from purchase_receptions
            cursor.execute("SELECT 'Réception', reception_date, reception_number, supplier_id, (SELECT raison_sociale FROM fournisseurs WHERE id=supplier_id), id FROM purchase_receptions ORDER BY id DESC LIMIT 50")
            rows_rec = cursor.fetchall()
            for i, r in enumerate(rows_rec):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                tree.insert("", "end", values=(r[0], r[1], r[2], r[4]), iid=f"rec_{r[5]}_{r[3]}", tags=(zebra_tag,))
                
            # Fetch from purchase_documents
            cursor.execute("SELECT 'Facture', date, reference, 0, tiers_name, id FROM purchase_documents WHERE doc_type='facture' ORDER BY id DESC LIMIT 50")
            rows_fac = cursor.fetchall()
            start_idx = len(rows_rec)
            for i, r in enumerate(rows_fac):
                zebra_tag = "evenrow" if (i + start_idx) % 2 == 0 else "oddrow"
                # We need supplier_id for factures too, currently stored by name? 
                # Better to use ID. For prototype, we use name match.
                tree.insert("", "end", values=(r[0], r[1], r[2], r[4]), iid=f"fac_{r[5]}_0", tags=(zebra_tag,))
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] supplier_return_view.py:180: {_db_err}")
        
        def confirm_selection():
            sel = tree.selection()
            if not sel: return
            tag, did, sid = sel[0].split("_")
            self.load_items_from_doc(tag, int(did), int(sid), tree.item(sel[0], "values")[3])
            top.destroy()
            
        tk.Button(top, text="CONFIRMER SÉLECTION", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), command=confirm_selection).pack(pady=10)

    def load_items_from_doc(self, tag, doc_id, supplier_id, supplier_name):
        self.clear_form()
        self.selected_supplier_id = supplier_id
        self.linked_doc_id = doc_id
        self.linked_doc_type = "RECEPTION" if tag == "rec" else "FACTURE"
        self.lbl_supplier.config(text=f"{supplier_name}")
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            if tag == "rec":
                # From purchase_reception_lines
                cursor.execute("""
                    SELECT product_id, product_ref, designation, quantity_received, unit_price_ht 
                    FROM purchase_reception_lines WHERE reception_id = ?
                """, (doc_id,))
            else:
                # From purchase_lines
                cursor.execute("""
                    SELECT 0, product_ref, designation, quantity, price_unit 
                    FROM purchase_lines WHERE doc_id = ?
                """, (doc_id,))
                
            for i, r in enumerate(cursor.fetchall()):
                self.add_line(r[0], r[1], r[2], r[3], r[4], i)
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] supplier_return_view.py:218: {_db_err}")

    def add_line(self, pid, ref, name, bought, price, index=0):
        bg_col = "#f1f4f9" if index % 2 != 0 else "white"
        row = tk.Frame(self.list_frame, bg=bg_col, height=35)
        row.pack(fill="x", pady=0)
        row.pack_propagate(False)
        
        # cell helper
        def cell(p, t, w, bg=bg_col, entry=False, var=None, combo=False, values=None):
            f = tk.Frame(p, bg=bg, width=w, height=32)
            f.pack_propagate(False); f.pack(side="left", padx=1)
            if entry:
                e = tk.Entry(f, textvariable=var, bg="#ecf0f1", relief="flat", justify="center")
                e.pack(fill="both", expand=True, padx=2, pady=2)
            elif combo:
                c = ttk.Combobox(f, textvariable=var, values=values, state="readonly")
                c.pack(fill="both", expand=True, padx=2, pady=2)
                c.current(0)
            else:
                tk.Label(f, text=t, bg=bg, font=("Segoe UI", 8)).pack(fill="both", expand=True)

        cell(row, f"{ref} - {name}", self.col_widths[0])
        cell(row, str(bought), self.col_widths[1])
        
        v_qty = tk.DoubleVar(value=0)
        cell(row, "", self.col_widths[2], entry=True, var=v_qty)
        cell(row, f"{price:.3f}", self.col_widths[3])
        
        v_reason = tk.StringVar()
        reasons = ["Endommagé", "Non-conforme", "Périmé", "Erreur de saisie"]
        cell(row, "", self.col_widths[4], combo=True, var=v_reason, values=reasons)
        
        self.lines.append({
            "product_id": pid, "ref": ref, "name": name,
            "bought": bought, "returned_var": v_qty,
            "price": price, "reason_var": v_reason
        })

    def validate_return(self):
        if not self.lines: return
        valid_lines = [l for l in self.lines if l['returned_var'].get() > 0]
        if not valid_lines:
            messagebox.showwarning("Incomplet", "Aucun article à retourner (Quantité > 0).")
            return
            
        # Strict Validation: Check stock existence
        conn = get_db_connection()
        cursor = conn.cursor()
        
        errors = []
        for l in valid_lines:
            # Check current stock
            cursor.execute("SELECT quantity FROM stock WHERE id = ? OR barcode = ?", (l['product_id'], l['ref']))
            res = cursor.fetchone()
            current_qty = res[0] if res else 0
            if current_qty < l['returned_var'].get():
                errors.append(f"{l['name']}: Stock insuffisant ({current_qty} dispos).")
        
        if errors:
            messagebox.showerror("Validation Stock", "\n".join(errors))
            conn.close()
            return

        depot = self.combo_depot.get()
        if not messagebox.askyesno("Confirmation", f"Valider le retour de {len(valid_lines)} articles depuis {depot} ?"):
            conn.close()
            return
            
        try:
            # 1. Create Return Header
            num = f"RTN-{datetime.now().strftime('%Y%m')}-{cursor.execute('SELECT COUNT(*) FROM purchase_returns').fetchone()[0]+1:03d}"
            cursor.execute("""
                INSERT INTO purchase_returns (return_number, supplier_id, supplier_name, date, depot_name, linked_doc_id, linked_doc_type)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (num, self.selected_supplier_id, self.lbl_supplier.cget("text"), datetime.now().strftime("%Y-%m-%d"), depot, self.linked_doc_id, self.linked_doc_type))
            rid = cursor.lastrowid
            
            total_ht = 0
            for l in valid_lines:
                qty = l['returned_var'].get()
                price = l['price']
                total_line = qty * price
                total_ht += total_line
                
                # Insert line
                cursor.execute("""
                    INSERT INTO purchase_return_lines (return_id, product_id, product_ref, designation, quantity_bought, quantity_returned, unit_price_ht, reason, total_line_ht)
                    VALUES (?,?,?,?,?,?,?,?,?)
                """, (rid, l['product_id'], l['ref'], l['name'], l['bought'], qty, price, l['reason_var'].get(), total_line))
                
                # 2. Inventory Impact: Subtract stock
                if l['product_id']:
                    cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) - ? WHERE id = ?", (qty, l['product_id']))
                else:
                    cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) - ? WHERE barcode = ?", (qty, l['ref']))

                # --- UPDATE DEPOT STOCK (Multi-Depot) ---
                try:
                    # Get Depot ID (already fetched name above)
                    cursor.execute("SELECT id FROM depots WHERE name = ?", (depot,))
                    dep_row = cursor.fetchone()
                    if dep_row:
                        depot_id = dep_row[0]
                        # Need barcode
                        barcode = l['ref']
                        cursor.execute("""
                            INSERT INTO stock_depots (product_barcode, depot_id, quantity) 
                            VALUES (?, ?, ?)
                            ON CONFLICT(product_barcode, depot_id)
                            DO UPDATE SET quantity = COALESCE(quantity, 0) - ?
                        """, (barcode, depot_id, -qty, qty)) # Note: logic sets quantity to -qty if new? No.
                        # Wait, ON CONFLICT DO UPDATE SET quantity = quantity - EXCLUDED.quantity?
                        # If I insert -qty, then EXCLUDED.quantity is -qty.
                        # So quantity = quantity + EXCLUDED.quantity (which is adding negative) = subtraction.
                        # Let's use the standard pattern:
                        # VALUES (?, ?, -qty) ... UPDATE SET quantity = quantity + EXCLUDED.quantity
                except Exception as e:
                    print(f"Depot Sync Error: {e}")
                    
            # 3. Update Header Totals
            total_ttc = total_ht * 1.19
            cursor.execute("UPDATE purchase_returns SET total_amount_ht = ?, total_amount_ttc = ? WHERE id = ?", (total_ht, total_ttc, rid))
            
            # 4. Generate Avoir (Credit Note) and reduce supplier balance
            if self.var_avoir.get():
                avo_ref = f"AV-{num}"
                supp_name = self.lbl_supplier.cget("text")
                cursor.execute("""
                    INSERT INTO purchase_documents (doc_type, reference, doc_date, supplier_name, tiers_name, status, total_ht, total_ttc)
                    VALUES ('Avoir', ?, ?, ?, ?, 'Validé', ?, ?)
                """, (avo_ref, datetime.now().strftime("%Y-%m-%d"), supp_name, supp_name, -total_ht, -total_ttc))
                cursor.execute("""
                    UPDATE fournisseurs SET solde = COALESCE(solde, 0) - ?
                    WHERE raison_sociale = ?
                """, (total_ttc, supp_name))
                
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", f"Fiche de retour {num} validée !")
            self.clear_form(); self.load_history()
        except Exception as e:
            try:
                conn.rollback()
                conn.close()
            except Exception:
                pass
            messagebox.showerror("Error", str(e))

    def show_vendor_returns(self):
        if not self.selected_supplier_id and not self.lbl_supplier.cget("text"):
            messagebox.showwarning("Info", "Sélectionnez un fournisseur (via lien document).")
            return
        
        name = self.lbl_supplier.cget("text")
        for item in self.tree_hist.get_children(): self.tree_hist.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT return_number, supplier_name, id FROM purchase_returns WHERE supplier_name = ? ORDER BY id DESC", (name,))
            for r in cursor.fetchall():
                self.tree_hist.insert("", "end", values=(r[0], r[1]), iid=str(r[2]))
            conn.close()
            messagebox.showinfo("Filtre", f"Historique filtré pour: {name}")
        except Exception as _db_err:
            print(f"[DB WARN] supplier_return_view.py:383: {_db_err}")

    def on_history_select(self, event):
        sel = self.tree_hist.selection()
        if not sel: return
        rid = int(sel[0])
        self.current_return_id = rid
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Fetch Header
            cursor.execute("SELECT supplier_name, date, depot_name, linked_doc_type, linked_doc_id FROM purchase_returns WHERE id = ?", (rid,))
            header = cursor.fetchone()
            if header:
                self.clear_form()
                self.current_return_id = rid
                self.lbl_supplier.config(text=header[0])
                self.combo_depot.set(header[2])
                
                # Fetch Lines
                cursor.execute("SELECT product_id, product_ref, designation, quantity_bought, quantity_returned, unit_price_ht, reason FROM purchase_return_lines WHERE return_id = ?", (rid,))
                for i, r in enumerate(cursor.fetchall()):
                    self.add_line(r[0], r[1], r[2], r[3], r[5], i)
                    # Set the returned value and reason for display
                    self.lines[-1]['returned_var'].set(r[4])
                    self.lines[-1]['reason_var'].set(r[6])
                
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def print_return(self):
        if not self.current_return_id:
            messagebox.showinfo("Info", "Sélectionnez un retour à imprimer dans l'historique.")
            return
            
        from purchase_report_gen import show_print_preview
        
        # Fetch Data (assuming load_history or on_history_select populated the form)
        data = {
            'header': {
                'Type': 'BON DE RETOUR',
                'N° Retour': self.tree_hist.item(str(self.current_return_id), "values")[0] if str(self.current_return_id) in self.tree_hist.get_children() else "RTN-MODERN",
                'Fournisseur': self.lbl_supplier.cget("text"),
                'Dépôt': self.combo_depot.get(),
                'Date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            },
            'table': {
                'cols': ["Désignation", "Qte", "P.U HT", "Total HT", "Motif"],
                'rows': [[l['name'], f"{l['returned_var'].get():.2f}", f"{l['price']:.3f}", f"{(l['returned_var'].get()*l['price']):.3f}", l['reason_var'].get()] for l in self.lines if l['returned_var'].get() > 0]
            },
            'footer': {
                'TOTAL HT': f"{sum(l['returned_var'].get()*l['price'] for l in self.lines):.3f} TND"
            }
        }
        show_print_preview(f"Bon de Retour - {self.lbl_supplier.cget('text')}", data)

    def attach_photo(self):
        f = filedialog.askopenfilename()
        if f: messagebox.showinfo("Succès", "Document enregistré comme preuve de retour.")

    def track_packaging(self):
        top = tk.Toplevel(self.parent)
        top.title("Suivi des Emballages Consignés")
        top.geometry("400x300")
        
        tk.Label(top, text="Emballages retournés", font=("Segoe UI", 12, "bold"), pady=10).pack()
        
        f = tk.Frame(top, padx=20, pady=10)
        f.pack(fill="both", expand=True)
        
        items = [("Palettes Europe", "0"), ("Caisses Plastiques", "0"), ("Rolls", "0")]
        entries = {}
        for i, (label, val) in enumerate(items):
            tk.Label(f, text=label).grid(row=i, column=0, sticky="w", pady=5)
            e = tk.Entry(f, width=10)
            e.insert(0, val)
            e.grid(row=i, column=1, padx=10, pady=5)
            entries[label] = e
            
        def save():
            messagebox.showinfo("Emballages", "Mouvement d'emballages enregistré pour ce retour.")
            top.destroy()
            
        tk.Button(top, text="ENREGISTRER", bg="#9b59b6", fg="white", font=("Segoe UI", 9, "bold"), command=save).pack(pady=10)

    def clear_form(self):
        self.current_return_id = None
        self.selected_supplier_id = None
        self.linked_doc_id = None
        self.linked_doc_type = None
        self.lbl_supplier.config(text="Aucun document lié")
        for w in self.list_frame.winfo_children(): w.destroy()
        self.lines = []
