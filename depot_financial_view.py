import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime, timedelta
import tkcalendar
from export_utils import export_treeview_to_csv

class DepotFinancialView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        self.create_header()
        self.create_kpi_cards()
        self.create_grid()
        self.load_data()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=60)
        header.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header, text="💰 Dépôts Règlements (Trésorerie)", 
                 font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=10)
        
        # Filter Frame
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right", padx=10)
        
        # Depot Selector
        tk.Label(filter_frame, text="Dépôt:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        self.cb_depot = ttk.Combobox(filter_frame, state="readonly", width=15)
        self.cb_depot.pack(side="left", padx=5)
        self.cb_depot.bind("<<ComboboxSelected>>", self.load_data)
        
        tk.Label(filter_frame, text="|", bg="white", fg="#bdc3c7").pack(side="left", padx=10)
        
        # Date Range
        tk.Label(filter_frame, text="Période:", bg="white").pack(side="left", padx=5)
        self.date_from = tkcalendar.DateEntry(filter_frame, width=10)
        self.date_from.pack(side="left", padx=5)
        # Default start of month
        self.date_from.set_date(datetime.now().replace(day=1))
        
        tk.Label(filter_frame, text="au", bg="white").pack(side="left")
        self.date_to = tkcalendar.DateEntry(filter_frame, width=10)
        self.date_to.pack(side="left", padx=5)
        
        tk.Button(filter_frame, text="🔄 Actualiser", bg="#3498db", fg="white", 
                  relief="flat", command=self.load_data).pack(side="left", padx=10)

    def create_kpi_cards(self):
        kpi_container = tk.Frame(self, bg="#f5f6fa")
        kpi_container.pack(fill="x", padx=10, pady=(0, 10))
        
        self.card_total = self.add_card(kpi_container, "Total Encaissé", "0.000 DT", "#27ae60")
        self.card_cash = self.add_card(kpi_container, "Espèces (Caisse)", "0.000 DT", "#f39c12")
        self.card_check = self.add_card(kpi_container, "Chèques / Traites", "0.000 DT", "#3498db")

    def add_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=15, pady=10)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        # Border Left
        tk.Frame(card, bg=color, width=4).pack(side="left", fill="y", padx=(0, 10))
        
        content = tk.Frame(card, bg="white")
        content.pack(side="left", fill="both", expand=True)
        
        tk.Label(content, text=title, font=("Segoe UI", 9), fg="#7f8c8d", bg="white").pack(anchor="w")
        val_label = tk.Label(content, text=value, font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white")
        val_label.pack(anchor="w")
        
        return val_label

    def create_grid(self):
        body = tk.Frame(self, bg="#f5f6fa")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Sidebar
        sidebar = tk.Frame(body, bg="#f5f6fa", width=150)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        
        tk.Button(sidebar, text="💰 Collecte de Fonds", bg="white", relief="solid", bd=1, pady=5, command=self.collect_funds).pack(fill="x", pady=2)
        tk.Button(sidebar, text="📊 Exporter État", bg="white", relief="solid", bd=1, pady=5, command=self.export).pack(fill="x", pady=2)
        tk.Button(sidebar, text="🖨️ Imprimer Bordereau", bg="white", relief="solid", bd=1, pady=5, command=self.print_report).pack(fill="x", pady=2)
        tk.Button(sidebar, text="🔍 Détails Transactions", bg="white", relief="solid", bd=1, pady=5, command=self.show_details).pack(fill="x", pady=2)
        
        # Grid
        columns = ("depot", "espece", "cheque", "tpe", "autre", "total")
        self.tree = ttk.Treeview(body, columns=columns, show="headings", height=15)
        
        self.tree.heading("depot", text="Dépôt / Point de Vente")
        self.tree.heading("espece", text="Total Espèce")
        self.tree.heading("cheque", text="Chèque / Traite")
        self.tree.heading("tpe", text="TPE / Carte")
        self.tree.heading("autre", text="Autres")
        self.tree.heading("total", text="Total Général")
        
        self.tree.column("depot", width=150)
        self.tree.column("espece", width=100, anchor="e")
        self.tree.column("cheque", width=100, anchor="e")
        self.tree.column("tpe", width=100, anchor="e")
        self.tree.column("autre", width=80, anchor="e")
        self.tree.column("total", width=120, anchor="e")
        
        self.tree.pack(side="left", fill="both", expand=True)
        apply_zebra_tags(self.tree)

    def load_data(self, event=None):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Load Depots Combo if empty
        if not self.cb_depot['values']:
            cursor.execute("SELECT name FROM depots")
            depots = ["Tous"] + [row[0] for row in cursor.fetchall()]
            self.cb_depot['values'] = depots
            self.cb_depot.current(0)

        start = self.date_from.get_date()
        end = self.date_to.get_date() + timedelta(days=1)
        selected_depot = self.cb_depot.get()

        # Query Logic: Aggregate by Depot and Pivot by Mode (ensure reglements table exists)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reglements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT, amount REAL, mode TEXT, depot_id INTEGER, doc_id INTEGER, client_name TEXT
            )
        """)
        query = """
            SELECT d.name, 
                   SUM(CASE WHEN r.mode = 'Espèce' THEN r.amount ELSE 0 END) as cash,
                   SUM(CASE WHEN r.mode IN ('Chèque', 'Traite') THEN r.amount ELSE 0 END) as paper,
                   SUM(CASE WHEN r.mode IN ('TPE', 'Carte Bancaire') THEN r.amount ELSE 0 END) as card,
                   SUM(CASE WHEN r.mode NOT IN ('Espèce', 'Chèque', 'Traite', 'TPE', 'Carte Bancaire') THEN r.amount ELSE 0 END) as other
            FROM depots d
            LEFT JOIN reglements r ON d.id = r.depot_id AND r.date >= ? AND r.date < ?
        """
        params = [start, end]
        
        if selected_depot != "Tous":
            query += " WHERE d.name = ?"
            params.append(selected_depot)
        
        query += " GROUP BY d.id"
            
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        total_all = 0
        total_cash = 0
        total_checks = 0
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in rows:
            depot = row[0]
            cash = row[1] or 0
            paper = row[2] or 0
            card = row[3] or 0
            other = row[4] or 0
            total_depot = cash + paper + card + other
            
            self.tree.insert("", "end", values=(
                depot,
                f"{cash:.3f}",
                f"{paper:.3f}",
                f"{card:.3f}",
                f"{other:.3f}",
                f"{total_depot:.3f}"
            ), tags=('evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow',))
            
            total_all += total_depot
            total_cash += cash
            total_checks += paper

        # Cards
        self.card_total.config(text=f"{total_all:.3f} DT")
        self.card_cash.config(text=f"{total_cash:.3f} DT")
        self.card_check.config(text=f"{total_checks:.3f} DT")
        
        conn.close()

    def collect_funds(self):
        messagebox.showinfo("Collecte", "Module de transfert de fonds à venir.")
        
    def export(self):
        export_treeview_to_csv(self.tree, "depot_financial_export", self)
        
    def print_report(self):
        messagebox.showinfo("Print", "Impression non implémentée.")
        
    def show_details(self):
        messagebox.showinfo("Détail", "Vue détaillée des transactions à venir.")
