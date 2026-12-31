import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME

class LoyaltyManagementView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Modern Marketing/Loyalty Dashboard
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Config Bar (Loyalty Rules)
        config_bar = tk.LabelFrame(self.main_layout, text="⚙️ CONFIGURATION PROGRAMME FIDÉLITÉ", bg="white", padx=15, pady=15, font=("Segoe UI", 10, "bold"))
        config_bar.pack(fill="x", pady=(0, 20))

        tk.Label(config_bar, text="1 DT Dépensé =", bg="white").pack(side="left")
        self.ent_rate = tk.Entry(config_bar, width=5, relief="solid", bd=1)
        self.ent_rate.insert(0, "1")
        self.ent_rate.pack(side="left", padx=5)
        tk.Label(config_bar, text="Point(s)", bg="white").pack(side="left")

        tk.Label(config_bar, text=" | Valeur 100 Points =", bg="white", padx=20).pack(side="left")
        self.ent_val = tk.Entry(config_bar, width=8, relief="solid", bd=1)
        self.ent_val.insert(0, "5.000")
        self.ent_val.pack(side="left", padx=5)
        tk.Label(config_bar, text="DT de remise", bg="white").pack(side="left")

        tk.Button(config_bar, text="💾 Sauvegarder Règles", bg="#3498db", fg="white", font=("Segoe UI", 9, "bold")).pack(side="right")

        # 2. Main Tables
        body = tk.PanedWindow(self.main_layout, orient="horizontal", bg="#f1f2f6", sashwidth=4)
        body.pack(fill="both", expand=True)

        # LEFT: Points Balance
        points_frame = tk.LabelFrame(body, text="🏆 CUMUL POINTS CLIENTS", bg="white", padx=10, pady=10, font=("Segoe UI", 10, "bold"))
        body.add(points_frame, width=600)

        search_f = tk.Frame(points_frame, bg="white", pady=5)
        search_f.pack(fill="x")
        tk.Entry(search_f, width=30).pack(side="left")
        tk.Button(search_f, text="🔍", width=3).pack(side="left", padx=5)

        cols = ("Client", "Total Dépensé", "Points Acquis", "Valeur Remise Disp.")
        self.tree_points = ttk.Treeview(points_frame, columns=cols, show="headings", height=20)
        for c in cols:
            self.tree_points.heading(c, text=c)
            self.tree_points.column(c, width=100, anchor="center")
        self.tree_points.column("Client", width=200, anchor="w")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_points)
        
        self.tree_points.pack(fill="both", expand=True)

        # RIGHT: Promotions & Coupons
        promo_frame = tk.LabelFrame(body, text="📢 PROMOTIONS & COUPONS", bg="white", padx=10, pady=10, font=("Segoe UI", 10, "bold"))
        body.add(promo_frame)

        tk.Button(promo_frame, text="+ Créer un Coupon de Réduction", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold")).pack(fill="x", pady=5)
        tk.Button(promo_frame, text="+ Lancer une Campagne SMS", bg="#f39c12", fg="white", font=("Segoe UI", 9, "bold")).pack(fill="x", pady=5)

        cols_p = ("Code", "Type", "Remise", "Expire le")
        self.tree_promo = ttk.Treeview(promo_frame, columns=cols_p, show="headings", height=15)
        for cp in cols_p:
            self.tree_promo.heading(cp, text=cp)
            self.tree_promo.column(cp, width=80, anchor="center")
            
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_promo)
            
        self.tree_promo.pack(fill="both", expand=True, pady=10)

    def load_data(self):
        # Simulation for now as we need to link with sales_documents
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # This would normally query sales_documents grouped by client
            query = """
                SELECT client_name, SUM(total_ttc), CAST(SUM(total_ttc) AS INT) 
                FROM sales_documents 
                WHERE client_name != 'Passager' 
                GROUP BY client_name
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            
            for i in self.tree_points.get_children(): self.tree_points.delete(i)
            for r in rows:
                val_remise = (r[2] / 100) * 5.0 # based on default rule
                zebra_tag = "evenrow" if len(self.tree_points.get_children()) % 2 == 0 else "oddrow"
                self.tree_points.insert("", "end", values=(r[0], f"{r[1]:.3f}", r[2], f"{val_remise:.3f} DT"), tags=(zebra_tag,))
            
            conn.close()
        except: pass
