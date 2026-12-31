import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_low_stock_notifications, get_db_connection

class StockDepotView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.create_header()
        self.create_filters()
        self.create_tree()
        self.load_data()

    def create_header(self):
        header = tk.Frame(self, bg="#2c3e50", height=60)
        header.pack(fill="x")
        
        tk.Label(header, text="📦 État de Stock par Dépôt", 
                 font=("Segoe UI", 16, "bold"), fg="white", bg="#2c3e50").pack(side="left", padx=20, pady=10)
        
        actions = tk.Frame(header, bg="#2c3e50")
        actions.pack(side="right", padx=20)
        
        tk.Button(actions, text="📊 Exporter l'État Global", bg="#27ae60", fg="white", 
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=10,
                  command=self.export_excel).pack(side="left", padx=5)

    def create_filters(self):
        filter_frame = tk.Frame(self, bg="white", pady=10)
        filter_frame.pack(fill="x", padx=10, pady=10)
        
        # Search
        tk.Label(filter_frame, text="Recherche (🔍):", bg="white").pack(side="left", padx=5)
        self.ent_search = tk.Entry(filter_frame, width=30)
        self.ent_search.pack(side="left", padx=5)
        self.ent_search.bind("<Return>", self.load_data)
        
        # Category
        tk.Label(filter_frame, text="Famille:", bg="white").pack(side="left", padx=10)
        self.cb_category = ttk.Combobox(filter_frame, state="readonly", width=20)
        self.cb_category.pack(side="left", padx=5)
        self.cb_category.bind("<<ComboboxSelected>>", self.load_data)
        
        # Zero Stock Toggle
        self.var_hide_zero = tk.BooleanVar(value=False)
        tk.Checkbutton(filter_frame, text="Masquer les articles épuisés", variable=self.var_hide_zero, bg="white",
                       command=self.load_data).pack(side="left", padx=15)

        # Refresh
        tk.Button(filter_frame, text="🔄 Actualiser", command=self.load_data).pack(side="left", padx=20)
        
        # Right Actions
        tk.Button(filter_frame, text="🔍 Fiche Article", command=self.show_detail).pack(side="right", padx=5)
        tk.Button(filter_frame, text="📍 Localiser", command=self.show_location).pack(side="right", padx=5)

    def create_tree(self):
        # Initial columns, will be rebuilt dynamically
        self.tree_frame = tk.Frame(self)
        self.tree_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        self.tree = ttk.Treeview(self.tree_frame, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        self.scrollbar_y = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.scrollbar_x = ttk.Scrollbar(self.tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=self.scrollbar_y.set, xscrollcommand=self.scrollbar_x.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.scrollbar_y.grid(row=0, column=1, sticky="ns")
        self.scrollbar_x.grid(row=1, column=0, sticky="ew")
        
        self.tree_frame.columnconfigure(0, weight=1)
        self.tree_frame.rowconfigure(0, weight=1)

    def load_categories(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM stock WHERE category IS NOT NULL AND category != ''")
        cats = ["Toutes"] + [row[0] for row in cursor.fetchall()]
        self.cb_category['values'] = cats
        if not self.cb_category.get(): self.cb_category.set("Toutes")
        conn.close()

    def load_data(self, event=None):
        if not self.cb_category['values']: self.load_categories()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Get List of Depots for Columns
        cursor.execute("SELECT id, name FROM depots ORDER BY id")
        depots = cursor.fetchall()
        
        # 2. Rebuild Tree Columns
        base_cols = ["barcode", "name", "unit"]
        depot_cols = [f"depot_{d[0]}" for d in depots]
        calc_cols = ["total_qty", "total_val"]
        
        all_cols = base_cols + depot_cols + calc_cols
        self.tree['columns'] = all_cols
        
        self.tree.heading("barcode", text="Référence")
        self.tree.heading("name", text="Désignation")
        self.tree.heading("unit", text="Unité")
        
        self.tree.column("barcode", width=100)
        self.tree.column("name", width=250)
        self.tree.column("unit", width=60, anchor="center")
        
        for d in depots:
            col_id = f"depot_{d[0]}"
            self.tree.heading(col_id, text=d[1])
            self.tree.column(col_id, width=100, anchor="e")
            
        self.tree.heading("total_qty", text="Total Global")
        self.tree.heading("total_val", text="Valeur Stock (DT)")
        self.tree.column("total_qty", width=100, anchor="e")
        self.tree.column("total_val", width=120, anchor="e")
        
        # 3. Build Query
        # We need a LEFT JOIN for each depot or grouping
        # Simpler approach: Fetch all products, then fetch all stock_depots map
        
        search = self.ent_search.get().lower()
        cat = self.cb_category.get()
        
        query = "SELECT barcode, product_name, unit, price, quantity, category FROM stock WHERE 1=1"
        params = []
        
        if search:
            query += " AND (barcode LIKE ? OR product_name LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
        if cat != "Toutes":
            query += " AND category = ?"
            params.append(cat)
            
        cursor.execute(query, params)
        products = cursor.fetchall() # List of (barcode, name, unit, price, global_qty, family)
        
        # Fetch Depot Breakdown
        cursor.execute("SELECT product_barcode, depot_id, quantity FROM stock_depots")
        stock_map = {} # {(barcode, depot_id): qty}
        for row in cursor.fetchall():
            stock_map[(row[0], row[1])] = row[2]
            
        # 4. Populate Tree
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for p in products:
            barcode = p[0]
            name = p[1]
            unit = p[2] or "U"
            price = p[3] or 0
            
            # Build Row Values
            row_values = [barcode, name, unit]
            
            p_total = 0
            
            for d in depots:
                d_qty = stock_map.get((barcode, d[0]), 0)
                # If depot 1 (Main) and no entry in stock_map, use global stock if applicable? 
                # Since we seeded, it should be fine. But let's assume stock_map is truth.
                # Fallback: If no stock_depots entry exists AT ALL for this product, maybe it's new?
                # For now use d_qty.
                
                row_values.append(f"{d_qty:.3f}")
                p_total += d_qty
            
            val_total = p_total * price
            
            if self.var_hide_zero.get() and p_total <= 0:
                continue
                
            row_values.append(f"{p_total:.3f}")
            row_values.append(f"{val_total:.3f}")
            
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=row_values, tags=(zebra_tag,))
            
        conn.close()

    def show_detail(self):
        # Open Article Details (Reuse existing)
        pass

    def show_location(self):
        messagebox.showinfo("Localisation", "Information de localisation non disponible pour cet article.")

    def export_excel(self):
        messagebox.showinfo("Export", "Fonctionnalité d'export en cours de développement.")
