import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class UnifiedFinancialLedger:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Professional Accounting Interface
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. KPI Ribbon (Top)
        kpi_frame = tk.Frame(self.main_layout, bg="#f1f2f6")
        kpi_frame.pack(fill="x", pady=(0, 20))
        
        self.kpi_income = self.create_kpi_card(kpi_frame, "ENTRÉES (TOTAL)", "0.000 DT", "#27ae60", 0)
        self.kpi_expense = self.create_kpi_card(kpi_frame, "SORTIES (TOTAL)", "0.000 DT", "#e74c3c", 1)
        self.kpi_net = self.create_kpi_card(kpi_frame, "SOLDE NET", "0.000 DT", "#2980b9", 2)

        # 2. Advanced Filters
        filter_bar = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=15, pady=10)
        filter_bar.pack(fill="x", pady=(0, 15))
        
        tk.Label(filter_bar, text="Filtrer par Flux:", bg="white").pack(side="left")
        self.cb_type = ttk.Combobox(filter_bar, values=["Tout", "Entrées (Recettes)", "Sorties (Dépenses)"])
        self.cb_type.set("Tout")
        self.cb_type.pack(side="left", padx=10)
        
        tk.Label(filter_bar, text="Source:", bg="white").pack(side="left", padx=(20, 0))
        self.cb_cat = ttk.Combobox(filter_bar, values=["Tout", "Vente", "Achat", "Salaire", "Charge Fixe"])
        self.cb_cat.set("Tout")
        self.cb_cat.pack(side="left", padx=10)

        tk.Button(filter_bar, text="Générer Rapport PDF 🖨️", bg="#34495e", fg="white", padx=15).pack(side="right")
        tk.Button(filter_bar, text="Actualiser 🔄", bg="#2980b9", fg="white", command=self.load_data, padx=10).pack(side="right", padx=10)

        # 3. Universal Transaction Grid
        grid_container = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(fill="both", expand=True)

        cols = ("Date", "Source", "Description", "Tiers / Bénéficiaire", "Référence Doc", "Montant", "Type")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", height=20)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=120, anchor="center")
        
        self.tree.column("Description", width=300, anchor="w")
        self.tree.column("Tiers / Bénéficiaire", width=200, anchor="w")
        
        self.tree.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

    def create_kpi_card(self, parent, title, val, color, col):
        f = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=20, pady=15)
        f.grid(row=0, column=col, sticky="ew", padx=(0 if col==0 else 10, 0))
        tk.Label(f, text=title, font=("Segoe UI", 9, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
        lbl = tk.Label(f, text=val, font=("Segoe UI", 16, "bold"), fg=color, bg="white")
        lbl.pack(anchor="w", pady=(5, 0))
        parent.columnconfigure(col, weight=1)
        return lbl

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # This query joins Caisse with allocations where possible
            query = """
                SELECT date, category, description, partner, reference, amount, type 
                FROM caisse 
                ORDER BY date DESC, id DESC
                LIMIT 500
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            
            total_in = 0
            total_out = 0
            
            for r in rows:
                amt = abs(float(r[5] or 0))
                tp = r[6]
                
                # Format type for UI
                is_in = tp in ("income", "IN", "in", "entrée", "recette")
                nice_type = "🟢 RECETTE" if is_in else "🔴 DÉPENSE"
                if is_in: total_in += amt
                else: total_out += amt
                
                # Category Styling
                tag = "normal"
                if r[1] == "Vente": tag = "sale"
                elif r[1] == "Achat": tag = "purchase"
                elif r[1] == "Salaire": tag = "salary"
                
                row_idx = len(self.tree.get_children())
                zebra_tag = "evenrow" if row_idx % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    r[0], r[1], r[2], r[3], r[4], f"{amt:.3f}", nice_type
                ), tags=(tag, zebra_tag))
            
            self.tree.tag_configure("sale", foreground="#27ae60")
            self.tree.tag_configure("purchase", foreground="#c0392b")
            self.tree.tag_configure("salary", foreground="#d35400")
            
            self.kpi_income.config(text=f"{total_in:.3f} DT")
            self.kpi_expense.config(text=f"{total_out:.3f} DT")
            self.kpi_net.config(text=f"{total_in - total_out:.3f} DT")
            
            conn.close()
        except Exception as e:
            print(f"Financial Load Error: {e}")
