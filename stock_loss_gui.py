import tkinter as tk
from tkinter import ttk, simpledialog
import pro_dialog as messagebox
import sqlite3
from datetime import datetime
from database import DB_NAME, get_db_connection

class StockLossWindow:
    def __init__(self, parent, loss_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Déclaration de Perte / Avarie Stock — Datly")
        sw = self.window.winfo_screenwidth()
        sh = self.window.winfo_screenheight()
        self.window.geometry(f"{sw}x{max(sh - 60, 720)}+0+0")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f1f5f9")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.loss_id = loss_id
        
        self.ensure_tables_exist()
        self.create_layout()
        
        if loss_id:
            self.load_data(loss_id)
        else:
            self.init_new()


    def ensure_tables_exist(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Documents Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_loss_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT UNIQUE,
                    date_creation DATE,
                    type_perte TEXT, -- Casse, Péremption, Vol, etc.
                    warehouse TEXT,
                    user_id TEXT,
                    status TEXT DEFAULT 'Brouillon', -- Brouillon, Validé
                    total_ht REAL,
                    total_tva REAL,
                    total_ttc REAL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 2. Lines Table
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
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Database Initialization Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def create_layout(self):
        # 1. TOP DATLY HEADER BAR
        top_bar = tk.Frame(self.window, bg="#0f172a", height=58)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)
        tk.Label(
            top_bar, text="Déclaration de Perte / Avarie Stock",
            font=("Segoe UI", 14, "bold"), bg="#0f172a", fg="#ffffff"
        ).pack(side="left", padx=22, pady=14)
        tk.Button(
            top_bar, text="Historique", bg="#1e293b", fg="#f8fafc",
            activebackground="#334155", activeforeground="#ffffff",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0,
            padx=14, pady=6, cursor="hand2", command=self.open_historique
        ).pack(side="right", padx=20, pady=12)

        # 2. DOCUMENT META CARD
        header_frame = tk.Frame(
            self.window, bg="#ffffff", padx=20, pady=14, bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0"
        )
        header_frame.pack(fill="x", padx=20, pady=(14, 10))
        
        fields = [
            ("N° Perte", "reference", 0),
            ("Date", "date", 2),
            ("Type", "type", 4),
        ]
        
        self.entries = {}
        for label, key, c in fields:
            tk.Label(
                header_frame, text=label.upper(), font=("Segoe UI", 8, "bold"),
                bg="#ffffff", fg="#64748b"
            ).grid(row=0, column=c, sticky="w", padx=(0 if c == 0 else 20, 8))
            
            if key == "type":
                self.cb_type = ttk.Combobox(
                    header_frame,
                    values=["Casse / Endommagé", "Péremption / Expiré", "Vol / Disparition", "Autre"],
                    state="readonly", width=22, font=("Segoe UI", 10)
                )
                self.cb_type.grid(row=0, column=c+1, sticky="w")
                self.cb_type.set("Casse / Endommagé")
            elif key == "date":
                import tkcalendar
                entry = tkcalendar.DateEntry(
                    header_frame, background="#0f172a", foreground="white",
                    borderwidth=1, date_pattern="yyyy-mm-dd", width=14
                )
                entry.grid(row=0, column=c+1, sticky="w")
                self.entries[key] = entry
            else:
                entry = tk.Entry(
                    header_frame, width=22, font=("Segoe UI", 10),
                    bg="#f8fafc", fg="#0f172a", relief="flat", bd=0,
                    highlightthickness=1, highlightbackground="#cbd5e1", highlightcolor="#2563eb"
                )
                entry.grid(row=0, column=c+1, sticky="w", ipady=4)
                self.entries[key] = entry
        
        # 4. CLEAN FOOTER ACTION BAR (packed before expand=True widget)
        sep_bot = tk.Frame(self.window, bg="#e2e8f0", height=1)
        sep_bot.pack(side="bottom", fill="x")
        action_bar = tk.Frame(self.window, bg="#ffffff", height=58, padx=20)
        action_bar.pack(side="bottom", fill="x")
        action_bar.pack_propagate(False)

        self.btn_validate = tk.Button(
            action_bar, text="Valider la Perte", bg="#2563eb", fg="#ffffff",
            activebackground="#1d4ed8", activeforeground="#ffffff",
            font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
            padx=20, pady=8, cursor="hand2", command=self.validate_loss
        )
        self.btn_validate.pack(side="right", padx=(8, 0), pady=10)

        self.btn_save = tk.Button(
            action_bar, text="Enregistrer Brouillon", bg="#f1f5f9", fg="#1e293b",
            activebackground="#e2e8f0", activeforeground="#0f172a",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0,
            padx=16, pady=8, cursor="hand2", command=self.save_draft
        )
        self.btn_save.pack(side="right", padx=8, pady=10)

        tk.Button(
            action_bar, text="Imprimer", bg="#f1f5f9", fg="#1e293b",
            activebackground="#e2e8f0", activeforeground="#0f172a",
            font=("Segoe UI", 9), relief="flat", bd=0,
            padx=16, pady=8, cursor="hand2",
            command=lambda: messagebox.showinfo("Info", "Impression...", parent=self.window)
        ).pack(side="right", padx=8, pady=10)

        tk.Button(
            action_bar, text="Fermer", bg="#f1f5f9", fg="#475569",
            activebackground="#e2e8f0", activeforeground="#0f172a",
            font=("Segoe UI", 9), relief="flat", bd=0,
            padx=16, pady=8, cursor="hand2", command=self.window.destroy
        ).pack(side="left", pady=10)

        # 3. TOTALS STRIP
        footer_frame = tk.Frame(self.window, bg="#f1f5f9", pady=8)
        footer_frame.pack(side="bottom", fill="x", padx=20)

        right_footer = tk.Frame(
            footer_frame, bg="#ffffff", padx=20, pady=10, bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0"
        )
        right_footer.pack(side="right")

        self.lbl_ht  = self.add_total_row(right_footer, "Total HT :",   "0.000", 0)
        self.lbl_tva = self.add_total_row(right_footer, "Total TVA :",  "0.000", 1)
        tk.Frame(right_footer, height=1, bg="#e2e8f0").grid(row=2, column=0, columnspan=2, sticky="ew", pady=5)
        tk.Label(right_footer, text="VALEUR NETTE PERTE", font=("Segoe UI", 10, "bold"), bg="#ffffff", fg="#0f172a").grid(row=3, column=0, sticky="w", padx=(0, 20))
        self.lbl_net = tk.Label(right_footer, text="0.000 DT", font=("Segoe UI", 13, "bold"), bg="#ffffff", fg="#0f172a")
        self.lbl_net.grid(row=3, column=1, sticky="e")

        # 2. LINES TABLE CARD
        table_frame = tk.Frame(
            self.window, bg="#ffffff", padx=16, pady=14, bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0"
        )
        table_frame.pack(fill="both", expand=True, padx=20)

        # Clean Toolbar
        toolbar = tk.Frame(table_frame, bg="#ffffff")
        toolbar.pack(fill="x", pady=(0, 12))
        
        search_container = tk.Frame(toolbar, bg="#ffffff")
        search_container.pack(side="left", fill="x", expand=True)
        
        tk.Label(search_container, text="🔍", font=("Segoe UI", 12), bg="#ffffff", fg="#64748b").pack(side="left", padx=(0, 6))
        
        self.ent_search = tk.Entry(
            search_container, font=("Segoe UI", 10), bg="#f8fafc", fg="#94a3b8",
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground="#cbd5e1", highlightcolor="#2563eb"
        )
        self.ent_search.pack(side="left", fill="x", expand=True, ipady=6)
        
        self.ent_search.insert(0, "Scannez un code ou cherchez un produit...")
        
        def on_focus_in(e):
            if self.ent_search.get() == "Scannez un code ou cherchez un produit...":
                self.ent_search.delete(0, tk.END)
                self.ent_search.config(fg="#0f172a")
                
        def on_focus_out(e):
            if not self.ent_search.get():
                self.ent_search.insert(0, "Scannez un code ou cherchez un produit...")
                self.ent_search.config(fg="#94a3b8")
                
        self.ent_search.bind("<FocusIn>", on_focus_in)
        self.ent_search.bind("<FocusOut>", on_focus_out)
        self.ent_search.bind("<Return>", lambda e: self.on_smart_search())
        
        self.btn_smart_search = tk.Button(
            toolbar, text="Rechercher", bg="#f1f5f9", fg="#1e293b",
            activebackground="#e2e8f0", font=("Segoe UI", 9, "bold"),
            relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=self.on_smart_search
        )
        self.btn_smart_search.pack(side="left", padx=(10, 5))

        self.btn_add = tk.Button(
            toolbar, text="+ Saisie Manuelle", bg="#2563eb", fg="#ffffff",
            activebackground="#1d4ed8", font=("Segoe UI", 9, "bold"),
            relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=self.add_product_dialog
        )
        self.btn_add.pack(side="left", padx=5)
        
        self.btn_del = tk.Button(
            toolbar, text="Supprimer", bg="#fee2e2", fg="#b91c1c",
            activebackground="#fecaca", font=("Segoe UI", 9, "bold"),
            relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=self.delete_line
        )
        self.btn_del.pack(side="left", padx=5)

        cols = ("Référence", "Désignation", "Qté", "Unité", "C.U. HT", "TVA %", "Total HT", "Total TTC", "Centre Coût")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=10)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        widths = [100, 250, 60, 60, 80, 60, 100, 100, 120]
        for i, col in enumerate(cols):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=widths[i])
            
        self.tree.pack(fill="both", expand=True)


    def add_total_row(self, parent, label, value, r):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=value, font=("Segoe UI", 10, "bold"), bg="white")
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def init_new(self):
        self.entries['reference'].insert(0, f"PRT-{datetime.now().strftime('%Y%m%d-%H%M')}")
        if 'user' in self.entries:
            self.entries['user'].insert(0, "Admin")

    def on_smart_search(self):
        if hasattr(self, 'current_status') and self.current_status == "Validé":
            return
            
        term = self.ent_search.get().strip()
        if not term or term == "Scannez un code ou cherchez un produit...": 
            return
        
        conn = get_db_connection()
        cursor = conn.cursor()
        # Search by barcode (exact) or name (like)
        query = "SELECT barcode, product_name, purchase_price, 0 FROM stock WHERE barcode = ? OR product_name LIKE ?"
        cursor.execute(query, (term, f"%{term}%"))
        results = cursor.fetchall()
        conn.close()
        
        if not results:
            messagebox.showwarning("Non trouvé", f"Aucun produit trouvé pour '{term}'", parent=self.window)
            self.ent_search.focus_set()
            self.ent_search.selection_range(0, tk.END)
            return
            
        if len(results) == 1:
            self.prompt_quantity_quick(results[0])
        else:
            self.show_selection_dialog(results, None, is_smart=True)

    def add_product_dialog(self):
        if hasattr(self, 'current_status') and self.current_status == "Validé":
            messagebox.showerror("Erreur", "Impossible d'ajouter des produits à un document déjà validé.", parent=self.window)
            return

        dialog = tk.Toplevel(self.window)
        dialog.title("Saisie Manuelle - Perte")
        dialog.geometry("550x550") # Reduced height
        dialog.configure(bg="#f8f9fa")
        dialog.transient(self.window)
        dialog.grab_set()

        # Header (Slimmer)
        header = tk.Frame(dialog, bg="#27ae60", pady=10)
        header.pack(fill="x")
        tk.Label(header, text="➕ AJOUT MANUEL D'ARTICLE", font=("Segoe UI", 11, "bold"), bg="#27ae60", fg="white").pack()
        
        # Content Frame (Compact)
        content = tk.Frame(dialog, bg="white", padx=20, pady=10)
        content.pack(fill="both", expand=True, padx=15, pady=10)

        fields = {}
        
        def auto_lookup(event=None):
            code = fields['ref'].get().strip()
            if not code: return
            
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_name, purchase_price FROM stock WHERE barcode = ?", (code,))
            res = cursor.fetchone()
            conn.close()
            
            if res:
                fields['name'].delete(0, tk.END)
                fields['name'].insert(0, res[0])
                fields['pu'].delete(0, tk.END)
                fields['pu'].insert(0, str(res[1]))
                fields['qty'].focus_set()
                fields['qty'].selection_range(0, tk.END)

        def create_entry(label, var_name, row, default="", is_search=False):
            tk.Label(content, text=label, font=("Segoe UI", 8, "bold"), bg="white", fg="#2d3436").grid(row=row, column=0, sticky="w", pady=(5, 0))
            
            frame = tk.Frame(content, bg="white")
            frame.grid(row=row+1, column=0, sticky="ew", pady=(2, 5))
            
            ent = tk.Entry(frame, font=("Segoe UI", 10), relief="flat", highlightthickness=1, 
                           highlightbackground="#dfe6e9", highlightcolor="#3498db")
            ent.pack(side="left", fill="x", expand=True, ipady=3)
            ent.insert(0, default)
            fields[var_name] = ent
            
            if is_search:
                ent.bind("<Return>", auto_lookup)
                ent.bind("<FocusOut>", auto_lookup)
                btn = tk.Button(frame, text="OK", font=("Segoe UI", 10, "bold"), bg="#2563eb", fg="white", 
                                relief="flat", padx=14, pady=6, cursor="hand2", command=auto_lookup)
                btn.pack(side="right", padx=(5, 0))
            else:
                ent.bind("<Return>", lambda e: confirm())

        create_entry("CODE BARRE / RÉFÉRENCE", "ref", 0, is_search=True)
        create_entry("DÉSIGNATION DE L'ARTICLE", "name", 2)
        create_entry("QUANTITÉ PERDUE", "qty", 4, "1")
        create_entry("PRIX D'ACHAT HT (C.U.)", "pu", 6)
        
        # TVA
        tk.Label(content, text="TAUX DE TVA (%)", font=("Segoe UI", 8, "bold"), bg="white", fg="#2d3436").grid(row=8, column=0, sticky="w", pady=(5, 0))
        cb_tva = ttk.Combobox(content, values=["0", "7", "13", "19"], font=("Segoe UI", 10), state="readonly")
        cb_tva.set("0")
        cb_tva.grid(row=9, column=0, sticky="ew", pady=(2, 5))
        
        create_entry("CENTRE DE COÛT (Optionnel)", "center", 10, "Général")

        # Buttons (Slimmer)
        btn_frame = tk.Frame(dialog, bg="#f8f9fa", pady=10)
        btn_frame.pack(fill="x", side="bottom")

        def confirm():
            try:
                qty = float((fields['qty'].get() or "0").strip().replace(",", "."))
                pu = float((fields['pu'].get() or "0").strip().replace(",", "."))
                tva_rate = float((cb_tva.get() or "0").strip().replace(",", "."))
                
                ht_total = qty * pu
                tva_amt = ht_total * (tva_rate / 100)
                ttc = ht_total + tva_amt
                
                self.tree.insert("", "end", values=(
                    fields['ref'].get(),
                    fields['name'].get(),
                    f"{qty:.2f}",
                    "U",
                    f"{pu:.3f}",
                    f"{tva_rate:.0f}",
                    f"{ht_total:.3f}",
                    f"{ttc:.3f}",
                    fields['center'].get()
                ), tags=("evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow",))
                self.recalculate_totals()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Erreur", "Veuillez vérifier les valeurs numériques.", parent=dialog)

        tk.Button(btn_frame, text="ANNULER", font=("Segoe UI", 9, "bold"), bg="#ecf0f1", fg="#7f8c8d", 
                  relief="flat", padx=25, pady=10, command=dialog.destroy).pack(side="left", padx=30)
        
        tk.Button(btn_frame, text="AJOUTER À LA LISTE", font=("Segoe UI", 9, "bold"), bg="#27ae60", fg="white", 
                  relief="flat", padx=25, pady=10, command=confirm).pack(side="right", padx=30)

    def prompt_quantity_quick(self, product_data):
        # product_data: barcode, name, pu, tva
        d = tk.Toplevel(self.window)
        d.title("Détails de la Perte")
        d.geometry("400x300")
        d.configure(bg="white")
        d.transient(self.window)
        d.grab_set()
        
        # Center the small popup
        d.update_idletasks()
        w = d.winfo_width()
        h = d.winfo_height()
        extra_x = (self.window.winfo_width() - w) // 2
        extra_y = (self.window.winfo_height() - h) // 2
        d.geometry(f"+{self.window.winfo_x() + extra_x}+{self.window.winfo_y() + extra_y}")

        # Top Banner
        tk.Label(d, text="QUANTITÉ PERDUE", font=("Segoe UI", 10, "bold"), bg="#3498db", fg="white", pady=10).pack(fill="x")

        # Content area
        content = tk.Frame(d, bg="white", padx=30, pady=20)
        content.pack(fill="both", expand=True)

        tk.Label(content, text=product_data[1], font=("Segoe UI", 11, "bold"), bg="white", fg="#2d3436", wraplength=340).pack(pady=(0, 15))
        
        tk.Label(content, text="Combien d'unités sont perdues ?", font=("Segoe UI", 9), bg="white", fg="#636e72").pack()
        
        ent_qty = tk.Entry(content, font=("Segoe UI", 24, "bold"), justify="center", width=8, relief="flat", highlightthickness=1, 
                           highlightbackground="#dfe6e9", highlightcolor="#3498db")
        ent_qty.pack(pady=10)
        ent_qty.insert(0, "1")
        ent_qty.focus_set()
        ent_qty.selection_range(0, tk.END)

        def confirm(e=None):
            try:
                qty_str = ent_qty.get()
                if not qty_str: return
                qty = float(qty_str)
                if qty <= 0: raise ValueError
                
                barcode, name, pu, tva_rate = product_data
                ht_total = qty * pu
                tva_amt = ht_total * (tva_rate / 100)
                ttc = ht_total + tva_amt
                
                self.tree.insert("", "end", values=(
                    barcode, name, f"{qty:.2f}", "U", f"{pu:.3f}", 
                    f"{tva_rate:.0f}", f"{ht_total:.3f}", f"{ttc:.3f}", "General"
                ), tags=("evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow",))
                
                self.recalculate_totals()
                self.ent_search.delete(0, tk.END)
                self.ent_search.focus_set()
                d.destroy()
            except ValueError:
                messagebox.showerror("Erreur", "Veuillez saisir une quantité valide.", parent=d)

        ent_qty.bind("<Return>", confirm)
        
        btn_frame = tk.Frame(d, bg="#f8f9fa", pady=15)
        btn_frame.pack(fill="x", side="bottom")
        
        tk.Button(btn_frame, text="ANNULER", font=("Segoe UI", 9), bg="white", fg="#7f8c8d", relief="flat", 
                  padx=15, command=d.destroy).pack(side="left", padx=20)
                  
        tk.Button(btn_frame, text="VALIDER & AJOUTER", font=("Segoe UI", 9, "bold"), bg="#3498db", fg="white", 
                  relief="flat", padx=20, pady=8, command=confirm).pack(side="right", padx=20)

    def search_product_modal(self, fields):
        # This is now focused on name search or more complex lookup if needed
        # But we'll make it more integrated. Actually, let's just make it show results for whatever is in Name
        term = fields['name'].get().strip() or fields['ref'].get().strip()
        if not term:
            messagebox.showinfo("Info", "Veuillez saisir un début de nom ou un code barre avant de chercher.", parent=self.window)
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        query = "SELECT barcode, product_name, purchase_price, 0 FROM stock WHERE barcode LIKE ? OR product_name LIKE ?"
        cursor.execute(query, (f"%{term}%", f"%{term}%"))
        results = cursor.fetchall()
        conn.close()
        
        if not results:
            messagebox.showwarning("Non trouvé", "Produit introuvable", parent=self.window)
            return
            
        if len(results) == 1:
            res = results[0]
            fields['ref'].delete(0, tk.END); fields['ref'].insert(0, res[0])
            fields['name'].delete(0, tk.END); fields['name'].insert(0, res[1])
            fields['pu'].delete(0, tk.END); fields['pu'].insert(0, str(res[2]))
        else:
            self.show_selection_dialog(results, fields)

    def show_selection_dialog(self, results, fields, is_smart=False):
        top = tk.Toplevel(self.window)
        top.title("Choisir le bon produit")
        top.geometry("700x500")
        top.configure(bg="#f8f9fa")
        top.transient(self.window)
        top.grab_set()

        header = tk.Frame(top, bg="#34495e", pady=15)
        header.pack(fill="x")
        tk.Label(header, text="🔎 PLUSIEURS MATCHES TROUVÉS", font=("Segoe UI", 11, "bold"), bg="#34495e", fg="white").pack()
        
        content = tk.Frame(top, bg="white", padx=20, pady=20)
        content.pack(fill="both", expand=True, padx=15, pady=15)

        cols = ("Code Barre", "Désignation", "Prix d'Achat")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=12)
        
        # Style the tree
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, anchor="center")
        tree.column("Désignation", width=350, anchor="w")
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True)
        
        for r in results:
            tree.insert("", "end", values=(r[0], r[1], f"{float(r[2] or 0):.3f} DT"))
            
        def on_select(event=None):
            sel = tree.selection()
            if sel:
                item = tree.item(sel[0])['values']
                p_code = item[0]
                p_name = item[1]
                p_pu = float(item[2].split()[0]) # Extract numeric part
                p_tva = 0.0 # Default fallback to 0
                
                top.destroy()
                if is_smart:
                    self.prompt_quantity_quick((p_code, p_name, p_pu, p_tva))
                else:
                    fields['ref'].delete(0, tk.END); fields['ref'].insert(0, p_code)
                    fields['name'].delete(0, tk.END); fields['name'].insert(0, p_name)
                    fields['pu'].delete(0, tk.END); fields['pu'].insert(0, str(p_pu))

        footer = tk.Frame(top, bg="#f8f9fa", pady=10)
        footer.pack(fill="x", side="bottom")
        
        tk.Button(footer, text="✕ FERMER", font=("Segoe UI", 9), bg="white", relief="flat", 
                  padx=20, command=top.destroy).pack(side="left", padx=25)
                  
        tk.Button(footer, text="SÉLECTIONNER CE PRODUIT", font=("Segoe UI", 9, "bold"), bg="#3498db", fg="white", 
                  relief="flat", padx=30, pady=10, command=on_select).pack(side="right", padx=25)
        
        tree.bind("<Double-1>", on_select)

    def delete_line(self):
        if hasattr(self, 'current_status') and self.current_status == "Validé":
            messagebox.showerror("Erreur", "Impossible de supprimer une ligne d'un document validé.", parent=self.window)
            return

        sel = self.tree.selection()
        if sel:
            self.tree.delete(sel)
            self.recalculate_totals()

    def recalculate_totals(self):
        total_ht = 0
        total_tva = 0
        
        for item in self.tree.get_children():
            # values: (Ref, Des, Qty, Unit, PU, TVA, HT, TTC, Center)
            vals = self.tree.item(item, 'values')
            total_ht += float(str(vals[6] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            
            # Simple recalc
            tva_rate = float(str(vals[5] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            tva_amt = float(str(vals[6] or 0).replace(",", ".").replace("DT", "").strip() or 0) * (tva_rate / 100)
            total_tva += tva_amt
            
        ttc = total_ht + total_tva
        
        self.lbl_ht.config(text=f"{total_ht:.3f}")
        self.lbl_tva.config(text=f"{total_tva:.3f}")
        self.lbl_net.config(text=f"{ttc:.3f} DT")
        
        self.current_totals = {"ht": total_ht, "tva": total_tva, "ttc": ttc}

    def open_historique(self):
        """Show a popup list of all saved Pertes documents."""
        hist = tk.Toplevel(self.window)
        hist.title("Historique des Pertes / Avaries")
        hist.geometry("900x500")
        hist.transient(self.window)
        hist.grab_set()

        # Center on screen
        hist.update_idletasks()
        x = (hist.winfo_screenwidth() - 900) // 2
        y = (hist.winfo_screenheight() - 500) // 2
        hist.geometry(f"900x500+{x}+{y}")

        # Header
        hdr = tk.Frame(hist, bg="#8e44ad", height=45)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="📋  Historique des Pertes / Avaries Stock",
                 font=("Segoe UI", 12, "bold"), bg="#8e44ad", fg="white").pack(side="left", padx=15, pady=10)

        # Table
        frame = tk.Frame(hist, bg="white")
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        cols = ("ref", "date", "type", "statut", "total_ttc")
        tree = ttk.Treeview(frame, columns=cols, show="headings", height=18)
        tree.heading("ref",       text="Référence")
        tree.heading("date",      text="Date")
        tree.heading("type",      text="Type")
        tree.heading("statut",    text="Statut")
        tree.heading("total_ttc", text="Valeur Totale (DT)")
        tree.column("ref",       width=180)
        tree.column("date",      width=110, anchor="center")
        tree.column("type",      width=180)
        tree.column("statut",    width=100, anchor="center")
        tree.column("total_ttc", width=150, anchor="e")

        try:
            from table_styling import apply_zebra_tags
            apply_zebra_tags(tree)
        except Exception as _err:
            print(f"[WARN] stock_loss_gui.py:588: {_err}")

        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        # Load data
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, reference, date_creation, type_perte, status, total_ttc
                FROM stock_loss_documents
                ORDER BY date_creation DESC, id DESC
            """)
            rows = cursor.fetchall()
            conn.close()
            for row in rows:
                tag = "zebra_even" if row[4] == "Validé" else "zebra_odd"
                tree.insert("", "end", iid=str(row[0]),
                            values=(row[1], row[2], row[3], row[4], f"{float(row[5] or 0):.3f}"),
                            tags=(tag,))
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Historique load error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        # Footer
        foot = tk.Frame(hist, bg="#f8f9fa", pady=8)
        foot.pack(fill="x")
        tk.Label(foot, text="Double-cliquez sur un document pour l'ouvrir",
                 font=("Segoe UI", 9), bg="#f8f9fa", fg="#7f8c8d").pack(side="left", padx=15)
        tk.Button(foot, text="✕ Fermer (Nouveau document)", bg="#ecf0f1", fg="#2c3e50",
                  font=("Segoe UI", 9), relief="flat", padx=15, pady=5,
                  command=hist.destroy).pack(side="right", padx=10)

        def on_double_click(e):
            sel = tree.selection()
            if not sel:
                return
            loss_id = int(sel[0])
            hist.destroy()
            # Clear current form then load
            for row in self.tree.get_children():
                self.tree.delete(row)
            self.loss_id = loss_id
            self.load_data(loss_id)

        tree.bind("<Double-1>", on_double_click)

    def save_draft(self):
        self.save_to_db("Brouillon")


    def validate_loss(self):
        # Confirm before validating as it affects stock
        if not self.tree.get_children():
            messagebox.showwarning("Attention", "Veuillez ajouter au moins un produit.", parent=self.window)
            return
            
        confirm = messagebox.askyesno("Validation", "Voulez-vous valider cette perte ? Cela mettra à jour le stock et ne pourra plus être modifié.", parent=self.window)
        if confirm:
            self.save_to_db("Validé")

    def save_to_db(self, status):
        conn = None
        try:
            # Check if already validated
            if hasattr(self, 'current_status') and self.current_status == "Validé":
                messagebox.showerror("Erreur", "Ce document est déjà validé et ne peut plus être modifié.", parent=self.window)
                return

            ref = self.entries['reference'].get()
            date = self.entries['date'].get_date().strftime("%Y-%m-%d")
            p_type = self.cb_type.get()
            wh = getattr(self, 'cb_wh', None)
            wh = wh.get() if wh else "Dépôt Principal"
            user = self.entries.get('user')
            user = user.get() if user else "Admin"
            
            # Totals
            if not hasattr(self, 'current_totals'): self.recalculate_totals()
            tot_ht = self.current_totals['ht']
            tot_tva = self.current_totals['tva']
            tot_ttc = self.current_totals['ttc']
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Double check status in DB if updating
            if self.loss_id:
                cursor.execute("SELECT status FROM stock_loss_documents WHERE id=?", (self.loss_id,))
                db_status = cursor.fetchone()
                if db_status and db_status[0] == "Validé":
                    conn.close()
                    messagebox.showerror("Erreur", "Ce document est déjà validé en base de données.", parent=self.window)
                    return

            if self.loss_id:
                # Update
                cursor.execute("""
                    UPDATE stock_loss_documents 
                    SET date_creation=?, type_perte=?, warehouse=?, user_id=?, status=?, total_ht=?, total_tva=?, total_ttc=?
                    WHERE id=?
                """, (date, p_type, wh, user, status, tot_ht, tot_tva, tot_ttc, self.loss_id))
                lid = self.loss_id
                cursor.execute("DELETE FROM stock_loss_lines WHERE loss_id=?", (lid,))
            else:
                # Insert
                cursor.execute("""
                    INSERT INTO stock_loss_documents (reference, date_creation, type_perte, warehouse, user_id, status, total_ht, total_tva, total_ttc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (ref, date, p_type, wh, user, status, tot_ht, tot_tva, tot_ttc))
                lid = cursor.lastrowid
                self.loss_id = lid
            
            # Save Lines & Update Stock if Validated
            for item in self.tree.get_children():
                # Values: (Ref, Des, Qty, Unit, PU, TVA, HT, TTC, Center)
                v = self.tree.item(item, 'values')
                barcode = v[0]
                name = v[1]
                qty = float(v[2])
                pu = float(v[4])
                tva = float(v[5])
                tht = float(v[6])
                tttc = float(v[7])
                center = v[8]
                
                cursor.execute("""
                    INSERT INTO stock_loss_lines (loss_id, product_barcode, product_name, quantity, unit_price, tva_rate, total_ht, total_ttc, cost_center)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (lid, barcode, name, qty, pu, tva, tht, tttc, center))
                
                if status == "Validé":
                    # 1. Decrease Stock
                    # Find product ID by barcode or name to be safe
                    cursor.execute("SELECT id, quantity FROM stock WHERE barcode=?", (barcode,))
                    prod = cursor.fetchone()
                    if not prod:
                        cursor.execute("SELECT id, quantity FROM stock WHERE product_name=?", (name,))
                        prod = cursor.fetchone()
                    
                    if prod:
                        pid, old_q = prod
                        old_q = float(old_q or 0)
                        if qty <= 0:
                            raise ValueError(f"Quantité de perte invalide ({qty}) pour {name}")
                        new_q = max(0.0, old_q - qty)
                        cursor.execute("UPDATE stock SET quantity = MAX(0, COALESCE(quantity, 0) - ?) WHERE id=?", (qty, pid))
                        
                        # 2. Log to Stock Logs
                        cursor.execute("""
                            INSERT INTO stock_logs (product_barcode, product_name, action_type, quantity_change, old_quantity, new_quantity, user, reason)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (barcode, name, f"Perte: {p_type}", -qty, old_q, new_q, user, f"Ref: {ref} - {center}"))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", f"Déclaration de Perte {status} enregistrée!", parent=self.window)
            self.current_status = status
            if status == "Validé":
                self.window.destroy()
                
        except Exception as e:
            try:
                conn.rollback()
                conn.close()
            except Exception:
                pass
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {e}", parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def load_data(self, loss_id):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, reference, date_creation, type_perte, warehouse, user_id, status FROM stock_loss_documents WHERE id=?", (loss_id,))
            doc = cursor.fetchone()
            
            if doc:
                self.entries['reference'].delete(0, tk.END)
                self.entries['reference'].insert(0, doc[1])
                try:
                    self.entries['date'].set_date(doc[2])
                except Exception as _err:
                    print(f"[WARN] stock_loss_gui.py:773: {_err}")
                self.cb_type.set(doc[3])
                if hasattr(self, 'cb_wh'):
                    self.cb_wh.set(doc[4])
                if 'user' in self.entries:
                    self.entries['user'].delete(0, tk.END)
                    self.entries['user'].insert(0, doc[5] or "Admin")
                
                self.current_status = doc[6]
                
                # Load Lines
                cursor.execute("SELECT * FROM stock_loss_lines WHERE loss_id=?", (loss_id,))
                lines = cursor.fetchall()
                for l in lines:
                    self.tree.insert("", "end", values=(l[2], l[3], l[4], "U", l[5], l[6], l[7], l[8], l[9]))
                
                self.recalculate_totals()
                
                # If validated, disable editing
                if self.current_status == "Validé":
                    self.disable_editing()
                
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Load Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def disable_editing(self):
        """Disable all interactive elements when a document is validated."""
        for entry in self.entries.values():
            try: entry.config(state="disabled")
            except Exception as _err:
                print(f"[WARN] stock_loss_gui.py:804: {_err}")
        try: self.cb_type.config(state="disabled")
        except Exception as _err:
            print(f"[WARN] stock_loss_gui.py:806: {_err}")
        if hasattr(self, 'cb_wh'):
            try: self.cb_wh.config(state="disabled")
            except Exception as _err:
                print(f"[WARN] stock_loss_gui.py:809: {_err}")
        
        # Disable buttons
        if hasattr(self, 'btn_add'): self.btn_add.config(state="disabled")
        if hasattr(self, 'btn_del'): self.btn_del.config(state="disabled")
        if hasattr(self, 'btn_save'): self.btn_save.config(state="disabled")
        if hasattr(self, 'btn_validate'): self.btn_validate.config(state="disabled")
