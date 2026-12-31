import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
import tkcalendar

class ProfitLossView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        # High-Density Accounting Dashboard
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Period Selector Header
        header = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=25, pady=15)
        header.pack(fill="x", pady=(0, 20))
        
        tk.Label(header, text="📈 BILAN DE RÉSULTAT (PÉRIODIQUE)", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right")
        
        tk.Label(filter_frame, text="PÉRIODE DU:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.ent_start = tkcalendar.DateEntry(filter_frame, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_start.pack(side="left", padx=5)
        self.ent_start.set_date(datetime.now() - timedelta(days=30))
        
        tk.Label(filter_frame, text="AU:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.ent_end = tkcalendar.DateEntry(filter_frame, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_end.pack(side="left", padx=5)
        
        tk.Button(header, text="📊 Calculer Rentabilité", bg="#3498db", fg="white", font=("Segoe UI", 8, "bold"), 
                  command=self.load_data).pack(side="right", padx=15)

        # 2. Results Grid
        self.content_frame = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=40, pady=40)
        self.content_frame.pack(fill="both", expand=True)

        # Title
        tk.Label(self.content_frame, text="PRODUITS D'EXPLOITATION (REVENUS)", bg="white", font=("Segoe UI", 10, "bold"), fg="#27ae60").pack(anchor="w")
        self.items_inc = self.create_result_row(self.content_frame, "CHIFFRE D'AFFAIRES BRUT (TTC)", "0.000 DT")
        self.items_inc_ht = self.create_result_row(self.content_frame, "DONT TOTAL TAXES (TVA/FODEC)", "0.000 DT")
        
        tk.Frame(self.content_frame, height=2, bg="#f1f2f6").pack(fill="x", pady=20)
        
        tk.Label(self.content_frame, text="CHARGES D'EXPLOITATION (DÉPENSES)", bg="white", font=("Segoe UI", 10, "bold"), fg="#e74c3c").pack(anchor="w")
        self.items_exp_ach = self.create_result_row(self.content_frame, "ACHATS DE MARCHANDISES (Stock vendu)", "0.000 DT")
        self.items_exp_loss = self.create_result_row(self.content_frame, "PERTES & AVARIES (Casse, Périmé...)", "0.000 DT")
        self.items_exp_fr = self.create_result_row(self.content_frame, "CHARGES GÉNÉRALES (Loyer, Elec...)", "0.000 DT")
        self.items_exp_sal = self.create_result_row(self.content_frame, "CHARGES DE PERSONNEL (Salaires)", "0.000 DT")

        tk.Frame(self.content_frame, height=1, bg="black").pack(fill="x", pady=30)

        # NET RESULT
        res_frame = tk.Frame(self.content_frame, bg="#2c3e50", padx=20, pady=20)
        res_frame.pack(fill="x")
        tk.Label(res_frame, text="RÉSULTAT NET (BÉNÉFICE / PERTE)", font=("Segoe UI", 12, "bold"), fg="white", bg="#2c3e50").pack(side="left")
        self.lbl_net = tk.Label(res_frame, text="0.000 DT", font=("Segoe UI", 18, "bold"), fg="#2ecc71", bg="#2c3e50")
        self.lbl_net.pack(side="right")

    def create_result_row(self, parent, label, val):
        f = tk.Frame(parent, bg="white")
        f.pack(fill="x", pady=5)
        tk.Label(f, text=label, bg="white", font=("Segoe UI", 10)).pack(side="left")
        l_v = tk.Label(f, text=val, bg="white", font=("Segoe UI", 10, "bold"))
        l_v.pack(side="right")
        return l_v

    def load_data(self):
        start = self.ent_start.get()
        end = self.ent_end.get()
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Total Sales (Revenue) - Gross
            cursor.execute("SELECT IFNULL(SUM(total_ttc), 0), IFNULL(SUM(total_tva + total_fodec), 0) FROM sales_documents WHERE date BETWEEN ? AND ? AND status != 'Annulé'", (start, end))
            sales_gross, taxes = cursor.fetchone()
            
            # 1b. Customer Returns
            cursor.execute("SELECT IFNULL(SUM(total_ttc), 0) FROM returns_header WHERE date BETWEEN ? AND ? AND status = 'Validé' AND type = 'Retour Client'", (start, end))
            returns = cursor.fetchone()[0] or 0
            
            sales_net = sales_gross - returns
            
            # 2. COGS (Cost of Goods Sold) - The REAL cost of what was sold
            # (Cost of sales lines - Cost of return lines)
            cursor.execute("""
                SELECT IFNULL(SUM(sl.quantity * IFNULL(sl.purchase_unit, 0)), 0)
                FROM sales_lines sl
                JOIN sales_documents sd ON sl.doc_id = sd.id
                WHERE sd.date BETWEEN ? AND ? AND sd.status != 'Annulé'
            """, (start, end))
            row_cos = cursor.fetchone()
            cost_of_sales = float((row_cos[0] if row_cos else 0) or 0)
            
            cursor.execute("""
                SELECT IFNULL(SUM(rl.quantity * IFNULL(rl.purchase_unit, 0)), 0)
                FROM returns_lines rl
                JOIN returns_header rh ON rl.return_id = rh.id
                WHERE rh.date BETWEEN ? AND ? AND rh.status = 'Validé' AND rh.type = 'Retour Client'
            """, (start, end))
            row_cor = cursor.fetchone()
            cost_of_returns = float((row_cor[0] if row_cor else 0) or 0)
            
            cogs = cost_of_sales - cost_of_returns
            
            # 3. Operations Expenses (from Caisse) - Excluding Purchases and Refunds (already in COGS/Sales)
            cursor.execute("""
                SELECT IFNULL(SUM(amount), 0) 
                FROM caisse 
                WHERE type='expense' 
                AND category NOT IN ('Achat', 'Retour Client') 
                AND date BETWEEN ? AND ?
            """, (start, end))
            expenses = cursor.fetchone()[0] or 0
            
            # 4. Salaries
            cursor.execute("SELECT IFNULL(SUM(amount), 0) FROM hr_transactions WHERE type='SALAIRE' AND date BETWEEN ? AND ?", (start, end))
            salaries = cursor.fetchone()[0] or 0
            
            # 5. Stock Losses (Casse, Périmé...)
            cursor.execute("SELECT IFNULL(SUM(total_ht), 0) FROM stock_loss_documents WHERE status='Validé' AND date_creation BETWEEN ? AND ?", (start, end))
            stock_losses = cursor.fetchone()[0] or 0
            
            net_profit = sales_net - cogs - expenses - salaries - stock_losses
            
            self.items_inc.config(text=f"{sales_net:.3f} DT")
            self.items_inc_ht.config(text=f"- {taxes:.3f} DT (TVA Est.)")
            self.items_exp_ach.config(text=f"{cogs:.3f} DT")
            self.items_exp_loss.config(text=f"{stock_losses:.3f} DT")
            self.items_exp_fr.config(text=f"{expenses:.3f} DT")
            self.items_exp_sal.config(text=f"{salaries:.3f} DT")
            
            label_text = "BÉNÉFICE NET" if net_profit >= 0 else "PERTE NETTE"
            self.lbl_net.config(text=f"{net_profit:.3f} DT", fg="#2ecc71" if net_profit >= 0 else "#e74c3c")
            
            conn.close()
        except Exception as e:
            print(f"Profit Loss Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
