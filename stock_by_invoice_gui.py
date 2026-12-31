import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection
from table_styling import create_styled_table, apply_zebra_tags, add_placeholder_rows, clear_and_fill_placeholders

class StockByInvoiceWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("État de Stock par Facture d'Achat")
        self.window.geometry("1400x850")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa")
        
        # Center the window
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry('{}x{}+{}+{}'.format(width, height, x, y))
        
        self.create_layout()
        self.load_suppliers()
        self.load_data()
        
    def create_layout(self):
        # 1. Header (Standard Clean Header)
        header = tk.Frame(self.window, bg="#1e3799", height=70)
        header.pack(fill="x")
        
        tk.Label(header, text="🧾 État de Stock par Facture", font=("Segoe UI", 18, "bold"), 
                 bg="#1e3799", fg="white").pack(side="left", padx=30, pady=15)
        
        # 2. KPI Cards
        kpi_frame = tk.Frame(self.window, bg="#f5f6fa", pady=20)
        kpi_frame.pack(fill="x", padx=30)
        
        def mk_stat_card(parent, title, value, color):
            card = tk.Frame(parent, bg="white", bd=0, relief="flat", highlightthickness=1, highlightbackground="#dcdde1")
            card.pack(side="left", fill="x", expand=True, padx=10)
            
            # Colored top border
            tk.Frame(card, bg=color, height=4).pack(fill="x")
            
            content = tk.Frame(card, bg="white", padx=15, pady=15)
            content.pack(fill="both", expand=True)
            
            tk.Label(content, text=title, font=("Segoe UI", 10, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
            val_lbl = tk.Label(content, text=value, font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white")
            val_lbl.pack(anchor="w", pady=(5,0))
            
            return val_lbl
            
        self.lbl_total_qty = mk_stat_card(kpi_frame, "Total Articles Achetés", "0", "#3498db")
        self.lbl_total_ht = mk_stat_card(kpi_frame, "Total HT (TND)", "0.000", "#f1c40f")
        self.lbl_total_tva = mk_stat_card(kpi_frame, "Total TVA (TND)", "0.000", "#e67e22")
        self.lbl_total_ttc = mk_stat_card(kpi_frame, "Total TTC (TND)", "0.000", "#2ecc71")

        # 3. Filters
        filter_frame = tk.Frame(self.window, bg="white", bd=1, relief="solid", padx=20, pady=15)
        filter_frame.pack(fill="x", padx=30, pady=10)
        
        # Supplier Filter
        f_sup = tk.Frame(filter_frame, bg="white")
        f_sup.pack(side="left", padx=10)
        tk.Label(f_sup, text="Fournisseur:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.sup_cb = ttk.Combobox(f_sup, width=30, state="readonly")
        self.sup_cb.pack(pady=2)
        self.sup_cb.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
        # Date Filter
        f_date = tk.Frame(filter_frame, bg="white")
        f_date.pack(side="left", padx=10)
        tk.Label(f_date, text="Depuis le:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.date_entry = tkcalendar.DateEntry(f_date, width=15, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_entry.pack(pady=2)
        # Default to 30 days ago
        from datetime import timedelta
        thirty_days_ago = datetime.now() - timedelta(days=30)
        self.date_entry.set_date(thirty_days_ago)
        
        # Search / Refresh
        tk.Button(filter_frame, text="🔍 Filtrer", command=self.load_data, 
                  bg="#2980b9", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", padx=15).pack(side="left", padx=10, pady=(15,0))
        
        tk.Button(filter_frame, text="🔄 Actualiser", command=self.reset_filters, 
                  bg="#f1f2f6", font=("Segoe UI", 9), relief="flat", padx=10).pack(side="left", padx=5, pady=(15,0))

        tk.Button(filter_frame, text="📤 Exporter", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=15, command=self.export_excel).pack(side="right", pady=(15,0))

        # 4. Table (Unified Design)
        cols = ("FACTURE #", "DATE", "FOURNISSEUR", "DESIGNATION", "QTY", "P.U HT", "FODEC", "TVA %", "P.U TTC", "TOTAL TTC")
        widths = [100, 100, 200, 250, 60, 100, 80, 80, 100, 120]
        
        self.tree, vsb, hsb, table_container = create_styled_table(self.window, cols, widths, height=20)
        table_container.pack(fill="both", expand=True, padx=30, pady=(0, 20))

    def load_suppliers(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale")
            suppliers = [row[0] for row in cursor.fetchall()]
            conn.close()
        except Exception:
            suppliers = []
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        self.sup_cb['values'] = ["-- Tous les fournisseurs --"] + suppliers
        self.sup_cb.current(0)

    def reset_filters(self):
        self.sup_cb.current(0)
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, "2024-01-01")
        self.load_data()

    def load_data(self):
        clear_and_fill_placeholders(self.tree, 30)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Build Query
            query = """
                SELECT d.reference, d.doc_date, d.supplier_name, l.designation, l.quantity, l.price_ht, l.tva_rate, l.amount_ttc 
                FROM purchase_document_lines l 
                JOIN purchase_documents d ON l.doc_id = d.id
                WHERE 1=1
            """
            params = []
            
            # Supplier filter
            selected_sup = self.sup_cb.get()
            if selected_sup and selected_sup != "-- Tous les fournisseurs --":
                query += " AND d.supplier_name = ?"
                params.append(selected_sup)
                
            # Date filter
            if self.date_entry.get():
                query += " AND d.doc_date >= ?"
                params.append(self.date_entry.get())
                
            query += " ORDER BY d.doc_date DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            # Clear tree
            for item in self.tree.get_children():
                self.tree.delete(item)
                
            total_qty = 0
            total_ht = 0.0
            total_tva = 0.0
            total_ttc = 0.0
            
            if not rows:
                add_placeholder_rows(self.tree, 30)
            else:
                for idx, row in enumerate(rows):
                    ref, date, tiers, desig, qty, pu_ht, tva_rate, ttc_line = row
                    
                    qty = float(qty or 0)
                    pu_ht = float(pu_ht or 0)
                    tva_rate = float(tva_rate or 0)
                    ttc_line = float(ttc_line or 0)
                    
                    # Calculated fields for display
                    amt_ht = qty * pu_ht
                    tva_val = ttc_line - amt_ht # Simple diff or use formula
                    fodec_val = 0.0 # Mocking fodec as we don't store it per line yet
                    pu_ttc = pu_ht * (1 + tva_rate/100)
                    
                    total_qty += qty
                    total_ht += amt_ht
                    total_tva += tva_val
                    total_ttc += ttc_line
                    
                    tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                    self.tree.insert("", "end", values=(
                        ref, date, tiers, desig, f"{qty:g}", 
                        f"{pu_ht:.3f}", f"{fodec_val:.3f}", f"{tva_rate}%", 
                        f"{pu_ttc:.3f}", f"{ttc_line:.3f}"
                    ), tags=(tag,))
            
            # Update Dashboard
            self.lbl_total_qty.config(text=f"{total_qty:g}")
            self.lbl_total_ht.config(text=f"{total_ht:,.3f}")
            self.lbl_total_tva.config(text=f"{total_tva:,.3f}")
            self.lbl_total_ttc.config(text=f"{total_ttc:,.3f}")

            if len(rows) < 30:
                add_placeholder_rows(self.tree, 30 - len(rows))
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading invoice stock: {e}")
            messagebox.showerror("Erreur", f"Erreur base de données: {e}", parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def export_excel(self):
        from export_utils import export_treeview_to_csv
        export_treeview_to_csv(self.tree, "stock_par_facture", self.window)
