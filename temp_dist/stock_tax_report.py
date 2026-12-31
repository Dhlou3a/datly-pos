import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME

from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders

class StockTaxReportWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Etat de stock par taxes")
        self.window.geometry("1200x800")
        self.window.state("zoomed")
        self.window.configure(bg="white")
        
        # Center the window
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry('{}x{}+{}+{}'.format(width, height, x, y))
        
        self.create_layout()
        self.load_data()
        
    def create_layout(self):
        # 1. Header (Standard Clean Header)
        header = tk.Frame(self.window, bg="#1e3799", height=60)
        header.pack(fill="x")
        
        tk.Label(header, text="Etat de stock par taxes", font=("Segoe UI", 16, "bold"), bg="#1e3799", fg="white").pack(side="left", padx=30, pady=15)

        # 2. KPI Cards (Clean look)
        kpi_frame = tk.Frame(self.window, bg="white", pady=10)
        kpi_frame.pack(fill="x", padx=20)
        
        def mk_stat_card(parent, title, value, icon, color):
            card = tk.Frame(parent, bg="white", bd=1, relief="solid", highlightthickness=0, highlightbackground="#e0e0e0")
            card.pack(side="left", fill="x", expand=True, padx=5)
            
            # Colored left strip
            tk.Frame(card, bg=color, width=5).pack(side="left", fill="y")
            
            content = tk.Frame(card, bg="white", padx=10, pady=10)
            content.pack(side="left", fill="both", expand=True)
            
            tk.Label(content, text=title, font=("Segoe UI", 9, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
            val_lbl = tk.Label(content, text=value, font=("Segoe UI", 14, "bold"), fg="#2c3e50", bg="white")
            val_lbl.pack(anchor="w")
            
            return val_lbl
            
        self.lbl_total_items = mk_stat_card(kpi_frame, "Total Articles", "0", "📦", "#3498db")
        self.lbl_total_value = mk_stat_card(kpi_frame, "Valeur Stock (TTC)", "0.000", "💰", "#2ecc71")
        self.lbl_alerts = mk_stat_card(kpi_frame, "Alertes Stock", "0", "⚠️", "#e74c3c")

        # 3. Filters
        filter_frame = tk.Frame(self.window, bg="white", pady=10)
        filter_frame.pack(fill="x", padx=20)
        
        tk.Label(filter_frame, text="Catégorie:", bg="white").pack(side="left")
        self.cat_cb = ttk.Combobox(filter_frame, width=20, state="readonly")
        self.cat_cb.pack(side="left", padx=5)
        self.cat_cb.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
        tk.Button(filter_frame, text="Actualiser", command=self.load_data, bg="#f1f2f6", relief="flat", padx=10).pack(side="left", padx=10)
        
        tk.Button(filter_frame, text="📤 Exporter Excel", bg="#27ae60", fg="white", relief="flat", font=("Segoe UI", 9, "bold"), padx=15, pady=5, command=self.export_excel).pack(side="right")

        # 4. Table (Unified Design)
        cols = ("CODE", "DESIGNATION", "CATEGORIE", "STOCK", "PMP", "VAL. HT", "TVA %", "TVA", "TOTAL TTC")
        widths = [100, 300, 150, 80, 100, 100, 80, 100, 110]
        
        self.tree, vsb, hsb, table_container = create_styled_table(self.window, cols, widths)
        table_container.pack(fill="both", expand=True, padx=20, pady=10)

    def load_data(self):
        clear_and_fill_placeholders(self.tree)
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # 1. Load categories for filter if empty
            if not self.cat_cb['values']:
                cursor.execute("""
                    SELECT DISTINCT category FROM stock WHERE category IS NOT NULL AND category != ''
                    UNION
                    SELECT DISTINCT famille FROM stock WHERE famille IS NOT NULL AND famille != ''
                """)
                cats = [row[0] for row in cursor.fetchall()]
                self.cat_cb['values'] = ["-- Toutes --"] + cats
                self.cat_cb.set("-- Toutes --")

            # 2. Build Query
            query = "SELECT barcode, product_name, COALESCE(category, famille, 'Non classé'), quantity, purchase_price, tva_rate FROM stock WHERE 1=1"
            params = []
            
            selected_cat = self.cat_cb.get()
            if selected_cat and selected_cat != "-- Toutes --":
                query += " AND (category = ? OR famille = ?)"
                params.extend([selected_cat, selected_cat])
                
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            total_items_count = 0
            total_val_ttc = 0.0
            alerts_count = 0

            if not rows:
                add_placeholder_rows(self.tree)
            else:
                # Re-clear placeholders if we have data
                for item in self.tree.get_children():
                    self.tree.delete(item)
                    
                for i, row in enumerate(rows):
                    barcode, name, cat, qty, pmp, tva_rate = row
                    
                    pmp = float(pmp or 0.0)
                    qty = float(qty or 0.0)
                    tva_rate = float(tva_rate or 19.0)
                    
                    val_ht = qty * pmp
                    val_tva = val_ht * (tva_rate / 100)
                    val_ttc = val_ht + val_tva
                    
                    total_items_count += 1
                    total_val_ttc += val_ttc
                    
                    tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                    self.tree.insert("", "end", values=(
                        barcode, name, cat, f"{qty:g}", 
                        f"{pmp:.3f}", f"{val_ht:.3f}", 
                        f"{tva_rate}%", f"{val_tva:.3f}", f"{val_ttc:.3f}"
                    ), tags=(tag,))
                
            # Update Cards
            self.lbl_total_items.config(text=str(total_items_count))
            self.lbl_total_value.config(text=f"{total_val_ttc:,.3f} TND")
            # For alerts count, let's just use a simple placeholder or count rows if we had threshold
            self.lbl_alerts.config(text="--")
            
        except Exception as e:
            print(f"Error loading tax report: {e}")
            messagebox.showerror("Erreur", f"Impossible de charger les données: {e}", parent=self.window)

    def export_excel(self):
        from export_utils import export_treeview_to_csv
        export_treeview_to_csv(self.tree, "etat_stock_tax", self.window)

if __name__ == "__main__":
    root = tk.Tk()
    tk.Button(root, text="Test Standard Report", command=lambda: StockTaxReportWindow(root)).pack(padx=20, pady=20)
    root.mainloop()
