import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from datetime import datetime
from database import DB_NAME
from table_styling import create_styled_table, apply_zebra_tags, add_placeholder_rows, clear_and_fill_placeholders

class StockHistoryWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("État de Stock à une Date (Historique)")
        self.window.geometry("1400x850")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa")
        
        # Center the window
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry('{}x{}+{}+{}'.format(width, height, x, y))
        
        self.create_layout()
        self.load_categories()
        # Default load
        self.calculate_historical_stock()
        
    def create_layout(self):
        # 1. Header
        header = tk.Frame(self.window, bg="#1e3799", height=70) # Brand Blue
        header.pack(fill="x")
        
        tk.Label(header, text="📅 Rapport de Stock Historique", font=("Segoe UI", 18, "bold"), 
                 bg="#1e3799", fg="white").pack(side="left", padx=30, pady=15)
        
        # 2. Control Panel (Date Selection)
        ctrl_frame = tk.Frame(self.window, bg="white", bd=1, relief="solid", padx=20, pady=15)
        ctrl_frame.pack(fill="x", padx=30, pady=20)
        
        # Date Picker
        import tkcalendar
        tk.Label(ctrl_frame, text="Calculer le stock au :", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0,10))
        self.date_entry = tkcalendar.DateEntry(ctrl_frame, width=15, background='darkblue',
                                             foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_entry.pack(side="left", padx=5)
        
        # Category Filter
        tk.Label(ctrl_frame, text="Catégorie:", bg="white", font=("Segoe UI", 10)).pack(side="left", padx=(20,5))
        self.cat_cb = ttk.Combobox(ctrl_frame, width=20, state="readonly")
        self.cat_cb.pack(side="left", padx=5)
        
        # Action Buttons
        tk.Button(ctrl_frame, text="🚀 Calculer", command=self.calculate_historical_stock,
                  bg="#16a085", fg="white", font=("Segoe UI", 10, "bold"), 
                  relief="flat", padx=20).pack(side="left", padx=20)
        
        tk.Label(ctrl_frame, text="ℹ️ Ce rapport remonte le temps en analysant les mouvements.", 
                 font=("Segoe UI", 9, "italic"), bg="white", fg="#7f8c8d").pack(side="right")
        
        tk.Button(ctrl_frame, text="📤 Exporter", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), 
                  relief="flat", padx=15, command=self.export_excel).pack(side="right", padx=10)

        # 3. KPI Cards
        kpi_frame = tk.Frame(self.window, bg="#f5f6fa")
        kpi_frame.pack(fill="x", padx=30, pady=(0, 10))
        
        def mk_stat_card(parent, title, value, color):
            card = tk.Frame(parent, bg="white", bd=0, relief="flat", highlightthickness=1, highlightbackground="#dcdde1")
            card.pack(side="left", fill="x", expand=True, padx=10)
            tk.Frame(card, bg=color, height=4).pack(fill="x")
            content = tk.Frame(card, bg="white", padx=15, pady=10)
            content.pack(fill="both")
            tk.Label(content, text=title, font=("Segoe UI", 9, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
            val_lbl = tk.Label(content, text=value, font=("Segoe UI", 14, "bold"), fg="#2c3e50", bg="white")
            val_lbl.pack(anchor="w")
            return val_lbl
            
        self.lbl_total_items = mk_stat_card(kpi_frame, "Total Articles en Stock", "0", "#3498db")
        self.lbl_total_valuation = mk_stat_card(kpi_frame, "Valorisation Estimée", "0.000", "#e67e22")

        # 4. Table
        cols = ("CODE", "DESIGNATION", "CATEGORIE", "STOCK A LA DATE", "STOCK ACTUEL", "DIFF. MVT", "PMP", "VALORISATION")
        widths = [120, 350, 150, 100, 100, 100, 100, 120]
        
        self.tree, vsb, hsb, table_container = create_styled_table(self.window, cols, widths, height=20)
        table_container.pack(fill="both", expand=True, padx=30, pady=(0, 20))

    def load_categories(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT category FROM stock WHERE category IS NOT NULL AND category != ''
                UNION
                SELECT DISTINCT famille FROM stock WHERE famille IS NOT NULL AND famille != ''
            """)
            cats = [row[0] for row in cursor.fetchall()]
            conn.close()
            self.cat_cb['values'] = ["-- Toutes --"] + cats
            self.cat_cb.current(0)
        except:
            self.cat_cb['values'] = ["-- Toutes --"]
            self.cat_cb.current(0)

    def calculate_historical_stock(self):
        clear_and_fill_placeholders(self.tree, 30)
        
        target_date = self.date_entry.get()
        if not target_date:
            return
            
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # 1. Get current stock - Use COALESCE for category
            cursor.execute("SELECT barcode, product_name, COALESCE(category, famille, 'Non classé'), quantity, purchase_price FROM stock")
            stock_rows = cursor.fetchall()
            
            # 2. Get movements since target_date
            cursor.execute("""
                SELECT product_name, imei, quantity, movement_type 
                FROM stock_movements 
                WHERE date > ?
            """, (target_date,))
            movements = cursor.fetchall()
            
            # Aggregate movements by product
            mv_agg = {} # key: product_name -> net_change
            for mv in movements:
                key = mv[0] 
                qty = float(mv[2] or 0)
                mtype = str(mv[3]).upper()
                
                if key not in mv_agg: mv_agg[key] = 0
                
                # If movement added stock, it needs to be subtracted for past state
                if mtype in ('IN', 'ACHAT', 'RECEPTION', 'RETOUR_CLIENT', 'ENTRÉE', 'CORRECTION_PLUS'):
                    mv_agg[key] += qty
                # If movement removed stock, it needs to be added back for past state
                elif mtype in ('OUT', 'VENTE', 'PERTE', 'RETOUR_FOURNISSEUR', 'SORTIE', 'CORRECTION_MOINS'):
                    mv_agg[key] -= qty
            
            # 3. Calculate and Fill Tree
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            total_items_past = 0
            total_valuation_past = 0.0
            
            # Filter matches
            selected_cat = self.cat_cb.get()
            
            found_rows = 0
            for idx, s_row in enumerate(stock_rows):
                barcode, name, cat, curr_qty, pmp = s_row
                curr_qty = float(curr_qty or 0)
                pmp = float(pmp or 0)
                
                if selected_cat and selected_cat != "-- Toutes --" and cat != selected_cat:
                    continue
                
                net_change = mv_agg.get(name, 0)
                past_qty = curr_qty - net_change 
                
                val_past = past_qty * pmp
                
                found_rows += 1
                total_items_past += 1
                total_valuation_past += val_past
                
                tag = 'evenrow' if found_rows % 2 == 0 else 'oddrow'
                self.tree.insert("", "end", values=(
                    barcode, name, cat,
                    f"{past_qty:g}",
                    f"{curr_qty:g}",
                    f"{net_change:+g}",
                    f"{pmp:.3f}",
                    f"{val_past:.3f}"
                ), tags=(tag,))
                
            # Update KPIs
            self.lbl_total_items.config(text=f"{total_items_past}")
            self.lbl_total_valuation.config(text=f"{total_valuation_past:,.3f} TND")
            
            if found_rows < 30:
                add_placeholder_rows(self.tree, 30 - found_rows)
                
            conn.close()
        except Exception as e:
            print(f"Error calculating historical stock: {e}")
            messagebox.showerror("Erreur", f"Erreur de calcul: {e}", parent=self.window)

    def export_excel(self):
        from export_utils import export_treeview_to_csv
        export_treeview_to_csv(self.tree, "stock_historique", self.window)
