import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime, timedelta

class DebtRecoveryView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        # High-Priority Debt Recovery Tool
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Summary Cards
        summary_frame = tk.Frame(self.main_layout, bg="#f1f2f6")
        summary_frame.pack(fill="x", pady=(0, 20))

        self.lbl_total_debt = self.create_summary_box(summary_frame, "TOTAL CRÉDITS CLIENTS", "0.000 DT", "#e74c3c", 0)
        self.lbl_overdue = self.create_summary_box(summary_frame, "CRÉDITS EN RETARD (>30j)", "0.000 DT", "#c0392b", 1)
        self.lbl_count = self.create_summary_box(summary_frame, "CLIENTS DÉBITEURS", "0", "#2980b9", 2)

        # 2. Main Grid
        grid_container = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(fill="both", expand=True)

        cols = ("Client", "Téléphone", "Dernière Vente", "Solde Total", "Ancienneté (Jours)", "Actions")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", height=15)
        
        for c in cols:
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=150, anchor="center")
        
        self.tree.column("Client", width=250, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        apply_zebra_tags(self.tree)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 3. Action Footer
        footer = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, pady=15, padx=20)
        footer.pack(fill="x", pady=(20, 0))
        
        tk.Button(footer, text="📧 Envoyer Rappels (SMS/Email)", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), padx=20, command=self.send_reminders).pack(side="right")
        tk.Button(footer, text="📥 Exporter Liste Noire", bg="#7f8c8d", fg="white", font=("Segoe UI", 10), command=self.export_blacklist).pack(side="right", padx=10)

    def create_summary_box(self, parent, title, val, color, col):
        f = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=20, pady=15)
        f.grid(row=0, column=col, sticky="ew", padx=(0 if col==0 else 10, 0))
        tk.Label(f, text=title, font=("Segoe UI", 9, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
        lbl = tk.Label(f, text=val, font=("Segoe UI", 16, "bold"), fg=color, bg="white")
        lbl.pack(anchor="w", pady=(5, 0))
        parent.columnconfigure(col, weight=1)
        return lbl

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Legally accurate query for debt tracking
            # Grouping sales with 'Crédit' status per client
            query = """
                SELECT client_name, MAX(date), SUM(total_ttc), 
                       (julianday('now') - julianday(MIN(date))) as age
                FROM sales_documents 
                WHERE status = 'Crédit' 
                GROUP BY client_name
                HAVING SUM(total_ttc) > 0
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            
            total_debt = 0
            overdue_debt = 0
            client_count = 0
            
            for r in rows:
                name, last_date, solde, age = r
                solde = float(solde or 0)
                age = float(age or 0)
                total_debt += solde
                if age > 30: overdue_debt += solde
                client_count += 1
                
                # Colors for aging
                tag = "normal"
                if age > 60: tag = "critical"
                elif age > 30: tag = "warning"
                
                self.tree.insert("", "end", values=(
                    name, "---", last_date, f"{solde:.3f}", int(age), "📞 Appeler"
                ), tags=(tag, 'evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow'))
                
            self.tree.tag_configure("critical", foreground="#c0392b")
            self.tree.tag_configure("warning", foreground="#d35400")
            
            self.lbl_total_debt.config(text=f"{total_debt:.3f} DT")
            self.lbl_overdue.config(text=f"{overdue_debt:.3f} DT")
            self.lbl_count.config(text=str(client_count))
            
            conn.close()
        except Exception as e:
            print(f"Recovery Load Error: {e}")

    def send_reminders(self):
        items = self.tree.selection() or self.tree.get_children()
        if not items:
            messagebox.showinfo("Rappels", "Aucun client débiteur à relancer.")
            return
        lines = []
        for iid in items:
            vals = self.tree.item(iid, "values")
            if vals and vals[0]:
                lines.append(f"- {vals[0]}: {vals[3]} DT (retard {vals[4]} j)")
        msg = "Rappel de paiement préparé pour:\n" + "\n".join(lines[:15])
        if len(lines) > 15:
            msg += f"\n... (+{len(lines) - 15} autres)"
        try:
            self.parent.clipboard_clear()
            self.parent.clipboard_append(msg)
        except Exception:
            pass
        messagebox.showinfo("Rappels Préparés", msg + "\n\n(Copié dans le presse-papiers pour envoi SMS/Email)")

    def export_blacklist(self):
        try:
            from export_utils import export_treeview_to_excel
            export_treeview_to_excel(self.tree, "Liste_Noire_Recouvrement")
        except Exception as e:
            messagebox.showerror("Export", f"Impossible d'exporter la liste noire: {e}")
