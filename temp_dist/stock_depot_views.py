"""
Stock Views for Multi-Depot System
- Stock par Dépôts: View stock for a single depot
- Stock Tous les Dépôts: View combined stock across all depots
"""
import tkinter as tk
from tkinter import ttk
import sqlite3
from database import DB_NAME
from depot_manager import DepotManager
from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders

class StockParDepotsWindow:
    """View stock for a selected depot"""
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Stock par Dépôts")
        self.window.geometry("1200x700")
        self.window.state("zoomed")
        self.window.configure(bg="white")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_ui()
        self.load_depots()
    
    def create_ui(self):
        # Header
        header = tk.Frame(self.window, bg="#1e3799", height=60)
        header.pack(fill="x")
        tk.Label(header, text="📦 Stock par Dépôts", font=("Segoe UI", 18, "bold"),
                bg="#1e3799", fg="white").pack(side="left", padx=20, pady=15)
        
        # Filter bar
        filter_frame = tk.Frame(self.window, bg="white", pady=15)
        filter_frame.pack(fill="x", padx=20)
        
        tk.Label(filter_frame, text="Sélectionner Dépôt:", font=("Segoe UI", 11, "bold"),
                bg="white").pack(side="left", padx=10)
        
        self.depot_cb = ttk.Combobox(filter_frame, width=30, state="readonly")
        self.depot_cb.pack(side="left", padx=5)
        self.depot_cb.bind("<<ComboboxSelected>>", lambda e: self.load_stock())
        
        tk.Button(filter_frame, text="🔄 Actualiser", bg="#3498db", fg="white",
                 command=self.load_stock, padx=15, pady=5).pack(side="left", padx=10)

        # Export Button
        tk.Button(filter_frame, text="📤 Exporter", bg="#27ae60", fg="white",
                 command=self.export_excel, padx=15, pady=5).pack(side="left")
        
        # Stats
        self.stats_label = tk.Label(filter_frame, text="Total Articles: 0 | Valeur: 0.000 TND",
                                    font=("Segoe UI", 10), bg="white", fg="#7f8c8d")
        self.stats_label.pack(side="right", padx=10)
        
        # Table with Canvas-based dark headers
        cols = ("CODE", "IMEI", "DESIGNATION", "QTE", "P.ACHAT", "P.DETAIL", "P.GROS", "TOTAL", "CATEGORIE")
        widths = [100, 130, 250, 70, 90, 90, 90, 100, 120]
        
        self.tree, vsb, hsb, table_container = create_styled_table(self.window, cols, widths)
        table_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
    
    def load_depots(self):
        """Load depot list from stock locations"""
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT location FROM stock WHERE location IS NOT NULL AND location != ''")
            locations = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            if not locations:
                locations = ["Principal"] # Default
                
            self.depot_cb['values'] = locations
            if locations:
                self.depot_cb.current(0)
                self.load_stock()
        except:
            self.depot_cb['values'] = ["Principal"]
            self.depot_cb.current(0)
    
    def load_stock(self):
        """Load stock for selected location from database"""
        clear_and_fill_placeholders(self.tree)
        
        selected_location = self.depot_cb.get()
        if not selected_location:
            return
            
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT barcode, numero_serie, product_name, quantity, purchase_price, price, prix_gros, 
                       COALESCE(category, famille, 'Non classé')
                FROM stock 
                WHERE location = ?
            """, (selected_location,))
            
            rows = cursor.fetchall()
            conn.close()
            
            total_items = 0
            total_value = 0.0
            
            # Re-clear if searching
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            if not rows:
                add_placeholder_rows(self.tree)
            else:
                for idx, row in enumerate(rows):
                    code, imei, name, qty, p_achat, p_detail, p_gros, cat = row
                    qty = float(qty or 0)
                    p_achat = float(p_achat or 0)
                    p_detail = float(p_detail or 0)
                    p_gros = float(p_gros or 0)
                    valeur = qty * p_achat
                    
                    total_items += 1
                    total_value += valeur
                    
                    tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                    self.tree.insert("", "end", values=(
                        code, imei or "", name, f"{qty:g}",
                        f"{p_achat:.3f}", f"{p_detail:.3f}", f"{p_gros:.3f}", 
                        f"{valeur:.3f}", cat or ""
                    ), tags=(tag,))
            
            self.stats_label.config(text=f"Total Articles: {total_items} | Valeur: {total_value:,.3f} TND")
        except Exception as e:
            print(f"Error loading depot stock: {e}")

    def export_excel(self):
        from export_utils import export_treeview_to_csv
        export_treeview_to_csv(self.tree, "stock_par_depot", self.window)


class StockTousLesDepotsWindow:
    """View combined stock across all depots"""
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Stock Tous les Dépôts")
        self.window.geometry("1400x700")
        self.window.state("zoomed")
        self.window.configure(bg="white")
        
        x = (self.window.winfo_screenwidth() - 1400) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1400x700+{x}+{y}")
        
        self.create_ui()
        self.load_stock()
    
    def create_ui(self):
        # Header
        header = tk.Frame(self.window, bg="#1e3799", height=60)
        header.pack(fill="x")
        tk.Label(header, text="🏘️ Stock Tous les Dépôts", font=("Segoe UI", 18, "bold"),
                bg="#1e3799", fg="white").pack(side="left", padx=20, pady=15)
        
        tk.Button(header, text="🔄 Actualiser", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold"), command=self.load_stock,
                 padx=15, pady=8).pack(side="right", padx=20)

        # Export Button
        tk.Button(header, text="📤 Exporter Tout", bg="#f39c12", fg="white",
                 font=("Segoe UI", 10, "bold"), command=self.export_excel,
                 padx=15, pady=8).pack(side="right", padx=5)
        
        # Stats
        stats_frame = tk.Frame(self.window, bg="white", pady=10)
        stats_frame.pack(fill="x", padx=20)
        
        self.stats_label = tk.Label(stats_frame, text="Chargement...",
                                    font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50")
        self.stats_label.pack()
        
        # Table with Canvas-based dark headers
        cols = ("DEPOT", "CODE", "IMEI", "DESIGNATION", "QTE", "P.ACHAT", "P.DETAIL", "P.GROS", "TOTAL", "CATEGORIE")
        widths = [120, 100, 130, 250, 70, 90, 90, 90, 100, 120]
        
        self.tree, vsb, hsb, table_container = create_styled_table(self.window, cols, widths)
        table_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
    
    def load_stock(self):
        """Load stock from all locations from database"""
        clear_and_fill_placeholders(self.tree)
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT location, barcode, numero_serie, product_name, quantity, purchase_price, price, prix_gros, 
                       COALESCE(category, famille, 'Non classé')
                FROM stock 
                WHERE quantity > 0
                ORDER BY location, product_name
            """)
            
            rows = cursor.fetchall()
            conn.close()
            
            total_items = 0
            total_value = 0.0
            depot_totals = {}
            
            # Clear placeholders
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            if not rows:
                add_placeholder_rows(self.tree)
            else:
                for idx, row in enumerate(rows):
                    loc, code, imei, name, qty, p_achat, p_detail, p_gros, cat = row
                    loc = loc or "Non spécifié"
                    qty = float(qty or 0)
                    p_achat = float(p_achat or 0)
                    p_detail = float(p_detail or 0)
                    p_gros = float(p_gros or 0)
                    valeur = qty * p_achat
                    
                    total_items += 1
                    total_value += valeur
                    
                    if loc not in depot_totals:
                        depot_totals[loc] = {'items': 0, 'value': 0.0}
                    depot_totals[loc]['items'] += 1
                    depot_totals[loc]['value'] += valeur
                    
                    tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                    self.tree.insert("", "end", values=(
                        loc, code, imei or "", name, f"{qty:g}",
                        f"{p_achat:.3f}", f"{p_detail:.3f}", f"{p_gros:.3f}", 
                        f"{valeur:.3f}", cat or ""
                    ), tags=(tag,))
            
            # Update stats
            depot_summary = " | ".join([f"{name}: {data['items']} art." 
                                        for name, data in depot_totals.items()])
            self.stats_label.config(
                text=f"Total Global: {total_items} articles | Valeur: {total_value:,.3f} TND\n{depot_summary}"
            )
        except Exception as e:
            print(f"Error loading all depots stock: {e}")
            self.stats_label.config(text=f"Erreur: {e}")

    def export_excel(self):
        from export_utils import export_treeview_to_csv
        export_treeview_to_csv(self.tree, "stock_tous_depots", self.window)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    
    # Test both windows
    StockParDepotsWindow(root)
    StockTousLesDepotsWindow(root)
    
    root.mainloop()
