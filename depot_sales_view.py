import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime, timedelta
import tkcalendar
from export_utils import export_treeview_to_csv

class DepotSalesView(tk.Frame):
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
        
        tk.Label(header, text="📦 Dépôts / Ventes (Performance)", 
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
        
        self.card_ca = self.add_card(kpi_container, "Chiffre d'Affaires (H.T)", "0.000 DT", "#27ae60")
        self.card_margin = self.add_card(kpi_container, "Marge Globale", "0.000 DT (0%)", "#f1c40f")
        self.card_top = self.add_card(kpi_container, "Meilleur Dépôt", "-", "#9b59b6")

    def add_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=15, pady=10)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        # Border Left
        tk.Frame(card, bg=color, width=4).pack(side="left", fill="y", padx=(0, 10))
        
        content = tk.Frame(card, bg="white")
        content.pack(side="left", fill="both", expand=True)
        
        tk.Label(content, text=title, font=("Segoe UI", 9), fg="#7f8c8d", bg="white").pack(anchor="w")
        val_label = tk.Label(content, text=value, font=("Segoe UI", 14, "bold"), fg="#2c3e50", bg="white")
        val_label.pack(anchor="w")
        
        return val_label

    def create_grid(self):
        body = tk.Frame(self, bg="#f5f6fa")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Sidebar
        sidebar = tk.Frame(body, bg="#f5f6fa", width=150)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        
        tk.Button(sidebar, text="📈 Vue Graphique", bg="white", relief="solid", bd=1, pady=5, command=self.show_chart).pack(fill="x", pady=2)
        tk.Button(sidebar, text="📊 Exporter Analyse", bg="white", relief="solid", bd=1, pady=5, command=self.export).pack(fill="x", pady=2)
        tk.Button(sidebar, text="🏆 Top Articles", bg="white", relief="solid", bd=1, pady=5, command=self.top_articles).pack(fill="x", pady=2)
        
        # Grid
        columns = ("depot", "count", "ca", "cost", "margin", "percent")
        self.tree = ttk.Treeview(body, columns=columns, show="headings", height=15)
        
        self.tree.heading("depot", text="Nom du Dépôt")
        self.tree.heading("count", text="Nb Ventes")
        self.tree.heading("ca", text="C.A Hors Taxe")
        self.tree.heading("cost", text="Coût Ventes (PUMP)")
        self.tree.heading("margin", text="Marge Brute")
        self.tree.heading("percent", text="Contribution (%)")
        
        self.tree.column("depot", width=150)
        self.tree.column("count", width=80, anchor="center")
        self.tree.column("ca", width=120, anchor="e")
        self.tree.column("cost", width=120, anchor="e")
        self.tree.column("margin", width=120, anchor="e")
        self.tree.column("percent", width=80, anchor="e")
        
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

        # Base Query for Revenue per Depot
        # We need to compute sums grouped by Depot
        # Cost Logic: Join sales_lines -> stock (for PUMP)
        # Revenue Logic: sales_documents.total_ht
        
        query = """
            SELECT d.name, d.id
            FROM depots d
        """
        if selected_depot != "Tous":
            query += " WHERE d.name = ?"
            cursor.execute(query, (selected_depot,))
        else:
            cursor.execute(query)
            
        depots = cursor.fetchall()
        
        results = []
        global_ca = 0
        global_margin = 0
        
        for depot_name, depot_id in depots:
            # 1. Get Sales Summary (Count, CA)
            cursor.execute("""
                SELECT COUNT(id), SUM(total_ht)
                FROM sales_documents
                WHERE depot_id = ? AND date >= ? AND date < ? AND status = 'Validé'
            """, (depot_id, start, end))
            res_sales = cursor.fetchone()
            count = res_sales[0] or 0
            ca = res_sales[1] or 0
            
            # 2. Get Cost of Goods Sold (COGS)
            # Sum(Quantity * Stock.PurchasePrice) for lines in these docs
            cursor.execute("""
                SELECT SUM(l.quantity * COALESCE(st.purchase_price, 0))
                FROM sales_lines l
                JOIN sales_documents s ON l.doc_id = s.id
                LEFT JOIN stock st ON l.product_ref = st.barcode
                WHERE s.depot_id = ? AND s.date >= ? AND s.date < ? AND s.status = 'Validé'
            """, (depot_id, start, end))
            cost = cursor.fetchone()[0] or 0
            
            margin = ca - cost
            results.append({
                "depot": depot_name,
                "count": count,
                "ca": ca,
                "cost": cost,
                "margin": margin
            })
            
            global_ca += ca
            global_margin += margin

        conn.close()
        
        # Sort by CA Desc
        results.sort(key=lambda x: x['ca'], reverse=True)
        
        # Populate Grid and Calculate KPIs
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        top_depot_name = "-"
        if results:
            top_depot_name = results[0]['depot']
            
        for r in results:
            contrib = 0
            if global_ca > 0:
                contrib = (r['ca'] / global_ca) * 100
                
            self.tree.insert("", "end", values=(
                r['depot'],
                r['count'],
                f"{r['ca']:.3f}",
                f"{r['cost']:.3f}",
                f"{r['margin']:.3f}",
                f"{r['margin']:.3f}",
                f"{contrib:.1f}%"
            ), tags=('evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow',))
            
        # Update Cards
        gm_percent = 0
        if global_ca > 0:
            gm_percent = (global_margin / global_ca) * 100
            
        self.card_ca.config(text=f"{global_ca:.3f} DT")
        self.card_margin.config(text=f"{global_margin:.3f} DT ({gm_percent:.1f}%)")
        self.card_top.config(text=top_depot_name)

    def show_chart(self):
        messagebox.showinfo("Graphique", "Visualisation (Pie/Bar) à venir.")
        
    def export(self):
        export_treeview_to_csv(self.tree, "depot_sales_performance_export", self)
        
    def top_articles(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Sélectionnez un dépôt pour voir ses Top Articles.")
            return
        
        depot_name = self.tree.item(sel[0])['values'][0]
        messagebox.showinfo("Top Articles", f"Affichage des articles les plus vendus pour: {depot_name}")
