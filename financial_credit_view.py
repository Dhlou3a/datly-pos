import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class FinancialCreditView:
    def __init__(self, parent):
        self.parent = parent
        self.current_avoir_id = None
        self.selected_supplier_id = None
        self.lines = [] # {description, base_ht, tva_rate, total_ttc}
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.setup_ui()
        self.load_history()

    def setup_ui(self):
        # Master Layout
        main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        main_layout.pack(fill="both", expand=True, padx=10, pady=10)

        # 1. Right Actions Panel
        right_panel = tk.Frame(main_layout, bg="#f1f2f6", width=220, relief="solid", bd=1)
        right_panel.pack(side="right", fill="y", padx=(10, 0))
        right_panel.pack_propagate(False)

        # 2. Left History Panel
        left_panel = tk.Frame(main_layout, bg="white", width=280, relief="solid", bd=1)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)

        # 3. Center Content
        center_panel = tk.Frame(main_layout, bg="#f5f6fa")
        center_panel.pack(side="left", fill="both", expand=True)

        # --- LEFT PANEL: HISTORY ---
        tk.Label(left_panel, text="📁 Historique Avoir Fin.", bg="#2c3e50", fg="white", font=("Segoe UI", 10, "bold"), pady=8).pack(fill="x")
        
        self.search_hist = tk.Entry(left_panel, bg="#ecf0f1", relief="flat")
        self.search_hist.pack(fill="x", padx=10, pady=10, ipady=3)
        self.search_hist.insert(0, "🔍 Rechercher...")

        self.tree_hist = ttk.Treeview(left_panel, columns=("Ref", "Mnt"), show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_hist)
        self.tree_hist.heading("Ref", text="Référence")
        self.tree_hist.heading("Mnt", text="Montant")
        self.tree_hist.column("Ref", width=150)
        self.tree_hist.column("Mnt", width=80, anchor="e")
        self.tree_hist.pack(fill="both", expand=True, padx=5, pady=5)
        self.tree_hist.bind("<<TreeviewSelect>>", self.on_history_select)

        # --- RIGHT PANEL: ACTIONS ---
        tk.Label(right_panel, text="FINANCE", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", fg="#7f8c8d", pady=15).pack(anchor="w", padx=15)
        
        btns = [
            ("➕ Nouvel Avoir", "#27ae60", self.reset_form),
            ("✅ Valider & Engager", "#2980b9", self.validate_avoir),
            ("🔗 Lier à Facture", "#34495e", self.link_invoice),
            ("SEPARATOR", None, None),
            ("📥 Verser Trésorerie", "#8e44ad", self.transfer_to_cash),
            ("🖨️ Imprimer Justif", "#34495e", self.print_voucher),
            ("📂 Pièce Jointe", "#f39c12", self.attach_document),
            ("SEPARATOR", None, None),
            ("🗑️ Supprimer", "#c0392b", self.delete_avoir)
        ]
        
        for txt, col, cmd in btns:
            if txt == "SEPARATOR":
                tk.Frame(right_panel, height=2, bg="#dcdde1").pack(fill="x", padx=10, pady=5)
            else:
                tk.Button(right_panel, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", padx=15, pady=5, ipady=4)

        # --- CENTER PANEL: FORM ---
        # Header Info Card
        header_card = tk.Frame(center_panel, bg="white", relief="solid", bd=1)
        header_card.pack(fill="x", padx=5, pady=0)
        
        tk.Label(header_card, text="AVOIR FINANCIER / RISTOURNE", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", padx=20, pady=15)
        
        form_grid = tk.Frame(header_card, bg="white", padx=20, pady=10)
        form_grid.pack(fill="x")

        # Column 1
        tk.Label(form_grid, text="Réf. Avoir (Interne):", bg="white", fg="gray").grid(row=0, column=0, sticky="w")
        self.entry_ref = tk.Entry(form_grid, width=20, font=("Segoe UI", 10, "bold"), bg="#ecf0f1", relief="flat")
        self.entry_ref.grid(row=1, column=0, sticky="w", pady=(0, 10), padx=(0, 20), ipady=3)

        tk.Label(form_grid, text="Réf. Document Fournisseur:", bg="white", fg="gray").grid(row=2, column=0, sticky="w")
        self.entry_supp_ref = tk.Entry(form_grid, width=20, bg="#ecf0f1", relief="flat")
        self.entry_supp_ref.grid(row=3, column=0, sticky="w", pady=(0, 10), padx=(0, 20), ipady=3)

        # Column 2
        tk.Label(form_grid, text="Fournisseur:", bg="white", fg="gray").grid(row=0, column=1, sticky="w")
        self.combo_supp = ttk.Combobox(form_grid, width=40, state="readonly")
        self.combo_supp.grid(row=1, column=1, sticky="w", pady=(0, 10), padx=(0, 20))
        self.combo_supp.bind("<<ComboboxSelected>>", self.on_supplier_selected)

        tk.Label(form_grid, text="Nature de l'avoir:", bg="white", fg="gray").grid(row=2, column=1, sticky="w")
        self.combo_nature = ttk.Combobox(form_grid, values=[
            "Ristourne de Fin d'Année", "Remise exceptionnelle", "Différence de prix", "Geste commercial"
        ], width=40, state="readonly")
        self.combo_nature.grid(row=3, column=1, sticky="w", pady=(0, 10), padx=(0, 20))
        self.combo_nature.current(0)

        # Debt Info Box
        self.info_frame = tk.Frame(form_grid, bg="#f8f9fa", relief="solid", bd=1, padx=15, pady=10)
        self.info_frame.grid(row=0, column=2, rowspan=4, sticky="nsew")
        
        tk.Label(self.info_frame, text="SOLDE ACTUEL", bg="#f8f9fa", font=("Segoe UI", 8, "bold"), fg="#7f8c8d").pack(anchor="w")
        self.lbl_solde = tk.Label(self.info_frame, text="0.000 TND", bg="#f8f9fa", font=("Segoe UI", 16, "bold"), fg="#c0392b")
        self.lbl_solde.pack(anchor="w")

        # Financial Grid
        grid_container = tk.Frame(center_panel, bg="white", relief="solid", bd=1)
        grid_container.pack(fill="both", expand=True, padx=5, pady=10)
        
        # Grid Header
        gh = tk.Frame(grid_container, bg="#34495e", height=30)
        gh.pack(fill="x")
        gh.pack_propagate(False)
        
        self.col_widths = [350, 120, 100, 120]
        headers = ["Libellé / Désignation", "Base H.T (TND)", "TVA (%)", "Montant TTC"]
        
        for h, w in zip(headers, self.col_widths):
            f = tk.Frame(gh, bg="#34495e", width=w)
            f.pack_propagate(False); f.pack(side="left", fill="y", padx=1)
            tk.Label(f, text=h, bg="#34495e", font=("Segoe UI", 8, "bold"), fg="white").pack(fill="both", expand=True)

        self.canvas = tk.Canvas(grid_container, bg="white")
        self.scroll = ttk.Scrollbar(grid_container, orient="vertical", command=self.canvas.yview)
        self.list_frame = tk.Frame(self.canvas, bg="white")
        
        self.list_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scroll.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")
        
        # Add first line by default
        self.add_line()
        
        # Footer Totals
        footer = tk.Frame(center_panel, bg="#2c3e50")
        footer.pack(fill="x", padx=5, pady=(0, 10))
        
        self.lbl_total = tk.Label(footer, text="TOTAL AVOIR : 0.000 TND", font=("Segoe UI", 12, "bold"), fg="#2ecc71", bg="#2c3e50", padx=20, pady=10)
        self.lbl_total.pack(side="right")

        self.load_suppliers()

    def load_suppliers(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, raison_sociale, solde FROM fournisseurs")
            self.suppliers = {row[1]: (row[0], row[2]) for row in cursor.fetchall()}
            self.combo_supp['values'] = list(self.suppliers.keys())
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] financial_credit_view.py:167: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def on_supplier_selected(self, event):
        name = self.combo_supp.get()
        if name in self.suppliers:
            sid, solde = self.suppliers[name]
            self.selected_supplier_id = sid
            self.lbl_solde.config(text=f"{solde:.3f} TND")

    def add_line(self):
        row = tk.Frame(self.list_frame, bg="white", height=32)
        row.pack(fill="x", pady=1)
        row.pack_propagate(False)
        
        v_desc = tk.StringVar()
        v_ht = tk.DoubleVar(value=0.0)
        v_tva = tk.StringVar(value="19%")
        v_ttc = tk.DoubleVar(value=0.0)

        # Libelle
        f1 = tk.Frame(row, width=self.col_widths[0], bg="white")
        f1.pack_propagate(False); f1.pack(side="left", padx=1)
        tk.Entry(f1, textvariable=v_desc, bg="#ecf0f1", relief="flat").pack(fill="both", expand=True, padx=2, pady=2)
        
        # HT
        f2 = tk.Frame(row, width=self.col_widths[1], bg="white")
        f2.pack_propagate(False); f2.pack(side="left", padx=1)
        e_ht = tk.Entry(f2, textvariable=v_ht, bg="#ecf0f1", relief="flat", justify="right")
        e_ht.pack(fill="both", expand=True, padx=2, pady=2)
        
        # TVA
        f3 = tk.Frame(row, width=self.col_widths[2], bg="white")
        f3.pack_propagate(False); f3.pack(side="left", padx=1)
        c_tva = ttk.Combobox(f3, textvariable=v_tva, values=["0%", "7%", "13%", "19%"], state="readonly")
        c_tva.pack(fill="both", expand=True, padx=2, pady=2)
        
        # TTC
        f4 = tk.Frame(row, width=self.col_widths[3], bg="white")
        f4.pack_propagate(False); f4.pack(side="left", padx=1)
        tk.Label(f4, textvariable=v_ttc, bg="white", fg="#27ae60", font=("Segoe UI", 9, "bold")).pack(fill="both", expand=True)

        def update_ttc(*args):
            try:
                rate = float(v_tva.get().replace("%", "")) / 100
                ttc = v_ht.get() * (1 + rate)
                v_ttc.set(round(ttc, 3))
                self.recalculate_totals()
            except Exception as _err:
                print(f"[WARN] financial_credit_view.py:215: {_err}")

        v_ht.trace_add("write", update_ttc)
        v_tva.trace_add("write", update_ttc)
        
        self.lines.append({"desc": v_desc, "ht": v_ht, "tva": v_tva, "ttc": v_ttc})

    def recalculate_totals(self):
        total = sum(l['ttc'].get() for l in self.lines)
        self.lbl_total.config(text=f"TOTAL AVOIR : {total:.3f} TND")

    def validate_avoir(self):
        if not self.selected_supplier_id:
            messagebox.showwarning("Incomplet", "Sélectionnez un fournisseur.")
            return
        
        total_ttc = sum(l['ttc'].get() for l in self.lines)
        if total_ttc <= 0:
            messagebox.showwarning("Incomplet", "Le montant doit être supérieur à 0.")
            return

        if not messagebox.askyesno("Confirmation", f"Valider cet avoir de {total_ttc:.3f} TND ?\nCeci réduira la dette fournisseur."):
            return

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            ref = self.entry_ref.get() or f"AV-FIN-{datetime.now().strftime('%y%m%d%H%M')}"
            
            # 1. Insert Avoir Header (with created_by for Audit)
            cursor.execute("""
                INSERT INTO purchase_documents (doc_type, reference, date, tiers_name, nature, total_ht, total_ttc, status, supplier_ref, created_by)
                VALUES ('avoir_financier', ?, ?, ?, ?, ?, ?, 'Validé', ?, ?)
            """, (ref, datetime.now().strftime("%Y-%m-%d"), self.combo_supp.get(), self.combo_nature.get(), total_ttc/1.19, total_ttc, self.entry_supp_ref.get(), "Admin-Manager"))
            
            # 2. Update Supplier Balance (Reduction of debt, NULL-safe)
            cursor.execute("UPDATE fournisseurs SET solde = COALESCE(solde, 0) - ? WHERE id = ?", (total_ttc, self.selected_supplier_id))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", f"Avoir {ref} validé (Auteur: Admin-Manager).")
            self.reset_form()
            self.load_history()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def reset_form(self):
        self.current_avoir_id = None
        self.selected_supplier_id = None
        self.entry_ref.delete(0, tk.END)
        self.entry_supp_ref.delete(0, tk.END)
        self.combo_supp.set("")
        self.lbl_solde.config(text="0.000 TND")
        for w in self.list_frame.winfo_children(): w.destroy()
        self.lines = []
        self.add_line()
        self.recalculate_totals()

    def load_history(self):
        for i in self.tree_hist.get_children(): self.tree_hist.delete(i)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, reference, total_ttc, tiers_name, status
                FROM purchase_documents
                WHERE doc_type IN ('avoir_financier', 'avoir', 'Avoir')
                ORDER BY id DESC
            """)
            for i, r in enumerate(cursor.fetchall()):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree_hist.insert("", "end",
                    values=(r[1] or "-", f"{abs(r[2]):.3f}"),
                    iid=str(r[0]), tags=(zebra_tag,))
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] financial_credit_view.py:291: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def on_history_select(self, event):
        sel = self.tree_hist.selection()
        if not sel: return
        self.current_avoir_id = int(sel[0])
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT reference, supplier_ref, tiers_name, nature, total_ttc, status FROM purchase_documents WHERE id = ?", (self.current_avoir_id,))
            row = cursor.fetchone()
            if row:
                self.reset_form()
                self.current_avoir_id = int(sel[0])
                self.entry_ref.insert(0, row[0])
                self.entry_supp_ref.insert(0, row[1])
                self.combo_supp.set(row[2])
                self.combo_nature.set(row[3])
                self.lbl_total.config(text=f"TOTAL AVOIR : {abs(row[4]):.3f} TND")
                # Load supplier balance
                self.on_supplier_selected(None)
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] financial_credit_view.py:314: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass


    def link_invoice(self):
        if not self.selected_supplier_id:
            messagebox.showwarning("Info", "Sélectionnez un fournisseur d'abord.")
            return
            
        top = tk.Toplevel(self.parent)
        top.title("Imputer sur Facture")
        top.geometry("500x350")
        
        tk.Label(top, text="Factures impayées", font=("Segoe UI", 10, "bold")).pack(pady=10)
        
        cols = ("Ref", "Date", "Montant", "Reste")
        tree = ttk.Treeview(top, columns=cols, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        for c in cols: tree.heading(c, text=c); tree.column(c, width=100)
        tree.pack(fill="both", expand=True, padx=10)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Find unpaid invoices for this supplier
            cursor.execute("""
                SELECT reference, date, total_ttc, (total_ttc - paid_amount) 
                FROM purchase_documents 
                WHERE tiers_name = ? AND (total_ttc - paid_amount) > 0 AND doc_type='facture'
            """, (self.combo_supp.get(),))
            for i, r in enumerate(cursor.fetchall()):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                tree.insert("", "end", values=(r[0], r[1], f"{float(r[2] or 0):.3f}", f"{float(r[3] or 0):.3f}"), tags=(zebra_tag,))
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] financial_credit_view.py:350: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        def confirm_imputation():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Info", "Sélectionnez une facture.")
                return
            
            # Use current_avoir_id or the one being created
            if not self.current_avoir_id:
                # If we are in the middle of a new form, we can't link until validated?
                # Or better: validation *then* link. 
                # Let's assume we can link a validated avoir fetched from history.
                messagebox.showinfo("Info", "Veuillez d'abord valider l'avoir ou en sélectionner un dans l'historique.")
                top.destroy()
                return

            tag, val_doc_ttc, val_doc_reste = tree.item(sel[0], "values")[0], float(tree.item(sel[0], "values")[2]), float(tree.item(sel[0], "values")[3])
            inv_ref = tree.item(sel[0], "values")[0]
            
            # Fetch Avoir amount and guard against double-imputation
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT total_ttc, status FROM purchase_documents WHERE id = ?", (self.current_avoir_id,))
                av_row = cursor.fetchone()
                if not av_row: 
                    return
                if av_row[1] in ('Imputé', 'Remboursé'):
                    messagebox.showwarning("Déjà Traité", f"Cet avoir a déjà été traité (statut: {av_row[1]}).")
                    return
                av_amount = abs(float(av_row[0] or 0))
                amount_to_impute = min(av_amount, val_doc_reste)
                
                # Update Avoir Status atomically first
                cursor.execute("""
                    UPDATE purchase_documents 
                    SET status = 'Imputé', nature = COALESCE(nature, '') || ' (Lié à ' || ? || ')' 
                    WHERE id = ? AND COALESCE(status, '') NOT IN ('Imputé', 'Remboursé')
                """, (inv_ref, self.current_avoir_id))
                if cursor.rowcount != 1:
                    conn.rollback()
                    messagebox.showwarning("Déjà Traité", "Cet avoir a déjà été imputé.")
                    return

                # Update Invoice
                cursor.execute("""
                    UPDATE purchase_documents 
                    SET paid_amount = COALESCE(paid_amount, 0) + ? 
                    WHERE reference = ? AND LOWER(doc_type)='facture'
                """, (amount_to_impute, inv_ref))
                
                conn.commit()
                messagebox.showinfo("Succès", f"Montant de {amount_to_impute:.3f} TND imputé sur la facture {inv_ref}.")
                top.destroy()
                self.load_history()
            except Exception as e:
                if conn:
                    conn.rollback()
                messagebox.showerror("Erreur", str(e))
            finally:
                if conn:
                    conn.close()

        tk.Button(top, text="IMPUTER SUR CETTE FACTURE", bg="#34495e", fg="white", font=("Segoe UI", 9, "bold"), 
                  command=confirm_imputation).pack(pady=10, ipady=5, fill="x", padx=20)

    def transfer_to_cash(self):
        total_ttc = sum(l['ttc'].get() for l in self.lines)
        if total_ttc <= 0: return
        
        if messagebox.askyesno("Trésorerie", f"Enregistrer un remboursement direct de {total_ttc:.3f} TND en Caisse ?"):
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                if self.current_avoir_id:
                    cursor.execute(
                        "UPDATE purchase_documents SET status = 'Remboursé' WHERE id = ? AND COALESCE(status, '') NOT IN ('Imputé', 'Remboursé')",
                        (self.current_avoir_id,)
                    )
                    if cursor.rowcount != 1:
                        messagebox.showwarning("Déjà Traité", "Cet avoir a déjà été remboursé ou imputé.")
                        return
                cursor.execute("""
                    INSERT INTO caisse (date, type, description, amount, partner, category, payment_method, reference)
                    VALUES (?, 'income', ?, ?, ?, 'Remboursement Fournisseur', 'Espèce', ?)
                """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), f"Remboursement Avoir {self.entry_ref.get()}", total_ttc, self.combo_supp.get(), self.entry_ref.get()))
                cursor.execute("UPDATE fournisseurs SET solde = COALESCE(solde, 0) - ? WHERE raison_sociale = ?", (total_ttc, self.combo_supp.get()))
                conn.commit()
                messagebox.showinfo("Trésorerie", "Entrée de caisse effectuée avec succès.")
            except Exception as e:
                if conn:
                    conn.rollback()
                messagebox.showerror("Error", str(e))
            finally:
                if conn:
                    conn.close()

    def print_voucher(self):
        if not self.current_avoir_id:
            messagebox.showinfo("Info", "Sélectionnez un avoir à imprimer.")
            return
            
        from purchase_report_gen import show_print_preview
        
        # Fetch Data
        data = {
            'header': {
                'Type': 'AVOIR FINANCIER',
                'Référence': self.entry_ref.get(),
                'Fournisseur': self.combo_supp.get(),
                'Nature': self.combo_nature.get(),
                'Date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            },
            'table': {
                'cols': ["Libellé / Désignation", "Base H.T", "TVA", "Montant TTC"],
                'rows': [[l['desc'].get(), f"{l['ht'].get():.3f}", l['tva'].get(), f"{l['ttc'].get():.3f}"] for l in self.lines]
            },
            'footer': {
                'TOTAL AVOIR TTC': self.lbl_total.cget("text").split(":")[-1].strip()
            }
        }
        show_print_preview(f"Avoir Financier - {self.entry_ref.get()}", data)

    def attach_document(self):
        filedialog.askopenfilename()

    def delete_avoir(self):
        if not self.current_avoir_id:
            messagebox.showinfo("Info", "Sélectionnez un avoir à supprimer dans l'historique.")
            return

        if not messagebox.askyesno("Attention", "Voulez-vous vraiment supprimer cet avoir ? Cette action est irréversible."):
            return

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Fetch status first
            cursor.execute("SELECT status, total_ttc, tiers_name FROM purchase_documents WHERE id = ?", (self.current_avoir_id,))
            row = cursor.fetchone()
            if not row:
                conn.close()
                return
            
            status, ttc, tname = row[0], row[1], row[2]
            
            if status == "Validé" or status == "Imputé":
                if messagebox.askyesno("Comptabilité", "Ce document est validé. Supprimer annulera l'impact sur le solde fournisseur. Continuer?"):
                    cursor.execute("UPDATE fournisseurs SET solde = COALESCE(solde, 0) + ? WHERE raison_sociale = ?", (abs(ttc), tname))
                else:
                    conn.close(); return

            cursor.execute("DELETE FROM purchase_documents WHERE id = ?", (self.current_avoir_id,))
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", "Document supprimé.")
            self.reset_form()
            self.load_history()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
