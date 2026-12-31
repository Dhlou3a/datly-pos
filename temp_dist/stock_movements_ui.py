import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME

class StockMovementsWindow:
    def __init__(self, parent, product_id=None, movement_type=None):
        self.window = tk.Toplevel(parent)
        title = "Historique des Mouvements (Logs)"
        if product_id:
            title += " (Article Spécifique)"
        self.window.title(title)
        self.window.geometry("1100x700")
        self.window.state("zoomed")
        self.window.configure(bg="#f0f0f0")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.product_id = product_id
        self.movement_type = movement_type # e.g. 'OUT', 'IN', 'SALE'
        
        self.create_layout()
        self.load_data()
        
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#2c3e50", height=50)
        header.pack(fill="x")
        
        ICON = "📊" if not self.movement_type else "🚚"
        tk.Label(header, text=f"{ICON} Historique / Mouvements de Stock", font=("Segoe UI", 14, "bold"), bg="#2c3e50", fg="white").pack(side="left", padx=20, pady=10)
        
        # Filters (Only if not single product?)
        filter_frame = tk.Frame(self.window, bg="white", pady=10)
        filter_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(filter_frame, text="Période:", bg="white").pack(side="left", padx=5)
        self.period_cb = ttk.Combobox(filter_frame, values=["Aujourd'hui", "Cette Semaine", "Ce Mois", "Tout"], state="readonly")
        self.period_cb.current(3) # Default to TOUT to avoid empty screen confusion
        self.period_cb.pack(side="left", padx=5)
        self.period_cb.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
        if not self.product_id:
            tk.Label(filter_frame, text="Article:", bg="white").pack(side="left", padx=5)
            self.search_entry = tk.Entry(filter_frame, width=30)
            self.search_entry.pack(side="left", padx=5)
            tk.Button(filter_frame, text="🔍", command=self.load_data).pack(side="left")
            
        tk.Button(filter_frame, text="Actualiser", command=self.load_data).pack(side="right", padx=10)

        # Table
        cols = ("ID", "Date", "Type", "Article", "Quantité", "Ancien", "Nouveau", "Utilisateur", "Réf Pièce")
        self.tree = ttk.Treeview(self.window, columns=cols, show="headings", height=20)
        
        self.tree.heading("ID", text="ID")
        self.tree.column("ID", width=50)
        
        self.tree.heading("Date", text="Date & Heure")
        self.tree.column("Date", width=140)
        
        self.tree.heading("Type", text="Type Mvmt")
        self.tree.column("Type", width=100)
        
        self.tree.heading("Article", text="Article")
        self.tree.column("Article", width=250)
        
        self.tree.heading("Quantité", text="Mouvement")
        self.tree.column("Quantité", width=80, anchor="e")
        
        self.tree.heading("Ancien", text="Anc. Qté")
        self.tree.column("Ancien", width=80, anchor="e")
        
        self.tree.heading("Nouveau", text="Nouv. Qté")
        self.tree.column("Nouveau", width=80, anchor="e")
        
        self.tree.heading("Utilisateur", text="Utilisateur")
        self.tree.column("Utilisateur", width=120)
        
        self.tree.heading("Réf Pièce", text="Raison / Note")
        self.tree.column("Réf Pièce", width=150)
        
        # Tags for colors
        self.tree.tag_configure("IN", background="#e8f8f5", foreground="#27ae60") # Greenish
        self.tree.tag_configure("OUT", background="#fdedec", foreground="#c0392b") # Reddish
        self.tree.tag_configure("SALE", background="#ffffff", foreground="black")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
    def load_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # 1. Build Query from STOCK_LOGS
            query = """
                SELECT id, timestamp, action_type, product_name, quantity_change, old_quantity, new_quantity, user, reason 
                FROM stock_logs 
                WHERE 1=1
            """
            params = []
            
            if self.product_id:
                query += " AND product_barcode = (SELECT barcode FROM stock WHERE id=?)"
                params.append(self.product_id)
            
            if self.movement_type:
                query += " AND action_type = ?"
                params.append(self.movement_type)
                
            # Period filter
            period = self.period_cb.get()
            if period == "Aujourd'hui":
                query += " AND date(timestamp) >= date('now')"
            elif period == "Cette Semaine":
                query += " AND date(timestamp) >= date('now', '-7 days')"
            elif period == "Ce Mois":
                query += " AND date(timestamp) >= date('now', 'start of month')"
            
            # Search entry if available
            if hasattr(self, 'search_entry'):
                search = self.search_entry.get()
                if search:
                    query += " AND product_name LIKE ?"
                    params.append(f"%{search}%")
            
            query += " ORDER BY id DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            for row in rows:
                m_type = str(row[2]).upper()
                tag = "SALE"
                if m_type in ["IN", "ACHAT", "RECEPTION", "ENTRÉE", "CORRECTION_PLUS", "AJOUT", "INVENTAIRE"]: tag = "IN"
                if m_type in ["OUT", "VENTE", "PERTE", "SORTIE", "CORRECTION_MOINS"]: tag = "OUT"
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(tag, zebra_tag))
                
        except Exception as e:
            print(f"Error loading stock movements: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    btn = tk.Button(root, text="Test History", command=lambda: StockMovementsWindow(root))
    btn.pack(padx=20, pady=20)
    root.mainloop()
