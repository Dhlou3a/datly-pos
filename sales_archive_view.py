import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta

class SalesArchiveView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Professional Master Layout
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=15, pady=15)

        # 1. High-Density Control Bar (Universal Search Header)
        self.control_bar = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=20, pady=15)
        self.control_bar.pack(fill="x", pady=(0, 15))

        # Filter Section
        filter_frame = tk.Frame(self.control_bar, bg="white")
        filter_frame.pack(side="left", fill="x", expand=True)

        # Universal Search
        tk.Label(filter_frame, text="🔍 RECHERCHE UNIVERSELLE", font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").grid(row=0, column=0, columnspan=2, sticky="w")
        self.ent_search = tk.Entry(filter_frame, width=40, font=("Segoe UI", 10), relief="solid", bd=1)
        self.ent_search.grid(row=1, column=0, padx=(0, 10), pady=2)
        self.ent_search.bind("<KeyRelease>", lambda e: self.load_data())

        # Document Type & Status
        tk.Label(filter_frame, text="TYPE DOCUMENT", font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").grid(row=0, column=2, sticky="w")
        self.cb_type = ttk.Combobox(filter_frame, values=["Tous", "Ticket", "Facture", "Bon de Livraison", "Devis", "Avoir"], width=18, state="readonly")
        self.cb_type.grid(row=1, column=2, padx=10, pady=2); self.cb_type.set("Tous")
        self.cb_type.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        tk.Label(filter_frame, text="STATUT", font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").grid(row=0, column=3, sticky="w")
        self.cb_status = ttk.Combobox(filter_frame, values=["Tous", "Brouillon", "Validé", "Payé", "Annulé"], width=15, state="readonly")
        self.cb_status.grid(row=1, column=3, padx=10, pady=2); self.cb_status.set("Tous")
        self.cb_status.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        # Date Filter
        tk.Label(filter_frame, text="PÉRIODE", font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").grid(row=0, column=4, sticky="w")
        self.cb_period = ttk.Combobox(filter_frame, values=["Aujourd'hui", "7 derniers jours", "Mois en cours", "Personnalisé", "Tout"], width=18, state="readonly")
        self.cb_period.grid(row=1, column=4, padx=10, pady=2); self.cb_period.set("Mois en cours")
        self.cb_period.bind("<<ComboboxSelected>>", self.on_period_change)

        # Date Range (hidden by default)
        self.date_frame = tk.Frame(filter_frame, bg="white")
        import tkcalendar
        tk.Label(self.date_frame, text="Du:", bg="white", font=("Segoe UI", 8)).pack(side="left")
        self.date_from = tkcalendar.DateEntry(self.date_frame, width=10, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_from.pack(side="left", padx=2)
        tk.Label(self.date_frame, text="Au:", bg="white", font=("Segoe UI", 8)).pack(side="left")
        self.date_to = tkcalendar.DateEntry(self.date_frame, width=10, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_to.pack(side="left", padx=2)
        
        # We'll show/hide this in on_period_change

        # 2. Master Sales Grid
        grid_container = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(side="left", fill="both", expand=True)

        cols = ("Date", "Type", "Référence", "Client", "HT", "TVA", "Net TTC", "Statut", "user")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", selectmode="extended")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=100, anchor="center")
        
        self.tree.column("Client", width=250, anchor="w")
        self.tree.column("Référence", width=120, anchor="center")
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 3. Action-Heavy Sidebar
        self.sidebar = tk.Frame(self.main_layout, bg="#f8f9fa", width=200, relief="solid", bd=1)
        self.sidebar.pack(side="right", fill="y", padx=(15, 0))
        self.sidebar.pack_propagate(False)

        tk.Label(self.sidebar, text="ACTIONS VENTE", font=("Segoe UI", 9, "bold"), bg="#f8f9fa", fg="#7f8c8d", pady=15).pack()
        
        actions = [
            ("👀 Consulter", "#3498db", self.view_doc),
            ("🖨️ Imprimer / PDF", "#2c3e50", self.print_doc),
            ("📧 Envoyer Mail", "#2980b9", self.email_doc),
            ("🌳 Arbre de Liaison", "#8e44ad", self.show_doc_tree),
            ("📊 Exporter Excel", "#27ae60", self.export_data),
            ("🗑️ Annuler Document", "#e74c3c", self.cancel_doc)
        ]

        for text, color, cmd in actions:
            btn = tk.Button(self.sidebar, text=text, bg=color, fg="white", font=("Segoe UI", 9, "bold"), 
                            relief="flat", cursor="hand2", command=cmd)
            btn.pack(fill="x", padx=15, pady=5, ipady=5)

        # Style Tags for Status
        self.tree.tag_configure("Validé", foreground="#27ae60")
        self.tree.tag_configure("Annulé", foreground="#e74c3c")
        self.tree.tag_configure("Brouillon", foreground="#f39c12")

        self.on_period_change() # Init visibility
        
    def on_period_change(self, event=None):
        if self.cb_period.get() == "Personnalisé":
            self.date_frame.grid(row=1, column=5, padx=10, sticky="w")
        else:
            self.date_frame.grid_forget()
        self.load_data()

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        search = self.ent_search.get().lower()
        doc_type = self.cb_type.get()
        status = self.cb_status.get()
        period = self.cb_period.get()
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = "SELECT date, doc_type, reference, client_name, total_ht, total_tva, total_ttc, status, created_by, id FROM sales_documents WHERE 1=1"
            params = []
            
            if search:
                query += " AND (LOWER(reference) LIKE ? OR LOWER(client_name) LIKE ?)"
                params.extend([f"%{search}%", f"%{search}%"])
            
            if doc_type != "Tous":
                # Match nomenclature in DB
                map_type = {"Ticket": "ticket", "Facture": "facture", "Bon de Livraison": "bl", "Devis": "devis", "Avoir": "avoir"}
                query += " AND doc_type = ?"
                params.append(map_type.get(doc_type))
            
            if status != "Tous":
                query += " AND status = ?"
                params.append(status)
                
            # Date filter logic
            if period == "Aujourd'hui":
                query += " AND date = ?"
                params.append(datetime.now().strftime("%Y-%m-%d"))
            elif period == "7 derniers jours":
                query += " AND date >= ?"
                params.append((datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"))
            elif period == "Mois en cours":
                query += " AND date >= ?"
                params.append(datetime.now().strftime("%Y-%m-01"))
            elif period == "Personnalisé":
                query += " AND date >= ? AND date <= ?"
                params.extend([self.date_from.get_date().strftime("%Y-%m-%d"), 
                               self.date_to.get_date().strftime("%Y-%m-%d")])
            
            query += " ORDER BY date DESC, id DESC LIMIT 500"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            for r in rows:
                # Map doc_type back to nice text
                dt_map = {"ticket": "🎫 Ticket", "facture": "📄 Facture", "bl": "🚚 Livraison", "devis": "📋 Devis", "avoir": "↩️ Avoir"}
                nice_type = dt_map.get(r[1], r[1])
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    r[0], nice_type, r[2], r[3], 
                    f"{float(r[4] or 0):.3f}", f"{float(r[5] or 0):.3f}", f"{float(r[6] or 0):.3f}", r[7], r[8]
                ), tags=(r[7], zebra_tag))
            
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, 25)
                
            conn.close()
        except Exception as e:
            print(f"Sales Data Error: {e}")

    def view_doc(self):
        sel = self.tree.selection()
        if not sel: return
        messagebox.showinfo("Consultation", f"Ouverture du document {self.tree.item(sel[0])['values'][2]}...")

    def print_doc(self):
        messagebox.showinfo("Impression", "Génération du document Vente (Modèle Officiel PDF)...")

    def email_doc(self):
        messagebox.showinfo("E-mail", "Préparation de l'envoi au client...")

    def show_doc_tree(self):
        sel = self.tree.selection()
        if not sel: return
        ref = self.tree.item(sel[0])['values'][2]
        from document_tree_view import DocumentTreePopup
        DocumentTreePopup(self.parent, ref)

    def export_data(self):
        from export_utils import export_treeview_to_excel
        export_treeview_to_excel(self.tree, "Journal_Ventes", self.parent)

    def cancel_doc(self):
        sel = self.tree.selection()
        if not sel: return
        ref = self.tree.item(sel[0])['values'][2]
        if messagebox.askyesno("Confirmation", f"Voulez-vous vraiment annuler le document {ref} ?"):
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()

                # Fetch document details and prevent double-cancellation
                cursor.execute(
                    "SELECT id, status, client_name, total_ttc, mode_reglement FROM sales_documents WHERE reference=?",
                    (ref,)
                )
                doc = cursor.fetchone()
                if not doc:
                    messagebox.showerror("Erreur", f"Document {ref} introuvable.")
                    return

                doc_id, status, client_name, total_ttc, mode_reg = doc
                if status == 'Annulé':
                    messagebox.showwarning("Attention", f"Le document {ref} est déjà annulé.")
                    return

                # Mark cancelled atomically
                cursor.execute(
                    "UPDATE sales_documents SET status='Annulé' WHERE id=? AND COALESCE(status, '') != 'Annulé'",
                    (doc_id,)
                )
                if cursor.rowcount == 0:
                    conn.rollback()
                    messagebox.showwarning("Attention", f"Le document {ref} est déjà annulé.")
                    return

                # Restore stock quantities from sales_lines
                cursor.execute(
                    "SELECT product_ref, designation, quantity FROM sales_lines WHERE doc_id=?",
                    (doc_id,)
                )
                for p_ref, desig, qty in cursor.fetchall():
                    if qty and qty > 0:
                        cursor.execute(
                            "UPDATE stock SET quantity = COALESCE(quantity, 0) + ? WHERE barcode=? OR product_name=?",
                            (qty, p_ref, desig)
                        )

                # Reverse financial impact (caisse or client solde)
                ttc_val = float(total_ttc or 0.0)
                if ttc_val > 0:
                    mode_str = (mode_reg or "").lower()
                    if "crédit" in mode_str or "credit" in mode_str:
                        if client_name and client_name != "Client Passager":
                            cursor.execute(
                                "UPDATE clients SET solde = COALESCE(solde, 0) - ? WHERE nom=?",
                                (ttc_val, client_name)
                            )
                    else:
                        cursor.execute(
                            """
                            INSERT INTO caisse (date, type, category, amount, description, payment_method, partner, status)
                            VALUES (?, 'expense', 'Annulation Vente', ?, ?, ?, ?, 'Validé')
                            """,
                            (
                                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                ttc_val,
                                f"Annulation document {ref}",
                                mode_reg or "Espèce",
                                client_name or "Client Passager"
                            )
                        )

                conn.commit()
                self.load_data()
            except Exception as e:
                if conn:
                    conn.rollback()
                messagebox.showerror("Erreur", f"Échec de l'annulation: {e}")
            finally:
                if conn:
                    conn.close()
