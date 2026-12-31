import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
import tkcalendar

class StockHistoryView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.article_map = {} # {name_ref: barcode}
        
        self.create_header()
        self.create_grid()
        self.load_depots()
        self.load_articles()

    def create_header(self):
        # Top Header
        header_top = tk.Frame(self, bg="#34495e", height=50)
        header_top.pack(fill="x")
        tk.Label(header_top, text="📜 Historique & Mouvements", font=("Segoe UI", 14, "bold"), fg="white", bg="#34495e").pack(side="left", padx=15, pady=10)
        
        # Filter Bar
        filter_frame = tk.Frame(self, bg="white", pady=10)
        filter_frame.pack(fill="x", padx=10, pady=10)
        
        # Article Picker
        tk.Label(filter_frame, text="Article:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        self.cb_article = ttk.Combobox(filter_frame, width=40)
        self.cb_article.pack(side="left", padx=5)
        self.cb_article.bind('<KeyRelease>', self.filter_articles)
        self.cb_article.bind("<<ComboboxSelected>>", self.load_data)
        
        # Depot
        tk.Label(filter_frame, text="Dépôt:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(15,5))
        self.cb_depot = ttk.Combobox(filter_frame, state="readonly", width=15)
        self.cb_depot.pack(side="left", padx=5)
        self.cb_depot.bind("<<ComboboxSelected>>", self.load_data)

        # Date Range
        tk.Label(filter_frame, text="Du:", bg="white").pack(side="left", padx=(15,5))
        self.date_from = tkcalendar.DateEntry(filter_frame, width=12, background='darkblue',
                                            foreground='white', borderwidth=2, date_pattern='dd/mm/yyyy')
        self.date_from.pack(side="left", padx=5)
        # Set default to start of month
        today = datetime.now()
        start_month = today.replace(day=1)
        self.date_from.set_date(start_month)
        
        tk.Label(filter_frame, text="Au:", bg="white").pack(side="left", padx=5)
        self.date_to = tkcalendar.DateEntry(filter_frame, width=12, background='darkblue',
                                          foreground='white', borderwidth=2, date_pattern='dd/mm/yyyy')
        self.date_to.pack(side="left", padx=5)
        
        tk.Button(filter_frame, text="🔍 Filtrer", bg="#3498db", fg="white", command=self.load_data).pack(side="left", padx=15)
        
        # Initial Stock Display
        self.lbl_initial = tk.Label(filter_frame, text="Stock Initial: -", font=("Segoe UI", 10, "bold"), bg="#dee2e6", padx=10, pady=2)
        self.lbl_initial.pack(side="right", padx=10)

    def create_grid(self):
        # Container for Grid + Sidebar
        body = tk.Frame(self, bg="#f5f6fa")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Sidebar Actions
        sidebar = tk.Frame(body, bg="#f5f6fa", width=150)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        
        actions = [
            ("🖨️ Imprimer Fiche", self.print_ledger),
            ("📊 Analyse Flux", self.analyze_flow),
            ("🔍 Tracer Doc", self.trace_doc),
            ("🔄 Recalculer", self.recalculate)
        ]
        
        for text, cmd in actions:
            tk.Button(sidebar, text=text, command=cmd, bg="white", relief="solid", bd=1, pady=5).pack(fill="x", pady=2)
            
        # Treeview
        columns = ("date", "type", "ref", "depot", "in", "out", "balance")
        self.tree = ttk.Treeview(body, columns=columns, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("date", text="Date & Heure")
        self.tree.heading("type", text="Type Doc")
        self.tree.heading("ref", text="N° Pièce")
        self.tree.heading("depot", text="Dépôt")
        self.tree.heading("in", text="Entrée (+)")
        self.tree.heading("out", text="Sortie (-)")
        self.tree.heading("balance", text="Stock Cumulé")
        
        self.tree.column("date", width=120)
        self.tree.column("type", width=80)
        self.tree.column("ref", width=100)
        self.tree.column("depot", width=100)
        self.tree.column("in", width=80, anchor="e")
        self.tree.column("out", width=80, anchor="e")
        self.tree.column("balance", width=100, anchor="e")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Tags
        self.tree.tag_configure("in", foreground="#27ae60")
        self.tree.tag_configure("out", foreground="#c0392b")
        self.tree.tag_configure("balance", font=("Segoe UI", 9, "bold"))

    def load_depots(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM depots")
        depots = ["Tous"] + [row[0] for row in cursor.fetchall()]
        self.cb_depot['values'] = depots
        self.cb_depot.current(0)
        conn.close()
        
    def load_articles(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT barcode, product_name FROM stock")
        rows = cursor.fetchall()
        self.article_list = [f"{r[1]} | {r[0]}" for r in rows]
        self.article_map = {f"{r[1]} | {r[0]}": r[0] for r in rows}
        self.cb_article['values'] = self.article_list
        conn.close()
        
    def filter_articles(self, event):
        typed = self.cb_article.get().lower()
        if typed == '':
            self.cb_article['values'] = self.article_list
        else:
            filtered = [item for item in self.article_list if typed in item.lower()]
            self.cb_article['values'] = filtered

    def load_data(self, event=None):
        selection = self.cb_article.get()
        if not selection or selection not in self.article_map:
            return
            
        barcode = self.article_map[selection]
        depot_name = self.cb_depot.get()
        date_start = self.date_from.get_date()
        date_end = self.date_to.get_date() + timedelta(days=1) # Include end date
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Calculate Initial Stock (Sum of changes BEFORE start date)
        # Note: This relies on the ledger being complete. If legacy data exists without ledger, this might be off.
        # Fallback: We might need a "snapshot" or just rely on dynamic calc.
        # For now, we assume ledger starts from 0 or a "Stock Initial" entry was made.
        
        init_query = "SELECT SUM(quantity_change) FROM stock_ledger WHERE product_barcode = ? AND transaction_date < ?"
        init_params = [barcode, date_start]
        
        if depot_name != "Tous":
            init_query += " AND depot_id = (SELECT id FROM depots WHERE name = ?)"
            init_params.append(depot_name)
            
        cursor.execute(init_query, init_params)
        initial_stock = cursor.fetchone()[0] or 0.0
        
        self.lbl_initial.config(text=f"Stock Initial: {initial_stock:.3f}")
        
        # 2. Fetch Movements in Range
        query = """
            SELECT l.transaction_date, l.doc_type, l.doc_ref, d.name, l.quantity_change
            FROM stock_ledger l
            LEFT JOIN depots d ON l.depot_id = d.id
            WHERE l.product_barcode = ? AND l.transaction_date >= ? AND l.transaction_date < ?
        """
        params = [barcode, date_start, date_end]
        
        if depot_name != "Tous":
            query += " AND d.name = ?"
            params.append(depot_name)
            
        query += " ORDER BY l.transaction_date ASC, l.id ASC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # 3. Populate Grid with Running Balance
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        current_balance = initial_stock
        
        for row in rows:
            date_str = row[0]
            doc_type = row[1]
            ref = row[2]
            depot = row[3]
            change = row[4]
            
            # Update Balance
            current_balance += change
            
            # Format
            in_qty = f"{change:.3f}" if change > 0 else ""
            out_qty = f"{abs(change):.3f}" if change < 0 else ""
            tag = "in" if change > 0 else "out"
            
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(
                date_str, doc_type, ref, depot, in_qty, out_qty, f"{current_balance:.3f}"
            ), tags=(tag, zebra_tag))
            
        conn.close()

    def print_ledger(self):
        messagebox.showinfo("Impression", "Génération du PDF en cours... (Simulation)")
        
    def analyze_flow(self):
        messagebox.showinfo("Analyse", "Graphique des flux Entrants/Sortants à venir.")
        
    def trace_doc(self):
        sel = self.tree.selection()
        if not sel: return
        item = self.tree.item(sel[0])
        ref = item['values'][2]
        messagebox.showinfo("Trace", f"Ouverture du document {ref}...")
        
    def recalculate(self):
        # Admin function to fix sync issues if any
        # Could re-sum all ledger entries and update 'stock' table?
        pass
