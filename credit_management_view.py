import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import csv, os, tempfile, webbrowser
from database import DB_NAME, get_db_connection
from datetime import datetime

class CreditManagementView:
    def __init__(self, parent_frame):
        self.parent = parent_frame
        self.mode = "fournisseur" # or "client"
        self.current_partner_data = None
        self.hide_zero_balance = False
        
        # print("DEBUG: Loading CreditManagementView v2.1 (Action Sidebar)") # Debug check
        
        self.setup_styles()
        self.create_layout()
        self.refresh_data()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.parent)

    def create_layout(self):
        # Clears parent frame
        for widget in self.parent.winfo_children():
            widget.destroy()
            
        # === HEADER SECTION ===
        header_frame = tk.Frame(self.parent, bg="white", height=60, padx=20, pady=10)
        header_frame.pack(fill="x")
        
        # Title
        tk.Label(header_frame, text="📊 Suivi des Comptes Partenaires", 
                 font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(side="left")

        # Custom Toggle Switch
        toggle_container = tk.Frame(header_frame, bg="#f1f2f6", padx=3, pady=3, relief="flat", bd=0)
        toggle_container.pack(side="right")
        
        self.btn_frs = tk.Label(toggle_container, text="Dettes Fournisseurs", font=("Segoe UI", 10, "bold"),
                                width=18, pady=6, cursor="hand2")
        self.btn_frs.pack(side="left")
        self.btn_frs.bind("<Button-1>", lambda e: self.switch_mode("fournisseur"))
        
        self.btn_clt = tk.Label(toggle_container, text="Créances Clients", font=("Segoe UI", 10, "bold"),
                                width=18, pady=6, cursor="hand2")
        self.btn_clt.pack(side="left", padx=(3, 0))
        self.btn_clt.bind("<Button-1>", lambda e: self.switch_mode("client"))

        # === KPI CARDS ===
        kpi_frame = tk.Frame(self.parent, bg="white", padx=20, pady=10)
        kpi_frame.pack(fill="x")
        
        self.card_vol = self.create_kpi_card(kpi_frame, "🛒 Volume d'Affaires", "0.000", "#3498db")
        self.card_vol.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.card_paid = self.create_kpi_card(kpi_frame, "💰 Total Réglé", "0.000", "#27ae60")
        self.card_paid.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.card_balance = self.create_kpi_card(kpi_frame, "⚖ Position Nette", "0.000", "#e74c3c")
        self.card_balance.pack(side="left", fill="x", expand=True)

        # === MAIN LAYOUT: Content + Right Sidebar ===
        main_layout = tk.Frame(self.parent, bg="white")
        main_layout.pack(fill="both", expand=True, padx=20, pady=10)

        # Content Area (Left)
        self.content_area = tk.Frame(main_layout, bg="white")
        self.content_area.pack(side="left", fill="both", expand=True)
        
        # Right Sidebar (Actions)
        self.sidebar_actions = tk.Frame(main_layout, bg="#f8f9fa", width=200, relief="flat", bd=0)
        self.sidebar_actions.pack(side="right", fill="y", padx=(15, 0))
        self.sidebar_actions.pack_propagate(False) # Fixed width
        
        # Sidebar Header
        tk.Label(self.sidebar_actions, text="ACTIONS RAPIDES", font=("Segoe UI", 9, "bold"), 
                 bg="#f8f9fa", fg="#95a5a6", pady=10).pack(fill="x")
                 
        # Action Buttons configuration
        self.action_buttons = [
            ("📄 Imprimer Liste", "#34495e", self.print_master_list),
            ("📊 Balance Agée Globale", "#8e44ad", self.show_global_ageing),
            ("📁 Exporter Excel (CSV)", "#27ae60", self.export_to_csv),
            ("👁️ Cacher Solde Zéro", "#7f8c8d", self.toggle_zero_balances)
        ]
        
        for txt, col, cmd in self.action_buttons:
            btn = tk.Button(self.sidebar_actions, text=txt, bg="white", fg=col, font=("Segoe UI", 9, "bold"),
                            relief="flat", bd=1, cursor="hand2", pady=8, anchor="w", padx=10, command=cmd)
            btn.pack(fill="x", pady=2, padx=5)
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg="#f1f2f6"))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg="white"))
        
        # Legend / Info
        tk.Label(self.sidebar_actions, text="LÉGENDE", font=("Segoe UI", 9, "bold"), 
                 bg="#f8f9fa", fg="#95a5a6", pady=10).pack(fill="x", pady=(20, 0))
                 
        legend_items = [
            ("Dette Importante (>1000)", "#c0392b"),
            ("Dette Moyenne", "#e67e22"),
            ("Crédit / Avoir", "#2ecc71"),
            ("Solde Nul", "#bdc3c7")
        ]
        
        for txt, col in legend_items:
            row = tk.Frame(self.sidebar_actions, bg="#f8f9fa")
            row.pack(fill="x", padx=10, pady=2)
            tk.Frame(row, bg=col, width=12, height=12).pack(side="left")
            tk.Label(row, text=txt, font=("Segoe UI", 8), bg="#f8f9fa", fg="#2c3e50").pack(side="left", padx=5)

        # Create Master List by default
        self.create_master_list_view()
        self.update_toggle_style()

    def create_kpi_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", relief="raised", bd=1, padx=15, pady=10)
        strip = tk.Frame(card, bg=color, width=4)
        strip.pack(side="left", fill="y", padx=(0, 10))
        content = tk.Frame(card, bg="white")
        content.pack(side="left", fill="both", expand=True)
        tk.Label(content, text=title, font=("Segoe UI", 9), fg="#95a5a6", bg="white").pack(anchor="w")
        val_lbl = tk.Label(content, text=f"{value} DT", font=("Segoe UI", 16, "bold"), fg=color, bg="white")
        val_lbl.pack(anchor="w")
        card.lbl_value = val_lbl
        return card

    def switch_mode(self, mode):
        if self.mode == mode: return
        self.mode = mode
        self.update_toggle_style()
        self.refresh_data()
        self.create_master_list_view()

    def update_toggle_style(self):
        active_bg = "#e74c3c" if self.mode == "fournisseur" else "#27ae60"
        active_fg = "white"
        inactive_bg = "#f1f2f6"
        inactive_fg = "#95a5a6"
        if self.mode == "fournisseur":
            self.btn_frs.config(bg=active_bg, fg=active_fg)
            self.btn_clt.config(bg=inactive_bg, fg=inactive_fg)
        else:
            self.btn_frs.config(bg=inactive_bg, fg=inactive_fg)
            self.btn_clt.config(bg=active_bg, fg=active_fg)

    def refresh_data(self):
        self.refresh_master_list()

    def toggle_zero_balances(self):
        self.hide_zero_balance = not self.hide_zero_balance
        self.filter_master_list()

    def create_master_list_view(self):
        for w in self.content_area.winfo_children(): w.destroy()
        
        ctrl_frame = tk.Frame(self.content_area, bg="white", pady=10)
        ctrl_frame.pack(fill="x")
        
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.filter_master_list)
        tk.Label(ctrl_frame, text="🔍", bg="white", font=("Segoe UI", 12)).pack(side="left")
        tk.Entry(ctrl_frame, textvariable=self.search_var, width=35, font=("Segoe UI", 10), relief="solid", bd=1).pack(side="left", padx=5)
        tk.Label(ctrl_frame, text="Double-cliquez pour voir les détails", font=("Segoe UI", 9, "italic"), fg="#95a5a6", bg="white").pack(side="right")

        cols = ("ID", "Partenaire", "Matricule", "Volume Achat", "Total Réglé", "Dernière Trans.", "Solde Actuel")
        if self.mode == "client":
            cols = ("ID", "Partenaire", "Matricule", "Volume Vente", "Total Reçu", "Dernière Trans.", "Solde Actuel")
            
        self.tree = ttk.Treeview(self.content_area, columns=cols, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        widths = [50, 250, 100, 120, 120, 100, 120]
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="e" if "Solde" in c or "Volume" in c or "Total" in c else "w")
            
        sb = ttk.Scrollbar(self.content_area, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        
        self.tree.tag_configure("debt_high", foreground="#c0392b", font=("Segoe UI", 10, "bold"))
        self.tree.tag_configure("debt_med", foreground="#e67e22")
        self.tree.tag_configure("credit", foreground="#27ae60", font=("Segoe UI", 10, "bold"))
        self.tree.bind("<Double-1>", self.on_partner_select)
        self.refresh_master_list()

    def refresh_master_list(self):
        if not hasattr(self, 'tree'): return
        import threading
        def _load():
            data = []
            conn = None
            try:
                conn = get_db_connection()
                cur = conn.cursor()
                if self.mode == "fournisseur":
                    cur.execute("""
                        SELECT f.id, f.raison_sociale, COALESCE(f.matricule_fiscal,''),
                               COALESCE(f.ville,''),   COALESCE(f.solde,0),
                               COALESCE((SELECT SUM(pd.total_ttc) FROM purchase_documents pd
                                         WHERE pd.supplier_name = f.raison_sociale COLLATE NOCASE
                                           AND pd.status NOT IN ('Brouillon', 'Annulé')), 0),
                               COALESCE((SELECT SUM(py.amount) FROM payments py
                                         WHERE py.entity_id=f.id AND py.payment_type IN ('supplier', 'fournisseur')), 0)
                        FROM fournisseurs f
                        ORDER BY f.raison_sociale
                    """)
                else:
                    cur.execute("""
                        SELECT c.id, c.nom, COALESCE(c.matricule_fiscal,''),
                               COALESCE(c.ville,''),  COALESCE(c.solde,0),
                               COALESCE((SELECT SUM(sd.total_ttc) FROM sales_documents sd
                                         WHERE sd.client_name = c.nom COLLATE NOCASE
                                           AND sd.status NOT IN ('Brouillon', 'Annulé')), 0),
                               COALESCE((SELECT SUM(py.amount) FROM payments py
                                         WHERE py.entity_id=c.id AND py.payment_type='client'), 0)
                        FROM clients c
                        ORDER BY c.nom
                    """)
                for r in cur.fetchall():
                    data.append({
                        "id": r[0], "name": r[1], "mf": r[2], "ville": r[3],
                        "solde": r[4], "vol": r[5], "paid": r[6], "last": "-"
                    })
                conn.close()
            except Exception as _db_err:
                print(f"[DB WARN] credit_management_view.py:231: {_db_err}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
            # Update UI on main thread (safe if window closed before thread finishes)
            try:
                if self.parent.winfo_exists():
                    self.parent.after(0, lambda: self.parent.winfo_exists() and self._apply_master_data(data))
            except Exception as _err:
                print(f"[WARN] credit_management_view.py:236: {_err}")

        threading.Thread(target=_load, daemon=True).start()

    def _apply_master_data(self, data):
        if not hasattr(self, 'tree'): return
        g_vol = sum(d['vol'] for d in data)
        g_paid = sum(d['paid'] for d in data)
        g_bal = sum(d['solde'] for d in data)
        self.master_data = data
        self.card_vol.lbl_value.config(text=f"{g_vol:,.3f} DT")
        self.card_paid.lbl_value.config(text=f"{g_paid:,.3f} DT")
        self.card_balance.lbl_value.config(text=f"{g_bal:,.3f} DT")
        col = "#e74c3c" if (self.mode=="fournisseur" and g_bal > 0) or (self.mode=="client" and g_bal < 0) else "#27ae60"
        self.card_balance.lbl_value.config(fg=col)
        self.filter_master_list()


    def filter_master_list(self, *args):
        query = self.search_var.get().lower()
        if not hasattr(self, 'tree'): return
        for i in self.tree.get_children(): self.tree.delete(i)
        for item in self.master_data:
            if self.hide_zero_balance and abs(item["solde"]) < 0.005: continue
            if query in item["name"].lower() or query in item["mf"].lower() or query in item["ville"].lower():
                s = item["solde"]
                tag = ""
                if self.mode == "fournisseur":
                    if s > 1000: tag = "debt_high"
                    elif s > 0: tag = "debt_med"
                    elif s < 0: tag = "credit"
                else:
                    if s > 0: tag = "credit"
                    elif s < 0: tag = "debt_med"
                # Combine zebra tags with status tags
                zebra_tag = 'evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow'
                self.tree.insert("", "end", values=(item["id"], item["name"], item["mf"], f"{item['vol']:,.3f}", f"{item['paid']:,.3f}", item["last"], f"{s:,.3f}"), tags=(tag, zebra_tag))

    def on_partner_select(self, event):
        item_id = self.tree.selection()
        if not item_id: return
        vals = self.tree.item(item_id[0])["values"]
        try: raw_bal = float(str(vals[6]).replace(",", ""))
        except Exception: raw_bal = 0.0
        partner_data = {"id": vals[0], "name": vals[1], "balance": vals[6], "raw_balance": raw_bal}
        self.create_details_view(partner_data)

    def create_details_view(self, partner_data):
        self.current_partner_data = partner_data
        for w in self.content_area.winfo_children(): w.destroy()
        h_frame = tk.Frame(self.content_area, bg="white", pady=10)
        h_frame.pack(fill="x")
        tk.Button(h_frame, text="⬅ Retour", command=self.create_master_list_view, bg="#ecf0f1", fg="#2c3e50", relief="flat", padx=15, pady=5).pack(side="left")
        tk.Label(h_frame, text=f"{partner_data['name']}", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=20)
        bal_bg = "#e74c3c" if partner_data['raw_balance'] > 0 and self.mode=="fournisseur" else "#27ae60"
        tk.Label(h_frame, text=f"Solde: {partner_data['balance']} DT", font=("Segoe UI", 12, "bold"), bg=bal_bg, fg="white", padx=10, pady=5).pack(side="right")
        
        action_bar = tk.Frame(self.content_area, bg="#f1f2f6", pady=5)
        action_bar.pack(fill="x", pady=10)
        btns = [("🖨 Imprimer Relevé", "#3498db", self.print_statement), ("💰 Nouveau Règlement", "#27ae60", self.open_payment_popup),
                ("📊 Analyse Dette", "#8e44ad", self.show_ageing_balance)]
        for t, col, cmd in btns:
            tk.Button(action_bar, text=t, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=15, pady=5, command=cmd).pack(side="left", padx=5)

        cols = ("Date", "Type", "Reference", "Débit", "Crédit", "Solde Progressif")
        self.hist_tree = ttk.Treeview(self.content_area, columns=cols, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.hist_tree)
        for c in cols:
            self.hist_tree.heading(c, text=c)
            self.hist_tree.column(c, width=120, anchor="e" if "Solde" in c or "Débit" in c or "Crédit" in c else "w")
        self.hist_tree.pack(fill="both", expand=True)
        self.load_history(partner_data['id'])

    def load_history(self, partner_id):
        for i in self.hist_tree.get_children(): self.hist_tree.delete(i)
        conn = get_db_connection(); c = conn.cursor()
        transactions = []
        name = self.current_partner_data['name']
        if self.mode == "fournisseur":
            try:
                c.execute("SELECT date, reference, total_ttc, doc_type FROM purchase_documents WHERE tiers_name=? AND status != 'Brouillon'", (name,))
                for r in c.fetchall(): transactions.append({"date": r[0], "type": r[3] or "Facture", "ref": r[1], "debit": 0, "credit": r[2], "sort_date": r[0]})
                c.execute("SELECT payment_date, reference, amount, payment_mode FROM payments WHERE entity_id=? AND payment_type='supplier'", (partner_id,))
                for r in c.fetchall(): transactions.append({"date": r[0], "type": f"Règlement ({r[3]})", "ref": r[1] or "-", "debit": r[2], "credit": 0, "sort_date": r[0]})
            except Exception as _db_err:
                print(f"[DB WARN] credit_management_view.py:323: {_db_err}")
        else:
            try:
                c.execute("SELECT date, reference, total_ttc, doc_type FROM sales_documents WHERE client_name=? AND status != 'Brouillon'", (name,))
                for r in c.fetchall(): transactions.append({"date": r[0], "type": r[3] or "Facture", "ref": r[1], "debit": r[2], "credit": 0, "sort_date": r[0]})
                c.execute("SELECT payment_date, reference, amount, payment_mode FROM payments WHERE entity_id=? AND payment_type='client'", (partner_id,))
                for r in c.fetchall(): transactions.append({"date": r[0], "type": f"Règlement ({r[3]})", "ref": r[1] or "-", "debit": 0, "credit": r[2], "sort_date": r[0]})
            except Exception as _db_err:
                print(f"[DB WARN] credit_management_view.py:330: {_db_err}")
        conn.close()
        transactions.sort(key=lambda x: x['sort_date'] or "")
        
        net = 0.0
        for t in transactions:
            if self.mode == "fournisseur": net += (t['credit'] - t['debit'])
            else: net += (t['debit'] - t['credit'])
        
        op_bal = self.current_partner_data['raw_balance'] - net
        if abs(op_bal) > 0.001:
            op_d = 0.0; op_c = 0.0
            if self.mode == "fournisseur":
                if op_bal > 0: op_c = op_bal
                else: op_d = -op_bal
            else:
                if op_bal > 0: op_d = op_bal
                else: op_c = -op_bal
            transactions.insert(0, {"date": "-", "type": "Report à Nouveau", "ref": "-", "debit": op_d, "credit": op_c, "balance": op_bal, "sort_date": "0000-00-00"})
            running = op_bal
        else: running = 0.0

        for t in transactions:
            if t['type'] != "Report à Nouveau":
                if self.mode == "fournisseur": running += (t['credit'] - t['debit'])
                else: running += (t['debit'] - t['credit'])
            t['balance'] = running
            zebra_tag = 'evenrow' if len(self.hist_tree.get_children()) % 2 == 0 else 'oddrow'
            self.hist_tree.insert("", "end", values=(t['date'], t['type'], t['ref'], f"{t['debit']:,.3f}" if t['debit'] else "", f"{t['credit']:,.3f}" if t['credit'] else "", f"{t['balance']:,.3f}"), tags=(zebra_tag,))

    def print_statement(self):
        try:
            from print_utils import print_treeview
            print_treeview(self.hist_tree, title=f"Relevé: {self.current_partner_data['name']}")
        except Exception: messagebox.showerror("Err", "Impression non disponible")

    def show_ageing_balance(self):
        if not self.current_partner_data: return
        name = self.current_partner_data['name']; bal = self.current_partner_data['raw_balance']
        conn = get_db_connection(); c = conn.cursor(); invoices = []
        try:
             table = "purchase_documents" if self.mode == "fournisseur" else "sales_documents"
             col = "tiers_name" if self.mode == "fournisseur" else "client_name"
             c.execute(f"SELECT date, total_ttc FROM {table} WHERE {col}=? AND status!='Brouillon' ORDER BY date DESC", (name,))
             invoices = c.fetchall()
        except Exception as _db_err:
            print(f"[DB WARN] credit_management_view.py:375: {_db_err}")
        conn.close()
        breakdown = {"0-30 j": 0.0, "30-60 j": 0.0, "60-90 j": 0.0, "+90 j": 0.0}
        rem = abs(bal); now = datetime.now()
        for d_s, amt in invoices:
            if rem <= 0: break
            alloc = min(rem, amt)
            try:
                d = datetime.strptime(str(d_s)[:10], "%Y-%m-%d"); days = (now - d).days
                if days <= 30: cat = "0-30 j"
                elif days <= 60: cat = "30-60 j"
                elif days <= 90: cat = "60-90 j"
                else: cat = "+90 j"
                breakdown[cat] += alloc; rem -= alloc
            except Exception as _err:
                print(f"[WARN] credit_management_view.py:393: {_err}")
        p = tk.Toplevel(self.parent); p.title(f"Balance Agée - {name}"); p.geometry("400x300"); p.configure(bg="white")
        tk.Label(p, text=f"Total: {bal:,.3f} DT", font=("Segoe UI", 14, "bold"), bg="white").pack(pady=15)
        for k, v in breakdown.items():
            row = tk.Frame(p, bg="white"); row.pack(fill="x", pady=5, padx=20)
            tk.Label(row, text=k, width=10, anchor="w", bg="white").pack(side="left")
            bw = int((v / (abs(bal)+0.1)) * 200)
            tk.Frame(row, bg="#3498db", height=20, width=bw).pack(side="left", padx=10)
            tk.Label(row, text=f"{v:,.3f}", bg="white", font="bold").pack(side="right")

    def open_payment_popup(self):
        if not self.current_partner_data: return
        pid = self.current_partner_data['id']; name = self.current_partner_data['name']; bal = self.current_partner_data['raw_balance']
        top = tk.Toplevel(self.parent); top.title(f"Règlement: {name}"); top.geometry("400x550")
        tk.Label(top, text="Nouveau Règlement", font=("Segoe UI", 12, "bold"), pady=10).pack()
        f = tk.Frame(top, padx=20); f.pack(fill="both")
        tk.Label(f, text=f"Solde Actuel: {bal:,.3f} DT", fg="red" if bal>0 else "green").pack(anchor="w")
        v_av = tk.BooleanVar()
        tk.Checkbutton(f, text="Paiement Anticipé (Avance)", variable=v_av).pack(anchor="w", pady=5)
        
        tk.Label(f, text="Montant (DT):").pack(anchor="w")
        e_amt = tk.Entry(f); e_amt.pack(fill="x")
        
        tk.Label(f, text="Mode de Paiement:").pack(anchor="w")
        cb = ttk.Combobox(f, values=["Espèce", "Chèque", "Virement", "Traite"]); cb.pack(fill="x"); cb.set("Espèce")
        
        tk.Label(f, text="Référence / N° Chèque:").pack(anchor="w", pady=(10,0))
        e_ref = tk.Entry(f); e_ref.pack(fill="x")
        
        tk.Label(f, text="Banque (si Chèque):").pack(anchor="w")
        e_bank = tk.Entry(f); e_bank.pack(fill="x")
        
        tk.Label(f, text="Date Échéance:").pack(anchor="w")
        e_date = tk.Entry(f); e_date.pack(fill="x"); e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        def save():
            conn = None
            try:
                amt = float((e_amt.get() or "0").strip().replace(",", "."))
                ref = e_ref.get().strip()
                bank = e_bank.get().strip()
                date_ech = e_date.get().strip()
                mode = cb.get()
                
                if amt <= 0: return messagebox.showerror("Err", "Montant invalide")
                if not v_av.get() and amt > bal and bal > 0: return messagebox.showwarning("Stop", "Montant > Solde")
                
                # Check required fields for Checks
                if mode in ["Chèque", "Traite"] and not ref:
                    return messagebox.showwarning("Attention", "Veuillez saisir le numéro du chèque/traite")
                
                conn = get_db_connection(); c = conn.cursor()
                pt = "supplier" if self.mode == "fournisseur" else "client"
                
                # 1. Insert into payments history
                c.execute("INSERT INTO payments (payment_type, entity_id, amount, payment_mode, payment_date, reference, notes) VALUES (?, ?, ?, ?, DATE('now'), ?, ?)", 
                         (pt, pid, amt, mode, ref, f"Banque: {bank}" if bank else ""))
                
                # 2. Update Balance
                table = "fournisseurs" if self.mode=="fournisseur" else "clients"
                c.execute(f"UPDATE {table} SET solde = COALESCE(solde, 0) - ? WHERE id=?", (amt, pid))
                
                # 3. Log to Caisse (for immediate payments: Espèce, Virement)
                if mode not in ["Chèque", "Traite"]:
                    c_type = 'expense' if self.mode == 'fournisseur' else 'income'
                    c_desc = f"Règlement {mode}: {name} (Ref: {ref})"
                    c.execute("""INSERT INTO caisse (date, description, amount, type, payment_method) 
                                 VALUES (DATE('now'), ?, ?, ?, ?)""", 
                                 (c_desc, amt, c_type, mode))
                
                # 4. If Cheque/Traite, Insert into cheques table for tracking
                if mode in ["Chèque", "Traite"]:
                    cheque_type = "fournisseur" if self.mode == "fournisseur" else "client"
                    c_state = "En attente" 
                    c.execute("""INSERT INTO cheques (type, numero, banque, client_name, montant, date_cheque, etat) 
                                 VALUES (?, ?, ?, ?, ?, ?, ?)""", 
                                 (cheque_type, ref, bank, name, amt, date_ech, c_state))
                
                conn.commit(); conn.close()
                top.destroy()
                self.current_partner_data['raw_balance'] -= amt
                self.current_partner_data['balance'] = f"{self.current_partner_data['raw_balance']:,.3f}"
                self.create_details_view(self.current_partner_data)
                messagebox.showinfo("Succès", "Règlement enregistré avec succès dans le livre de caisse")
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Err", f"Erreur: {e}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
            
        tk.Button(top, text="Valider", bg="#27ae60", fg="white", command=save, pady=10).pack(fill="x", padx=20, pady=20)

    def export_to_csv(self):
        try:
            fname = os.path.join(tempfile.gettempdir(), f"export_{self.mode}_{datetime.now().strftime('%H%M%S')}.csv")
            with open(fname, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow([h for h in self.tree['columns']])
                for rid in self.tree.get_children(): writer.writerow(self.tree.item(rid)['values'])
            webbrowser.open(fname); messagebox.showinfo("Succès", "Exportation terminée")
        except Exception as e: messagebox.showerror("Err", f"Erreur: {e}")

    def show_global_ageing(self):
        """Show a global ageing balance for all partners with debt/credit"""
        top = tk.Toplevel(self.parent)
        title = "Balance Agée Fournisseurs" if self.mode == "fournisseur" else "Balance Agée Clients"
        top.title(title)
        top.geometry("1000x600")
        
        cols = ("ID", "Partenaire", "Solde Total", "0-30 j", "30-60 j", "60-90 j", "+90 j")
        tree = ttk.Treeview(top, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=120, anchor="e" if "j" in c or "Solde" in c else "w")
        tree.column("Partenaire", width=250)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Calculate for all
        conn = get_db_connection(); c = conn.cursor()
        now = datetime.now()
        
        for item in self.master_data:
            if abs(item["solde"]) < 0.005: continue
            
            # Breakdown logic (simplified loop over documents)
            name = item["name"]; bal = item["solde"]
            breakdown = {"0-30": 0.0, "30-60": 0.0, "60-90": 0.0, "+90": 0.0}
            
            try:
                table = "purchase_documents" if self.mode == "fournisseur" else "sales_documents"
                col = "tiers_name" if self.mode == "fournisseur" else "client_name"
                c.execute(f"SELECT date, total_ttc FROM {table} WHERE {col}=? AND status!='Brouillon' ORDER BY date DESC", (name,))
                docs = c.fetchall()
                
                rem = abs(bal)
                for d_s, amt in docs:
                    if rem <= 0: break
                    alloc = min(rem, amt)
                    d = datetime.strptime(str(d_s)[:10], "%Y-%m-%d")
                    days = (now - d).days
                    if days <= 30: breakdown["0-30"] += alloc
                    elif days <= 60: breakdown["30-60"] += alloc
                    elif days <= 90: breakdown["60-90"] += alloc
                    else: breakdown["+90"] += alloc
                    rem -= alloc
            except Exception as _db_err:
                print(f"[DB WARN] credit_management_view.py:529: {_db_err}")
            
            tree.insert("", "end", values=(item["id"], name, f"{bal:,.3f}", 
                                         f"{breakdown['0-30']:,.3f}", f"{breakdown['30-60']:,.3f}",
                                         f"{breakdown['60-90']:,.3f}", f"{breakdown['+90']:,.3f}"))
        
        conn.close()
        
        tk.Button(top, text="🖨 Imprimer", bg="#34495e", fg="white", 
                  command=lambda: self.print_ageing_report(tree, title)).pack(pady=10)

    def print_ageing_report(self, tree, title):
        from print_utils import print_treeview
        print_treeview(tree, title=title)

    def print_master_list(self):
        """Prints the main list of partners with their current balances"""
        try:
            from print_utils import print_treeview
            title = "Liste des Dettes Fournisseurs" if self.mode == "fournisseur" else "Liste des Créances Clients"
            print_treeview(self.tree, title=title)
        except Exception as e:
            messagebox.showerror("Erreur d'impression", f"Impossible d'imprimer la liste: {e}")
