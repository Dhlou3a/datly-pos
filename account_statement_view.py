import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, record_account_settlement, get_db_connection
from datetime import datetime

class AccountStatementView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        self.load_partners()

    def setup_ui(self):
        # Professional Account Statement View
        self.main_frame = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Partner Selection & Summary Card
        top_frame = tk.Frame(self.main_frame, bg="white", relief="solid", bd=1, padx=20, pady=20)
        top_frame.pack(fill="x", pady=(0, 20))

        # Left: Selector
        select_frame = tk.Frame(top_frame, bg="white")
        select_frame.pack(side="left")

        tk.Label(select_frame, text="TYPE:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w")
        self.cb_type = ttk.Combobox(select_frame, values=["Client", "Fournisseur"], width=15, state="readonly")
        self.cb_type.set("Client")
        self.cb_type.grid(row=1, column=0, pady=(0, 10))
        self.cb_type.bind("<<ComboboxSelected>>", lambda e: self.load_partners())

        tk.Label(select_frame, text="RECHERCHE NOM:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=1, sticky="w", padx=20)
        self.cb_partner = ttk.Combobox(select_frame, width=40)
        self.cb_partner.grid(row=1, column=1, padx=20, pady=(0, 10))
        self.cb_partner.bind("<<ComboboxSelected>>", lambda e: self.load_statement())

        # Right: Debt Summary
        self.summary_card = tk.Frame(top_frame, bg="#f8f9fa", padx=30, pady=10, relief="groove", bd=1)
        self.summary_card.pack(side="right")
        
        tk.Label(self.summary_card, text="SOLDE ACTUEL DUE", font=("Segoe UI", 9, "bold"), fg="#7f8c8d", bg="#f8f9fa").pack()
        self.lbl_solde = tk.Label(self.summary_card, text="0.000 DT", font=("Segoe UI", 20, "bold"), fg="#c0392b", bg="#f8f9fa")
        self.lbl_solde.pack()

        # 2. Main Statement Grid (Debit/Credit logic)
        grid_frame = tk.LabelFrame(self.main_frame, text="📑 EXTRAIT DE COMPTE DÉTAILLÉ", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        grid_frame.pack(fill="both", expand=True)

        cols = ("Date", "Opération", "Référence", "Débit (+)", "Crédit (-)", "Solde Cumulé")
        self.tree = ttk.Treeview(grid_frame, columns=cols, show="headings")
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120, anchor="center")
        
        self.tree.column("Opération", width=250, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 3. Quick Action: Add Settlement (Règlement)
        action_bar = tk.Frame(self.main_frame, bg="white", relief="solid", bd=1, padx=20, pady=15)
        action_bar.pack(fill="x", pady=(20, 0))

        tk.Label(action_bar, text="💰 NOUVEAU RÈGLEMENT:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left")
        
        tk.Label(action_bar, text="Montant:", bg="white").pack(side="left", padx=(20, 5))
        self.ent_amount = tk.Entry(action_bar, width=15)
        self.ent_amount.pack(side="left")

        tk.Label(action_bar, text="Mode:", bg="white").pack(side="left", padx=(20, 5))
        self.cb_mode = ttk.Combobox(action_bar, values=["Espèce", "Chèque", "Virement"], width=10, state="readonly")
        self.cb_mode.set("Espèce")
        self.cb_mode.pack(side="left")

        tk.Button(action_bar, text="ENREGISTRER PAIEMENT ✅", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), padx=20, command=self.submit_payment).pack(side="right")

    def load_partners(self):
        p_type = self.cb_type.get()
        table = "clients" if p_type == "Client" else "fournisseurs"
        name_col = "nom" if p_type == "Client" else "raison_sociale"
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(f"SELECT {name_col} FROM {table} ORDER BY {name_col}")
            names = [row[0] for row in cursor.fetchall()]
            self.cb_partner['values'] = names
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] account_statement_view.py:96: {_db_err}")

    def load_statement(self):
        partner = self.cb_partner.get()
        p_type = self.cb_type.get()
        if not partner: return

        for i in self.tree.get_children(): self.tree.delete(i)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get Current Solde from profile
            table = "clients" if p_type == "Client" else "fournisseurs"
            name_col = "nom" if p_type == "Client" else "raison_sociale"
            cursor.execute(f"SELECT solde FROM {table} WHERE {name_col}=?", (partner,))
            row = cursor.fetchone()
            solde_actual = float(row[0] or 0) if row else 0.0
            self.lbl_solde.config(text=f"{solde_actual:.3f} DT")

            # FETCH OPERATIONS
            # This is a complex union of Docs (Debits) and Payments (Credits)
            # For Clients: Sales are Debits, Caisse/Règlements are Credits
            # For Suppliers: Purchases are Debits, Payments are Credits
            
            is_client = (p_type == "Client")
            ops = []
            
            if is_client:
                # Sales
                cursor.execute("SELECT date, doc_type, reference, total_ttc FROM sales_documents WHERE client_name=? AND status='Validé'", (partner,))
                for r in cursor.fetchall():
                    ops.append({'date': r[0], 'desc': f"Document: {r[1]}", 'ref': r[2], 'debit': r[3], 'credit': 0})
                
                # Rule payments (from caisse)
                cursor.execute("SELECT date, category, reference, amount FROM caisse WHERE partner=? AND type='income'", (partner,))
                for r in cursor.fetchall():
                    ops.append({'date': r[0], 'desc': f"Mode: {r[1]}", 'ref': r[2], 'debit': 0, 'credit': r[3]})
            else:
                # Purchases
                cursor.execute("SELECT date, doc_type, reference, total_ttc FROM purchase_documents WHERE tiers_name=? AND status='Validé'", (partner,))
                for r in cursor.fetchall():
                    ops.append({'date': r[0], 'desc': f"Document: {r[1]}", 'ref': r[2], 'debit': r[3], 'credit': 0})
                
                # Payments to Supplier (from caisse)
                cursor.execute("SELECT date, category, reference, amount FROM caisse WHERE partner=? AND type='expense'", (partner,))
                for r in cursor.fetchall():
                    ops.append({'date': r[0], 'desc': f"Mode: {r[1]}", 'ref': r[2], 'debit': 0, 'credit': r[3]})

            # Sort by date
            ops.sort(key=lambda x: x['date'])
            
            cumul = 0
            for i, o in enumerate(ops):
                cumul += (o['debit'] - o['credit'])
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert("", "end", values=(
                    o['date'], o['desc'], o['ref'], 
                    f"{o['debit']:.3f}" if o['debit'] > 0 else "-",
                    f"{o['credit']:.3f}" if o['credit'] > 0 else "-",
                    f"{cumul:.3f}"
                ), tags=(tag,))

            conn.close()
        except Exception as e:
            print(f"Statement Error: {e}")

    def submit_payment(self):
        partner = self.cb_partner.get()
        amount = self.ent_amount.get()
        if not partner or not amount: return
        
        if messagebox.askyesno("Confirmation", f"Confirmer le règlement de {amount} DT pour {partner}?", parent=self.main_frame):
            try:
                record_account_settlement(self.cb_type.get(), partner, float(amount), self.cb_mode.get())
                messagebox.showinfo("Succès", "Règlement enregistré. Le solde a été mis à jour.", parent=self.main_frame)
                self.ent_amount.delete(0, tk.END)
                self.load_statement()
                # If we have a refresh callback for dashboard, call it here
            except Exception as e:
                messagebox.showerror("Erreur", str(e), parent=self.main_frame)
