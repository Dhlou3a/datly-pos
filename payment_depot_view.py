import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class PaymentDepotView:
    def __init__(self, parent_frame):
        self.parent = parent_frame
        self.setup_styles()
        self.create_layout()
        self.refresh_all()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.parent)

    def create_layout(self):
        # Header
        header = tk.Frame(self.parent, bg="white", padx=20, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="💰 Règlements & Banque", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(side="left")

        # KPI Cards
        kpi_frame = tk.Frame(self.parent, bg="white", padx=20, pady=5)
        kpi_frame.pack(fill="x")
        
        self.kpi_checks = self.create_kpi(kpi_frame, "🏦 Encours Chèques", "0.000", "#3498db")
        self.kpi_traites = self.create_kpi(kpi_frame, "📄 Encours Traites", "0.000", "#8e44ad")
        self.kpi_bank = self.create_kpi(kpi_frame, "🏛️ Position Bancaire", "0.000", "#27ae60")

        # Main Body (Content + Sidebar)
        main_body = tk.Frame(self.parent, bg="white")
        main_body.pack(fill="both", expand=True, padx=20, pady=10)

        # Content (Table)
        self.content_frame = tk.Frame(main_body, bg="white")
        self.content_frame.pack(side="left", fill="both", expand=True)
        
        # Action Sidebar
        sidebar = tk.Frame(main_body, bg="#f8f9fa", width=220, padx=10, pady=10, relief="solid", bd=1)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="COMMANDES", font=("Segoe UI", 10, "bold"), bg="#f8f9fa", fg="#7f8c8d").pack(pady=(0, 15))

        actions = [
            ("➕ Nouveau Règlement", "#27ae60", self.open_new_payment),
            ("🖨️ Imprimer Quittance", "#34495e", self.print_quittance),
            ("🔗 Lier à une Facture", "#2980b9", self.link_to_invoice),
            ("🏦 Verser en Banque", "#2ecc71", self.open_bank_deposit),
            ("🔄 Annuler / Retour", "#e74c3c", self.reversal_entry),
            ("📜 Historique Complet", "#95a5a6", self.show_history),
        ]

        for txt, col, cmd in actions:
            btn = tk.Button(sidebar, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), 
                            relief="flat", pady=8, cursor="hand2", command=cmd)
            btn.pack(fill="x", pady=4)

        # Table
        cols = ("ID", "Date", "Partenaire", "Mode", "Référence", "Échéance", "Montant", "Statut")
        self.tree = ttk.Treeview(self.content_frame, columns=cols, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=100)
        
        self.tree.pack(fill="both", expand=True)

    def create_kpi(self, parent, title, value, color):
        f = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=15, pady=10)
        f.pack(side="left", fill="x", expand=True, padx=5)
        tk.Label(f, text=title, font=("Segoe UI", 9), fg="#95a5a6", bg="white").pack(anchor="w")
        lbl = tk.Label(f, text=f"{value} DT", font=("Segoe UI", 14, "bold"), fg=color, bg="white")
        lbl.pack(anchor="w")
        f.lbl_val = lbl
        return f

    def refresh_all(self):
        # Refresh tree and KPIs
        self.load_payments()
        self.update_kpis()

    def update_kpis(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Encours Chèques (Status 'En attente' from checks table)
            cursor.execute("SELECT SUM(montant) FROM cheques WHERE etat='En attente'")
            res = cursor.fetchone()
            val_checks = res[0] if res and res[0] else 0.0
            
            # Encours Traites (from payments where mode='Traite' ?) 
            # Simplified: just showing sum of payments "Traite" for now as there is no specific traites table yet
            cursor.execute("SELECT SUM(amount) FROM payments WHERE payment_mode='Traite'")
            res = cursor.fetchone()
            val_traites = res[0] if res and res[0] else 0.0
            
            # Bank Position (from bank_statements or simple aggregation?)
            # Let's mock bank for now or use 0 as we don't have bank module fully
            val_bank = 0.0
            
            self.kpi_checks.lbl_val.config(text=f"{val_checks:,.3f} DT")
            self.kpi_traites.lbl_val.config(text=f"{val_traites:,.3f} DT")
            self.kpi_bank.lbl_val.config(text=f"{val_bank:,.3f} DT")
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] payment_depot_view.py:113: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def load_payments(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Join with clients/suppliers to get names if needed, or just specific queries
            # For simplicity, we just list raw payments
            cursor.execute("SELECT id, payment_date, entity_id, payment_type, payment_mode, reference, payment_date, amount, status FROM payments ORDER BY payment_date DESC LIMIT 50")
            rows = cursor.fetchall()
            
            for r in rows:
                pid, date, eid, ptype, mode, ref, due_date, amt, status = r
                
                # Fetch Name
                entity_name = "Inconnu"
                if ptype == 'client':
                    cursor.execute("SELECT nom FROM clients WHERE id=?", (eid,))
                    row = cursor.fetchone()
                    if row: entity_name = row[0]
                elif ptype == 'supplier':
                    cursor.execute("SELECT raison_sociale FROM fournisseurs WHERE id=?", (eid,))
                    row = cursor.fetchone()
                    if row: entity_name = row[0]
                
                tag = 'evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow'
                self.tree.insert("", "end", values=(pid, date, entity_name, mode, ref, due_date or "-", f"{amt:,.3f}", status), tags=(tag,))
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] payment_depot_view.py:143: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def open_new_payment(self):
        top = tk.Toplevel(self.parent)
        self.top = top
        top.title("Nouveau Règlement")
        top.geometry("600x500")
        top.configure(bg="#f1f2f6")

        # Top Bar
        tk.Label(top, text="💵 Enregistrement de règlement", font=("Segoe UI", 12, "bold"), 
                 bg="#27ae60", fg="white", pady=10).pack(fill="x")

        form = tk.Frame(top, bg="white", padx=20, pady=20)
        form.pack(fill="both", expand=True, padx=10, pady=10)

        # Tab Selection (Simplified with buttons)
        tab_frame = tk.Frame(form, bg="white")
        tab_frame.pack(fill="x", pady=(0, 15))
        
        self.pay_mode = tk.StringVar(value="Espèce")
        modes = [("💵 Espèce", "Espèce"), ("✍️ Chèque", "Chèque"), ("📄 Traite", "Traite"), ("🏦 Virement", "Virement")]
        
        for icon_txt, val in modes:
            tk.Radiobutton(tab_frame, text=icon_txt, variable=self.pay_mode, value=val, 
                           indicatoron=0, width=15, selectcolor="#2ecc71", font=("Segoe UI", 9, "bold")).pack(side="left", padx=2)

        # Common Fields
        fields_f = tk.Frame(form, bg="white")
        fields_f.pack(fill="both", expand=True)

        tk.Label(fields_f, text="Partenaire:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.ent_name = ttk.Combobox(fields_f, width=40)
        self.ent_name.grid(row=0, column=1, pady=5, padx=10)
        self.load_partners()
        
        tk.Label(fields_f, text="Montant (TND):", bg="white").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_amount = tk.Entry(fields_f, font=("Segoe UI", 11), width=20)
        self.ent_amount.grid(row=1, column=1, sticky="w", pady=5, padx=10)
        
        tk.Label(fields_f, text="N° Référence:", bg="white").grid(row=2, column=0, sticky="w", pady=5)
        self.ent_ref = tk.Entry(fields_f, font=("Segoe UI", 11), width=25)
        self.ent_ref.grid(row=2, column=1, sticky="w", pady=5, padx=10)
        
        # Timbre fiscal checkbox for cash
        self.timbre_var = tk.BooleanVar(value=True)
        self.chk_timbre = tk.Checkbutton(fields_f, text="Appliquer Timbre Fiscal (1.000 DT)", 
                                       variable=self.timbre_var, bg="white", font=("Segoe UI", 9))
        self.chk_timbre.grid(row=3, column=1, sticky="w", pady=10)
        
        tk.Button(top, text="💾 ENREGISTRER RÈGLEMENT", bg="#27ae60", fg="white", 
                  font=("Segoe UI", 10, "bold"), pady=12, relief="flat",
                  command=self.save_payment).pack(fill="x", side="bottom")

    def load_partners(self):
        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("SELECT nom FROM clients")
            cls = [f"CLIENT: {r[0]}" for r in c.fetchall()]
            c.execute("SELECT raison_sociale FROM fournisseurs")
            frs = [f"FRS: {r[0]}" for r in c.fetchall()]
            self.ent_name['values'] = cls + frs
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] payment_depot_view.py:208: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def save_payment(self):
        conn = None
        try:
            p_val = self.ent_name.get()
            amt = float((self.ent_amount.get() or "0").strip().replace(",", "."))
            mode = self.pay_mode.get()
            ref = self.ent_ref.get()
            
            if not p_val or amt <= 0:
                return messagebox.showerror("Erreur", "Veuillez remplir les champs obligatoires.", parent=self.top)
            
            # Apply Timbre Fiscal for Cash (Espèce)
            final_amt = amt
            if mode == "Espèce" and self.timbre_var.get():
                final_amt += 1.000
                
            conn = get_db_connection()
            c = conn.cursor()
            
            p_type = 'client' if p_val.startswith("CLIENT:") else 'supplier'
            p_name = p_val.split(": ", 1)[1] if ": " in p_val else p_val
            
            # Get internal ID
            if p_type == 'client':
                c.execute("SELECT id FROM clients WHERE nom=?", (p_name,))
            else:
                c.execute("SELECT id FROM fournisseurs WHERE raison_sociale=?", (p_name,))
            
            res = c.fetchone()
            if not res: 
                conn.close()
                return messagebox.showerror("Erreur", "Partenaire non trouvé.", parent=self.top)
            p_id = res[0]
            
            # Save Payment
            c.execute("""
                INSERT INTO payments (payment_type, entity_id, amount, payment_mode, reference, payment_date, status)
                VALUES (?, ?, ?, ?, ?, DATE('now'), 'Complété')
            """, (p_type, p_id, final_amt, mode, ref))
            
            # Update Balances (NULL-safe)
            table = "clients" if p_type == 'client' else "fournisseurs"
            c.execute(f"UPDATE {table} SET solde = COALESCE(solde, 0) - ? WHERE id=?", (final_amt, p_id))
            
            # Log to Caisse (for immediate payments)
            if mode not in ["Chèque", "Traite"]:
                c_type = 'expense' if p_type == 'supplier' else 'income'
                c_desc = f"Règlement {mode}: {p_name} (Ref: {ref})"
                c.execute("""INSERT INTO caisse (date, description, amount, type, payment_method) 
                             VALUES (DATE('now'), ?, ?, ?, ?)""", 
                             (c_desc, final_amt, c_type, mode))
            
            # If check, add to checks table
            if mode == "Chèque":
                c.execute("""
                    INSERT INTO cheques (numero, montant, client_name, client_id, type, etat, date_cheque)
                    VALUES (?, ?, ?, ?, ?, 'En attente', DATE('now'))
                """, (ref, final_amt, p_name if p_type=='client' else None, p_id if p_type=='client' else None, p_type))

            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", f"Règlement de {final_amt:,.3f} TND enregistré!", parent=self.top)
            self.refresh_all()
            self.top.destroy()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Échec de l'enregistrement: {e}", parent=self.top)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def print_quittance(self):
        """Generate a simple receipt for the selected payment"""
        sel = self.tree.selection()
        if not sel: return
        vals = self.tree.item(sel[0])['values']
        from print_utils import print_treeview
        # We can't easily print a single quittance with print_treeview designed for tables, 
        # but let's at least show the payment details in a mini-report
        messagebox.showinfo("Impression", f"Impression de quittance pour le règlement {vals[0]}...")

    def link_to_invoice(self):
        messagebox.showinfo("Info", "Lier un règlement à une facture (Lettrage automatique) en cours.")
        
    def open_bank_deposit(self):
        from gestion_encours import GestionEncoursWindow
        GestionEncoursWindow(self.parent)

    def reversal_entry(self):
        """Cancel a payment by creating a reversal entry (Counter-passation)"""
        sel = self.tree.selection()
        if not sel:
            return messagebox.showwarning("Attention", "Veuillez sélectionner un règlement à annuler.")
        
        vals = self.tree.item(sel[0])['values']
        p_id = vals[0]
        p_name = vals[2]
        mode = vals[3]
        amt_str = str(vals[6]).replace(",", "")
        amt = float(amt_str)
        
        if vals[7] == "Annulé":
            return messagebox.showerror("Erreur", "Ce règlement est déjà annulé.")

        if not messagebox.askyesno("Confirmation", f"Voulez-vous annuler le règlement N°{p_id} de {amt:.3f} DT de {p_name}?\nUne écriture d'annulation sera générée."):
            return
            
        conn = None
        try:
            conn = get_db_connection(); c = conn.cursor()
            
            # 1. Update original payment status atomically
            c.execute("UPDATE payments SET status = 'Annulé' WHERE id = ? AND COALESCE(status, '') != 'Annulé'", (p_id,))
            if c.rowcount != 1:
                conn.rollback()
                conn.close()
                return messagebox.showwarning("Attention", "Ce règlement est déjà annulé.")
            
            # 2. Re-adjust Partner Balance (NULL-safe)
            c.execute("SELECT payment_type, entity_id FROM payments WHERE id = ?", (p_id,))
            p_type, entity_id = c.fetchone()
            
            table = "clients" if p_type == 'client' else "fournisseurs"
            c.execute(f"UPDATE {table} SET solde = COALESCE(solde, 0) + ? WHERE id = ?", (amt, entity_id))
            
            # 3. Log to Caisse (Inverse entry)
            c_type = 'expense' if p_type == 'client' else 'income'
            c_desc = f"ANNULATION Règlement {p_id}: {p_name}"
            c.execute("INSERT INTO caisse (date, description, amount, type, payment_method) VALUES (?, ?, ?, ?, ?)",
                      (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), c_desc, amt, c_type, mode))
            conn.commit()
            conn.close()
            conn = None

            # 4. Audit Log AFTER commit to prevent SQLite write-lock deadlock
            from database import log_audit_event
            log_audit_event("PAYMENT_REVERSAL", "payments", p_id, "ADMIN", f"Annulation du règlement {p_id} de {amt:.3f} DT.")
            
            messagebox.showinfo("Succès", "Annulation effectuée et solde partenaire mis à jour.")
            self.refresh_all()
        except Exception as e:
            if conn is not None:
                try:
                    conn.rollback()
                    conn.close()
                except Exception:
                    pass
            messagebox.showerror("Erreur", f"Échec de l'annulation: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def show_history(self):
        self.load_payments()

    def open_scanner(self):
        messagebox.showwarning("Scanner", "Scanner de chèques non détecté.")
