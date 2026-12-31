import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection

class PurchaseDocumentWindow:
    def __init__(self, parent, doc_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Règlement / Document Achat")
        self.window.geometry("1400x900")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa") # Professional light gray
        self.doc_id = doc_id
        
        self.ensure_tables_exist()
        self.setup_styles()
        self.create_layout()
        
        if doc_id:
            self.load_data(doc_id)
        else:
            self.init_new()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.window)

    def ensure_tables_exist(self):
        conn = get_db_connection()
        c = conn.cursor()
        
        # 1. Documents Table
        c.execute("""
            CREATE TABLE IF NOT EXISTS purchase_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reference TEXT UNIQUE,
                doc_date DATE,
                supplier_name TEXT,
                doc_type TEXT, -- Facture, Avoir, Bon de Commande
                status TEXT DEFAULT 'Brouillon', -- Brouillon, Validé, Payé, Annulé
                total_ht REAL DEFAULT 0,
                total_tva REAL DEFAULT 0,
                total_ttc REAL DEFAULT 0,
                amount_paid REAL DEFAULT 0,
                amount_remaining REAL DEFAULT 0,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 2. Document Lines
        c.execute("""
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
        
        # 3. Linked Payments (History for this doc)
        c.execute("""
            CREATE TABLE IF NOT EXISTS purchase_document_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id INTEGER,
                payment_date DATE,
                payment_mode TEXT,
                amount REAL,
                reference_payment TEXT,
                notes TEXT,
                FOREIGN KEY(doc_id) REFERENCES purchase_documents(id)
            )
        """)
        
        conn.commit()
        conn.close()

    def create_layout(self):
        # Main Container with Scrollbar if needed, but we'll try to fit in 1400x900
        main_frame = tk.Frame(self.window, bg="#f5f6fa")
        main_frame.pack(fill="both", expand=True)

        # === 1. HEADER (Identity) ===
        header_frame = tk.Frame(main_frame, bg="white", padx=20, pady=15, relief="raised", bd=1)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header_frame, text="📑 DOCUMENT ACHAT & RÈGLEMENT", font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0,10))
        
        fields = [
            ("N° Document:", "reference", 1, 0),
            ("Date Doc:", "date", 1, 2),
            ("Type:", "type", 1, 4),
            ("Fournisseur:", "supplier", 2, 0),
            ("Statut:", "status", 2, 4)
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=5, padx=(0,5))
            
            if key == "status":
                self.lbl_status = tk.Label(header_frame, text="Brouillon", font=("Segoe UI", 9, "bold"), bg="#f1c40f", fg="white", padx=15, pady=2)
                self.lbl_status.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "type":
                self.cb_type = ttk.Combobox(header_frame, values=["Facture", "Avoir", "Bon de Commande", "Devis"], state="readonly", width=25)
                self.cb_type.grid(row=r, column=c+1, sticky="w", padx=5)
                self.cb_type.set("Facture")
            elif key == "supplier":
                self.cb_supplier = ttk.Combobox(header_frame, width=30) # To populate from DB
                try:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale")
                    suppliers = [row[0] for row in cursor.fetchall()]
                    self.cb_supplier['values'] = suppliers
                    conn.close()
                except Exception:
                    self.cb_supplier['values'] = []
                self.cb_supplier.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "date":
                entry = tkcalendar.DateEntry(header_frame, width=22, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1, width=28)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry

        # === 2. SPLIT CONTENT (Lines & Payments) ===
        content_frame = tk.Frame(main_frame, bg="#f5f6fa")
        content_frame.pack(fill="both", expand=True, padx=10)
        
        # Left: Lines
        lines_frame = tk.LabelFrame(content_frame, text="Lignes du Document", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        lines_frame.pack(side="top", fill="both", expand=True, pady=(0,10))
        
        # Toolbar Lines
        l_toolbar = tk.Frame(lines_frame, bg="white")
        l_toolbar.pack(fill="x", pady=(0,5))
        tk.Button(l_toolbar, text="+ Ajouter Ligne", bg="#3498db", fg="white", relief="flat", command=self.add_line_dialog).pack(side="left")
        tk.Button(l_toolbar, text="- Supprimer", bg="#e74c3c", fg="white", relief="flat", padx=10, command=self.delete_line).pack(side="left", padx=5)

        cols = ("Ref", "Désignation", "Qté", "P.U. HT", "TVA %", "Total HT", "Total TTC")
        self.tree_lines = ttk.Treeview(lines_frame, columns=cols, show="headings", height=6)
        widths = [80, 250, 60, 80, 60, 80, 80]
        for i, c in enumerate(cols):
            self.tree_lines.heading(c, text=c)
            self.tree_lines.column(c, width=widths[i])
        self.tree_lines.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_lines)

        # Right/Bottom: Payments & Totals
        bottom_frame = tk.Frame(content_frame, bg="#f5f6fa")
        bottom_frame.pack(side="bottom", fill="both", expand=True)
        
        # 3. Payment History Section
        pay_frame = tk.LabelFrame(bottom_frame, text="Historique des Règlements", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        pay_frame.pack(side="left", fill="both", expand=True, padx=(0,10))
        
        # Add Payment Controls
        add_pay_frame = tk.Frame(pay_frame, bg="#f1f2f6", pady=5)
        add_pay_frame.pack(fill="x", pady=(0,5))
        
        tk.Label(add_pay_frame, text="Ajouter:", bg="#f1f2f6", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        self.cb_pay_mode = ttk.Combobox(add_pay_frame, values=["Espèce", "Chèque", "Virement", "Carte Bancaire", "Autre"], width=12, state="readonly")
        self.cb_pay_mode.pack(side="left", padx=2)
        
        self.ent_pay_date = tkcalendar.DateEntry(add_pay_frame, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_pay_date.pack(side="left", padx=2)
        self.ent_pay_ref = tk.Entry(add_pay_frame, width=10); self.ent_pay_ref.insert(0, "Ref..."); self.ent_pay_ref.pack(side="left", padx=2)
        self.ent_pay_amt = tk.Entry(add_pay_frame, width=10); self.ent_pay_amt.insert(0, "0.000"); self.ent_pay_amt.pack(side="left", padx=2)
        
        tk.Button(add_pay_frame, text="➕ Enregistrer", bg="#27ae60", fg="white", relief="flat", command=self.add_payment).pack(side="left", padx=5)
        tk.Button(add_pay_frame, text="🏷️ Étiquettes", bg="#a29bfe", fg="white", relief="flat", command=self.open_labels_for_doc).pack(side="left", padx=5)

        # Payment Table
        p_cols = ("Date", "Mode", "Référence", "Doc Lié", "Montant", "Statut")
        self.tree_pay = ttk.Treeview(pay_frame, columns=p_cols, show="headings", height=5)
        widths = [80, 80, 100, 100, 80, 80]
        for i, c in enumerate(p_cols): 
            self.tree_pay.heading(c, text=c)
            self.tree_pay.column(c, width=widths[i])
        self.tree_pay.pack(fill="both", expand=True)

        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_pay)

        # 4. Totals & Balance Section
        totals_frame = tk.LabelFrame(bottom_frame, text="Synthèse Financière", bg="white", font=("Segoe UI", 10, "bold"), padx=20, pady=20)
        totals_frame.pack(side="right", fill="y")
        
        self.lbl_total_ht = self.add_summary_row(totals_frame, "Total HT:", "0.000", 0)
        self.lbl_total_tva = self.add_summary_row(totals_frame, "Total TVA:", "0.000", 1)
        tk.Frame(totals_frame, height=1, bg="#bdc3c7").grid(row=2, column=0, columnspan=2, sticky="ew", pady=5)
        self.lbl_total_ttc = self.add_summary_row(totals_frame, "Total TTC:", "0.000", 3, "#2c3e50")
        
        tk.Label(totals_frame, text="", bg="white").grid(row=4, pady=5) # Spacer
        
        self.lbl_paid = self.add_summary_row(totals_frame, "Déjà Payé:", "0.000", 5, "#27ae60")
        tk.Frame(totals_frame, height=2, bg="#c0392b").grid(row=6, column=0, columnspan=2, sticky="ew", pady=10)
        self.lbl_rest = self.add_summary_row(totals_frame, "RESTANT DÛ:", "0.000", 7, "#c0392b", font_size=14)

        # === 5. ACTION BAR ===
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        
        # Right aligned buttons
        btn_style = {"bg": "#95a5a6", "fg": "white", "font": ("Segoe UI", 9, "bold"), "relief": "flat", "padx": 15, "pady": 5}
        
        tk.Button(action_bar, text="Fermer", command=self.window.destroy, **btn_style).pack(side="right", padx=10, pady=10)
        
        btn_style['bg'] = "#a29bfe"
        tk.Button(action_bar, text="🏷️ Étiquettes", command=self.open_labels_for_doc, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#e74c3c"
        tk.Button(action_bar, text="🛑 Annuler", command=self.cancel_doc, **btn_style).pack(side="right", padx=10)

        btn_style['bg'] = "#8e44ad"
        tk.Button(action_bar, text="📒 Compta", command=self.generate_compta, **btn_style).pack(side="right", padx=10)

        btn_style['bg'] = "#7f8c8d" 
        tk.Button(action_bar, text="📎 Joindre", command=self.attach_file, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#d35400"
        tk.Button(action_bar, text="🖨 Sans Prix", command=lambda: self.print_doc(price=False), **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#f39c12"
        tk.Button(action_bar, text="🖨 Imprimer", command=lambda: self.print_doc(price=True), **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#2980b9" 
        tk.Button(action_bar, text="🔗 Lier Facture/Avoir", command=self.link_document_dialog, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#27ae60"
        tk.Button(action_bar, text="✅ Valider", command=self.validate_document, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#3498db"
        tk.Button(action_bar, text="💾 Enregistrer", command=self.save_draft, **btn_style).pack(side="right", padx=10)

    def add_summary_row(self, parent, label, value, r, color="#2c3e50", font_size=11):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white", fg="#7f8c8d").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=f"{value} DT", font=("Segoe UI", font_size, "bold"), bg="white", fg=color)
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def init_new(self):
        self.entries['reference'].insert(0, f"DOC-{datetime.now().strftime('%Y%m%d-%H%M')}")
        # DateEntry automatically picks today
        
    def add_line_dialog(self):
        d = tk.Toplevel(self.window)
        d.title("Ajouter Ligne")
        d.geometry("500x420")
        d.configure(bg="white")
        
        fields = {}
        row = 0
        def add(label, key, def_val=""):
            nonlocal row
            tk.Label(d, text=label, bg="white").grid(row=row, column=0, padx=10, pady=5, sticky="w")
            e = tk.Entry(d, width=28)
            e.insert(0, def_val)
            e.grid(row=row, column=1, padx=10, pady=5)
            fields[key] = e
            row += 1
        
        # Reference field with auto-lookup button
        tk.Label(d, text="Ref / Code Barre:", bg="white").grid(row=row, column=0, padx=10, pady=5, sticky="w")
        ref_frame = tk.Frame(d, bg="white")
        ref_frame.grid(row=row, column=1, padx=10, pady=5, sticky="w")
        fields['ref'] = tk.Entry(ref_frame, width=20)
        fields['ref'].pack(side="left")
        
        def lookup_product():
            """Look up product from stock and auto-fill TVA + name + price"""
            ref_val = fields['ref'].get().strip()
            if not ref_val:
                return
            try:
                conn = get_db_connection()
                c = conn.cursor()
                c.execute("""
                    SELECT product_name, purchase_price, tva_rate 
                    FROM stock 
                    WHERE barcode = ? OR product_name LIKE ? 
                    LIMIT 1
                """, (ref_val, f"%{ref_val}%"))
                result = c.fetchone()
                conn.close()
                if result:
                    name, pu, tva = result
                    fields['desc'].delete(0, tk.END)
                    fields['desc'].insert(0, name)
                    fields['pu'].delete(0, tk.END)
                    fields['pu'].insert(0, f"{float(pu or 0):.3f}")
                    # Set the correct TVA rate from stock
                    tva_val = float(tva) if tva is not None else 0.0
                    cb_tva.set(str(int(tva_val)) if tva_val == int(tva_val) else str(tva_val))
            except Exception as e:
                print(f"Lookup error: {e}")
        
        tk.Button(ref_frame, text="🔍", bg="#3498db", fg="white", relief="flat",
                  command=lookup_product).pack(side="left", padx=3)
        fields['ref'].bind("<FocusOut>", lambda e: lookup_product())
        row += 1
        
        add("Désignation:", "desc")
        add("Quantité:", "qty", "1")
        add("P.U. HT:", "pu", "0.000")
        
        tk.Label(d, text="Remise (%):", bg="white").grid(row=row, column=0, padx=10, pady=5, sticky="w")
        e_rem = tk.Entry(d, width=28)
        e_rem.insert(0, "0")
        e_rem.grid(row=row, column=1, padx=10, pady=5)
        fields['remise'] = e_rem
        row += 1
        
        tk.Label(d, text="TVA (%):", bg="white").grid(row=row, column=0, padx=10, pady=5, sticky="w")
        cb_tva = ttk.Combobox(d, values=["0", "7", "13", "19"], width=25)
        cb_tva.set("0")  # Default to 0% — will be overridden by lookup
        cb_tva.grid(row=row, column=1, padx=10, pady=5)
        row += 1
        
        def confirm():
            try: 
                qty = float((fields['qty'].get() or "0").strip().replace(",", "."))
                pu = float((fields['pu'].get() or "0").strip().replace(",", "."))
                rem = float((fields['remise'].get() or "0").strip().replace(",", "."))
                tva = float((cb_tva.get() or "0").strip().replace(",", "."))
                ht = qty * pu * (1 - rem/100)
                ttc = ht * (1 + tva/100)
                
                row_tag = "evenrow" if self.tree_lines.get_children().__len__() % 2 == 0 else "oddrow"
                
                self.tree_lines.insert("", "end", values=(
                    fields['ref'].get(), fields['desc'].get(), f"{qty:.2f}",
                    f"{pu:.3f}", f"{tva:.0f}", f"{ht:.3f}", f"{ttc:.3f}", f"{rem:.0f}"
                ), tags=(row_tag,))
                self.recalculate_totals()
                d.destroy()
            except Exception: messagebox.showerror("Erreur", "Valeurs invalides")
            
        tk.Button(d, text="✅ Ajouter", bg="#27ae60", fg="white", font=("Segoe UI", 11, "bold"),
                  relief="flat", padx=20, command=confirm).grid(row=row, columnspan=2, pady=20)

    def delete_line(self):
        sel = self.tree_lines.selection()
        if sel:
            for item in sel:
                self.tree_lines.delete(item)
            self.recalculate_totals()

    def add_payment(self):
        try:
            amt = float((self.ent_pay_amt.get() or "0").strip().replace(",", "."))
            if amt <= 0: return
            
            # Values: Date, Mode, Ref, Doc Lie, Montant, Statut
            row_tag = "evenrow" if self.tree_pay.get_children().__len__() % 2 == 0 else "oddrow"
            
            self.tree_pay.insert("", "end", values=(
                self.ent_pay_date.get(),
                self.cb_pay_mode.get(),
                self.ent_pay_ref.get(),
                self.entries['reference'].get(), # Default to linking to self
                f"{amt:.3f}",
                "Validé"
            ), tags=(row_tag,))
            self.recalculate_totals()
            # Clear inputs
            self.ent_pay_amt.delete(0, tk.END); self.ent_pay_amt.insert(0, "0.000")
            self.ent_pay_ref.delete(0, tk.END); self.ent_pay_ref.insert(0, "")
        except Exception: messagebox.showerror("Erreur", "Montant invalide")

    def recalculate_totals(self):
        # 1. Sum Lines
        tot_ht, tot_tva, tot_ttc = 0, 0, 0
        for item in self.tree_lines.get_children():
            # values: Ref, Desc, Qty, PU, TVA, HT, TTC
            v = self.tree_lines.item(item, "values")
            tot_ht += float(v[5])
            tot_ttc += float(v[6])
        tot_tva = tot_ttc - tot_ht
        
        # 2. Sum Payments
        paid = 0
        for item in self.tree_pay.get_children():
             v = self.tree_pay.item(item, "values")
             paid += float(v[4]) # Index 4 is Amount now
             
        remain = tot_ttc - paid
        status = "Payé" if remain <= 0.001 and paid > 0 else "Partiellement Payé" if paid > 0 else "Non Payé"
        if tot_ttc == 0: status = "Brouillon"
        
        self.lbl_total_ht.config(text=f"{tot_ht:.3f} DT")
        self.lbl_total_tva.config(text=f"{tot_tva:.3f} DT")
        self.lbl_total_ttc.config(text=f"{tot_ttc:.3f} DT")
        self.lbl_paid.config(text=f"{paid:.3f} DT")
        self.lbl_rest.config(text=f"{remain:.3f} DT")
        self.lbl_status.config(text=status)
        
        if status == "Payé": self.lbl_status.config(bg="#27ae60", fg="white")
        elif status == "Partiellement Payé": self.lbl_status.config(bg="#f39c12", fg="white")
        else: self.lbl_status.config(bg="#e74c3c", fg="white")

    # === ACTIONS IMPLEMENTATION ===
    
    def attach_file(self):
        from tkinter import filedialog
        filename = filedialog.askopenfilename(title="Joindre un fichier", filetypes=[("Documents", "*.pdf *.jpg *.png *.docx")])
        if filename:
            messagebox.showinfo("Pièce Jointe", f"Fichier joint avec succès:\n{filename}")

    def print_doc(self, price=True):
        mode = "AVEC PRIX" if price else "SANS PRIX"
        messagebox.showinfo("Impression", f"Lancement de l'impression du document {self.entries['reference'].get()}\nMode: {mode}")

    def generate_compta(self):
        # Preview accounting entry
        ref = self.entries['reference'].get()
        ttc = self.lbl_total_ttc.cget("text")
        msg = f"--- PRÉVISUALISATION ÉCRITURE COMPTABLE ---\n\n"
        msg += f"Journal: ACHATS\n"
        msg += f"Date: {self.entries['date'].get()}\n"
        msg += f"Libellé: Facture {ref} - {self.cb_supplier.get()}\n"
        msg += f"Debit: 607 Achats Marchandises ({self.lbl_total_ht.cget('text')})\n"
        msg += f"Debit: 4456 TVA Déductible ({self.lbl_total_tva.cget('text')})\n"
        msg += f"Credit: 401 Fournisseurs ({ttc})\n"
        messagebox.showinfo("Comptabilité", msg)

    def link_document_dialog(self):
        d = tk.Toplevel(self.window)
        d.title("Lier Facture / Avoir")
        d.geometry("400x200")
        
        tk.Label(d, text="Entrez la référence du document à lier:").pack(pady=20)
        e = tk.Entry(d, width=30)
        e.pack(pady=10)
        
        def link():
            if e.get():
                messagebox.showinfo("Liaison", f"Document {e.get()} lié avec succès à ce règlement.")
                d.destroy()
        
        tk.Button(d, text="Lier le document", bg="#2980b9", fg="white", command=link).pack(pady=10)

    def cancel_doc(self):
        if messagebox.askyesno("Annuler", "Voulez-vous vraiment annuler ce document ?"):
            self.lbl_status.config(text="Annulé", bg="#7f8c8d", fg="white")
    
    def save_draft(self):
        self.save_to_db("Brouillon")
        
    def validate_document(self):
        self.save_to_db("Validé")
        
    def save_to_db(self, status_override=None):
        try:
            conn = get_db_connection()
            c = conn.cursor()
            
            # Header
            self.recalculate_totals()
            paid = float(self.lbl_paid.cget("text").split()[0])
            ttc = float(self.lbl_total_ttc.cget("text").split()[0])
            rem = float(self.lbl_rest.cget("text").split()[0])
            ht = float(self.lbl_total_ht.cget("text").split()[0])
            tva = float(self.lbl_total_tva.cget("text").split()[0])
            
            # Calculate total remise from lines
            total_remise = 0
            for item in self.tree_lines.get_children():
                v = self.tree_lines.item(item, "values")
                # Ref(0), Desc(1), Qty(2), PU(3), TVA(4), HT(5), TTC(6), Rem(7)
                if len(v) > 7:
                    qty = float(v[2])
                    pu = float(v[3])
                    rem_pct = float(v[7])
                    total_remise += qty * pu * rem_pct / 100

            final_status = status_override if status_override else self.lbl_status.cget("text")
            
            c.execute("""
                INSERT OR REPLACE INTO purchase_documents
                (reference, doc_date, supplier_name, doc_type, status, total_ht, total_tva, total_ttc, total_remise, amount_paid, amount_remaining)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                self.entries['reference'].get(), self.entries['date'].get(), 
                self.cb_supplier.get(), self.cb_type.get(), final_status,
                ht, tva, ttc, total_remise, paid, rem
            ))
            doc_id = c.lastrowid
            
            # Lines
            c.execute("DELETE FROM purchase_document_lines WHERE doc_id=?", (doc_id,))
            for item in self.tree_lines.get_children():
                v = self.tree_lines.item(item, "values")
                # Ref(0), Desc(1), Qty(2), PU(3), TVA(4), HT(5), TTC(6), Rem(7)
                rem_val = float(v[7]) if len(v) > 7 else 0
                c.execute("""
                    INSERT INTO purchase_document_lines (doc_id, product_ref, designation, quantity, price_ht, tva_rate, remise_percent, amount_ht, amount_ttc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (doc_id, v[0], v[1], float(v[2]), float(v[3]), float(v[4]), rem_val, float(v[5]), float(v[6])))
                
            # Payments
            c.execute("DELETE FROM purchase_document_payments WHERE doc_id=?", (doc_id,))
            for item in self.tree_pay.get_children():
                v = self.tree_pay.item(item, "values")
                # Values: Date(0), Mode(1), Ref(2), DocLie(3), Amt(4), Statut(5)
                c.execute("""
                    INSERT INTO purchase_document_payments (doc_id, payment_date, payment_mode, reference_payment, amount)
                    VALUES (?, ?, ?, ?, ?)
                """, (doc_id, v[0], v[1], v[2], float(v[4])))
                
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", "Document enregistré !")
            if status_override == "Validé": self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def load_data(self, doc_id):
        # Logic to load document would go here
        pass

    def open_labels_for_doc(self):
        """Open the labels generator with all items from this document."""
        items = []
        for item in self.tree_lines.get_children():
            v = self.tree_lines.item(item, "values")
            # v: Ref, Designation, Qty, PU, TVA, HT, TTC
            try:
                qty = float(v[2])
                price_ttc = float(v[6])
                unit_price = price_ttc / qty if qty > 0 else 0
                items.append({
                    'id': 0, 
                    'name': v[1],
                    'barcode': v[0],
                    'price': unit_price,
                    'qty': int(qty)
                })
            except Exception: continue
        
        if not items:
            return messagebox.showwarning("Vidé", "Aucun article dans ce document.")
            
        from stock_labels_gui import StockLabelsWindow
        StockLabelsWindow(self.window, initial_items=items)
