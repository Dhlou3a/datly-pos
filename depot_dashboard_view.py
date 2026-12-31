import tkinter as tk
from tkinter import ttk
import sqlite3
from database import DB_NAME, get_db_connection

class DepotDashboardView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.pack(fill="both", expand=True)
        
        self.create_header()
        self.create_kpi_area()
        self.create_shortcuts()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=80)
        header.pack(fill="x", padx=20, pady=20)
        
        tk.Label(header, text="Bienvenue dans la Gestion des Dépôts", 
                 font=("Segoe UI", 24, "bold"), bg="white", fg="#2c3e50").pack(anchor="w")
        tk.Label(header, text="Vue d'ensemble de votre stock et logistique", 
                 font=("Segoe UI", 12), bg="white", fg="#7f8c8d").pack(anchor="w")

    def create_kpi_area(self, event=None):
        # Container
        kpi_frame = tk.Frame(self, bg="white")
        kpi_frame.pack(fill="x", padx=20, pady=10)
        
        # Fetch Data
        stock_val, stock_count, alert_count = self.get_kpi_data()
        
        self.draw_kpi_card(kpi_frame, "Valeur Stock Globale", f"{stock_val:.3f} DT", "#3498db")
        self.draw_kpi_card(kpi_frame, "Articles en Stock", f"{stock_count}", "#2ecc71")
        self.draw_kpi_card(kpi_frame, "Alertes Stock Bas", f"{alert_count}", "#e74c3c")
        self.draw_kpi_card(kpi_frame, "Dépôts Actifs", "3", "#9b59b6")

    def draw_kpi_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, width=250, height=120)
        card.pack(side="left", padx=10, fill="y")
        card.pack_propagate(False)
        
        # Left color strip
        tk.Frame(card, bg=color, width=5).pack(side="left", fill="y")
        
        content = tk.Frame(card, bg="white", padx=15, pady=15)
        content.pack(side="left", fill="both", expand=True)
        
        tk.Label(content, text=title, font=("Segoe UI", 10, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
        tk.Label(content, text=value, font=("Segoe UI", 20, "bold"), fg="#2c3e50", bg="white").pack(anchor="w", pady=5)

    def create_shortcuts(self):
        sc_frame = tk.LabelFrame(self, text="Accès Rapide", font=("Segoe UI", 12, "bold"), bg="white", padx=20, pady=20)
        sc_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        shortcuts = [
            ("📦 Stock par Dépôt", "STOCK_DEPOT"),
            ("📝 Bon de Sortie", "MOVEMENTS"),
            ("🚚 Transfert Inter-Dépôt", "REPORT_TRANSFER"),
            ("📉 Analyse Ventes", "REPORT_SALES")
        ]
        
        for text, view in shortcuts:
            btn = tk.Button(sc_frame, text=text, font=("Segoe UI", 12),
                          bg="#f1f2f6", fg="#2f3542", relief="flat", padx=20, pady=15, cursor="hand2")
            btn.pack(side="left", padx=10, fill="x", expand=True)
            # Bind in controller would be better, but for now just visual placeholder or need parent callback
            # Since this is a view, we can't easily switch strictly from here without ref parent.
            # We'll just leave them as indicators for now or simple visual blocks.
            
    def get_kpi_data(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Calculate using purchase_price for asset value
        cursor.execute("SELECT SUM(quantity * purchase_price), SUM(quantity) FROM stock")
        res = cursor.fetchone()
        val = res[0] or 0
        count = res[1] or 0
        
        cursor.execute("SELECT COUNT(*) FROM stock WHERE quantity <= seuil")
        alert = cursor.fetchone()[0]
        
        conn.close()
        return val, count, alert
