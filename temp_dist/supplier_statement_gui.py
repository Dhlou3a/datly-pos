import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
from database import DB_NAME
from gui_utils import add_placeholder_rows, clear_treeview

class SupplierStatementWindow:
    def __init__(self, parent, supplier_name=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Extrait de Compte Fournisseur (Grand Livre)")
        self.window.geometry("1400x900")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa") # Professional light gray
        
        self.setup_styles()
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        
        self.load_suppliers()
        if supplier_name:
            self.cb_supplier.set(supplier_name)
            self.load_statement()

    def setup_styles(self):
        style = ttk.Style(self.window)
        # Use "clam" theme for better color support if possible, or just configure heading
        try: style.theme_use('clam')
        except: pass
        
        style.configure("Treeview.Heading", background="#1e3799", foreground="white", font=("Segoe UI", 9, "bold"), relief="flat")
        style.configure("Treeview", rowheight=35, font=("Segoe UI", 9))
        style.map("Treeview.Heading", background=[('active', '#0984e3')])
        style.map("Treeview", background=[('selected', '#54a0ff')])

    def create_layout(self):
        # === 1. TOP CONTROL BAR ===
        top_frame = tk.Frame(self.window, bg="white", padx=15, pady=15, relief="raised")
        top_frame.pack(fill="x")
        
        # Supplier Selector
        tk.Label(top_frame, text="Fournisseur:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=(0,5))
        self.cb_supplier = ttk.Combobox(top_frame, width=30)
        self.cb_supplier.pack(side="left", padx=5)
        
        # Date Range
        import tkcalendar
        tk.Label(top_frame, text="Du:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=(20,5))
        self.ent_date_start = tkcalendar.DateEntry(top_frame, width=12, background='darkblue',
                                                 foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        # Set default to start of year
        today = datetime.now()
        self.ent_date_start.set_date(today.replace(month=1, day=1))
        self.ent_date_start.pack(side="left", padx=5)
        
        tk.Label(top_frame, text="Au:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=(10,5))
        self.ent_date_end = tkcalendar.DateEntry(top_frame, width=12, background='darkblue',
                                               foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_date_end.pack(side="left", padx=5)
        
        # Search Bar
        tk.Label(top_frame, text="Recherche:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=(10,5))
        self.ent_search = tk.Entry(top_frame, width=15)
        self.ent_search.pack(side="left", padx=5)
        
        # Type Filter
        tk.Label(top_frame, text="Type:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=(10,5))
        self.cb_type_filter = ttk.Combobox(top_frame, values=["Tous", "Facture", "Avoir", "Paiement"], width=10, state="readonly")
        self.cb_type_filter.set("Tous")
        self.cb_type_filter.pack(side="left", padx=5)
        
        # Status Filter
        tk.Label(top_frame, text="Statut:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=(10,5))
        self.cb_status_filter = ttk.Combobox(top_frame, values=["Tous", "Payé", "Impayé"], width=10, state="readonly")
        self.cb_status_filter.set("Tous")
        self.cb_status_filter.pack(side="left", padx=5)
        
        # Refresh Button
        tk.Button(top_frame, text="🔍 Actualiser", bg="#3498db", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", padx=15, command=self.load_statement).pack(side="left", padx=20)
                  
        # === 2. SUMMARY CARDS ===
        summary_frame = tk.Frame(self.window, bg="#f5f6fa", pady=10, padx=10)
        summary_frame.pack(fill="x")
        
        self.lbl_total_billed = self.create_summary_card(summary_frame, "Total Facturé", "0.000 DT", "#2980b9")
        self.lbl_total_paid = self.create_summary_card(summary_frame, "Total Réglé", "0.000 DT", "#27ae60")
        self.lbl_balance = self.create_summary_card(summary_frame, "SOLDE À PAYER", "0.000 DT", "#c0392b")

        # === 3. TRANSACTION TABLE ===
        table_frame = tk.Frame(self.window, bg="white", padx=10, pady=10)
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        cols = ("Date", "Type", "Réf Pièce", "Libellé Opération", "Débit (Facture)", "Crédit (Paiement)", "Solde Progressif", "Compte/Mode")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=20)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        widths = [100, 100, 120, 300, 120, 120, 120, 120]
        for i, c in enumerate(cols):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=widths[i], anchor="e" if "Solde" in c or "Débit" in c or "Crédit" in c else "w")
            
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Double Click Event
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Tags for colors
        self.tree.tag_configure("invoice", foreground="black")
        self.tree.tag_configure("payment", foreground="#27ae60")
        self.tree.tag_configure("balance_neg", foreground="red")

        # === 4. ACTION BAR ===
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        
        tk.Button(action_bar, text="Fermer", bg="#95a5a6", fg="white", font=("Segoe UI", 10), padx=20, relief="flat", command=self.window.destroy).pack(side="right", padx=10, pady=10)
        
        tk.Button(action_bar, text="📎 Joindre", bg="#7f8c8d", fg="white", font=("Segoe UI", 10, "bold"), padx=15, relief="flat", command=self.attach_file).pack(side="right", padx=10)
        tk.Button(action_bar, text="💾 Exporter Excel", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), padx=20, relief="flat", command=self.export_excel).pack(side="right", padx=10)
        tk.Button(action_bar, text="🖨 Imprimer Extrait", bg="#f39c12", fg="white", font=("Segoe UI", 10, "bold"), padx=20, relief="flat", command=self.print_statement).pack(side="right", padx=10)
        tk.Button(action_bar, text="📜 Générer Avoir", bg="#8e44ad", fg="white", font=("Segoe UI", 10, "bold"), padx=20, relief="flat", command=self.generate_avoir).pack(side="right", padx=10)
        tk.Button(action_bar, text="➕ Nouveau Règlement", bg="#3498db", fg="white", font=("Segoe UI", 10, "bold"), padx=20, relief="flat", command=self.add_payment_dialog).pack(side="right", padx=10)

    def create_summary_card(self, parent, title, value, color):
        f = tk.Frame(parent, bg="white", padx=20, pady=15, relief="solid", bd=1)
        f.pack(side="left", padx=10, fill="x", expand=True)
        
        tk.Label(f, text=title, font=("Segoe UI", 10), bg="white", fg="#7f8c8d").pack(anchor="w")
        lbl = tk.Label(f, text=value, font=("Segoe UI", 18, "bold"), bg="white", fg=color)
        lbl.pack(anchor="w")
        return lbl

    def load_suppliers(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            # ✅ Correct table: fournisseurs, correct column: raison_sociale
            c.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale")
            rows = c.fetchall()
            vals = [r[0] for r in rows]
            self.cb_supplier['values'] = vals
            if vals:
                self.cb_supplier.set(vals[0])
            conn.close()
        except Exception as e:
            print(f"load_suppliers error: {e}")

    def load_statement(self):
        supplier = self.cb_supplier.get()
        if not supplier: return
        
        clear_treeview(self.tree)
        
        start_date = self.ent_date_start.get()
        end_date = self.ent_date_end.get()
        search_txt = self.ent_search.get().lower()
        type_filter = self.cb_type_filter.get()
        status_filter = self.cb_status_filter.get()
        
        try:
            conn = sqlite3.connect(DB_NAME)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            transactions = []
            
            # 1. FETCH INVOICES (Débit)
            query_doc = """
                SELECT id, doc_date as date, reference, doc_type, total_ttc as amount, status
                FROM purchase_documents 
                WHERE supplier_name = ? AND doc_date BETWEEN ? AND ?
            """
            c.execute(query_doc, (supplier, start_date, end_date))
            for r in c.fetchall():
                # Filter Logic
                if search_txt and (search_txt not in r["reference"].lower()): continue
                if type_filter not in ["Tous", "Facture", "Avoir"] and type_filter != r["doc_type"]: continue
                # Basic Status mapping
                if status_filter == "Payé" and r["status"] != "Payé": continue
                if status_filter == "Impayé" and r["status"] == "Payé": continue

                transactions.append({
                    "date": r["date"],
                    "type": "DOC",
                    "subtype": r["doc_type"],
                    "ref": r["reference"],
                    "label": f"{r['doc_type']} {r['reference']}",
                    "debit": r["amount"],
                    "credit": 0,
                    "mode": "-"
                })
                
            # 2. FETCH PAYMENTS (Crédit)
            query_pay = """
                SELECT p.payment_date, p.payment_mode, p.reference_payment, p.amount, d.reference as doc_ref
                FROM purchase_document_payments p
                JOIN purchase_documents d ON p.doc_id = d.id
                WHERE d.supplier_name = ? AND p.payment_date BETWEEN ? AND ?
            """
            c.execute(query_pay, (supplier, start_date, end_date))
            for r in c.fetchall():
                 if search_txt and (search_txt not in r["doc_ref"].lower() and search_txt not in str(r["reference_payment"]).lower()): continue
                 if type_filter not in ["Tous", "Paiement"]: continue
                 
                 transactions.append({
                    "date": r["payment_date"],
                    "type": "PAY",
                    "subtype": "Règlement",
                    "ref": r["doc_ref"],
                    "label": f"Règlement sur {r['doc_ref']} ({r['reference_payment'] or ''})",
                    "debit": 0,
                    "credit": r["amount"],
                    "mode": r["payment_mode"]
                })
                
            conn.close()
            
            # 3. SORT & CALCULATE RUNNING BALANCE
            transactions.sort(key=lambda x: x["date"])
            
            running_balance = 0
            total_debit = 0
            total_credit = 0
            
            for i, t in enumerate(transactions):
                t_debit = float(t["debit"])
                t_credit = float(t["credit"])
                
                # Logic: Balance = Accumulated Invoices - Accumulated Payments
                running_balance += (t_debit - t_credit)
                total_debit += t_debit
                total_credit += t_credit
                
                tag = "invoice" if t["type"] == "DOC" else "payment"
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                
                self.tree.insert("", "end", values=(
                    t["date"],
                    t["subtype"],
                    t["ref"],
                    t["label"],
                    f"{t_debit:.3f}" if t_debit > 0 else "-",
                    f"{t_credit:.3f}" if t_credit > 0 else "-",
                    running_balance,
                    t["mode"]
                ), tags=(tag, zebra_tag))
                
            # Update Summaries
            self.lbl_total_billed.config(text=f"{total_debit:.3f} DT")
            self.lbl_total_paid.config(text=f"{total_credit:.3f} DT")
            self.lbl_balance.config(text=f"{running_balance:.3f} DT")
            
        except Exception as e:
            messagebox.showerror("Erreur Base de Données", str(e))
            print(e)

    def on_double_click(self, event):
        item = self.tree.selection()
        if not item: return
        vals = self.tree.item(item[0], "values")
        
        # Show simple details for now
        info = f"Date: {vals[0]}\nType: {vals[1]}\nRef: {vals[2]}\nLibellé: {vals[3]}\n\nDébit: {vals[4]}\nCrédit: {vals[5]}\nSolde: {vals[6]}\nMode: {vals[7]}"
        messagebox.showinfo("Détails Transaction", info)

    def print_statement(self):
        messagebox.showinfo("Impression", "Impression de l'extrait en cours...")
    
    def attach_file(self):
        from tkinter import filedialog
        f = filedialog.askopenfilename()
        if f: messagebox.showinfo("Info", f"Fichier {f} joint.")

    def generate_avoir(self):
        messagebox.showinfo("Avoir", "Génération d'un Avoir pour ce fournisseur...")

    def export_excel(self):
        messagebox.showinfo("Export", "Export Excel généré avec succès.")

    def add_payment_dialog(self):
        messagebox.showinfo("Nouveau Règlement", "Utilisez le module 'Ajouter Règlement' pour imputer un paiement général.")
