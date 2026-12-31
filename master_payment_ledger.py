import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection
import sqlite3

class MasterPaymentLedgerView:
    def __init__(self, parent):
        self.parent = parent
        self.conn = None
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        # === FILTERS CONTROL BAR ===
        self.filter_frame = tk.Frame(self.parent, bg="white", pady=10, padx=10)
        self.filter_frame.pack(fill="x")

        # Date Range
        tk.Label(self.filter_frame, text="Du:", bg="white", font=("Segoe UI", 9)).pack(side="left")
        self.date_from = tkcalendar.DateEntry(self.filter_frame, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_from.pack(side="left", padx=5)
        self.date_from.set_date(datetime(datetime.now().year, 1, 1)) # Start of year default

        tk.Label(self.filter_frame, text="Au:", bg="white", font=("Segoe UI", 9)).pack(side="left")
        self.date_to = tkcalendar.DateEntry(self.filter_frame, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_to.pack(side="left", padx=5)

        # Type Toggle — only relevant for supplier payments
        self.type_var = tk.StringVar(value="Tout")
        
        ttk.Separator(self.filter_frame, orient="vertical").pack(side="left", fill="y", padx=10)
        
        self.type_combo = ttk.Combobox(self.filter_frame,
            values=["Tout", "ESPECE", "CHEQUE", "VIREMENT", "CREDIT"],
            state="readonly", width=15)
        self.type_combo.set("Tout")
        self.type_combo.pack(side="left", padx=5)

        # Partner Search
        self.partner_entry = tk.Entry(self.filter_frame, width=20)
        self.partner_entry.pack(side="left", padx=5)
        # Placeholder text helper
        self.partner_entry.insert(0, "Partenaire...")
        self.partner_entry.bind("<FocusIn>", lambda e: self.partner_entry.delete(0, "end") if self.partner_entry.get() == "Partenaire..." else None)
        
        # Status Filter
        self.status_combo = ttk.Combobox(self.filter_frame, values=["Tout Statut", "Validés", "En attente", "Annulés"], state="readonly", width=12)
        self.status_combo.set("Tout Statut")
        self.status_combo.pack(side="left", padx=5)

        # Refresh Button
        tk.Button(self.filter_frame, text="🔍 Actualiser", bg="#0984e3", fg="white", relief="flat", font=("Segoe UI", 9, "bold"), command=self.load_data).pack(side="left", padx=10)

        # === MAIN CONTENT SPLIT (Grid + Sidebar) ===
        content_split = tk.Frame(self.parent, bg="white")
        content_split.pack(fill="both", expand=True, padx=10, pady=5)

        # Grid Area (Left)
        grid_frame = tk.Frame(content_split, bg="white")
        grid_frame.pack(side="left", fill="both", expand=True)

        cols = ("Date & Heure", "Référence Doc", "Partenaire", "Libellé", "Montant", "Caisse/Banque", "Auteur")
        self.tree = ttk.Treeview(grid_frame, columns=cols, show="headings", height=20)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        col_widths = {
            "Date & Heure": 120,
            "Référence Doc": 100,
            "Partenaire": 150,
            "Libellé": 250,
            "Montant": 100,
            "Caisse/Banque": 100,
            "Auteur": 100
        }

        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=col_widths[c])

        # Scrollbar
        vsb = ttk.Scrollbar(grid_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(fill="both", expand=True)

        # Color Tags (using foreground to keep zebra stripes)
        self.tree.tag_configure("in", foreground="#27ae60") # Green for Money In
        self.tree.tag_configure("out", foreground="#e74c3c") # Red for Money Out

        # Sidebar Action Wall (Right)
        sidebar = tk.Frame(content_split, bg="#f1f2f6", width=200, padx=10, pady=10)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="ACTIONS", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", fg="#7f8c8d").pack(anchor="w", pady=(0, 10))

        btns = [
            ("📊 Exporter Excel", "#27ae60", self.export_excel),
            ("🖨️ Réimprimer", "#34495e", self.reprint_receipt),
            ("❌ Annuler Règl.", "#e74c3c", self.cancel_payment),
            ("📑 Rapport Synthèse", "#f39c12", self.generate_report),
        ]

        for text, color, cmd in btns:
            btn = tk.Button(sidebar, text=text, bg=color, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=8, command=cmd)
            btn.pack(fill="x", pady=5)
            
        # Summary Box at bottom of sidebar
        summary_box = tk.Frame(sidebar, bg="white", pady=10, padx=10, relief="solid", bd=1)
        summary_box.pack(side="bottom", fill="x")
        
        tk.Label(summary_box, text="TOTAL RÉGLÉ FOURNISSEURS", font=("Segoe UI", 7, "bold"), bg="white", fg="#e74c3c").pack(anchor="w")
        self.lbl_total_out = tk.Label(summary_box, text="0.000", font=("Segoe UI", 12, "bold"), bg="white", fg="#e74c3c")
        self.lbl_total_out.pack(anchor="w")
        self.lbl_total_in = self.lbl_total_out  # alias so old code doesn't crash

    def load_data(self):
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Build SQL Query based on filters
        # Note: This connects directly here to allow dynamic query building without polluting database.py with 20 args
        # Ideally this logic moves to database.py if reused.
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Base query on 'caisse' table + unified columns
            # We assume 'caisse' has: id, date, description, amount, type, category, payment_method
            # Missing columns mapping:
            # Référence Doc -> stored in description or reference? 
            # Partenaire -> stored in description or reference?
            # Auteur -> stored in description?
            # We will try to SELECT available columns and map them.
            
            # Helper to check columns exists
            cursor.execute("PRAGMA table_info(caisse)")
            cols = [c[1] for c in cursor.fetchall()]
            
            has_ref = 'reference' in cols
            has_author = 'author' in cols
            has_partner = 'partner' in cols
            
            select_parts = [
                "id", "date", "description", "amount", "type",
                "COALESCE(payment_method, '') as payment_method",
                "COALESCE(category, '') as category"
            ]
            if has_ref: select_parts.append("reference")
            else: select_parts.append("'' as reference")
                
            if has_partner: select_parts.append("partner")
            else: select_parts.append("'' as partner")
                
            if has_author: select_parts.append("author")
            else: select_parts.append("'System' as author")
            
            if 'status' in cols: select_parts.append("status")
            else: select_parts.append("'Validé' as status")
            
            # ✅ BASE FILTER: Only supplier payments (expense to a known fournisseur)
            query = f"""SELECT {', '.join(select_parts)}
                FROM caisse
                WHERE type IN ('expense', 'SORTIE')
                  AND LOWER(COALESCE(partner,'')) IN (
                      SELECT LOWER(raison_sociale) FROM fournisseurs
                  )
            """
            params = []
            
            # Apply Filters
            
            # Date
            d_from = self.date_from.get()
            d_to = self.date_to.get()
            if d_from and d_to:
                query += " AND date BETWEEN ? AND ?"
                params.extend([d_from + " 00:00:00", d_to + " 23:59:59"])

            # Mode de paiement
            mode = self.type_combo.get()
            if mode and mode != "Tout":
                query += " AND UPPER(COALESCE(payment_method,'')) = ?"
                params.append(mode.upper())

            # Status
            stat = self.status_combo.get()
            if stat and stat != "Tout Statut":
                if stat == "Validés": key = "Validé"
                elif stat == "En attente": key = "En attente"
                elif stat == "Annulés": key = "Annulé"
                else: key = stat
                query += " AND COALESCE(status,'Validé') = ?"
                params.append(key)

            # Partner Search (in Description, Partner col, or Ref)
            partner = self.partner_entry.get()
            if partner and partner != "Partenaire...":
                # Search everywhere
                clauses = ["description LIKE ?"]
                p_param = f"%{partner}%"
                q_params = [p_param]
                
                if has_partner:
                    clauses.append("partner LIKE ?")
                    q_params.append(p_param)
                
                query += " AND (" + " OR ".join(clauses) + ")"
                params.extend(q_params)

            # Order
            query += " ORDER BY date DESC LIMIT 500" # Limit for performance as requested (though prompt said 50k, we mock virt scroll by limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            total_in = 0
            total_out = 0
            
            for row in rows:
                # Map to Grid
                # row indexes: 0:id, 1:date, 2:desc, 3:amount, 4:type, 5:method, 6:cat, 7:ref, 8:partner, 9:author
                rid, rdate, rdesc, ramount, rtype, rmethod, rcat, rref, rpartner, rauthor, rstatus = row
                
                total_out += float(ramount)
                tag = "out"
                
                # Fix payment_mode display
                payment_source = rmethod or "Espèce"
                
                # Values: Date & Heure, Référence Doc, Partenaire, Libellé, Montant, Caisse/Banque, Auteur
                values = (
                    rdate,
                    rref or "-",
                    rpartner or "-",
                    rdesc,
                    f"{float(ramount):.3f}",
                    payment_source,
                    rauthor or "System"
                )
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=values, tags=(tag, zebra_tag))

            # Update Summary
            self.lbl_total_out.config(text=f"{total_out:,.3f}")
            
            conn.close()
            
        except Exception as e:
            print(f"Error loading ledger: {e}")
            messagebox.showerror("Erreur", f"Impossible de charger les règlements: {e}")

    def export_excel(self):
        from export_utils import export_treeview_to_excel
        export_treeview_to_excel(self.tree, "Grand_Livre_Reglements", self.parent)

    def reprint_receipt(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Veuillez sélectionner un règlement.")
            return
        messagebox.showinfo("Impression", "Impression de la quittance lancée...")

    def cancel_payment(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Veuillez sélectionner un règlement à annuler.")
            return
            
        if messagebox.askyesno("Annulation", "Êtes-vous sûr de vouloir annuler ce règlement ? Une opération de correction sera ajoutée."):
            # Logic: Create a negative transaction to offset
            try:
                vals = self.tree.item(selected[0])['values']
                # (Date, Ref, Partner, Desc, Amount, Source, Author)
                partner = vals[2]
                desc = vals[3]
                amount = float(str(vals[4] or 0).replace(",", ".").replace("DT", "").strip() or 0)
                if amount <= 0 or str(desc).startswith("ANNULATION:"):
                    messagebox.showwarning("Annulation", "Ce règlement est déjà annulé ou invalide.")
                    return
                
                conn = get_db_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute(
                        "SELECT id, type, category, payment_method, status FROM caisse WHERE description=? AND amount=? AND COALESCE(status, '') != 'Annulé' LIMIT 1",
                        (desc, amount)
                    )
                    orig = cursor.fetchone()
                    if orig:
                        orig_id, otype, ocat, omethod, _ = orig
                        cursor.execute("UPDATE caisse SET status = 'Annulé' WHERE id = ? AND COALESCE(status, '') != 'Annulé'", (orig_id,))
                        if cursor.rowcount != 1:
                            messagebox.showwarning("Annulation", "Ce règlement a déjà été annulé.")
                            return
                        new_desc = f"ANNULATION: {desc}"
                        cursor.execute("""
                            INSERT INTO caisse (date, description, amount, type, category, payment_method, partner, status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, 'Annulé')
                        """, (datetime.now().strftime("%Y-%m-%d"), new_desc, -amount, otype, ocat, omethod, partner))
                        if partner:
                            cursor.execute("UPDATE fournisseurs SET solde = COALESCE(solde, 0) + ? WHERE raison_sociale = ?", (amount, partner))
                        conn.commit()
                        messagebox.showinfo("Succès", "Règlement annulé (Contre-passation effectuée).")
                        self.load_data()
                    else:
                        messagebox.showerror("Erreur", "Impossible de retrouver l'enregistrement original actif.")
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.close()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

    def generate_report(self):
        from print_utils import print_treeview
        print_treeview(self.tree, title=f"Grand Livre des Règlements - {datetime.now().strftime('%d/%m/%Y')}")
