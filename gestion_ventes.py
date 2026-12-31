import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import time
from datetime import datetime
from database import DB_NAME, get_db_connection
from sales_archive_view import SalesArchiveView
from popup_utils import ModernInputForm

class GestionVentesWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion de Ventes")
        self.window.geometry("1400x850")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1400) // 2
        y = (self.window.winfo_screenheight() - 850) // 2
        self.window.geometry(f"1400x850+{x}+{y}")
        
        self.create_layout()
        
        from table_styling import apply_global_style
        apply_global_style(self.window)

    def create_layout(self):
        # === SIDEBAR ===
        sidebar = tk.Frame(self.window, bg="#f5f6fa", width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        
        tk.Label(sidebar, text="Gestion de Ventes", font=("Segoe UI", 12, "bold"), 
                 bg="#f5f6fa", fg="#2c3e50", anchor="w", padx=10, pady=10).pack(fill="x")

        self.sidebar_sections = [
            ("Articles", [
                ("🏷️", "Offre de prix", self.show_offre_prix),
                ("📦", "Liste Articles", lambda: self.show_generic_list("Liste Articles"))
            ]),
            ("Opération Client", [
                ("👥", "Clients", self.show_clients_list),
                ("🧾", "Tickets de Caisse", self.show_tickets),
                ("📑", "Tous les documents (Journal)", self.show_sales_archive),
                ("📊", "Récapitulatif Ventes", self.show_recap_ventes)
            ]),
            ("Documents de Vente", [
                ("📝", "Devis / Proforma", self.show_devis),
                ("📦", "Bon de Commande (BC)", lambda: self.show_sales_editor("Bon de Commande", "bc")),
                ("🚚", "Bon de Livraison (BL)", self.show_bon_livraison),
                ("🧾", "Facture", self.show_invoice),
                ("🔄", "Avoir / Retour", self.show_credit_notes)
            ]),
            ("Règlements & Caisse", [
                ("💰", "Liste Règlements", self.show_reglements),
                ("📔", "Journal Caisse", lambda: self.show_generic_list("Journal"))
            ])
        ]
        
        for title, items in self.sidebar_sections:
            self.create_section(sidebar, title, items)

        # === MAIN CONTENT ===
        self.main_content_container = tk.Frame(self.window, bg="white")
        self.main_content_container.pack(side="left", fill="both", expand=True)

        # 1. Professional Universal Search Header (Enterprise Style)
        self.header = tk.Frame(self.main_content_container, bg="white", height=60, padx=20)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        # Title
        tk.Label(self.header, text="VENTES", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        # Universal Search Bar
        search_frame = tk.Frame(self.header, bg="#f1f2f6", padx=10, pady=5)
        search_frame.pack(side="left", padx=50)
        
        tk.Label(search_frame, text="🔍", bg="#f1f2f6", fg="#7f8c8d").pack(side="left")
        self.universal_search = tk.Entry(search_frame, width=50, bg="#f1f2f6", relief="flat", font=("Segoe UI", 10))
        self.universal_search.pack(side="left", padx=5)
        self.universal_search.insert(0, "Rechercher Facture, Client, Référence...")
        self.universal_search.bind("<FocusIn>", lambda e: self.universal_search.delete(0, tk.END))
        self.universal_search.bind("<Return>", self.perform_universal_search)

        # User Profile & Quick Stats
        tk.Label(self.header, text="CA DU JOUR: 1,450.000 DT", font=("Segoe UI", 9, "bold"), fg="#27ae60", bg="white").pack(side="right", padx=15)
        tk.Label(self.header, text="👤 ADMIN", font=("Segoe UI", 9, "bold"), bg="white").pack(side="right")

        # Visual Divider
        tk.Frame(self.main_content_container, bg="#dfe6e9", height=1).pack(fill="x")

        # Main Workspace for views
        self.main_content = tk.Frame(self.main_content_container, bg="white")
        self.main_content.pack(fill="both", expand=True)

        self.show_recap_ventes()

    def perform_universal_search(self, event=None):
        query = self.universal_search.get()
        self.show_sales_archive(query)

    def create_section(self, parent, title, items):
        lbl = tk.Label(parent, text=title, font=("Segoe UI", 9, "bold"), 
                 bg="#f5f6fa", fg="#34495e", anchor="w", padx=10)
        lbl.pack(fill="x", pady=(10, 5))
        
        for icon, text, cmd in items:
            btn = tk.Frame(parent, bg="#f5f6fa", cursor="hand2")
            btn.pack(fill="x", pady=1)
            
            def on_click(e, c=cmd):
                if c: c()
            
            btn.bind("<Button-1>", on_click)
            btn.bind("<Enter>", lambda e, f=btn: f.config(bg="#dfe6e9"))
            btn.bind("<Leave>", lambda e, f=btn: f.config(bg="#f5f6fa"))
            
            lbl_item = tk.Label(btn, text=f"  {icon}  {text}", font=("Segoe UI", 9), 
                     bg="#f5f6fa", fg="#2c3e50", anchor="w")
            lbl_item.pack(fill="x", padx=15, pady=4)
            
            lbl_item.bind("<Button-1>", on_click)
            lbl_item.bind("<Enter>", lambda e, f=btn: f.config(bg="#dfe6e9"))
            lbl_item.bind("<Leave>", lambda e, f=btn: f.config(bg="#f5f6fa"))
                     
    def clear_content(self):
        for widget in self.main_content.winfo_children():
            widget.destroy()

    def show_generic_list(self, title):
        self.clear_content()
        tk.Label(self.main_content, text=f"📂 {title}", font=("Segoe UI", 16, "bold"), bg="white").pack(pady=20)
        tk.Label(self.main_content, text="(Liste des éléments ici - À implémenter avec seed_data)", bg="white").pack()

    def show_sales_archive(self, query=None):
        self.clear_content()
        # Master Sales Ledger Integration
        view = SalesArchiveView(self.main_content)
        if query:
            view.ent_search.delete(0, tk.END)
            view.ent_search.insert(0, query)
            view.load_data()

    def show_tickets(self):
        self.clear_content()
        # Pre-filtered for tickets
        view = SalesArchiveView(self.main_content)
        view.cb_type.set("Ticket") 
        view.load_data()

    def show_recap_ventes(self):
        """Dashboard for Sales"""
        self.clear_content()
        from database import get_sales_docs
        
        header = tk.Frame(self.main_content, bg="white", height=60, padx=20, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="📈 Tableau de Bord Ventes", font=("Segoe UI", 18, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        docs = get_sales_docs()
        total_sales = sum(d[9] for d in docs) # index 9 is total_ttc
        
        cards = tk.Frame(self.main_content, bg="#f5f6fa", pady=20)
        cards.pack(fill="x", padx=20)
        
        def card(parent, t, v, c):
            f = tk.Frame(parent, bg="white", bd=1, relief="solid", padx=20, pady=10)
            f.pack(side="left", padx=10)
            tk.Label(f, text=t, font=("Segoe UI", 8), fg="#7f8c8d", bg="white").pack(anchor="w")
            tk.Label(f, text=v, font=("Segoe UI", 14, "bold"), fg=c, bg="white").pack(anchor="w")

        card(cards, "Chiffre d'Affaires (TTC)", f"{total_sales:.3f} DT", "#27ae60")
        card(cards, "Documents Vente", str(len(docs)), "#2980b9")
        card(cards, "Clients Actifs", "5", "#8e44ad")

        # Recent Docs List
        cols = ("Date", "Type", "Client", "Total TTC", "Statut")
        tree = ttk.Treeview(self.main_content, columns=cols, show="headings")
        for c in cols: tree.heading(c, text=c)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        for d in docs:
            # d: id, type, ref, date, client, status, ht, tva, timbre, ttc
            zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
            tree.insert("", "end", values=(d[3], d[1], d[4], f"{float(d[9] or 0):.3f}", d[5]), tags=(zebra_tag,))
        if not docs:
            from table_styling import add_placeholder_rows
            add_placeholder_rows(tree, 15)

    def show_sales_editor(self, title, doc_type):
        """Editor for Quote, Invoice, BL..."""
        self.clear_content()
        from database import create_sales_doc, add_sales_line, get_sales_docs
        
        # --- List View ---
        top = tk.Frame(self.main_content, bg="white", pady=10)
        top.pack(fill="x", padx=10)
        tk.Label(top, text=f"Liste : {title}", font=("Segoe UI", 14, "bold"), bg="white").pack(side="left")
        
        tk.Button(top, text=f"+ Créer {title}", bg="#27ae60", fg="white", 
                  command=lambda: self.open_sales_popup(title, doc_type)).pack(side="right")
        
        cols = ("Ref", "Date", "Client", "Total TTC")
        tree = ttk.Treeview(self.main_content, columns=cols, show="headings")
        for c in cols: tree.heading(c, text=c)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True, padx=10)
        
        docs = get_sales_docs(doc_type)
        for d in docs:
            zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
            tree.insert("", "end", values=(d[2], d[3], d[4], f"{float(d[9] or 0):.3f}"), tags=(zebra_tag,))
        if not docs:
            from table_styling import add_placeholder_rows
            add_placeholder_rows(tree, 20)

    def open_sales_popup(self, title, doc_type):
        popup = tk.Toplevel(self.window)
        popup.title(f"Nouveau {title}")
        popup.geometry("1100x800")
        popup.configure(bg="#f8f9fa")
        
        # Modern Header
        color = "#2c3e50" # Professional dark navy
        icon = "📝"
        head = tk.Frame(popup, bg=color, height=80)
        head.pack(fill="x")
        head.pack_propagate(False)
        
        tk.Label(head, text=icon, font=("Segoe UI Emoji", 24), bg=color, fg="white").pack(side="left", padx=(20, 10))
        tk.Label(head, text=f"NOUVEAU {title.upper()}", font=("Segoe UI", 16, "bold"), bg=color, fg="white").pack(side="left")
        
        # Sub-header for fields
        sub_head = tk.Frame(popup, bg="white", pady=15, padx=20)
        sub_head.pack(fill="x")
        
        tk.Label(sub_head, text="Client:", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left")
        e_client = ttk.Combobox(sub_head)
        e_client.pack(side="left", padx=(5, 20))
        
        # Load clients from DB
        try:
            import sqlite3
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT nom FROM clients ORDER BY nom ASC")
            clients = [r[0] for r in cursor.fetchall()]
            e_client['values'] = clients
            if clients: 
                e_client.set(clients[0])
            else:
                e_client.set("Passager")
            conn.close()
        except Exception:
            e_client.set("Passager")
        
        tk.Label(sub_head, text="Date:", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left")
        from date_picker import DateEntry
        e_date = DateEntry(sub_head, width=12)
        e_date.pack(side="left", padx=5)
        
        # Tunisian Specifics
        var_timbre = tk.BooleanVar(value=(doc_type=="facture"))
        if doc_type == "facture":
            tk.Checkbutton(sub_head, text="Timbre Fiscal (+1.000)", variable=var_timbre, bg="white", 
                           font=("Segoe UI", 10)).pack(side="left", padx=20)
        
        # Lines
        lines_frame = tk.Frame(popup, bg="white", padx=10, pady=10)
        lines_frame.pack(fill="both", expand=True, pady=10)
        
        cols = ("Produit", "Qté", "Prix U.", "TVA%", "Total")
        tree = ttk.Treeview(lines_frame, columns=cols, show="headings")
        for c in cols: tree.heading(c, text=c)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True)
        
        msg_lines = []
        
        def add_line():
            fields = [
                ("Produit", "prod"),
                ("Quantité", "qty", "default", "1"),
                ("Prix Unitaire (DT)", "price"),
                ("TVA (%)", "tva", "list", ["19", "7", "13", "0"], "19")
            ]
            
            diag = ModernInputForm(popup, "Ajouter Ligne", fields, icon="📦", color="#27ae60")
            popup.wait_window(diag)
            
            if diag.result:
                try:
                    q = float(diag.result['qty'].replace(",", "."))
                    pr = float(diag.result['price'].replace(",", "."))
                    tv = float(diag.result['tva'])
                    tot = q * pr * (1 + tv/100)
                    zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
                    tree.insert("", "end", values=(diag.result['prod'], q, pr, tv, f"{tot:.3f}"), tags=(zebra_tag,))
                    msg_lines.append({"name": diag.result['prod'], "qty": q, "price": pr, "tva": tv})
                except Exception as e:
                    messagebox.showerror("Erreur", f"Données invalides: {e}")
            
        tk.Button(lines_frame, text="+ Ajouter Produit", command=add_line).pack(anchor="w")
        
        def save():
            from database import create_sales_doc, add_sales_line
            if not msg_lines:
                messagebox.showwarning("Attention", "Veuillez ajouter au moins une ligne produit.", parent=popup)
                return
            try:
                timbre_val = 1.000 if var_timbre.get() else 0.0
                doc_id = create_sales_doc(doc_type, e_client.get(), e_date.variable.get(), f"VE-{int(time.time())}", timbre_val)
                for l in msg_lines:
                    add_sales_line(doc_id, "REF", l['name'], l['qty'], l['price'], l['tva'])
                messagebox.showinfo("Succès", "Document enregistré !", parent=self.window)
                popup.destroy()
                self.show_sales_editor(title, doc_type)
            except Exception as e:
                messagebox.showerror("Erreur", f"Une erreur est survenue lors de l'enregistrement: {str(e)}", parent=self.window)

        footer = tk.Frame(popup, bg="#f8f9fa", pady=12, padx=20)
        footer.pack(fill="x", side="bottom")
        tk.Button(footer, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8, command=save).pack(side="right", padx=5)
        tk.Button(footer, text="Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=15, pady=8, command=popup.destroy).pack(side="right", padx=5)

    def show_invoice(self):
        """Show Invoices list/editor"""
        self.show_sales_editor("Facture", "facture")

    def show_offre_prix(self):
        """Opens the Offre de Prix window"""
        from offre_prix import OffrePrixWindow
        OffrePrixWindow(self.window)
    
    def show_devis(self):
        """Open rich Devis form"""
        from sales_documents_complete import CreateDevisWindow
        CreateDevisWindow(self.window)
    
    def show_bon_livraison(self):
        """Open rich Bon Livraison form"""
        try:
            from sales_documents_complete import CreateBonLivraisonWindow
            CreateBonLivraisonWindow(self.window)
        except Exception as e:
            import traceback
            import tkinter.messagebox as messagebox
            error_details = traceback.format_exc()
            messagebox.showerror("Erreur Bon Livraison", f"Impossible d'ouvrir le module:\n{e}\n\n{error_details}", parent=self.window)

    def show_reglements(self):
        """Show the master payment ledger for settlements"""
        try:
            self.clear_content()
            from master_payment_ledger import MasterPaymentLedgerView
            MasterPaymentLedgerView(self.main_content)
        except Exception as e:
            import traceback
            import tkinter.messagebox as messagebox
            error_details = traceback.format_exc()
            messagebox.showerror("Erreur Règlements", f"Impossible d'ouvrir le module:\n{e}\n\n{error_details}", parent=self.window)

    def show_credit_notes(self):
        """Open rich Credit Notes form"""
        from financial_credit_view import FinancialCreditView
        FinancialCreditView(self.window)

    def open_client_editor(self, client_data=None):
        from client_editor import ClientEditorWindow
        ClientEditorWindow(self.window, client_data)

    def show_clients_list(self):
        """Detailed Clients List based on user screenshot"""
        self.clear_content()
        from database import DB_NAME
        import sqlite3
        
        # Header (Blue like screenshot)
        header_bar = tk.Frame(self.main_content, bg="#0984e3", height=40, padx=10)
        header_bar.pack(fill="x")
        
        # Title "Clients" + Icon
        icon_lbl = tk.Label(header_bar, text="👥", bg="#0984e3", fg="white", font=("Segoe UI", 14))
        icon_lbl.pack(side="left")
        title_lbl = tk.Label(header_bar, text=" Clients", bg="#0984e3", fg="white", font=("Segoe UI", 12, "bold"))
        title_lbl.pack(side="left")
        
        # Buttons (Top Right inside header or right aligned)
        # Screenshot shows them in a white area? 
        # Actually user screenshot #1 shows them adjacent to filters or in header. 
        # But commonly they are in header or top bar. I'll put them in header right for visibility.
        
        btn_frame = tk.Frame(header_bar, bg="#0984e3")
        btn_frame.pack(side="right")
        
        tk.Button(btn_frame, text="Nouveau ➕", bg="#dfe6e9", fg="#2d3436", 
                 command=lambda: self.open_client_editor(None)).pack(side="left", padx=2)
        tk.Button(btn_frame, text="Modifier ✏️", bg="#dfe6e9", fg="#2d3436",
                 command=self.edit_selected_client).pack(side="left", padx=2)
        tk.Button(btn_frame, text="Supprimer 🗑️", bg="#c0392b", fg="white",
                 command=self.delete_selected_client).pack(side="left", padx=2)
        
        # Print Button
        from print_utils import print_treeview
        tk.Button(btn_frame, text="🖨️", bg="#dfe6e9", fg="#2d3436",
                 command=lambda: print_treeview(self.tree_clients, "Liste des Clients")).pack(side="left", padx=2)

        # Filters Area
        filter_frame = tk.Frame(self.main_content, bg="white", padx=10, pady=10)
        filter_frame.pack(fill="x")
        
        # Row 1 and 2 filters (unchanged logic, just layout)
        # ... (Filters code preserved or re-inserted if needed, simpler to just start Treeview below)
        
        # Row 1
        r1 = tk.Frame(filter_frame, bg="white")
        r1.pack(fill="x", pady=2)
        tk.Label(r1, text="Catégorie Client:", bg="white", width=15, anchor="w").pack(side="left")
        ttk.Combobox(r1, values=["Tout", "VIP", "Standard"]).pack(side="left", padx=5)
        
        tk.Label(r1, text="Nom et prénom:", bg="white", width=15, anchor="e").pack(side="left")
        tk.Entry(r1, width=30).pack(side="left", padx=5)
        
        tk.Label(r1, text="Parrain:", bg="white", width=10, anchor="e").pack(side="left")
        tk.Entry(r1, width=20).pack(side="left", padx=5)
        
        # Row 2
        r2 = tk.Frame(filter_frame, bg="white")
        r2.pack(fill="x", pady=2)
        tk.Label(r2, text="Ville-Zone:", bg="white", width=15, anchor="w").pack(side="left")
        tk.Entry(r2, width=15).pack(side="left", padx=5)
        
        tk.Label(r2, text="Région:", bg="white", width=15, anchor="e").pack(side="left")
        tk.Entry(r2, width=15).pack(side="left", padx=5)
        
        tk.Label(r2, text="Gouvernorat:", bg="white", width=12, anchor="e").pack(side="left")
        tk.Entry(r2, width=15).pack(side="left", padx=5)
        
        # Table
        cols = ("Code", "Numero", "Categorie", "Nom Complete", "Matricule fiscale", "Ville-Zone", "Délégation", "Gouvernorat", "Téléphone")
        self.tree_clients = ttk.Treeview(self.main_content, columns=cols, show="headings")
        
        col_widths = {
            "Code": 50, "Numero": 80, "Categorie": 100, "Nom Complete": 200, 
            "Matricule fiscale": 100, "Ville-Zone": 100, "Délégation": 100, 
            "Gouvernorat": 100, "Téléphone": 100
        }
        for c in cols:
            self.tree_clients.heading(c, text=c)
            self.tree_clients.column(c, width=col_widths.get(c, 100))
            
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_clients)
            
        self.tree_clients.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Double click to edit
        def on_dbl_click(event):
            sel = self.tree_clients.selection()
            if not sel:
                return
            item = sel[0]
            values = self.tree_clients.item(item, "values")
            self.open_client_editor(values)
            
        self.tree_clients.bind("<Double-1>", on_dbl_click)

        # Add Scrollbars
        hsb = ttk.Scrollbar(self.main_content, orient="horizontal", command=self.tree_clients.xview)
        hsb.pack(fill="x", padx=10)
        self.tree_clients.configure(xscrollcommand=hsb.set)
        
        # Populate with error handling
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, id, type, nom, matricule_fiscal, ville, '', '', telephone FROM clients")
            rows = cursor.fetchall()
            for r in rows:
                zebra_tag = "evenrow" if len(self.tree_clients.get_children()) % 2 == 0 else "oddrow"
                self.tree_clients.insert("", "end", values=r, tags=(zebra_tag,))
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree_clients, 25)
            conn.close()
        except Exception as e:
            messagebox.showerror(
                "Erreur Base de Données",
                f"❌ Impossible de charger la liste des clients.\n\nDétails: {str(e)}",
                parent=self.window
            )
    
    def edit_selected_client(self):
        """Edit the selected client from the list"""
        try:
            selection = self.tree_clients.selection()
            if not selection:
                messagebox.showwarning(
                    "Sélection Requise",
                    "⚠️ Veuillez sélectionner un client à modifier.\n\n"
                    "💡 Astuce: Cliquez sur un client dans la liste pour le sélectionner.",
                    parent=self.window
                )
                return
            
            item = selection[0]
            values = self.tree_clients.item(item, "values")
            self.open_client_editor(values)
        except Exception as e:
            messagebox.showerror(
                "Erreur",
                f"❌ Impossible de modifier le client.\n\nDétails: {str(e)}",
                parent=self.window
            )
    
    def delete_selected_client(self):
        """Delete the selected client from the list"""
        try:
            selection = self.tree_clients.selection()
            if not selection:
                messagebox.showwarning(
                    "Sélection Requise",
                    "⚠️ Veuillez sélectionner un client à supprimer.\n\n"
                    "💡 Astuce: Cliquez sur un client dans la liste pour le sélectionner.",
                    parent=self.window
                )
                return
            
            item = selection[0]
            values = self.tree_clients.item(item, "values")
            client_name = values[3]  # Nom Complete
            
            if messagebox.askyesno(
                "Confirmer Suppression",
                f"⚠️ Êtes-vous sûr de vouloir supprimer ce client?\n\n"
                f"👤 Client: {client_name}\n\n"
                f"⚠️ Cette action est irréversible!",
                parent=self.window
            ):
                import sqlite3
                conn = get_db_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute("SELECT COALESCE(solde, 0) FROM clients WHERE id = ?", (values[0],))
                    srow = cursor.fetchone()
                    if srow and abs(float(srow[0] or 0)) > 0.001:
                        messagebox.showwarning("Suppression bloquée", f"Impossible de supprimer '{client_name}' : solde impayé ({float(srow[0]):.3f} DT).", parent=self.window)
                        return
                    cursor.execute("DELETE FROM clients WHERE id = ?", (values[0],))
                    conn.commit()
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.close()
                
                self.tree_clients.delete(item)
                messagebox.showinfo(
                    "Client Supprimé",
                    f"✅ Le client '{client_name}' a été supprimé avec succès.",
                    parent=self.window
                )
        except Exception as e:
            messagebox.showerror(
                "Erreur de Suppression",
                f"❌ Impossible de supprimer le client.\n\nDétails: {str(e)}",
                parent=self.window
            )
