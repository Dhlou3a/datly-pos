import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
from tunisian_business_logic import TunisianTaxCalculator

class VATReportView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # High-Density Audit Layout
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Period Selector & Header
        header = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=20, pady=15)
        header.pack(fill="x", pady=(0, 15))
        
        tk.Label(header, text="📑 DÉCLARATION MENSUELLE DE TVA (TUNISIE)", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        # Period Filters
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right")
        
        tk.Label(filter_frame, text="Mois:", bg="white").pack(side="left")
        self.cb_month = ttk.Combobox(filter_frame, values=[str(i).zfill(2) for i in range(1, 13)], width=5, state="readonly")
        self.cb_month.set(datetime.now().strftime("%m"))
        self.cb_month.pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="Année:", bg="white").pack(side="left")
        self.cb_year = ttk.Combobox(filter_frame, values=[str(y) for y in range(2024, 2031)], width=8, state="readonly")
        self.cb_year.set(datetime.now().strftime("%Y"))
        self.cb_year.pack(side="left", padx=5)
        
        tk.Button(header, text="Actualiser 🔄", bg="#3498db", fg="white", command=self.load_data).pack(side="right", padx=15)

        # 2. Summary Tables (Split View)
        content_paned = tk.PanedWindow(self.main_layout, orient="horizontal", bg="#f1f2f6", sashwidth=4)
        content_paned.pack(fill="both", expand=True)

        # LEFT: Collected TVA (Sales)
        sales_frame = tk.LabelFrame(content_paned, text="TVA COLLECTÉE (VENTES)", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        content_paned.add(sales_frame, width=500)
        
        self.tree_sales = self.create_vat_table(sales_frame)

        # RIGHT: Deductible TVA (Purchases)
        purchase_frame = tk.LabelFrame(content_paned, text="TVA DÉDUCTIBLE (ACHATS)", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        content_paned.add(purchase_frame)
        
        self.tree_purchases = self.create_vat_table(purchase_frame)

        # 3. Bottom Net Position
        self.net_frame = tk.Frame(self.main_layout, bg="#dfe6e9", height=80, relief="solid", bd=1)
        self.net_frame.pack(fill="x", pady=(15, 0))
        
        self.lbl_net_position = tk.Label(self.net_frame, text="Calcul en cours...", font=("Segoe UI", 14, "bold"), bg="#dfe6e9", fg="#2c3e50")
        self.lbl_net_position.pack(pady=25)

    def create_vat_table(self, parent):
        cols = ("Taux", "Base HT", "FODEC", "TVA Due")
        tree = ttk.Treeview(parent, columns=cols, show="headings", height=8)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=100, anchor="center")
        tree.pack(fill="both", expand=True)
        return tree

    def load_data(self):
        # Clear
        for t in [self.tree_sales, self.tree_purchases]:
            for i in t.get_children(): t.delete(i)
            
        month = self.cb_month.get()
        year = self.cb_year.get()
        date_pattern = f"{year}-{month}-%"

        # Fetch Aggregated Data
        sales_data = self.fetch_vat_aggregated("sales_lines", "sales_documents", date_pattern)
        
        # Determine which purchase lines table to use
        # vat_report_view previously guessed. We know purchase_lines exists now (checked via script).
        # We also have purchase_document_lines from database.py.
        # Let's try purchase_lines first as it's the standard for new architecture.
        purchase_data = self.fetch_vat_aggregated("purchase_lines", "purchase_documents", date_pattern)

        # Populate Sales
        total_sales_tva = 0
        row_idx = 0
        for rate, vals in sorted(sales_data.items(), key=lambda x: float(x[0].replace('%',''))):
            tva_val = vals['tva']
            total_sales_tva += tva_val
            zebra_tag = "evenrow" if row_idx % 2 == 0 else "oddrow"
            self.tree_sales.insert("", "end", values=(rate, f"{vals['ht']:.3f}", f"{vals['fodec']:.3f}", f"{tva_val:.3f}"), tags=(zebra_tag,))
            row_idx += 1

        # Populate Purchases
        total_purchase_tva = 0
        row_idx = 0
        for rate, vals in sorted(purchase_data.items(), key=lambda x: float(x[0].replace('%',''))):
            tva_val = vals['tva']
            total_purchase_tva += tva_val
            zebra_tag = "evenrow" if row_idx % 2 == 0 else "oddrow"
            self.tree_purchases.insert("", "end", values=(rate, f"{vals['ht']:.3f}", f"{vals['fodec']:.3f}", f"{tva_val:.3f}"), tags=(zebra_tag,))
            row_idx += 1

        # Net calculation
        diff = total_sales_tva - total_purchase_tva
        if diff > 0:
            self.lbl_net_position.config(text=f"TVA À PAYER (TVA COLLECTÉE > DÉDUCTIBLE): {diff:.3f} DT", fg="#e74c3c")
        else:
            self.lbl_net_position.config(text=f"CRÉDIT DE TVA (TVA DÉDUCTIBLE > COLLECTÉE): {abs(diff):.3f} DT", fg="#27ae60")

    def fetch_vat_aggregated(self, lines_table, docs_table, date_pattern):
        """
        Fetch aggregated VAT data by rate.
        Returns dict: { '19%': {'ht': 100, 'fodec': 1, 'tva': 19.19}, ... }
        """
        acc = {}
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Check if tables exist
            try:
                cursor.execute(f"SELECT 1 FROM {lines_table} LIMIT 1")
            except Exception:
                # If purchase_lines missing, try purchase_document_lines
                if lines_table == "purchase_lines":
                    lines_table = "purchase_document_lines"
                elif lines_table == "sales_lines":
                    # If sales lines missing, return empty (shouldn't happen on valid Install)
                    conn.close()
                    return {}

            # Dynamic Query to group by Rate
            # We handle both numeric (19) and percentage text ('19.0') formats if DB is messy
            query = f"""
                SELECT 
                    IFNULL(L.tva_rate, 0) as rate,
                    SUM(L.quantity * IFNULL(L.price_unit, 0)) as total_ht,
                    SUM(
                        CASE 
                            WHEN L.fodec_rate > 0 THEN (L.quantity * IFNULL(L.price_unit, 0) * L.fodec_rate / 100)
                            ELSE 0 
                        END
                    ) as total_fodec,
                    SUM(
                        (L.quantity * IFNULL(L.price_unit, 0) * (1 + IFNULL(L.fodec_rate, 0)/100)) * IFNULL(L.tva_rate, 0) / 100
                    ) as total_tva
                FROM {lines_table} L
                JOIN {docs_table} D ON L.doc_id = D.id
                WHERE D.date LIKE ? AND D.status = 'Validé'
                GROUP BY L.tva_rate
            """
            
            # Note: For purchases, price_unit might be 'price_ht' in purchase_document_lines
            # We need to standardize column names or check schema.
            # database.py says purchase_document_lines has 'price_ht'
            # purchase_lines has 'price_unit'
            # sales_lines has 'price_unit'
            
            if lines_table == "purchase_document_lines":
                query = query.replace("price_unit", "price_ht")
            
            cursor.execute(query, (date_pattern,))
            results = cursor.fetchall()
            
            for rate, ht, fodec, tva in results:
                # Normalize key
                try:
                    r_val = float(str(rate).replace("%", ""))
                except Exception:
                    r_val = 0.0
                
                r_key = f"{int(r_val)}%"
                
                if r_key not in acc:
                    acc[r_key] = {'ht': 0, 'fodec': 0, 'tva': 0}
                
                acc[r_key]['ht'] += (ht or 0)
                acc[r_key]['fodec'] += (fodec or 0)
                acc[r_key]['tva'] += (tva or 0)
            
            conn.close()
            
        except Exception as e:
            print(f"VAT Fetch Error for {lines_table}: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
            # If error (e.g. column missing), return empty to avoid crash
            
        return acc
