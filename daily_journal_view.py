import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime
import tkcalendar

class DailyLegalJournalView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        # Professional Accounting Layout
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Date Selector Header
        header = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=25, pady=15)
        header.pack(fill="x", pady=(0, 20))
        
        tk.Label(header, text="📔 JOURNAL COMPTABLE QUOTIDIEN", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right")
        
        tk.Label(filter_frame, text="JOURNÉE DU:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.ent_date = tkcalendar.DateEntry(filter_frame, width=15, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_date.pack(side="left", padx=10)
        
        tk.Button(header, text="🔄 Générer Journal", bg="#3498db", fg="white", font=("Segoe UI", 8, "bold"), command=self.load_data).pack(side="right", padx=15)

        # 2. Main Ledger Grid
        grid_container = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(fill="both", expand=True)

        cols = ("Heure", "Type Flux", "Détails / Client / Fournisseur", "Débit (+)", "Crédit (-)", "Solde Progressif")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", height=20)
        
        for c in cols:
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=150, anchor="center")
        
        self.tree.column("Détails / Client / Fournisseur", width=400, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        apply_zebra_tags(self.tree)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 3. Footer Summary (Enterprise Style)
        footer = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, pady=15, padx=20)
        footer.pack(fill="x", pady=(20, 0))
        
        self.lbl_summary = tk.Label(footer, text="Résumé: ...", font=("Segoe UI", 10, "bold"), bg="white", fg="#2c3e50")
        self.lbl_summary.pack(side="left")
        
        tk.Button(footer, text="🖨️ Imprimer Journal Légal", bg="#2c3e50", fg="white", font=("Segoe UI", 9, "bold"), command=self.print_journal).pack(side="right", padx=5)
        tk.Button(footer, text="📊 Clôturer la Journée (Z-Report)", bg="#c0392b", fg="white", font=("Segoe UI", 9, "bold"), command=self.open_z_report).pack(side="right", padx=5)

    def print_journal(self):
        try:
            from export_utils import export_treeview_to_excel
            export_treeview_to_excel(self.tree, f"Journal_Legal_{self.ent_date.get()}")
        except Exception as e:
            from tkinter import messagebox
            messagebox.showinfo("Impression", f"Export / impression indisponible: {e}")

    def open_z_report(self):
        try:
            from caisse_closing_modal import CaisseClosingModal
            CaisseClosingModal(self.parent)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Impossible d'ouvrir la clôture Z-Report: {e}")

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        date_sel = self.ent_date.get()
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Fetch Sales
            cursor.execute("""
                SELECT substr(created_at, 12, 5), doc_type, client_name, total_ttc 
                FROM sales_documents 
                WHERE date = ? AND status != 'Annulé'
                LIMIT 500
            """, (date_sel,))
            sales = cursor.fetchall()
            
            # 2. Fetch Purchases
            cursor.execute("""
                SELECT substr(created_at, 12, 5), doc_type, tiers_name, total_ttc 
                FROM purchase_documents 
                WHERE date = ? AND status != 'Annulé'
                LIMIT 500
            """, (date_sel,))
            purchases = cursor.fetchall()
            
            # 3. Fetch Treasury Operations (Caisse)
            cursor.execute("""
                SELECT substr(date, 12, 5), category, description, amount, type 
                FROM caisse 
                WHERE date >= ? AND date < ?
                LIMIT 500
            """, (date_sel, f"{date_sel} 99:99:99"))
            treasury = cursor.fetchall()
            
            # Combine all into one timeline
            timeline = []
            for s in sales: timeline.append((s[0] or "", "VENTE", s[2] or "", float(s[3] or 0), 0.0))
            for p in purchases: timeline.append((p[0] or "", "ACHAT", p[2] or "", 0.0, float(p[3] or 0)))
            for t in treasury:
                if t[4] in ('IN', 'ENTREE'): timeline.append((t[0] or "", t[1] or "", t[2] or "", float(t[3] or 0), 0.0))
                else: timeline.append((t[0] or "", t[1] or "", t[2] or "", 0.0, float(t[3] or 0)))
            
            # Sort by time
            timeline.sort(key=lambda x: x[0])
            
            running_balance = 0
            total_in = 0
            total_out = 0
            
            for item in timeline:
                time, t_type, detail, plus, minus = item
                running_balance += (plus - minus)
                total_in += plus
                total_out += minus
                
                self.tree.insert("", "end", values=(
                    time, t_type, detail, 
                    f"{plus:.3f}" if plus > 0 else "-", 
                    f"{minus:.3f}" if minus > 0 else "-", 
                    f"{running_balance:.3f}"
                ), tags=('evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow',))
            
            self.lbl_summary.config(text=f"SYNTHÈSE DU JOUR:  TOTAL ENTRÉES: {total_in:.3f} DT  |  TOTAL SORTIES: {total_out:.3f} DT  |  NET: {running_balance:.3f} DT")
        except Exception as e:
            print(f"Journal Error: {e}")
        finally:
            if conn:
                conn.close()
