import tkinter as tk
from tkinter import ttk, filedialog
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
import tkcalendar
from table_styling import apply_global_style, apply_zebra_tags

class ArchiveDocumentsView:
    def __init__(self, parent, is_admin=True):
        self.parent = parent
        self.is_admin = is_admin # For read-only logic
        
        self.setup_ui()
        apply_global_style(self.parent)
        self.load_data()

    def setup_ui(self):
        # Main Layout
        main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        main_layout.pack(fill="both", expand=True, padx=10, pady=10)

        # 1. Filters Header (Massive)
        filter_header = tk.Frame(main_layout, bg="white", relief="solid", bd=1, padx=15, pady=15)
        filter_header.pack(fill="x", pady=(0, 10))
        
        # Row 1: Universal Search & Date
        r1 = tk.Frame(filter_header, bg="white")
        r1.pack(fill="x", pady=(0, 10))
        
        tk.Label(r1, text="📦 ARCHIVE UNIVERSELLE", font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=(0, 20))
        
        # Global Search
        search_frame = tk.Frame(r1, bg="#f1f2f6", padx=10)
        search_frame.pack(side="left", fill="x", expand=True, padx=20)
        self.entry_search = tk.Entry(search_frame, bg="#f1f2f6", relief="flat", font=("Segoe UI", 11))
        self.entry_search.pack(side="left", fill="x", expand=True, ipady=5)
        self.entry_search.insert(0, "Rechercher par N°, Fournisseur, ou Montant...")
        self.entry_search.bind("<KeyRelease>", lambda e: self.load_data())
        self.entry_search.bind("<FocusIn>", lambda e: self.entry_search.delete(0, tk.END) if "Rechercher" in self.entry_search.get() else None)
        
        # Date Selectors
        tk.Label(r1, text="Du:", bg="white", font=("Segoe UI", 9)).pack(side="left")
        self.date_from = tkcalendar.DateEntry(r1, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_from.pack(side="left", padx=5)
        
        tk.Label(r1, text="Au:", bg="white", font=("Segoe UI", 9)).pack(side="left")
        self.date_to = tkcalendar.DateEntry(r1, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_to.pack(side="left", padx=5)
        
        # Row 2: Type & status filters
        r2 = tk.Frame(filter_header, bg="white")
        r2.pack(fill="x")
        
        # Doc Types (Checkbuttons for Multi-select)
        tk.Label(r2, text="Types d'achat:", bg="white", font=("Segoe UI", 8, "bold"), fg="gray").pack(side="left")
        self.types_vars = {
            "COMMANDE": tk.BooleanVar(value=True),
            "RECEPTION": tk.BooleanVar(value=True),
            "FACTURE": tk.BooleanVar(value=True),
            "AVOIR": tk.BooleanVar(value=True),
            "RETOUR": tk.BooleanVar(value=True)
        }
        for name, var in self.types_vars.items():
            tk.Checkbutton(r2, text=name.title(), variable=var, bg="white", font=("Segoe UI", 8), command=self.load_data).pack(side="left", padx=5)

        ttk.Separator(r2, orient="vertical").pack(side="left", fill="y", padx=15)
        
        tk.Label(r2, text="Statut:", bg="white", font=("Segoe UI", 8, "bold"), fg="gray").pack(side="left")
        self.combo_status = ttk.Combobox(r2, values=["Tous les statuts", "Validé", "Brouillon", "Annulé", "En cours"], state="readonly", width=15)
        self.combo_status.pack(side="left", padx=5)
        self.combo_status.current(0)
        self.combo_status.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
        # Quick dates
        tk.Button(r2, text="Ce Mois", bg="#dfe6e9", relief="flat", font=("Segoe UI", 8), command=lambda: self.set_period("month")).pack(side="right", padx=2)
        tk.Button(r2, text="Hier", bg="#dfe6e9", relief="flat", font=("Segoe UI", 8), command=lambda: self.set_period("yesterday")).pack(side="right", padx=2)
        tk.Button(r2, text="Aujourd'hui", bg="#dfe6e9", relief="flat", font=("Segoe UI", 8), command=lambda: self.set_period("today")).pack(side="right", padx=2)

        # 2. Results Grid
        grid_container_main = tk.Frame(main_layout, bg="white", relief="solid", bd=1)
        grid_container_main.pack(fill="both", expand=True)
        
        cols = ("Date", "Type", "Ref", "Fournisseur", "Mnt HT", "Mnt TTC", "Etat", "Createur")
        col_widths_list = [120, 100, 120, 250, 100, 100, 100, 100]
        
        from table_styling import create_styled_table
        self.tree, vsb, hsb, container = create_styled_table(grid_container_main, cols, col_widths_list)
        container.pack(fill="both", expand=True)
        
        # Configure specific anchors that differ from default in create_styled_table
        self.tree.column("Mnt HT", anchor="e")
        self.tree.column("Mnt TTC", anchor="e")
        self.tree.column("Etat", anchor="center")

        # 3. Sidebar Actions (Restored Action Menu)
        self.sidebar = tk.Frame(main_layout, bg="#f5f6fa", width=160, padx=10, pady=10)
        self.sidebar.pack(side="right", fill="y", padx=(10, 0))
        self.sidebar.pack_propagate(False)
        
        tk.Label(self.sidebar, text="ACTIONS", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d").pack(pady=(0, 15))
        
        archive_actions = [
            ("👁️ Consulter", "#34495e", self.view_selected),
            ("🖨️ Impression", "#2980b9", self.bulk_print),
            ("📧 Envoyer Mail", "#8e44ad", self.email_doc),
            ("📊 Export Excel", "#27ae60", self.export_archive),
            ("🗑️ Corbeille", "#c0392b", self.show_trash),
            ("🌳 Liaison", "#f39c12", self.show_document_tree)
        ]
        
        for text, color, cmd in archive_actions:
            tk.Button(self.sidebar, text=text, bg=color, fg="white", 
                      font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=8, 
                      command=cmd, width=15).pack(fill="x", pady=5)

        # Tags for status
        self.tree.tag_configure("Validé", foreground="#27ae60")
        self.tree.tag_configure("Brouillon", foreground="#7f8c8d")
        self.tree.tag_configure("Annulé", foreground="#c0392b")
        self.tree.tag_configure("En cours", foreground="#f39c12")

    def set_period(self, period):
        today = datetime.now()
        if period == "today":
            self.date_from.set_date(today)
            self.date_to.set_date(today)
        elif period == "yesterday":
            import datetime as dt
            yst = today - dt.timedelta(days=1)
            self.date_from.set_date(yst)
            self.date_to.set_date(yst)
        elif period == "month":
            self.date_from.set_date(datetime(today.year, today.month, 1))
            self.date_to.set_date(today)
        self.load_data()

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        query_parts = []
        params = []
        
        # Filters logic
        d_from = self.date_from.get()
        d_to = self.date_to.get()
        search = self.entry_search.get().lower() if "Rechercher" not in self.entry_search.get() else ""
        status_filter = self.combo_status.get()

        # Build UNION ALL Query
        # Build UNION ALL Query
        if self.types_vars["COMMANDE"].get():
            query_parts.append("""
                SELECT po.created_at as created_at, '📦 Commande' as doc_type_display, po.order_number as doc_ref, po.supplier_name as tier, po.total_ht, po.total_ttc, po.status, po.created_by, f.matricule_fiscal 
                FROM purchase_orders po
                LEFT JOIN fournisseurs f ON po.supplier_id = f.id
            """)
        
        if self.types_vars["RECEPTION"].get():
            query_parts.append("""
                SELECT pr.created_at, '📥 Réception', pr.reception_number, f.raison_sociale, pr.total_ht, pr.total_ttc, 'Validé', pr.received_by, f.matricule_fiscal 
                FROM purchase_receptions pr
                LEFT JOIN fournisseurs f ON pr.supplier_id = f.id
                WHERE COALESCE(pr.total_ht, 0) > 0 OR COALESCE(pr.total_ttc, 0) > 0
            """)
            
        if self.types_vars["FACTURE"].get() or self.types_vars["AVOIR"].get():
            doc_types = []
            if self.types_vars["FACTURE"].get(): doc_types.extend(["'facture'", "'Facture'", "'Bon de livraison'", "'Bon de r\u00e9ception'", "'Bon de R\u00e9ception'", "'bon_livraison'"])
            if self.types_vars["AVOIR"].get(): doc_types.extend(["'avoir'", "'avoir_financier'", "'Avoir'"])
            
            if doc_types:
                query_parts.append(f"""
                    SELECT pd.created_at, 
                           CASE 
                            WHEN pd.doc_type IN ('facture','Facture') THEN '\U0001f9fe Facture'
                            WHEN pd.doc_type IN ('Bon de livraison','bon_livraison') THEN '\U0001f4e6 Bon de Livraison'
                            WHEN pd.doc_type IN ('Bon de r\u00e9ception','Bon de R\u00e9ception','reception','Reception') THEN '\U0001f4e5 R\u00e9ception'
                            WHEN pd.doc_type IN ('avoir','Avoir') THEN '\U0001f4dc Avoir'
                            ELSE '\U0001f4c9 Avoir Fin.'
                           END, 
                           pd.reference, 
                           COALESCE(pd.tiers_name, pd.supplier_name, '-'),
                           COALESCE(pd.total_ht,0), COALESCE(pd.total_ttc,0), 
                           COALESCE(pd.status,'En cours'),
                           COALESCE(pd.created_by,'Admin'),
                           (SELECT matricule_fiscal FROM fournisseurs WHERE raison_sociale = COALESCE(pd.tiers_name, pd.supplier_name) LIMIT 1)
                    FROM purchase_documents pd
                    WHERE pd.doc_type IN ({",".join(doc_types)})
                """)
        
        if self.types_vars["RETOUR"].get():
            query_parts.append("""
                SELECT rtn.created_at, '↩️ Retour', rtn.return_number, rtn.supplier_name, rtn.total_amount_ht, rtn.total_amount_ttc, rtn.status, 'Admin', f.matricule_fiscal 
                FROM purchase_returns rtn
                LEFT JOIN fournisseurs f ON rtn.supplier_id = f.id
            """)

        full_query = " UNION ALL ".join(query_parts)
        if not full_query: return
        
        final_query = f"SELECT * FROM ({full_query}) AS universal_archive WHERE 1=1"
        
        if d_from and d_to:
            final_query += " AND created_at BETWEEN ? AND ?"
            params.extend([d_from + " 00:00:00", d_to + " 23:59:59"])
            
        if search:
            # Map search to the positional result columns of the UNION
            final_query += " AND (LOWER(doc_ref) LIKE ? OR LOWER(tier) LIKE ? OR CAST(total_ttc AS TEXT) LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
            
        if status_filter != "Tous les statuts":
             final_query += " AND status = ?"
             params.append(status_filter)

        final_query += " ORDER BY created_at DESC LIMIT 1000"

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(final_query, params)
            rows = cursor.fetchall()
            for i, r in enumerate(rows):
                tag = r[6] # status
                zebra_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                supplier_display = f"{r[3]} ({r[8] or 'Sans MF'})"
                self.tree.insert("", "end", values=(
                    r[0], r[1], r[2], supplier_display, f"{float(r[4] or 0):.3f}", f"{float(r[5] or 0):.3f}", r[6], r[7]
                ), tags=(tag, zebra_tag))
            conn.close()
            
            # If no data, add placeholders to show styling
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, count=15)
                
        except Exception as e:
            print(f"Archive Error: {e}")

    def view_selected(self):
        sel = self.tree.selection()
        if not sel: return
        messagebox.showinfo("Détail", f"Ouverture du document en mode Lecture Seule (Read-Only Archive).", parent=self.parent)

    def bulk_print(self):
        messagebox.showinfo("Impression", "Génération du lot d'impression (PDF Groupé)...", parent=self.parent)

    def email_doc(self):
        messagebox.showinfo("E-mail", "Préparation de l'envoi vers le fournisseur...", parent=self.parent)

    def export_archive(self):
        from export_utils import export_treeview_to_excel
        export_treeview_to_excel(self.tree, "Archive_Achats", self.parent)

    def show_trash(self):
        # Filter for cancelled documents to act as a Trash view
        self.combo_status.set("Annulé")
        self.load_data()
        messagebox.showinfo("Audit Corbeille", "Affichage des documents annulés / supprimés.", parent=self.parent)

    def show_document_tree(self):
        # Implementation of the PO -> BR -> Facture visual link
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un document pour voir sa liaison.", parent=self.parent)
            return
            
        doc_ref = self.tree.item(sel[0])['values'][2]
        from document_tree_view import DocumentTreePopup
        DocumentTreePopup(self.parent, doc_ref)
