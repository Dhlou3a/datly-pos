import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_cheque_statistics, update_cheque_status, get_db_connection
from datetime import datetime

class GestionEncoursWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion d'encours (Chèques, traites ...)")
        self.window.geometry("1100x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="white")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
        
        from table_styling import apply_global_style
        apply_global_style(self.window)

    def create_layout(self):
        # === SIDEBAR ===
        sidebar = tk.Frame(self.window, bg="white", width=250)
        sidebar.pack(side="left", fill="y", padx=0, pady=0)
        sidebar.pack_propagate(False)
        
        from feature_placeholders import (
            BalanceWindow, FichesCompensationWindow, 
            FraisBancairesWindow, ArchiveEncours
        )
        
        # Sidebar Menu Items
        menu_items = [
            ("🏠", "Accueil", self.show_accueil),
            ("📨", "Encours Fournisseurs", self.show_encours_fournisseurs),
            ("📥", "Encours Clients", self.show_encours_clients),
            ("🛡️", "Chèques / Traites\n[Garantie]", self.show_cheques_traites),
        ]
        
        # Header "Gestion de chèque" (Small text above menu?)
        tk.Label(sidebar, text="Gestion de chèque", font=("Segoe UI", 9, "bold"), 
                 bg="white", fg="#7f8c8d", anchor="w", padx=10, pady=10).pack(fill="x")

        for icon, text, cmd in menu_items:
            btn = tk.Frame(sidebar, bg="white", cursor="hand2")
            btn.pack(fill="x", pady=1)
            
            # Layout for icon + text
            # Handling multi-line text
            f_inner = tk.Frame(btn, bg="white")
            f_inner.pack(fill="x", padx=10, pady=5)
            
            tk.Label(f_inner, text=icon, font=("Segoe UI", 12), bg="white", width=3).pack(side="left")
            tk.Label(f_inner, text=text, font=("Segoe UI", 9), bg="white", fg="#2c3e50", justify="left", anchor="w").pack(side="left")
            
            btn.bind("<Enter>", lambda e, b=btn: self.highlight_menu(b, True))
            btn.bind("<Leave>", lambda e, b=btn: self.highlight_menu(b, False))
            
            if cmd:
                btn.bind("<Button-1>", lambda e, c=cmd: c())
                for child in btn.winfo_children(): # Recursive bind might be needed
                     child.bind("<Button-1>", lambda e, c=cmd: c())
                     for sub in child.winfo_children():
                         sub.bind("<Button-1>", lambda e, c=cmd: c())

        # Separator line
        ttk.Separator(self.window, orient="vertical").pack(side="left", fill="y")

        # === MAIN CONTENT ===
        self.main_content = tk.Frame(self.window, bg="white")
        self.main_content.pack(side="left", fill="both", expand=True)

        self.show_accueil()

    def highlight_menu(self, widget, hover):
        bg = "#f1f2f6" if hover else "white"
        widget.config(bg=bg)
        for child in widget.winfo_children():
            child.config(bg=bg)
            for sub in child.winfo_children():
                sub.config(bg=bg)

    def show_accueil(self):
        self.clear_main_content()
        
        # Top Tab Bar
        tabs = tk.Frame(self.main_content, bg="#f5f6fa", height=30)
        tabs.pack(fill="x")
        
        tk.Label(tabs, text="Accueil ✕", bg="white", font=("Segoe UI", 9), padx=10, pady=5, relief="solid", bd=1).pack(side="left")

        # Search Icon Top Right
        tk.Button(self.main_content, text="🔍", bg="#fff9c4", relief="flat", padx=10,
                  command=lambda: getattr(self, "show_liste_cheques", self.show_accueil)()).place(relx=0.95, rely=0.08, anchor="center")

        # === DASHBOARD CONTENT ===
        # Center Container
        container = tk.Frame(self.main_content, bg="white")
        container.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.8, relheight=0.8)
        
        # Grid Layout for 2 Columns
        container.columnconfigure(0, weight=1) # Fournisseurs
        container.columnconfigure(1, weight=1) # Clients
        
        # Headers
        tk.Label(container, text="FOURNISSEURS", font=("Segoe UI", 10, "bold"), bg="white", anchor="w").grid(row=0, column=0, sticky="w", padx=20)
        tk.Label(container, text="CLIENTS", font=("Segoe UI", 10, "bold"), bg="white", anchor="w").grid(row=0, column=1, sticky="w", padx=20)
        
        # Calculate from DB
        stats_f = get_cheque_statistics('fournisseur')
        f_frame = tk.Frame(container, bg="white")
        f_frame.grid(row=1, column=0, sticky="nsew", padx=10)
        self.create_stat_card(f_frame, "En attente:", f"{stats_f['en_attente']['total']:,.3f}", "white", "black")
        self.create_stat_card(f_frame, "Préavisé:", f"{stats_f['preavis']['total']:,.3f}", "white", "#e67e22") 
        self.create_stat_card(f_frame, "Sans provision:", f"{stats_f['impayes']['total']:,.3f}", "white", "red")
        self.create_stat_card(f_frame, "Validés :", f"{stats_f['valides']['total']:,.3f}", "#1abc9c", "white", is_colored=True)

        # --- CLIENTS COLUMN ---
        c_frame = tk.Frame(container, bg="white")
        c_frame.grid(row=1, column=1, sticky="nsew", padx=10)
        
        stats_c = get_cheque_statistics('client')
        self.create_stat_card(c_frame, "En attente:", f"{stats_c['en_attente']['total']:,.3f}", "white", "black")
        self.create_stat_card(c_frame, "En remise :", f"{stats_c['en_remise']['total']:,.3f}", "white", "black")
        self.create_stat_card(c_frame, "Préavisé:", f"{stats_c['preavis']['total']:,.3f}", "white", "#e67e22")
        self.create_stat_card(c_frame, "Sans provision:", f"{stats_c['impayes']['total']:,.3f}", "white", "red")
        self.create_stat_card(c_frame, "Validés :", f"{stats_c['valides']['total']:,.3f}", "#1abc9c", "white", is_colored=True)

    def create_stat_card(self, parent, title, value, bg_color, text_color, is_colored=False):
        # Card Frame
        # If is_colored=True, the whole bg is that color (e.g. Green for Validés)
        # Else, white bg with maybe colored title?
        
        card = tk.Frame(parent, bg=bg_color, pady=10, highlightbackground="#ecf0f1", highlightthickness=1)
        card.pack(fill="x", pady=10)
        
        # Drop shadow simulation (very basic)
        card.configure(bd=1, relief="raised")

        if is_colored:
            tk.Label(card, text=title, bg=bg_color, fg=text_color, font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=10)
            tk.Label(card, text=value, bg=bg_color, fg=text_color, font=("Segoe UI", 14, "bold"), anchor="e").pack(fill="x", padx=10)
        else:
            # Title
            tk.Label(card, text=title, bg=bg_color, fg="black", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x", padx=10)
            # Value
            val_fg = text_color if text_color != "black" else "black"
            tk.Label(card, text=value, bg=bg_color, fg=val_fg, font=("Segoe UI", 14, "bold"), anchor="e").pack(fill="x", padx=10)

    def show_encours_fournisseurs(self):
        self.clear_main_content()
        self.render_encours_view("fournisseur")

    def show_encours_clients(self):
        self.clear_main_content()
        self.render_encours_view("client")

    def render_encours_view(self, mode):
        # mode: "client" or "fournisseur"
        title = "📨 Encours Fournisseurs" if mode == "fournisseur" else "📥 Encours Clients"
        bg_header = "#34495e" if mode == "fournisseur" else "#2980b9"
        search_label = "Recherche Fournisseur:" if mode == "fournisseur" else "Recherche Client:"
        col_name = "Fournisseur" if mode == "fournisseur" else "Client"
        total_label = "Total Dû:" if mode == "fournisseur" else "Total Crédit:"
        
        # Header
        header = tk.Frame(self.main_content, bg=bg_header, height=60)
        header.pack(fill="x")
        tk.Label(header, text=title, font=("Segoe UI", 16, "bold"), bg=bg_header, fg="white").pack(side="left", padx=20, pady=10)
        
        # Stats Bar
        stats_frame = tk.Frame(self.main_content, bg="white", pady=10)
        stats_frame.pack(fill="x", padx=10, pady=10)
        
        self.lbl_total_du = tk.Label(stats_frame, text=f"{total_label} 0.000 DT", font=("Segoe UI", 12, "bold"), 
                                   fg="#c0392b" if mode == "fournisseur" else "#27ae60", bg="white")
        self.lbl_total_du.pack(side="left", padx=20)
        
        self.lbl_cheques_cours = tk.Label(stats_frame, text="Chèques en cours: 0.000 DT", font=("Segoe UI", 12, "bold"), fg="#e67e22", bg="white")
        self.lbl_cheques_cours.pack(side="left", padx=20)
        
        # Filter Frame
        filter_frame = tk.Frame(self.main_content, bg="white")
        filter_frame.pack(fill="x", padx=10)
        
        tk.Label(filter_frame, text=search_label, bg="white").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.filter_encours_data())
        tk.Entry(filter_frame, textvariable=self.search_var, width=30).pack(side="left", padx=5)
        
        # Table
        columns = ("ID", col_name, "Matricule", "Total Vol.", "Total Payé", "Solde")
        self.tree = ttk.Treeview(self.main_content, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
            
        self.tree.column("ID", width=50)
        self.tree.column(col_name, width=250)
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons
        btn_frame = tk.Frame(self.main_content, bg="white", pady=10)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="Détails & Historique", bg="#34495e", fg="white", font=("Segoe UI", 10), 
                  command=lambda: self.open_encours_details(mode)).pack(side="right", padx=10)
        tk.Button(btn_frame, text="Actualiser", bg="#95a5a6", fg="white", font=("Segoe UI", 10), 
                  command=lambda: self.load_encours_data(mode)).pack(side="right", padx=10)
        
        self.encours_data = []
        self.load_encours_data(mode)

    def load_encours_data(self, mode):
        import sqlite3
        from database import DB_NAME
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.encours_data = []
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            total_global_bal = 0
            total_global_cheques = 0

            if mode == "fournisseur":
                # ── FOURNISSEURS: use the authoritative solde field ──
                cursor.execute("""
                    SELECT id, raison_sociale, COALESCE(matricule_fiscal,''), COALESCE(solde, 0)
                    FROM fournisseurs
                    ORDER BY raison_sociale
                """)
                rows = cursor.fetchall()
                for eid, name, mf, balance in rows:
                    # Volume purchased (for display)
                    cursor.execute("SELECT SUM(total_ttc) FROM purchase_documents WHERE (tiers_name=? OR supplier_name=?) AND status!='Brouillon'", (name, name))
                    res = cursor.fetchone()
                    vol = res[0] if res and res[0] else 0.0
                    
                    # Paid amount = vol - balance (derived)
                    paid = max(0.0, vol - balance)
                    
                    # Pending cheques
                    cursor.execute("SELECT SUM(montant) FROM cheques WHERE client_name=? AND LOWER(type) LIKE '%fourn%' AND etat='En attente'", (name,))
                    res_c = cursor.fetchone()
                    cheques = res_c[0] if res_c and res_c[0] else 0.0
                    
                    if balance > 0.001 or cheques > 0:
                        self.encours_data.append((eid, name, mf, vol, paid, balance, cheques))
                        total_global_bal += balance
                        total_global_cheques += cheques

            else:
                # ── CLIENTS: use the authoritative solde field ──
                cursor.execute("""
                    SELECT id, nom, COALESCE(matricule_fiscal,''), COALESCE(solde, 0)
                    FROM clients
                    ORDER BY nom
                """)
                rows = cursor.fetchall()
                for eid, name, mf, balance in rows:
                    # Volume sold (total sales to this client)
                    cursor.execute("SELECT SUM(total_ttc) FROM sales_documents WHERE client_name=? AND status='Validé'", (name,))
                    res = cursor.fetchone()
                    vol = res[0] if res and res[0] else 0.0
                    
                    # Paid = vol - balance (derived)
                    paid = max(0.0, vol - balance)
                    
                    # Pending cheques from client
                    cursor.execute("SELECT SUM(montant) FROM cheques WHERE client_name=? AND LOWER(type) LIKE '%client%' AND etat='En attente'", (name,))
                    res_c = cursor.fetchone()
                    cheques = res_c[0] if res_c and res_c[0] else 0.0
                    
                    if balance > 0.001 or cheques > 0:
                        self.encours_data.append((eid, name, mf, vol, paid, balance, cheques))
                        total_global_bal += balance
                        total_global_cheques += cheques

            conn.close()
            
            unit = "DT"
            total_label = "Total Dû:" if mode == "fournisseur" else "Total Crédit:"
            self.lbl_total_du.config(text=f"{total_label} {total_global_bal:,.3f} {unit}")
            self.lbl_cheques_cours.config(text=f"Chèques en cours: {total_global_cheques:,.3f} {unit}")
            self.filter_encours_data()
            
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def filter_encours_data(self):
        query = self.search_var.get().lower()
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in self.encours_data:
            if query in str(row[1]).lower() or query in str(row[2]).lower():
                bal = row[5]
                tags = ('evenrow',) if len(self.tree.get_children()) % 2 == 0 else ('oddrow',)
                if bal > 0: 
                    tag_name = "debt" if "Dû" in self.lbl_total_du.cget("text") else "credit"
                    tags = (tag_name,) + tags
                
                self.tree.insert("", "end", values=(
                    row[0], row[1], row[2], 
                    f"{row[3]:,.3f}", f"{row[4]:,.3f}", f"{row[5]:,.3f}"
                ), tags=tags)
                
        self.tree.tag_configure("debt", foreground="#c0392b", font=("Segoe UI", 9, "bold"))
        self.tree.tag_configure("credit", foreground="#27ae60", font=("Segoe UI", 9, "bold"))

    def open_encours_details(self, mode):
        sel = self.tree.selection()
        if not sel: return
        
        item = self.tree.item(sel[0])
        eid = item['values'][0]
        name = item['values'][1]
        
        top = tk.Toplevel(self.window)
        top.title(f"Historique: {name}")
        top.geometry("900x600")
        
        columns = ("Date", "Type", "Ref", "Débit", "Crédit", "Solde")
        tree = ttk.Treeview(top, columns=columns, show="headings")
        for c in columns: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True)
        
        from database import DB_NAME
        import sqlite3
        conn = get_db_connection()
        c = conn.cursor()
        
        trans = []
        if mode == "fournisseur":
            c.execute("SELECT date, reference, total_ttc, doc_type FROM purchase_documents WHERE (tiers_name=? OR supplier_name=?) AND status NOT IN ('Brouillon', 'Annulé')", (name, name))
            for r in c.fetchall(): trans.append({"date": r[0], "type": r[3] or "Achat", "ref": r[1], "debit": 0, "credit": r[2]})
            
            c.execute("SELECT payment_date, reference, amount, payment_mode FROM payments WHERE entity_id=? AND payment_type IN ('fournisseur', 'supplier') AND amount > 0", (eid,))
            paid_refs = set()
            for r in c.fetchall():
                if r[1]:
                    paid_refs.add(r[1])
                trans.append({"date": r[0], "type": f"Paiement {r[3]}", "ref": r[1] or "", "debit": r[2], "credit": 0})
            
            # Include caisse supplier payments only if not already represented in payments table
            c.execute("SELECT date, description, amount, payment_method, reference FROM caisse WHERE partner = ? COLLATE NOCASE AND type='expense' AND amount>0 AND COALESCE(status, '') != 'Annulé'", (name,))
            for r in c.fetchall():
                if r[4] and r[4] in paid_refs:
                    continue
                trans.append({"date": r[0], "type": f"Règlement {r[3] or ''}", "ref": r[4] or "", "debit": r[2], "credit": 0})
        else:
            c.execute("SELECT date, reference, total_ttc, doc_type FROM sales_documents WHERE client_name=? AND status='Validé'", (name,))
            for r in c.fetchall(): trans.append({"date": r[0], "type": r[3] or "Vente", "ref": r[1], "debit": r[2], "credit": 0})
            
            c.execute("SELECT payment_date, reference, amount, payment_mode FROM payments WHERE entity_id=? AND payment_type='client' AND amount > 0", (eid,))
            for r in c.fetchall(): 
                trans.append({"date": r[0], "type": f"Règlement {r[3]}", "ref": r[1] or "", "debit": 0, "credit": r[2]})
        
        trans.sort(key=lambda x: str(x['date']) if x['date'] else "")
        
        bal = 0
        for t in trans:
            if mode == "fournisseur":
                bal += (t['credit'] - t['debit'])
            else:
                bal += (t['debit'] - t['credit'])
                
            tree.insert("", "end", values=(t['date'], t['type'], t['ref'], 
                                         f"{t['debit']:,.3f}" if t['debit'] else "", 
                                         f"{t['credit']:,.3f}" if t['credit'] else "", 
                                         f"{bal:,.3f}"))
        conn.close()

    def show_cheques_traites(self):
        self.clear_main_content()
        
        header = tk.Frame(self.main_content, bg="#8e44ad", height=60)
        header.pack(fill="x")
        tk.Label(header, text="🛡️ Chèques & Traites [Garantie]", font=("Segoe UI", 16, "bold"), bg="#8e44ad", fg="white").pack(side="left", padx=20, pady=10)
        
        # Stats Bar
        stats_frame = tk.Frame(self.main_content, bg="white", pady=10)
        stats_frame.pack(fill="x", padx=10, pady=10)
        self.lbl_cheque_stats = tk.Label(stats_frame, text="En Portefeuille: 0.000 DT  |  Versés: 0.000 DT  |  Impayés: 0.000 DT", 
                                       font=("Segoe UI", 11, "bold"), fg="#2c3e50", bg="white")
        self.lbl_cheque_stats.pack()
        
        # Filter Frame
        filter_frame = tk.Frame(self.main_content, bg="white")
        filter_frame.pack(fill="x", padx=10)
        
        tk.Label(filter_frame, text="Recherche:", bg="white").pack(side="left")
        self.cheque_search_var = tk.StringVar()
        self.cheque_search_var.trace_add("write", lambda *args: self.filter_cheque_data())
        tk.Entry(filter_frame, textvariable=self.cheque_search_var, width=20).pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="Type:", bg="white").pack(side="left", padx=10)
        self.cheque_type_var = tk.StringVar(value="Tous")
        ttk.Combobox(filter_frame, textvariable=self.cheque_type_var, values=["Tous", "Client", "Fournisseur"], state="readonly", width=10).pack(side="left")
        self.cheque_type_var.trace_add("write", lambda *args: self.filter_cheque_data())
        
        tk.Label(filter_frame, text="Etat:", bg="white").pack(side="left", padx=10)
        self.cheque_etat_var = tk.StringVar(value="Tous")
        ttk.Combobox(filter_frame, textvariable=self.cheque_etat_var, values=["Tous", "En attente", "Versé", "Payé", "Impayé", "Retourné"], state="readonly", width=12).pack(side="left")
        self.cheque_etat_var.trace_add("write", lambda *args: self.filter_cheque_data())
        
        # Table
        columns = ("ID", "Type", "Numéro", "Banque", "Tiers", "Montant", "Échéance", "État", "Date Enc.")
        self.cheque_tree = ttk.Treeview(self.main_content, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.cheque_tree.heading(col, text=col)
            self.cheque_tree.column(col, width=100)
        self.cheque_tree.column("ID", width=40)
        self.cheque_tree.column("Tiers", width=200)
        
        self.cheque_tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.cheque_tree)
        
        # Buttons
        btn_frame = tk.Frame(self.main_content, bg="white", pady=10)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="✓ Versé", bg="#27ae60", fg="white", command=lambda: self.update_cheque_status("Versé")).pack(side="left", padx=10)
        tk.Button(btn_frame, text="✓ Payé", bg="#2980b9", fg="white", command=lambda: self.update_cheque_status("Payé")).pack(side="left", padx=10)
        tk.Button(btn_frame, text="⚠ Impayé", bg="#c0392b", fg="white", command=lambda: self.update_cheque_status("Impayé")).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Actualiser", bg="#95a5a6", fg="white", command=self.load_cheque_data).pack(side="right", padx=10)
        
        self.cheques_list = []
        self.load_cheque_data()

    def load_cheque_data(self):
        import sqlite3
        from database import DB_NAME
        for item in self.cheque_tree.get_children(): self.cheque_tree.delete(item)
        self.cheques_list = []
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, type, numero, banque, client_name, montant, date_cheque, etat, date_encaissement FROM cheques ORDER BY date_cheque")
            self.cheques_list = cursor.fetchall()
            
            p_portefeuille = sum(r[5] for r in self.cheques_list if r[7] == "En attente")
            p_verse = sum(r[5] for r in self.cheques_list if r[7] == "Versé")
            p_impaye = sum(r[5] for r in self.cheques_list if r[7] == "Impayé")
            
            self.lbl_cheque_stats.config(text=f"En Portefeuille: {p_portefeuille:,.3f} DT  |  Versés: {p_verse:,.3f} DT  |  Impayés: {p_impaye:,.3f} DT")
            self.filter_cheque_data()
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] gestion_encours.py:470: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def filter_cheque_data(self):
        query = self.cheque_search_var.get().lower()
        f_type = self.cheque_type_var.get()
        f_etat = self.cheque_etat_var.get()
        
        for item in self.cheque_tree.get_children(): self.cheque_tree.delete(item)
        for row in self.cheques_list:
            if f_type != "Tous" and str(row[1]).lower() != f_type.lower(): continue
            if f_etat != "Tous" and str(row[7]) != f_etat: continue
            if query in str(row[2]).lower() or query in str(row[3]).lower() or query in str(row[4]).lower():
                tags = ('impaye',) if row[7] == "Impayé" else (('evenrow',) if len(self.cheque_tree.get_children()) % 2 == 0 else ('oddrow',))
                self.cheque_tree.insert("", "end", values=(row[0], row[1], row[2], row[3], row[4], f"{row[5]:,.3f}", row[6], row[7], row[8] or ""), tags=tags)
        self.cheque_tree.tag_configure("impaye", background="#ffcccc", foreground="#c0392b")

    def update_cheque_status(self, new_status):
        sel = self.cheque_tree.selection()
        if not sel: 
            messagebox.showwarning("Attention", "Veuillez sélectionner un chèque.")
            return
        
        item = self.cheque_tree.item(sel[0])
        cid = item['values'][0]
        cheque_vals = item['values']
        
        # If status is Payé/Validé, use the centralized logic with bank selection
        if new_status == "Payé" or new_status == "Validé":
            from gestion_cheques import GestionChequesWindow
            # We can't easily use open_validation_popup directly without an instance or refactoring it.
            # But we can implement a quick version here that calls database.update_cheque_status
            self.open_quick_validation(cid, cheque_vals)
        else:
            if update_cheque_status(cid, new_status):
                messagebox.showinfo("Succès", f"Statut mis à jour: {new_status}")
                self.load_cheque_data()
            else:
                messagebox.showerror("Erreur", "Échec de la mise à jour")

    def open_quick_validation(self, cid, cheque_vals):
        """Quick popup to select bank account for validation"""
        pop = tk.Toplevel(self.window)
        pop.title("Validation Chèque")
        pop.geometry("350x250")
        
        tk.Label(pop, text=f"Valider Chèque #{cheque_vals[2]}", font=("Segoe UI", 10, "bold")).pack(pady=10)
        tk.Label(pop, text="Compte Bancaire:").pack(padx=20, anchor="w")
        
        # Get accounts
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT id, banque, numero FROM comptes_bancaires")
        accounts = c.fetchall()
        conn.close()
        
        acc_list = [f"{r[0]} - {r[1]} ({r[2]})" for r in accounts]
        acc_combo = ttk.Combobox(pop, values=acc_list, state="readonly", width=40)
        acc_combo.pack(padx=20, pady=5)
        if acc_list: acc_combo.current(0)
        
        tk.Label(pop, text="Date Valeur:").pack(padx=20, anchor="w")
        import tkcalendar
        cal = tkcalendar.DateEntry(pop, width=12, background='darkblue', foreground='white', borderwidth=2)
        cal.pack(padx=20, pady=5)
        
        def do_valid():
            if not acc_combo.get():
                messagebox.showwarning("Erreur", "Choisir un compte", parent=pop)
                return
            acc_id = int(acc_combo.get().split(' - ')[0])
            if update_cheque_status(cid, "Validé", cal.get_date().strftime("%Y-%m-%d"), acc_id):
                messagebox.showinfo("Succès", "Chèque validé et compte mis à jour", parent=self.window)
                pop.destroy()
                self.load_cheque_data()
            else:
                messagebox.showerror("Erreur", "Échec de la validation", parent=pop)
                
        tk.Button(pop, text="Confirmer", bg="#27ae60", fg="white", command=do_valid).pack(pady=20)

    def clear_main_content(self):
        for widget in self.main_content.winfo_children():
            widget.destroy()

