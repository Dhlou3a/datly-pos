import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime

class CheckDepositSlipView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        self.load_available_checks()

    def setup_ui(self):
        # Professional Treasury Tool
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Header (Bank selection)
        header = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=20, pady=15)
        header.pack(fill="x", pady=(0, 20))
        
        tk.Label(header, text="🏦 BORDEREAU DE VERSEMENT CHÈQUES", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right")
        
        tk.Label(filter_frame, text="VERSEMENT À LA BANQUE:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.cb_bank = ttk.Combobox(filter_frame, values=["Toutes", "Chèque", "Traite", "Virement"], width=20)
        self.cb_bank.pack(side="left", padx=10)
        self.cb_bank.set("Toutes")

        # 2. Split View: Available Checks vs Selected for Deposit
        paned = tk.PanedWindow(self.main_layout, orient="horizontal", bg="#f1f2f6", sashwidth=4)
        paned.pack(fill="both", expand=True)

        # LEFT: Available Checks in Drawer
        left_frame = tk.LabelFrame(paned, text="📥 CHÈQUES EN CAISSE (DISPONIBLES)", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        paned.add(left_frame, width=500)
        
        self.tree_available = self.create_check_table(left_frame)
        tk.Button(left_frame, text="Ajouter au bordereau ➡", bg="#3498db", fg="white", command=self.add_to_deposit).pack(pady=10)

        # RIGHT: Current Deposit Slip
        right_frame = tk.LabelFrame(paned, text="📄 NOUVEAU BORDEREAU", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        paned.add(right_frame)
        
        self.tree_deposit = self.create_check_table(right_frame)
        
        # 3. Footer Totals & Action
        footer = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, pady=15, padx=20)
        footer.pack(fill="x", pady=(20, 0))
        
        self.lbl_summary = tk.Label(footer, text="TOTAL BORDEREAU: 0 chèques | 0.000 DT", font=("Segoe UI", 12, "bold"), bg="white", fg="#27ae60")
        self.lbl_summary.pack(side="left")
        
        tk.Button(footer, text="🖨️ Valider & Imprimer Bordereau", bg="#2c3e50", fg="white", font=("Segoe UI", 10, "bold"), pady=8, padx=20, command=self.validate_deposit).pack(side="right")

    def create_check_table(self, parent):
        cols = ("N° Chèque", "Banque Émet.", "Client", "Échéance", "Montant")
        tree = ttk.Treeview(parent, columns=cols, show="headings", height=10)
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=100, anchor="center")
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
        return tree

    def load_available_checks(self):
        for i in self.tree_available.get_children(): self.tree_available.delete(i)
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            # Only checks 'En attente' (in drawer)
            cursor.execute("SELECT numero, banque, client_name, date_cheque, montant FROM cheques WHERE type='client' AND etat='En attente'")
            for row in cursor.fetchall():
                self.tree_available.insert("", "end", values=row, tags=('evenrow' if len(self.tree_available.get_children()) % 2 == 0 else 'oddrow',))
            conn.close()
        except: pass

    def add_to_deposit(self):
        sel = self.tree_available.selection()
        if not sel: return
        for item in sel:
            vals = self.tree_available.item(item, 'values')
            self.tree_deposit.insert("", "end", values=vals, tags=('evenrow' if len(self.tree_deposit.get_children()) % 2 == 0 else 'oddrow',))
            self.tree_available.delete(item)
        self.update_summary()

    def update_summary(self):
        count = len(self.tree_deposit.get_children())
        total = sum(float(self.tree_deposit.item(i, 'values')[4]) for i in self.tree_deposit.get_children())
        self.lbl_summary.config(text=f"TOTAL BORDEREAU: {count} chèques | {total:.3f} DT")

    def validate_deposit(self):
        checks = self.tree_deposit.get_children()
        if not checks: return
        
        bank = self.cb_bank.get()
        if messagebox.askyesno("Confirmation", f"Valider le versement de {len(checks)} chèques à la banque {bank}?"):
            try:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                for item in checks:
                    num = self.tree_deposit.item(item, 'values')[0]
                    cursor.execute("UPDATE cheques SET etat='Versé', detail_etat=? WHERE numero=?", (f"Bordereau {bank} - {datetime.now().strftime('%d/%m/%Y')}", num))
                conn.commit()
                conn.close()
                messagebox.showinfo("Succès", "Bordereau validé. Les chèques sont marqués comme 'Versés'.")
                self.tree_deposit.delete(*self.tree_deposit.get_children())
                self.update_summary()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
