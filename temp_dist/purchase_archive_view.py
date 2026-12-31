import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from datetime import datetime

class PurchaseArchiveView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Professional Master Purchase Ledger
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Universal Control Bar
        control_bar = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=15, pady=10)
        control_bar.pack(fill="x", pady=(0, 15))

        # Search
        tk.Label(control_bar, text="🔍", bg="white", font=("Segoe UI", 12)).pack(side="left")
        self.ent_search = tk.Entry(control_bar, width=30, font=("Segoe UI", 10), relief="flat")
        self.ent_search.pack(side="left", padx=10)
        self.ent_search.bind("<Return>", lambda e: self.load_data())

        # Filters
        filter_frame = tk.Frame(control_bar, bg="white")
        filter_frame.pack(side="right")

        tk.Label(filter_frame, text="Type:", bg="white").pack(side="left", padx=5)
        self.cb_type = ttk.Combobox(filter_frame, values=["Tous", "BC (Commande)", "BR (Réception)", "Facture", "Avoir"], width=15, state="readonly")
        self.cb_type.set("Tous")
        self.cb_type.pack(side="left")

        tk.Label(filter_frame, text="Période:", bg="white").pack(side="left", padx=10)
        self.cb_period = ttk.Combobox(filter_frame, values=["Tout", "Aujourd'hui", "Ce Mois", "Année"], width=12, state="readonly")
        self.cb_period.set("Tout")
        self.cb_period.pack(side="left")

        tk.Button(control_bar, text="Actualiser 🔄", bg="#2980b9", fg="white", command=self.load_data).pack(side="right", padx=15)

        # 2. Main Data Grid
        grid_container = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(fill="both", expand=True)

        cols = ("Date", "Type", "Référence", "Fournisseur", "Total HT", "Total TVA", "Total TTC", "Statut")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", height=20)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=120, anchor="center")
        
        self.tree.column("Fournisseur", width=250, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 3. Sidebar Actions
        sidebar = tk.Frame(self.main_layout, bg="#dfe6e9", width=200, padx=10, pady=10)
        sidebar.pack(side="right", fill="y", padx=(15, 0))
        
        btns = [
            ("📄 Voir Document", "#34495e"),
            ("✏️ Modifier Document", "#2980b9"),
            ("🗑️ Annuler Document", "#c0392b"),
            ("separator", ""),
            ("🖨️ Imprimer Bon", "#7f8c8d"),
            ("🚚 Transformer en BR", "#27ae60"),
            ("💰 Enregistrer Paiement", "#f39c12")
        ]
        
        for text, color in btns:
            if text == "separator":
                tk.Frame(sidebar, height=1, bg="#bdc3c7").pack(fill="x", pady=10)
                continue
            tk.Button(sidebar, text=text, bg=color, fg="white", font=("Segoe UI", 9, "bold"), pady=8).pack(fill="x", pady=2)

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        search = self.ent_search.get().lower()
        doc_type = self.cb_type.get()
        period = self.cb_period.get()
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Note: We use tiers_name for purchases
            query = "SELECT date, doc_type, reference, tiers_name, total_ht, total_tva, total_ttc, status FROM purchase_documents WHERE 1=1"
            params = []
            
            if search:
                query += " AND (LOWER(reference) LIKE ? OR LOWER(tiers_name) LIKE ?)"
                params.extend([f"%{search}%", f"%{search}%"])
            
            if doc_type != "Tous":
                map_type = {"BC (Commande)": "commande", "BR (Réception)": "reception", "Facture": "facture", "Avoir": "avoir"}
                query += " AND doc_type = ?"
                params.append(map_type.get(doc_type))
            
            query += " ORDER BY date DESC, id DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            for r in rows:
                dt_map = {"commande": "📋 Commande", "reception": "🚚 Réception", "facture": "📄 Facture", "avoir": "↩️ Avoir"}
                nice_type = dt_map.get(r[1], r[1])
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    r[0], nice_type, r[2], r[3], 
                    f"{r[4]:.3f}", f"{r[5]:.3f}", f"{r[6]:.3f}", r[7]
                ), tags=(zebra_tag,))
                
            conn.close()
        except Exception as e:
            print(f"Purchase Archive Error: {e}")
