import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection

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

        tk.Button(config_bar, text="💾 Sauvegarder Règles", bg="#3498db", fg="white", font=("Segoe UI", 9, "bold"), command=self.save_rules).pack(side="right")

        # 2. Main Tables
        body = tk.PanedWindow(self.main_layout, orient="horizontal", bg="#f1f2f6", sashwidth=4)
        body.pack(fill="both", expand=True)

        # LEFT: Points Balance
        points_frame = tk.LabelFrame(body, text="🏆 CUMUL POINTS CLIENTS", bg="white", padx=10, pady=10, font=("Segoe UI", 10, "bold"))
        body.add(points_frame, width=600)

        search_f = tk.Frame(points_frame, bg="white", pady=5)
        search_f.pack(fill="x")
        self.ent_search = tk.Entry(search_f, width=30)
        self.ent_search.pack(side="left")
        self.ent_search.bind("<Return>", lambda _e: self.filter_clients())
        tk.Button(search_f, text="🔍", width=3, command=self.filter_clients).pack(side="left", padx=5)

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

        tk.Button(promo_frame, text="+ Créer un Coupon de Réduction", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), command=self.create_coupon).pack(fill="x", pady=5)
        tk.Button(promo_frame, text="+ Lancer une Campagne SMS", bg="#f39c12", fg="white", font=("Segoe UI", 9, "bold"), command=self.launch_sms_campaign).pack(fill="x", pady=5)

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
            conn = get_db_connection()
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
                self.tree_points.insert("", "end", values=(r[0], f"{float(r[1] or 0):.3f}", r[2], f"{val_remise:.3f} DT"), tags=(zebra_tag,))
            
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] loyalty_management_view.py:107: {_db_err}")

    def save_rules(self):
        conn = None
        try:
            rate = float((self.ent_rate.get() or "1").strip().replace(",", "."))
            val = float((self.ent_val.get() or "5").strip().replace(",", "."))
            conn = get_db_connection()
            conn.execute("CREATE TABLE IF NOT EXISTS company_setup (id INTEGER PRIMARY KEY, key TEXT UNIQUE, value TEXT)")
            conn.execute("INSERT OR REPLACE INTO company_setup (key, value) VALUES (?, ?)", ("loyalty_points_per_dt", str(rate)))
            conn.execute("INSERT OR REPLACE INTO company_setup (key, value) VALUES (?, ?)", ("loyalty_100pts_value", str(val)))
            conn.commit()
            messagebox.showinfo("Succès", f"Règles enregistrées : 1 DT = {rate} pt(s), 100 pts = {val:.3f} DT.")
            self.load_data()
        except Exception as e:
            if conn: conn.rollback()
            messagebox.showerror("Erreur", f"Impossible d'enregistrer les règles: {e}")
        finally:
            if conn: conn.close()

    def filter_clients(self):
        q = self.ent_search.get().strip().lower()
        self.load_data()
        if not q:
            return
        for iid in list(self.tree_points.get_children()):
            vals = self.tree_points.item(iid, "values")
            if vals and q not in str(vals[0]).lower():
                self.tree_points.delete(iid)

    def create_coupon(self):
        from tkinter import simpledialog
        code = simpledialog.askstring("Nouveau Coupon", "Code promo (ex: PROMO10) :")
        if not code or not code.strip():
            return
        remise = simpledialog.askstring("Remise", "Remise (ex: 10% ou 5.000 DT) :", initialvalue="10%")
        if not remise:
            return
        exp = simpledialog.askstring("Expiration", "Date d'expiration (YYYY-MM-DD) :", initialvalue="2026-12-31") or ""
        self.tree_promo.insert("", "end", values=(code.strip().upper(), "Coupon", remise.strip(), exp.strip()))
        messagebox.showinfo("Coupon créé", f"Coupon {code.strip().upper()} ({remise.strip()}) ajouté.")

    def launch_sms_campaign(self):
        count = len(self.tree_points.get_children())
        messagebox.showinfo("Campagne SMS", f"Campagne prête pour {count} client(s) fidèle(s).\nExportez ou copiez la liste pour votre passerelle SMS.")
