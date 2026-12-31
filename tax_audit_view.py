import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class TaxAuditView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Master Layout
        main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        main_layout.pack(fill="both", expand=True, padx=15, pady=15)

        # 1. Tax Dashboard Header
        stats_frame = tk.Frame(main_layout, bg="#ecf0f1")
        stats_frame.pack(fill="x", pady=(0, 15))
        
        self.cards = {}
        metrics = [
            ("Total Hors Taxe (H.T)", "0.000 DT", "#34495e", "ht"),
            ("Cumul TVA (7/13/19)", "0.000 DT", "#2980b9", "tva"),
            ("Taxes Spécifiques (FODEC)", "0.000 DT", "#e67e22", "spec"),
            ("Montant Net à Payer", "0.000 DT", "#27ae60", "net")
        ]
        
        for label, val, color, key in metrics:
            card = tk.Frame(stats_frame, bg="white", relief="solid", bd=1, width=230, height=90, padx=15, pady=10)
            card.pack(side="left", padx=(0, 15), expand=True, fill="x")
            card.pack_propagate(False)
            tk.Label(card, text=label, bg="white", font=("Segoe UI", 8, "bold"), fg="#7f8c8d").pack(anchor="w")
            lbl = tk.Label(card, text=val, bg="white", font=("Segoe UI", 12, "bold"), fg=color)
            lbl.pack(anchor="w", pady=(5,0))
            self.cards[key] = lbl

        # 2. Control & Filter Line
        filter_bar = tk.Frame(main_layout, bg="white", relief="solid", bd=1, padx=20, pady=15)
        filter_bar.pack(fill="x", pady=(0, 15))
        
        tk.Label(filter_bar, text="🛡️ AUDIT ET RÉGULATION DES TAXES", font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        tk.Label(filter_bar, text="Fournisseur:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=(20, 5))
        self.cb_supplier = ttk.Combobox(filter_bar, width=25)
        self.cb_supplier.pack(side="left", padx=5)
        self.cb_supplier.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
        tk.Label(filter_bar, text="Période:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=(15, 5))
        self.cb_period = ttk.Combobox(filter_bar, values=["Mois en cours", "Trimestre", "Année", "Tout"], width=15, state="readonly")
        self.cb_period.pack(side="left", padx=5); self.cb_period.set("Mois en cours")
        self.cb_period.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
        self.chk_exonere = tk.BooleanVar()
        tk.Checkbutton(filter_bar, text="Exonéré", variable=self.chk_exonere, bg="white", font=("Segoe UI", 9), command=self.load_data).pack(side="left", padx=15)

        # 3. High-Density Tax Grid
        grid_container = tk.Frame(main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(side="left", fill="both", expand=True)
        
        cols = ("Type de Taxe", "Assiette (Base)", "Taux (%)", "Montant Taxe", "Code Comptable", "Source Doc")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", selectmode="browse")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120, anchor="center")
        self.tree.column("Type de Taxe", width=180, anchor="w")
        self.tree.column("Source Doc", width=150)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 4. Action Sidebar
        self.sidebar = tk.Frame(main_layout, bg="#f5f6fa", width=220)
        self.sidebar.pack(side="right", fill="y", padx=(15, 0))
        
        tk.Label(self.sidebar, text="COMPTABILITÉ FISCALE", font=("Segoe UI", 9, "bold"), bg="#f5f6fa", fg="#7f8c8d").pack(anchor="w", pady=(0, 10))
        
        btns = [
            ("⚙️ Configurer Taux", "#34495e", self.config_rates),
            ("⚖️ Retenue à la Source", "#e67e22", self.apply_retenue),
            ("📊 Rapport Déclaration", "#2980b9", self.gen_report),
            ("🔄 Recalculer Tout", "#27ae60", self.load_data),
            ("🛡️ Vérifier Timbre", "#8e44ad", self.verify_stamps)
        ]
        
        for txt, col, cmd in btns:
            tk.Button(self.sidebar, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", pady=5, ipady=5)

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Determine which lines table to use
            lines_table = "purchase_lines"
            price_col = "price_unit"
            try:
                cursor.execute(f"SELECT 1 FROM {lines_table} LIMIT 1")
            except Exception:
                lines_table = "purchase_document_lines"
                price_col = "price_ht"

            # Populate supplier combobox if needed
            try:
                cursor.execute("SELECT DISTINCT tiers_name FROM purchase_documents WHERE tiers_name IS NOT NULL AND tiers_name != '' ORDER BY tiers_name")
                suppliers = ["Tous"] + [r[0] for r in cursor.fetchall()]
                self.cb_supplier['values'] = suppliers
                if not self.cb_supplier.get():
                    self.cb_supplier.set("Tous")
            except Exception as _db_err:
                print(f"[DB WARN] tax_audit_view.py:125: {_db_err}")

            # Check whether remise_percent column exists on lines_table
            cursor.execute(f"PRAGMA table_info({lines_table})")
            line_cols = {row[1] for row in cursor.fetchall()}
            if "remise_percent" in line_cols:
                net_line_expr = f"(L.quantity * L.{price_col} * (1.0 - COALESCE(L.remise_percent, 0) / 100.0))"
            elif "remise" in line_cols:
                net_line_expr = f"(L.quantity * L.{price_col} * (1.0 - COALESCE(L.remise, 0) / 100.0))"
            else:
                net_line_expr = f"(L.quantity * L.{price_col})"

            fodec_expr = f"CASE WHEN IFNULL(L.fodec_rate, 0) > 0 THEN ({net_line_expr} * L.fodec_rate / 100.0) ELSE 0 END" if "fodec_rate" in line_cols else "0"

            # Build dynamic filters
            where_clauses = ["D.status = 'Validé'"]
            params = []

            selected_supplier = self.cb_supplier.get().strip()
            if selected_supplier and selected_supplier != "Tous":
                where_clauses.append("D.tiers_name = ?")
                params.append(selected_supplier)

            period = self.cb_period.get()
            now = datetime.now()
            if period == "Mois en cours":
                where_clauses.append("substr(D.date, 1, 7) = ?")
                params.append(now.strftime("%Y-%m"))
            elif period == "Trimestre":
                q_start_month = ((now.month - 1) // 3) * 3 + 1
                q_start = f"{now.year}-{q_start_month:02d}-01"
                where_clauses.append("substr(D.date, 1, 10) >= ?")
                params.append(q_start)
            elif period == "Année":
                where_clauses.append("substr(D.date, 1, 4) = ?")
                params.append(str(now.year))

            if self.chk_exonere.get():
                where_clauses.append("CAST(REPLACE(COALESCE(CAST(L.tva_rate AS TEXT), '0'), '%', '') AS REAL) = 0")

            where_sql = " AND ".join(where_clauses)

            # Fetch detailed tax breakdown per document
            # We want to see: Invoice Ref | Tax Type (TVA 19%) | Base | Tax Amount
            query = f"""
                SELECT 
                    D.tiers_name, 
                    D.reference, 
                    D.date,
                    L.tva_rate,
                    SUM({net_line_expr}) as base_ht,
                    SUM({fodec_expr}) as fodec_val,
                    D.timbre_fiscal
                FROM {lines_table} L
                JOIN purchase_documents D ON L.doc_id = D.id
                WHERE {where_sql}
                GROUP BY D.id, L.tva_rate
                ORDER BY D.date DESC, D.reference
            """
            
            try:
                cursor.execute(query, params)
                rows = cursor.fetchall()
            except Exception as e:
                print(f"Query Error in Tax Audit: {e}")
                rows = []
            
            sum_ht = 0.0
            sum_tva = 0.0
            sum_spec = 0.0
            sum_net = 0.0
            
            # Track processed documents to avoid double-counting document-levl fees like Timbre
            processed_docs = set()

            for r in rows:
                tiers, ref, date, rate, base_ht, fodec, timbre = r
                
                # Rate normalization
                try: rate_val = float(str(rate).replace("%",""))
                except Exception: rate_val = 0.0
                
                # Calculate TVA for this block
                # Base TVA = HT + FODEC
                tva_base = base_ht + fodec
                tva_amount = tva_base * (rate_val / 100)
                
                # Insert TVA Row
                row_tag_1 = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(f"TVA {rate_val:.0f}%", f"{tva_base:.3f}", f"{rate_val:.2f}", f"{tva_amount:.3f}", "436600", f"{ref} ({tiers})"), tags=(row_tag_1,))
                
                # Insert FODEC Row (if exists)
                if fodec > 0:
                    row_tag_2 = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                    self.tree.insert("", "end", values=("FODEC", f"{base_ht:.3f}", "1.00", f"{fodec:.3f}", "436100", f"{ref} ({tiers})"), tags=(row_tag_2,))
                
                # Insert Timbre (Only once per document)
                doc_key = f"{ref}_{tiers}"
                timbre_amount = 0
                if timbre and timbre > 0 and doc_key not in processed_docs:
                    row_tag_3 = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                    self.tree.insert("", "end", values=("Timbre Fiscal", "N/A", "Fixed", f"{timbre:.3f}", "436300", f"{ref} ({tiers})"), tags=(row_tag_3,))
                    processed_docs.add(doc_key)
                    timbre_amount = timbre

                sum_ht += base_ht
                sum_tva += tva_amount
                sum_spec += fodec
                sum_net += (base_ht + fodec + tva_amount + timbre_amount)

            # Update Header Cards
            self.cards["ht"].config(text=f"{sum_ht:,.3f} DT")
            self.cards["tva"].config(text=f"{sum_tva:,.3f} DT")
            self.cards["spec"].config(text=f"{sum_spec:,.3f} DT")
            self.cards["net"].config(text=f"{sum_net:,.3f} DT")
            
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Tax Audit Error: {e}")
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def config_rates(self):
        """Simple rate configuration: 1%, 1.5%, 3%, 5%, 10%, 15%"""
        pop = tk.Toplevel(self.parent)
        pop.title("Configuration Taux RS")
        pop.geometry("300x400")
        tk.Label(pop, text="Taux Retenue à la Source", font=("Segoe UI", 10, "bold"), pady=10).pack()
        
        rates = ["0.5%", "1%", "1.5%", "3%", "5%", "10%", "15%"]
        for r in rates:
            f = tk.Frame(pop)
            f.pack(fill="x", padx=20, pady=2)
            tk.Label(f, text=r, font=("Segoe UI", 9)).pack(side="left")
            tk.Label(f, text="✅ Actif", fg="green", font=("Segoe UI", 8)).pack(side="right")
        
        tk.Button(pop, text="Fermer", command=pop.destroy, bg="#34495e", fg="white").pack(pady=20)

    def apply_retenue(self):
        """Generate RS certificate for selected row or via selection"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Attention", "Veuillez sélectionner une ligne d'impôt (TVA/FODEC) ou une facture source.")
            return
            
        vals = self.tree.item(sel[0])['values']
        ref_tiers = vals[5] # Source Doc column contains "REF (TIERS)"
        if "(" not in ref_tiers: return
        
        _rt_parts = ref_tiers.split(" (")
        ref = _rt_parts[0]
        tiers = _rt_parts[1].replace(")", "") if len(_rt_parts) > 1 else ""
        
        # Open RS Generation Modal
        from rs_certificate_generator import RSCertificateViewerWindow, RSCertificateGenerator
        
        # Find invoice details in DB
        conn = None
        try:
            conn = get_db_connection(); c = conn.cursor()
            c.execute("SELECT id, total_ttc, reference, tiers_name FROM purchase_documents WHERE reference = ?", (ref,))
            inv = c.fetchone()
            
            # Fetch supplier MF if exists
            c.execute("SELECT matricule_fiscal FROM fournisseurs WHERE raison_sociale = ?", (tiers,))
            mf_row = c.fetchone()
            mf = mf_row[0] if mf_row else ""
            conn.close()
            
            if not inv:
                messagebox.showerror("Erreur", "Facture source introuvable.")
                return
                
            # Ask for RS Rate
            pop = tk.Toplevel(self.parent)
            pop.title("Générer Certificat RS")
            pop.geometry("400x300")
            
            tk.Label(pop, text=f"Certificat pour: {ref}", font=("Segoe UI", 11, "bold"), pady=10).pack()
            tk.Label(pop, text=f"Montant TTC: {inv[1]:.3f} DT").pack()
            
            tk.Label(pop, text="Taux de Retenue:").pack(pady=(10, 0))
            cb_rate = ttk.Combobox(pop, values=["1.5%", "1%", "5%", "10%", "15%"], state="readonly")
            cb_rate.set("1.5%")
            cb_rate.pack()
            
            def do_gen():
                rate_str = cb_rate.get().replace("%", "")
                rate_val = float(rate_str) / 100
                rs_amt = inv[1] * rate_val
                
                test_data = {
                    'invoice_number': inv[2],
                    'invoice_id': inv[0],
                    'supplier_name': tiers,
                    'supplier_mf': mf,
                    'rs_amount': rs_amt,
                    'rs_rate': rate_val,
                    'base_amount': inv[1]
                }
                
                gen = RSCertificateGenerator()
                cert_num = gen.generate_certificate(test_data)
                
                # Audit Log
                try:
                    from database import log_audit_event
                    log_audit_event("RS_CERT_CREATED", "rs_certificates", cert_num, "Admin", 
                                   f"Certificat RS {cert_num} généré pour {tiers} (Facture {ref}).")
                except Exception as _err:
                    print(f"[WARN] tax_audit_view.py:333: {_err}")
                
                pop.destroy()
                
                if messagebox.askyesno("Succès", f"Certificat {cert_num} généré.\nVisualiser le certificat?"):
                    RSCertificateViewerWindow(self.parent, cert_num)
            
            tk.Button(pop, text="Générer Certificat", bg="#27ae60", fg="white", command=do_gen, pady=8).pack(fill="x", padx=40, pady=20)
            
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def gen_report(self):
        """Export tax grid to HTML/Print"""
        try:
            from print_utils import print_treeview
            print_treeview(self.tree, title=f"Audit des Taxes - {datetime.now().strftime('%d/%m/%Y')}")
        except Exception as e:
            messagebox.showerror("Erreur", f"Échec de l'impression: {e}")

    def verify_stamps(self):
        """Check for invoices missing the 1.000 DT fiscal stamp (if applicable)"""
        # Logic: TTC > 0 usually should have a stamp in retail/B2B
        # Search for doc keys with total_ttc > 0 and timbre_fiscal = 0
        conn = None
        try:
            conn = get_db_connection(); c = conn.cursor()
            c.execute("SELECT reference, tiers_name, total_ttc FROM purchase_documents WHERE status='Validé' AND (timbre_fiscal IS NULL OR timbre_fiscal = 0)")
            missing = c.fetchall()
            conn.close()
            
            if missing:
                msg = f"Audite terminé. {len(missing)} factures n'ont pas de timbre fiscal:\n\n"
                for m in missing[:10]:
                    msg += f"- {m[0]} ({m[1]}): {m[2]:.3f} DT\n"
                if len(missing) > 10: msg += "..."
                messagebox.showwarning("Audit Timbre", msg)
            else:
                messagebox.showinfo("Audit Timbre", "Tous les documents validés contiennent un timbre fiscal.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
