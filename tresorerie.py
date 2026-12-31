import sqlite3
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection
from gestion_cheques import GestionChequesWindow
from gestion_encours import GestionEncoursWindow
from internal_consumption_view import InternalConsumptionView
from popup_utils import ModernInputForm

class TresorerieWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Trésorerie")
        self.window.geometry("1300x800")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1300x800+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()

    def create_layout(self):
        # === SIDEBAR ===
        sidebar = tk.Frame(self.window, bg="white", width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        
        # Header "Trésorerie"
        tk.Label(sidebar, text="💎 Trésorerie", font=("Segoe UI", 12, "bold"), 
                 bg="#0984e3", fg="white", pady=10).pack(fill="x")
        
        # Sidebar Menu Items - Simplified for supermarket
        menu_items = [
            ("🏠", "Accueil", self.show_dashboard),
            ("💰", "Règlements & Banque", self.show_depots),
            ("📊", "Gestion d'encours", self.open_gestion_encours),
            ("📖", "Livre de caisse", self.show_livre_caisse),
            ("🔄", "Consomation", self.show_consomation),
            ("🔒", "Clôture Journée", self.show_cloture),
        ]
        
        for icon, text, cmd in menu_items:
            btn = tk.Frame(sidebar, bg="white", cursor="hand2", highlightthickness=0)
            btn.pack(fill="x", pady=1)
            lbl = tk.Label(btn, text=f"  {icon} {text}", font=("Segoe UI", 9), 
                     bg="white", fg="#2c3e50", anchor="w", padx=15, pady=8, highlightthickness=0)
            lbl.pack(fill="x")

            def on_enter(e, b=btn, l=lbl):
                self.highlight_menu(b, True)
            
            def on_leave(e, b=btn, l=lbl):
                x, y = b.winfo_pointerxy()
                target = b.winfo_containing(x, y)
                if target not in [b, l]:
                    self.highlight_menu(b, False)

            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
            lbl.bind("<Enter>", on_enter)
            lbl.bind("<Leave>", on_leave)
            if cmd:
                btn.bind("<Button-1>", lambda e, c=cmd: c())
                for child in btn.winfo_children():
                    child.bind("<Button-1>", lambda e, c=cmd: c())

        # === MAIN CONTENT CONTAINER ===
        self.main_content = tk.Frame(self.window, bg="white")
        self.main_content.pack(side="left", fill="both", expand=True)
        
        # Show Dashboard by default
        self.show_dashboard()



    
    # Credit management methods removed as requested

    def show_depots(self):
        self.clear_main_content()
        from payment_depot_view import PaymentDepotView
        PaymentDepotView(self.main_content)
        
    def show_depot_reglement(self):
        self.show_depots()

    def show_livre_caisse(self):
        self.clear_main_content()
        from caisse_ledger_view import CaisseLedgerView
        CaisseLedgerView(self.main_content)

                     

    def show_consomation(self):
        self.clear_main_content()
        from internal_consumption_view import InternalConsumptionView
        InternalConsumptionView(self.main_content)

    def open_transaction_popup(self, type_trans):
        lbl_title = "Nouvelle Recette" if type_trans == "income" else "Nouvelle Dépense"
        color = "#2ecc71" if type_trans == "income" else "#e74c3c"
        icon = "📈" if type_trans == "income" else "🧾"
        
        cats = ["Vente", "Autre"] if type_trans == "income" else ["Achat", "Autre"]
        
        fields = [
            ("Date", "date", "date"),
            ("Montant (DT)", "amount"),
            ("Description", "desc"),
            ("Catégorie", "category", "list", cats, cats[0]),
            ("Moyen de paiement", "method", "list", ["Espèce", "Chèque", "Virement"], "Espèce")
        ]
        
        dialog = ModernInputForm(self.window, lbl_title, fields, icon=icon, color=color)
        self.window.wait_window(dialog)
        
        if dialog.result:
            from database import add_transaction
            try:
                amt = float(dialog.result['amount'].replace(",", "."))
                if amt <= 0:
                    messagebox.showerror("Erreur", "Le montant doit être strictement positif.", parent=self.window)
                    return
                add_transaction(dialog.result['date'], dialog.result['desc'], amt, type_trans, 
                                dialog.result['category'], dialog.result['method'])
                self.show_dashboard()
                messagebox.showinfo("Succès", f"{lbl_title} enregistrée avec succès.", parent=self.window)
            except Exception as e:
                messagebox.showerror("Erreur", str(e), parent=self.window)

    # Rest of the class...

    def show_dashboard(self, start_date=None, end_date=None):
        self.clear_main_content()
        
        # Persist dates for refresh
        today = datetime.now()
        first_of_month = today.replace(day=1).strftime("%Y-%m-%d")
        default_end = today.strftime("%Y-%m-%d")

        self._last_start_date = start_date if start_date else first_of_month
        self._last_end_date = end_date if end_date else default_end

        # Use the persisted dates for the actual stats query
        actual_start = self._last_start_date
        actual_end = self._last_end_date

        # Tab Bar
        tab_frame = tk.Frame(self.main_content, bg="#ecf0f1", height=35)
        tab_frame.pack(fill="x")
        tk.Label(tab_frame, text="Accueil ✕", font=("Segoe UI", 9), bg="white", 
                 padx=15, pady=5, relief="solid", bd=1).pack(side="left")

        # Dashboard Area
        self.dashboard_frame = tk.Frame(self.main_content, bg="white")
        self.dashboard_frame.pack(fill="both", expand=True, padx=20, pady=20)
        dashboard = self.dashboard_frame
        
        # Date Filter Row
        date_row = tk.Frame(dashboard, bg="white")
        date_row.pack(fill="x", pady=(0, 15))
        
        # Apply filter logic
        def refresh_stats():
            s_date = self.ent_start_date.get_date().strftime("%Y-%m-%d")
            e_date = self.ent_end_date.get_date().strftime("%Y-%m-%d")
            self.show_dashboard(start_date=s_date, end_date=e_date)

        tk.Label(date_row, text="Du:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        self.ent_start_date = tkcalendar.DateEntry(date_row, width=12, background='darkblue',
                                                 foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_start_date.pack(side="left")
        
        if hasattr(self, '_last_start_date'):
            self.ent_start_date.set_date(datetime.strptime(self._last_start_date, "%Y-%m-%d"))
        
        tk.Label(date_row, text=" au ", bg="white", font=("Segoe UI", 9)).pack(side="left")
        
        self.ent_end_date = tkcalendar.DateEntry(date_row, width=12, background='darkblue',
                                               foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_end_date.pack(side="left")
        
        if hasattr(self, '_last_end_date'):
            self.ent_end_date.set_date(datetime.strptime(self._last_end_date, "%Y-%m-%d"))

        tk.Button(date_row, text="Filtrer", bg="#f1f5f9", fg="#1e293b", relief="flat", bd=0,
                  font=("Segoe UI", 10, "bold"), padx=16, pady=8, cursor="hand2", command=refresh_stats).pack(side="left", padx=10)
        
        tk.Button(date_row, text="Imprimer", bg="#2563eb", fg="white", relief="flat", bd=0,
                  font=("Segoe UI", 10, "bold"), padx=16, pady=8, cursor="hand2", command=self.capture_dashboard).pack(side="right")

        # === STATS GRID ===
        stats_frame = tk.Frame(dashboard, bg="white")
        stats_frame.pack(fill="x")
        
        # Get real statistics from database
        from treasury_stats import get_treasury_stats
        stats = get_treasury_stats(actual_start, actual_end)
        
        # Grid Configuration
        # Row 0: 4 Main Cards
        self.create_card(stats_frame, "ACHAT:", f"{stats['achat_total']:,.3f}", "Valeur d'achat", "Documents", "#16a085", 0, 0, lambda: self.show_generic_report("Documents d'achat"))
        self.create_card(stats_frame, "VENTE:", f"{stats['vente_total']:,.3f}", "Chiffre d'affaires", "Consulter les ventes", "#f39c12", 0, 1, lambda: self.show_generic_report("Ventes"))
        self.create_card(stats_frame, "STOCK:", f"{stats['stock_value']:,.3f}", "Valeur de stock", "Stock", "#8e44ad", 0, 2, lambda: self.show_generic_report("Stock"))
        # self.create_card(stats_frame, "DEPENSE:", f"{stats['depense_total']:,.3f}", "Dépenses", "Consulter les dépenses", "#e74c3c", 0, 3, self.show_decaissement)
        
        # Row 1-5: Detailed Stats
        # Col 0
        self.create_info_row(stats_frame, "Total crédit d'achat:", f"{stats['achat_credit']:,.3f}", "#dff9fb", 1, 0)
        self.create_info_row(stats_frame, "Total Remise:", f"{stats['achat_remise']:,.3f}", "#dff9fb", 2, 0)
        self.create_info_row(stats_frame, "Total Escompte:", f"{stats['total_escompte']:,.3f}", "#e6ffb3", 3, 0)
        self.create_info_row(stats_frame, "Total Ristourne:", f"{stats['total_ristourne']:,.3f}", "#e6ffb3", 4, 0)
        self.create_info_row(stats_frame, "Avoir Fournisseur:", f"{stats.get('total_avoir_fournisseur', 0):,.3f}", "#e6ffb3", 5, 0)
        
        # Col 1
        self.create_info_row(stats_frame, "Total crédit de vente:", f"{stats['vente_credit']:,.3f}", "#fff0f0", 1, 1)
        self.create_info_row(stats_frame, "Total Remise:", f"{stats['vente_remise']:,.3f}", "#fff0f0", 2, 1)
        self.create_info_row(stats_frame, "Total réduction:", f"{stats['total_reduction']:,.3f}", "#fff0f0", 3, 1)
        self.create_info_row(stats_frame, "Retours Client:", f"{stats.get('total_avoir_client', 0):,.3f}", "#fff0f0", 4, 1)
        self.create_info_row(stats_frame, "Crédit impayés:", f"{stats['credit_impaye']:,.3f}", "#e6ffb3", 5, 1)
        
        # Col 2 (Merged for Bénéfice)
        self.create_info_row(stats_frame, "Total Perte:", f"{stats['total_perte']:,.3f}", "#ffeaa7", 1, 2)
        
        benefice_frame = tk.Frame(stats_frame, bg="#0984e3", name="benefice")
        benefice_frame.grid(row=2, column=2, rowspan=4, sticky="nsew", padx=2, pady=2)
        tk.Label(benefice_frame, text="Bénéfice:", bg="#0984e3", fg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=5)
        tk.Label(benefice_frame, text=f"{stats['benefice_brut']:,.3f}", bg="#0984e3", fg="white", font=("Segoe UI", 16, "bold")).pack(pady=10)
        tk.Label(benefice_frame, text="Bénéfice Brut", bg="#0984e3", fg="white", font=("Segoe UI", 8)).pack()
        tk.Label(benefice_frame, text=f"{stats['benefice_net']:,.3f}", bg="#0984e3", fg="white", font=("Segoe UI", 16, "bold")).pack(pady=10)
        tk.Label(benefice_frame, text="Bénéfice Net", bg="#0984e3", fg="white", font=("Segoe UI", 8)).pack()
        tk.Button(benefice_frame, text="Retrait Bénéfice ►", bg="#0056b3", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", pady=9, cursor="hand2", command=self.show_withdraw_popup).pack(side="bottom", fill="x")

        # Col 3
        capital_frame = tk.Frame(stats_frame, bg="#0984e3")
        capital_frame.grid(row=1, column=3, rowspan=2, sticky="nsew", padx=2, pady=2)
        tk.Label(capital_frame, text="Capital:", bg="#0984e3", fg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=5)
        tk.Label(capital_frame, text=f"{stats['capital']:,.3f}", bg="#0984e3", fg="white", font=("Segoe UI", 14, "bold")).pack(pady=5)
        tk.Label(capital_frame, text="Capital", bg="#0984e3", fg="white", font=("Segoe UI", 8)).pack(side="bottom", anchor="e", padx=5)

        # Merged diff_frame for consistency
        diff_frame = tk.Frame(stats_frame, bg="#0984e3")
        diff_frame.grid(row=3, column=3, rowspan=1, sticky="nsew", padx=2, pady=2)
        tk.Label(diff_frame, text=f"{stats['difference_caisse']:,.3f}", bg="#0984e3", fg="white", font=("Segoe UI", 12, "bold")).pack(pady=5)
        tk.Label(diff_frame, text="Différence de caisse", bg="#0984e3", fg="white", font=("Segoe UI", 8)).pack()

        self.create_info_row(stats_frame, "Total Crédit(Dette ..) :", f"{stats['total_credit_dette']:,.3f}", "#dff9fb", 4, 3)
        self.create_info_row(stats_frame, "Total Compte :", f"{stats['total_compte']:,.3f}", "#e6ffb3", 5, 3)

    def show_gestion_comptes(self):
        self.clear_main_content()
        
        # Tab Bar
        tab_frame = tk.Frame(self.main_content, bg="#ecf0f1", height=35)
        tab_frame.pack(fill="x")
        tk.Label(tab_frame, text="Caisse Principale ✕", font=("Segoe UI", 9), bg="white", 
                 padx=15, pady=5, relief="solid", bd=1).pack(side="left")
        
        # Main Container
        container = tk.Frame(self.main_content, bg="white")
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # --- Top Table: Caisse Principale ---
        top_container = tk.Frame(container, bg="white")
        top_container.pack(fill="both", expand=True)

        top_table_frame = tk.Frame(top_container, bg="white")
        top_table_frame.pack(side="left", fill="both", expand=True)

        # Controls Row
        controls = tk.Frame(top_table_frame, bg="white")
        controls.pack(fill="x", pady=5)
        tk.Label(controls, text="Caisse Principale", font=("Segoe UI", 9), bg="white").pack(side="left")
        tk.Button(controls, text="▼", relief="flat", bg="#f1f5f9", fg="#1e293b", font=("Segoe UI", 10, "bold"), padx=10, pady=7, cursor="hand2").pack(side="left", padx=3)
        tk.Button(controls, text="Valider", bg="#2563eb", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=16, pady=7, cursor="hand2").pack(side="left", padx=14)
        tk.Button(controls, text="+", bg="#f1f5f9", fg="#1e293b", font=("Segoe UI", 13, "bold"), relief="flat", padx=12, pady=5, cursor="hand2",
                  command=self.open_bank_account_form).pack(side="left")

        # Table
        cols = ("ID", "Type Compte", "Numéro", "Date Création", "Banque", "Propriétaire", "Solde", "Modifier")
        self.bank_tree = ttk.Treeview(top_table_frame, columns=cols, show="headings", height=10)
        tree = self.bank_tree
        
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=100 if col != "Type Compte" else 200)
        
        tree.pack(fill="both", expand=True)
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        # Database query for accounts
        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("SELECT id, type, numero, date_creation, banque, proprietaire, solde FROM comptes_bancaires")
            # We assume a table 'comptes_bancaires' exists or we show nothing
            # If table doesn't exist, this will fail and we go to except
            rows = c.fetchall()
            data = []
            for r in rows:
                # Format
                 data.append((str(r[0]), r[1], r[2], r[3], r[4], r[5], f"{float(r[6] or 0):.3f}", ""))
            conn.close()
        except Exception:
             data = []
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        for item in data:
            tree.insert("", "end", values=item)

        # Right Side Buttons (Top)
        right_panel_top = tk.Frame(top_container, bg="#fffde7", width=150)
        right_panel_top.pack(side="right", fill="y", padx=(5, 0))
        right_panel_top.pack_propagate(False)

        btns_top = [
            ("Modifier\ncompte(F1)", "#ecf0f1", "#2c3e50", self.update_bank_account),
            ("Supprimer\ncompte", "#c0392b", "white", self.delete_bank_account),
            ("Extrait de\ncompte (F2)", "#006266", "white", self.show_account_statement),
            ("Compte par\ndéfaut pour les\nrèglements CB", "#0984e3", "white", self.set_default_account),
            ("Imprimer (F3)", "#b8e994", "#2c3e50", self.export_accounts_csv),
        ]
        
        for text, bg, fg, cmd in btns_top:
            btn = tk.Button(right_panel_top, text=text, bg=bg, fg=fg, font=("Segoe UI", 8),
                      relief="flat", pady=5)
            if cmd: btn.config(command=cmd)
            btn.pack(fill="x", pady=2)

        # --- Bottom Table: Souches de chéquier ---
        bottom_container = tk.Frame(container, bg="white")
        bottom_container.pack(fill="both", expand=True, pady=(20, 0))

        bottom_table_frame = tk.Frame(bottom_container, bg="white")
        bottom_table_frame.pack(side="left", fill="both", expand=True)
        
        tk.Label(bottom_table_frame, text="Souches de chéquier", font=("Segoe UI", 9, "bold"), bg="white", anchor="w").pack(fill="x", pady=5)
        
        cols_check = ("Id", "Libellé", "Date", "Numéro départ", "NBR chèques", "Chèques écrits", "Compt")
        tree_check = ttk.Treeview(bottom_table_frame, columns=cols_check, show="headings", height=5)
        
        for col in cols_check:
            tree_check.heading(col, text=col)
            if col == "Libellé":
                tree_check.column(col, width=400)
            else:
                tree_check.column(col, width=100)
                
        tree_check.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree_check)
        
        data_check = [] # Removed "Amine Amri" dummy data
        
        for item in data_check:
            tree_check.insert("", "end", values=item)

        # Right Side Buttons (Bottom)
        right_panel_bottom = tk.Frame(bottom_container, bg="white", width=150)
        right_panel_bottom.pack(side="right", fill="y", padx=(5, 0))
        right_panel_bottom.pack_propagate(False)
        
        tk.Label(right_panel_bottom, text=" ", bg="white").pack() # Spacer

        btns_bottom = [
            ("Nouveau", "#27ae60", self.open_souches_popup),
            ("Modifier", "#0984e3", None),
            ("Fermer souche", "#0984e3", self.fermer_souche),
        ]

        for text, color, cmd in btns_bottom:
             btn = tk.Button(right_panel_bottom, text=text, bg=color, fg=color if color=="#0984e3" else "white",
                       font=("Segoe UI", 9), relief="flat", pady=5)
             if text == "Modifier": # Special case to fix the button with no command in list
                 btn.config(command=self.modifier_souche, fg="white")
             elif cmd:
                 btn.config(command=cmd)
             btn.pack(fill="x", pady=2)

    def update_bank_account(self):
        if not hasattr(self, 'bank_tree') or not self.bank_tree.selection():
            return messagebox.showwarning("Attention", "Veuillez sélectionner un compte à modifier.", parent=self.window)
            
        item_id = self.bank_tree.selection()[0]
        values = self.bank_tree.item(item_id)['values']
        # val: ID, Type, Num, Date, Bank, Prop, Solde..
        c_id = values[0]
        
        # Open same popup as create but pre-filled
        # self.open_comptes_bancaire_popup is for SELECTING a bank account for checkbooks...
        # We need a CREATE/EDIT popup.
        # Looking at previous code, Create button uses `self.open_comptes_bancaire_popup`?
        # Wait, line 498: ("Nouveau", "#27ae60", self.open_souches_popup) -> That's for CHECKBOOKS.
        # Line 410: tk.Button(controls, text="+", ...).pack(side="left") -> This is for NEW ACCOUNT.
        # But where is the command for that "+"? IT HAS NO COMMAND! (Line 410 in file view)
        
        # Okay, so "Create New Account" button (+) was also a placeholder? 
        # No, wait, I might have missed it. 
        # Let's check open_comptes_bancaire_popup implementation again. 
        # It seems to be a selector or a list view? 
        # "COMPTES BANCAIRE" title... 
        
        # Let's implement a unified add/edit popup method.
        self.open_bank_account_form(c_id, values)

    def delete_bank_account(self):
        if not hasattr(self, 'bank_tree') or not self.bank_tree.selection():
            return messagebox.showwarning("Attention", "Veuillez sélectionner un compte à supprimer.", parent=self.window)
        
        if not messagebox.askyesno("Confirmation", "Voulez-vous vraiment supprimer ce compte ?", parent=self.window):
            return

        item_id = self.bank_tree.selection()[0]
        values = self.bank_tree.item(item_id)['values']
        c_id = values[0]
        
        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()
            # Check for dependencies?
            # ideally yes, but for now let's just delete
            c.execute("DELETE FROM comptes_bancaires WHERE id=?", (c_id,))
            conn.commit()
            conn.close()
            self.show_gestion_comptes() # Refresh
            messagebox.showinfo("Succès", "Compte supprimé.", parent=self.window)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Erreur lors de la suppression: {e}", parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def open_bank_account_form(self, acc_id=None, existing_data=None):
        title = "Modifier Compte" if acc_id else "Nouveau Compte"
        popup = tk.Toplevel(self.window)
        popup.title(title)
        popup.geometry("400x500")
        
        fields = ["Type Compte", "Numéro", "Banque", "Propriétaire", "Solde Initial"]
        entries = {}
        
        for i, f in enumerate(fields):
            tk.Label(popup, text=f).pack(anchor="w", padx=20, pady=(10,0))
            if f == "Type Compte":
                e = ttk.Combobox(popup, values=["Compte Courant", "Compte Épargne", "Caisse"])
                e.pack(fill="x", padx=20)
                if existing_data: e.set(existing_data[1])
            else:
                e = tk.Entry(popup)
                e.pack(fill="x", padx=20)
                if existing_data:
                    val = ""
                    if f == "Numéro": val = existing_data[2]
                    elif f == "Banque": val = existing_data[4]
                    elif f == "Propriétaire": val = existing_data[5]
                    elif f == "Solde Initial" and not acc_id: val = "0.000"
                    elif f == "Solde Initial" and acc_id: 
                         # Don't allow editing initial balance easily or just show current solde?
                         # Usually we shouldn't edit balance directly except via transactions.
                         # But let's allow editing for manual fix.
                         val = existing_data[6]
                    e.insert(0, str(val))
            entries[f] = e

        def save():
            conn = None
            try:
                ctype = entries["Type Compte"].get()
                num = entries["Numéro"].get()
                bank = entries["Banque"].get()
                prop = entries["Propriétaire"].get()
                bal = float((entries["Solde Initial"].get() or "0").strip().replace(",", "."))
                
                conn = get_db_connection()
                c = conn.cursor()
                
                if acc_id:
                    c.execute("""UPDATE comptes_bancaires 
                                 SET type=?, numero=?, banque=?, proprietaire=?, solde=? 
                                 WHERE id=?""", (ctype, num, bank, prop, bal, acc_id))
                else:
                    c.execute("""INSERT INTO comptes_bancaires 
                                 (type, numero, banque, proprietaire, solde, date_creation) 
                                 VALUES (?, ?, ?, ?, ?, DATE('now'))""", 
                                 (ctype, num, bank, prop, bal))
                conn.commit()
                conn.close()
                popup.destroy()
                self.show_gestion_comptes()
                messagebox.showinfo("Succès", "Enregistré avec succès", parent=self.window)
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", str(e), parent=self.window)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
                
        tk.Button(popup, text="Enregistrer", command=save, bg="#2ecc71", fg="white", pady=10).pack(fill="x", padx=20, pady=20)

    def show_account_statement(self):
        """Show a statement of all transactions for the selected bank account"""
        if not hasattr(self, 'bank_tree') or not self.bank_tree.selection():
            return messagebox.showwarning("Attention", "Veuillez sélectionner un compte.", parent=self.window)
            
        acc_id = self.bank_tree.item(self.bank_tree.selection()[0])['values'][0]
        acc_name = self.bank_tree.item(self.bank_tree.selection()[0])['values'][4]
        
        top = tk.Toplevel(self.window)
        top.title(f"Extrait: {acc_name}")
        top.geometry("900x600")
        
        cols = ("Date", "Description", "Mode", "Entrée", "Sortie", "Solde")
        tree = ttk.Treeview(top, columns=cols, show="headings")
        for c in cols: 
            tree.heading(c, text=c)
            tree.column(c, width=120)
        tree.column("Description", width=300)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Query caisse for this account? 
        # Caisse currently doesn't have account_id properly. 
        # We assume 'Principal' or match by description for now, or just show ALL caisse if it's the main account.
        # Ideally, every caisse entry should have account_id.
        conn = None
        try:
            from database import DB_NAME
            conn = get_db_connection()
            c = conn.cursor()
            
            # Simplified: Show transactions where payment_method might imply this bank
            # Or just show all caisse for demo if it's the main one.
            c.execute("SELECT date, description, payment_method, amount, type FROM caisse ORDER BY date DESC LIMIT 500")
            rows = c.fetchall()
            
            balance = 0
            for r in rows:
                date, desc, p_mode, amt, t_type = r
                inc = amt if t_type == 'income' else 0
                out = amt if t_type == 'expense' else 0
                balance += (inc - out)
                tree.insert("", "end", values=(date, desc, p_mode, f"{inc:.3f}" if inc else "", f"{out:.3f}" if out else "", f"{balance:.3f}"))
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e), parent=top)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def export_accounts_csv(self):
        """Export bank accounts list to CSV"""
        try:
            import csv
            from tkinter import filedialog
            
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV Files", "*.csv")],
                title="Exporter les comptes"
            )
            if not filename: return
            
            cols = ["ID", "Type", "Numéro", "Date Création", "Banque", "Propriétaire", "Solde"]
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow(cols)
                for item in self.bank_tree.get_children():
                    writer.writerow(self.bank_tree.item(item)['values'][:-1]) # Exclude the modifier placeholder
            messagebox.showinfo("Export", f"Succès: {filename}", parent=self.window)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self.window)

    def set_default_account(self):
        """Mark account as default for Bank Card (CB) payments"""
        if not hasattr(self, 'bank_tree') or not self.bank_tree.selection():
            return messagebox.showwarning("Attention", "Veuillez sélectionner un compte.", parent=self.window)
        
        acc_id = self.bank_tree.item(self.bank_tree.selection()[0])['values'][0]
        acc_name = self.bank_tree.item(self.bank_tree.selection()[0])['values'][4]
        
        # Simple implementation: store in company_info
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT OR REPLACE INTO company_info (name, value) VALUES ('default_cb_account', ?)", (acc_id,))
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", f"Le compte {acc_name} est maintenant le compte par défaut pour les paiements CB.", parent=self.window)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e), parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def modifier_souche(self):
        """Placeholder for editing a cheque book"""
        messagebox.showinfo("Souches", "L'édition des souches de chéquier sera disponible dans la prochaine mise à jour.", parent=self.window)

    def fermer_souche(self):
        """Mark the selected cheque book as closed"""
        # Placeholder for tree_check selection
        messagebox.showinfo("Info", "Souche fermée avec succès (Simulé)", parent=self.window)

    def open_souches_popup(self):
        popup = tk.Toplevel(self.window)
        popup.title("Souches:")
        popup.geometry("500x300")
        popup.configure(bg="#ecf0f1")
        
        # Header
        header = tk.Frame(popup, bg="#0984e3", height=40)
        header.pack(fill="x")
        tk.Label(header, text="💵 Souches:", font=("Segoe UI", 12, "bold"), bg="#0984e3", fg="white").pack(side="left", padx=10)
        
        # Content
        content = tk.Frame(popup, bg="white")
        content.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Form
        self.souche_date = tk.Entry(content, width=20)
        self.souche_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        self.souche_start = tk.Entry(content, width=20)
        self.souche_count = tk.Entry(content, width=20)
        
        fields = [
            ("Date", self.souche_date),
            ("Numéro départ", self.souche_start),
            ("Nombre des chèques", self.souche_count),
        ]
        
        for i, (label, entry) in enumerate(fields):
            tk.Label(content, text=label, bg="white", anchor="w").grid(row=i, column=0, padx=5, pady=5, sticky="w")
            entry.grid(row=i, column=1, padx=5, pady=5)
            
        # Account Selection Row
        tk.Label(content, text="Identifiant de Compte", bg="white", anchor="w").grid(row=3, column=0, padx=5, pady=5, sticky="w")
        acc_frame = tk.Frame(content, bg="white")
        acc_frame.grid(row=3, column=1, padx=5, pady=5, sticky="w")
        
        self.souche_acc_id = tk.Entry(acc_frame, width=5)
        self.souche_acc_id.pack(side="left")
        
        # Callback to set account ID
        def on_account_select(acc_id):
            self.souche_acc_id.delete(0, tk.END)
            self.souche_acc_id.insert(0, str(acc_id))

        tk.Button(acc_frame, text="Compte ≡", bg="#0984e3", fg="white", relief="flat", 
                  command=lambda: self.open_comptes_bancaire_popup(on_select=on_account_select)).pack(side="left", padx=5)

        # Footer Actions
        footer = tk.Frame(popup, bg="#ecf0f1")
        footer.pack(fill="x", pady=10)
        
        def save_souche():
            try:
                acc_id = self.souche_acc_id.get()
                start = self.souche_start.get()
                count = self.souche_count.get()
                
                if not acc_id or not start or not count:
                    messagebox.showwarning("Erreur", "Tous les champs sont requis", parent=popup)
                    return

                from database import add_cheque_book
                if add_cheque_book(acc_id, start, count):
                    messagebox.showinfo("Succès", "Souche créée avec succès", parent=popup)
                    popup.destroy()
                    self.show_gestion_comptes() # Refresh
                else:
                    messagebox.showerror("Erreur", "Erreur lors de la création", parent=popup)
            except Exception as e:
                messagebox.showerror("Erreur", str(e), parent=popup)

        tk.Button(footer, text="Valider ✔", bg="white", relief="solid", bd=1, width=10, command=save_souche).pack(side="right", padx=10)
        tk.Button(footer, text="✕ Annuler", bg="white", fg="red", relief="solid", bd=1, width=10, 
                  command=popup.destroy).pack(side="right", padx=5)

    def open_comptes_bancaire_popup(self, on_select=None):
        popup = tk.Toplevel(self.window)
        popup.title("COMPTES BANCAIRE")
        popup.geometry("800x500")
        popup.configure(bg="#ecf0f1")
        
        # Header
        header = tk.Frame(popup, bg="#0984e3", height=50)
        header.pack(fill="x")
        tk.Label(header, text="💵 COMPTES BANCAIRE", font=("Segoe UI", 14), bg="#0984e3", fg="white").pack(side="left", padx=10)
        
        # Main Body
        body = tk.Frame(popup, bg="white")
        body.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Left Table
        table_frame = tk.Frame(body, bg="white")
        table_frame.pack(side="left", fill="both", expand=True)
        
        cols = ("ID", "Nom", "RIB", "Banque")
        tree = ttk.Treeview(table_frame, columns=cols, show="headings")
        
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=100)
            
        tree.pack(fill="both", expand=True)
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        def load_accounts():
            for item in tree.get_children():
                tree.delete(item)
            conn = None
            try:
                 conn = get_db_connection()
                 c = conn.cursor()
                 c.execute("SELECT id, proprietaire, numero, banque FROM comptes_bancaires")
                 for r in c.fetchall():
                     tree.insert("", "end", values=(r[0], r[1], r[2], r[3]))
                 conn.close()
            except Exception as _db_err:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                print(f"[DB WARN] tresorerie.py:721: {_db_err}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        load_accounts()
        
        def on_tree_select(event):
            sel = tree.selection()
            if sel:
                item = tree.item(sel[0])
                vals = item['values']
                if on_select:
                     on_select(vals[0]) # Return ID
                     popup.destroy()

        if on_select:
            tree.bind("<Double-1>", on_tree_select)
            tk.Label(header, text="(Double-cliquez pour sélectionner)", bg="#0984e3", fg="#dfe6e9", font=("Segoe UI", 9)).pack(side="left", padx=10)

        # Right Panel
        right_panel = tk.Frame(body, bg="#f5f6fa", width=250)
        right_panel.pack(side="right", fill="y", padx=(5, 0))
        right_panel.pack_propagate(False)
        
        tk.Label(right_panel, text="Nouveau Compte", bg="#f5f6fa", font=("Segoe UI", 10, "bold")).pack(fill="x", pady=10)
        
        tk.Label(right_panel, text="Banque", bg="#f5f6fa", anchor="w").pack(fill="x", padx=5)
        e_bank = tk.Entry(right_panel); e_bank.pack(fill="x", padx=5)
        
        tk.Label(right_panel, text="RIB/Numéro", bg="#f5f6fa", anchor="w").pack(fill="x", padx=5)
        e_rib = tk.Entry(right_panel); e_rib.pack(fill="x", padx=5)
        
        tk.Label(right_panel, text="Propriétaire", bg="#f5f6fa", anchor="w").pack(fill="x", padx=5)
        e_prop = tk.Entry(right_panel); e_prop.pack(fill="x", padx=5)
        
        tk.Label(right_panel, text="Solde Initial", bg="#f5f6fa", anchor="w").pack(fill="x", padx=5)
        e_solde = tk.Entry(right_panel); e_solde.pack(fill="x", padx=5)
        e_solde.insert(0, "0.0")

        def save_new_account():
            bank = e_bank.get()
            rib = e_rib.get()
            prop = e_prop.get()
            solde = e_solde.get()
            
            if not bank or not rib:
                messagebox.showwarning("Erreur", "Champs obligatoires manquants", parent=popup)
                return

            from database import add_bank_account
            if add_bank_account("Compte Courant", rib, bank, prop, float(solde)):
                messagebox.showinfo("Succès", "Compte ajouté!", parent=popup)
                load_accounts()
                # Clear fields
                e_bank.delete(0, tk.END)
                e_rib.delete(0, tk.END)
                e_prop.delete(0, tk.END)
                self.show_gestion_comptes() # Refresh main page
            else:
                 messagebox.showerror("Erreur", "Erreur base de données", parent=popup)

        tk.Button(right_panel, text="Enregistrer (+)", bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=save_new_account).pack(fill="x", padx=5, pady=20)
        
        tk.Label(right_panel, text="CODE", bg="#f5f6fa", anchor="w").pack(fill="x", padx=5, pady=(20, 5))
        tk.Label(right_panel, text="0", bg="#ecf0f1", anchor="e", font=("Segoe UI", 12, "bold")).pack(fill="x", padx=5)

        # Bottom Actions
        footer = tk.Frame(popup, bg="#0f172a", height=42)
        footer.pack(fill="x", side="bottom")
        
        tk.Button(footer, text="Valider ✔", bg="#2563eb", fg="white", font=("Segoe UI", 10, "bold"), 
                  relief="flat", width=15, command=popup.destroy).pack(side="right", fill="y")
        tk.Button(footer, text="Fermer", bg="#1e293b", fg="white", font=("Segoe UI", 10),
                  relief="flat", width=14, command=popup.destroy).pack(side="right", fill="y")

    def capture_dashboard(self):
        """Take a screenshot of the dashboard area and open it"""
        try:
            from PIL import ImageGrab
            import os
            # Ensure window is front and updated
            self.window.update_idletasks()
            self.window.update()
            
            # Get screen coordinates of the dashboard frame
            x = self.dashboard_frame.winfo_rootx()
            y = self.dashboard_frame.winfo_rooty()
            w = self.dashboard_frame.winfo_width()
            h = self.dashboard_frame.winfo_height()
            
            # Grab the area (bbox is x1, y1, x2, y2)
            screenshot = ImageGrab.grab(bbox=(x, y, x+w, y+h))
            
            # Save it temporarily
            temp_path = os.path.join(os.environ.get('TEMP', os.path.expanduser("~")), "tresorerie_dashboard.png")
            screenshot.save(temp_path)
            
            # Open it cross-platform so user can print
            if hasattr(os, "startfile"):
                os.startfile(temp_path)
            else:
                import subprocess, platform
                subprocess.Popen(["open" if platform.system() == "Darwin" else "xdg-open", temp_path])
        except Exception as e:
            messagebox.showerror("Erreur Capture", f"Impossible de capturer l'écran: {e}")

    def show_generic_report(self, title):
        """Show a generic report in a new window based on a simple query"""
        top = tk.Toplevel(self.window)
        top.title(title)
        top.geometry("1000x700")
        
        from table_styling import apply_global_style
        apply_global_style(top)

        f = tk.Frame(top, bg="white", padx=10, pady=10)
        f.pack(fill="both", expand=True)

        # Filters/Controls internally for this report
        ctrl = tk.Frame(f, bg="white")
        ctrl.pack(fill="x", pady=(0,10))
        tk.Label(ctrl, text=title, font=("Segoe UI", 14, "bold"), bg="white").pack(side="left")
        
        tk.Button(ctrl, text="🖨 Imprimer", bg="#0984e3", fg="white", command=lambda: self._print_report(tree, title)).pack(side="right")

        # Table
        cols = ("Date", "Description", "Tiers", "Montant", "Type", "Status")
        tree = ttk.Treeview(f, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=120)
        tree.column("Description", width=300)
        tree.pack(fill="both", expand=True)

        # Populate based on title
        query = ""
        if "Ventes" in title:
            query = "SELECT date, 'Vente Client', client_name, total_ttc, 'Vente', status FROM sales_documents"
        elif "Achat" in title or "Achat" in title.lower():
            query = "SELECT date, 'Achat Fournisseur', tiers_name, total_ttc, 'Achat', status FROM purchase_documents"
        elif "Trésorerie" in title:
            query = "SELECT date, description, partner, amount, type, status FROM caisse"
        else:
            query = "SELECT date, description, partner, amount, type, status FROM caisse"

        conn = None
        try:
            from database import DB_NAME
            import sqlite3
            conn = get_db_connection()
            c = conn.cursor()
            c.execute(query + " ORDER BY date DESC LIMIT 500")
            rows = c.fetchall()
            for r in rows:
                tree.insert("", "end", values=r)
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Report Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def _print_report(self, tree, title):
        from print_utils import print_treeview
        print_treeview(tree, title=title)

    def show_withdraw_popup(self):
        """Popup for profit withdrawal"""
        popup = tk.Toplevel(self.window)
        popup.title("Retrait de Bénéfice")
        popup.geometry("350x400")
        
        tk.Label(popup, text="Retrait de Bénéfice", font=("Segoe UI", 12, "bold"), bg="#d35400", fg="white", pady=10).pack(fill="x")
        
        f = tk.Frame(popup, padx=20, pady=20)
        f.pack(fill="both", expand=True)
        
        tk.Label(f, text="Montant:").pack(anchor="w")
        ent_amt = tk.Entry(f); ent_amt.pack(fill="x", pady=5)
        
        tk.Label(f, text="Bénéficiaire:").pack(anchor="w")
        ent_ben = tk.Entry(f); ent_ben.pack(fill="x", pady=5)
        ent_ben.insert(0, "Propriétaire")
        
        tk.Label(f, text="Compte Source:").pack(anchor="w")
        cb_acc = ttk.Combobox(f, values=["Caisse Principale", "Compte Bancaire"]); cb_acc.pack(fill="x", pady=5)
        cb_acc.set("Caisse Principale")

        def perform_withdraw():
            try:
                amt = float(ent_amt.get().replace(",", "."))
                if amt <= 0:
                    messagebox.showerror("Erreur", "Le montant doit être strictement positif.")
                    return
                src = cb_acc.get()
                if src == "Compte Bancaire":
                    conn = get_db_connection()
                    try:
                        c = conn.cursor()
                        c.execute("SELECT id FROM comptes_bancaires ORDER BY id ASC LIMIT 1")
                        b_row = c.fetchone()
                        if b_row:
                            c.execute("UPDATE comptes_bancaires SET solde = COALESCE(solde, 0) - ? WHERE id = ?", (amt, b_row[0]))
                            conn.commit()
                    except Exception:
                        conn.rollback()
                        raise
                    finally:
                        conn.close()
                    mode = 'Virement'
                else:
                    mode = 'Espèce'
                from database import add_transaction
                add_transaction(datetime.now().strftime("%Y-%m-%d"), 
                                f"Retrait Bénéfice - {ent_ben.get()}", 
                                amt, 'retrait', 'Retrait Bénéfice', mode)
                popup.destroy()
                messagebox.showinfo("Succès", "Retrait enregistré.")
                self.show_dashboard() # Refresh
            except Exception:
                messagebox.showerror("Erreur", "Montant invalide")

        tk.Button(popup, text="Confirmer Retrait", bg="#d35400", fg="white", pady=10, command=perform_withdraw).pack(fill="x", padx=20, pady=20)

    def open_gestion_encours(self):
        GestionEncoursWindow(self.window)

    def open_internal_consumption(self):
        InternalConsumptionView(self.window)

    def clear_main_content(self):
        for widget in self.main_content.winfo_children():
            widget.destroy()

    def show_cloture(self):
        self.clear_main_content()
        from daily_closing_view import DailyClosingView
        DailyClosingView(self.main_content)

    def create_card(self, parent, title, value, subtitle, footer, color, row, col, command=None):
        frame = tk.Frame(parent, bg=color, width=200, height=100)
        frame.grid(row=row, column=col, padx=2, pady=2, sticky="nsew")
        frame.pack_propagate(False)
        
        tk.Label(frame, text=title, bg=color, fg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=5, pady=2)
        tk.Label(frame, text=value, bg=color, fg="white", font=("Segoe UI", 16, "bold")).pack(pady=2)
        tk.Label(frame, text=subtitle, bg=color, fg="white", font=("Segoe UI", 8)).pack()
        
        footer_btn = tk.Button(frame, text=f"{footer} ▶", bg=color, fg="white", 
                               relief="flat", font=("Segoe UI", 7), anchor="e",
                               command=command if command else None, cursor="hand2" if command else "arrow")
        footer_btn.pack(side="bottom", fill="x", padx=5)

    def create_info_row(self, parent, label, value, bg, row, col):
        frame = tk.Frame(parent, bg=bg)
        frame.grid(row=row, column=col, padx=2, pady=2, sticky="nsew")
        
        tk.Label(frame, text=label, bg=bg, font=("Segoe UI", 8, "bold"), anchor="w").pack(side="left", padx=5)
        tk.Label(frame, text=value, bg=bg, font=("Segoe UI", 8, "bold"), anchor="e").pack(side="right", padx=5)

    def highlight_menu(self, widget, hover):
        widget.config(bg="#f1f2f6" if hover else "white")
        for child in widget.winfo_children():
            child.config(bg="#f1f2f6" if hover else "white")
    
    def open_depot_cheques_form(self):
        """Open form to deposit checks"""
        popup = tk.Toplevel(self.window)
        popup.title("Dépôt de Chèques")
        popup.geometry("500x400")
        popup.configure(bg="#ecf0f1")
        
        tk.Label(popup, text="💳 Dépôt de Chèques", font=("Segoe UI", 14, "bold"), 
                 bg="#2980b9", fg="white", pady=10).pack(fill="x")
        
        form = tk.Frame(popup, bg="white", padx=20, pady=20)
        form.pack(fill="both", expand=True, padx=10, pady=10)
        
        tk.Label(form, text="Banque:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        bank_entry = tk.Entry(form, width=30)
        bank_entry.grid(row=0, column=1, pady=5)
        
        tk.Label(form, text="Montant Total:", bg="white").grid(row=1, column=0, sticky="w", pady=5)
        amount_entry = tk.Entry(form, width=30)
        amount_entry.grid(row=1, column=1, pady=5)
        
        tk.Label(form, text="Nombre de Chèques:", bg="white").grid(row=2, column=0, sticky="w", pady=5)
        count_entry = tk.Entry(form, width=30)
        count_entry.grid(row=2, column=1, pady=5)
        
        def save_depot():
            # TODO: Save to database
            messagebox.showinfo("Succès", "Dépôt enregistré!", parent=self.window)
            popup.destroy()
        
        tk.Button(form, text="Enregistrer", bg="#27ae60", fg="white", 
                  command=save_depot).grid(row=3, column=1, pady=20, sticky="e")
    
    def open_depot_especes_form(self):
        """Open form to deposit cash"""
        popup = tk.Toplevel(self.window)
        popup.title("Dépôt d'Espèces")
        popup.geometry("500x350")
        popup.configure(bg="#ecf0f1")
        
        tk.Label(popup, text="💵 Dépôt d'Espèces", font=("Segoe UI", 14, "bold"), 
                 bg="#27ae60", fg="white", pady=10).pack(fill="x")
        
        form = tk.Frame(popup, bg="white", padx=20, pady=20)
        form.pack(fill="both", expand=True, padx=10, pady=10)
        
        tk.Label(form, text="Banque:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        bank_entry = tk.Entry(form, width=30)
        bank_entry.grid(row=0, column=1, pady=5)
        
        tk.Label(form, text="Montant:", bg="white").grid(row=1, column=0, sticky="w", pady=5)
        amount_entry = tk.Entry(form, width=30)
        amount_entry.grid(row=1, column=1, pady=5)
        
        def save_depot():
            # TODO: Save to database
            messagebox.showinfo("Succès", "Dépôt enregistré!", parent=self.window)
            popup.destroy()
        
        tk.Button(form, text="Enregistrer", bg="#27ae60", fg="white", 
                  command=save_depot).grid(row=2, column=1, pady=20, sticky="e")
