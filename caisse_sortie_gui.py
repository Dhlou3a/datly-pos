import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import tkcalendar
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags

class BonSortieCaisseWindow:
    def __init__(self, parent, sortie_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Bon de Sortie Caisse / Dépense")
        self.window.geometry("1100x850")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa") # Professional light gray
        self.sortie_id = sortie_id
        
        self.ensure_tables_exist()
        self.create_layout()
        
        if sortie_id:
            self.load_data(sortie_id)
        else:
            self.init_new()

    def ensure_tables_exist(self):
        # Initialisation déplacée vers database.py pour centralisation
        pass

    def create_layout(self):
        # 1. HEADER (Identity)
        header_frame = tk.Frame(self.window, bg="white", padx=20, pady=15, relief="raised", bd=1)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        # Left: Title & Logo placeholder
        tk.Label(header_frame, text="🧾 BON DE SORTIE CAISSE", font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white").grid(row=0, column=0, columnspan=2, sticky="w")
        
        # Grid Info
        fields = [
            ("Numéro:", "reference", 1, 0),
            ("Date:", "date", 1, 2),
            ("Caisse:", "caisse", 1, 4),
            ("Utilisateur:", "user", 2, 0),
            ("Statut:", "status", 2, 2),
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=2, padx=(0,5))
            if key == "status":
                self.lbl_status = tk.Label(header_frame, text="Brouillon", font=("Segoe UI", 9, "bold"), bg="#f1c40f", fg="white", padx=10, pady=2)
                self.lbl_status.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "caisse":
                self.cb_caisse = ttk.Combobox(header_frame, values=["Caisse Principale", "Caisse Secondaire"], state="readonly")
                self.cb_caisse.grid(row=r, column=c+1, sticky="w", padx=5)
                self.cb_caisse.set("Caisse Principale")
            elif key == "date":
                entry = tkcalendar.DateEntry(header_frame, width=18, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry

        # Beneficiary Section (Row 3)
        tk.Label(header_frame, text="Tiers / Bénéficiaire:", font=("Segoe UI", 9, "bold"), bg="white").grid(row=3, column=0, sticky="w", pady=10)
        self.entries['beneficiary'] = tk.Entry(header_frame, width=40, relief="solid", bd=1)
        self.entries['beneficiary'].grid(row=3, column=1, columnspan=2, sticky="w", padx=5)
        
        tk.Label(header_frame, text="Nature Opération:", font=("Segoe UI", 9, "bold"), bg="white").grid(row=3, column=3, sticky="e", padx=5)
        self.cb_nature = ttk.Combobox(header_frame, values=["Achat Comptant", "Dépense Générale", "Avance Fournisseur", "Avance Personnel", "Remboursement Client", "Autre"], state="readonly", width=25)
        self.cb_nature.grid(row=3, column=4, columnspan=2, sticky="w", padx=5)
        self.cb_nature.set("Dépense Générale")

        # 2. LINES TABLE
        table_frame = tk.Frame(self.window, bg="white", padx=10, pady=10, relief="flat")
        table_frame.pack(fill="both", expand=True, padx=10)
        
        # Toolbar
        toolbar = tk.Frame(table_frame, bg="white")
        toolbar.pack(fill="x", pady=(0, 5))
        tk.Button(toolbar, text="+ Ajouter Ligne", bg="#27ae60", fg="white", relief="flat", padx=10, command=self.add_line_dialog).pack(side="left")
        tk.Button(toolbar, text="- Supprimer", bg="#e74c3c", fg="white", relief="flat", padx=10, command=self.delete_line).pack(side="left", padx=5)

        table_container = tk.Frame(table_frame, bg="white")
        table_container.pack(fill="both", expand=True)

        cols = ("Compte", "Description", "Montant HT", "TVA %", "Montant TVA", "TTC", "Centre Coût")
        self.tree = ttk.Treeview(table_container, columns=cols, show="headings", height=8)
        
        for col in cols:
            self.tree.heading(col, text=col)
            width = 300 if col == "Description" else 100
            self.tree.column(col, width=width)
            
        self.tree.pack(fill="both", side="left", expand=True)
        apply_zebra_tags(self.tree)

        btn_del_cross = tk.Button(table_container, text="✖", bg="#c0392b", fg="white", font=("Segoe UI", 12, "bold"), 
                                 command=self.delete_line, width=3, relief="flat")
        btn_del_cross.pack(side="right", fill="y", padx=(2, 0))

        # 3. FOOTER (Fiscal & Totals)
        footer_frame = tk.Frame(self.window, bg="#ecf0f1", padx=10, pady=10)
        footer_frame.pack(fill="x", padx=10, pady=10)
        
        # Left: Payment & Accounting
        left_footer = tk.Frame(footer_frame, bg="#ecf0f1")
        left_footer.pack(side="left", fill="both", expand=True)
        
        # Payment Info
        tk.Label(left_footer, text="Règlement", font=("Segoe UI", 10, "bold"), bg="#ecf0f1").grid(row=0, column=0, sticky="w", pady=(0,5))
        tk.Label(left_footer, text="Mode:", bg="#ecf0f1").grid(row=1, column=0, sticky="w")
        self.cb_payment = ttk.Combobox(left_footer, values=["Espèces", "Chèque", "Virement"], width=15)
        self.cb_payment.grid(row=1, column=1, padx=5)
        self.cb_payment.set("Espèces")
        
        tk.Label(left_footer, text="N° Pièce:", bg="#ecf0f1").grid(row=2, column=0, sticky="w", pady=5)
        self.entries['cheque_num'] = tk.Entry(left_footer, width=17)
        self.entries['cheque_num'].grid(row=2, column=1, padx=5)

        # Accounting Info
        tk.Checkbutton(left_footer, text="Générer Écriture Comptable", bg="#ecf0f1").grid(row=3, column=0, columnspan=2, sticky="w", pady=(10,0))
        tk.Label(left_footer, text="Compte Ctrepartie:", bg="#ecf0f1").grid(row=4, column=0, sticky="w")
        self.entries['account_audit'] = tk.Entry(left_footer, width=17)
        self.entries['account_audit'].grid(row=4, column=1, padx=5)

        # Right: Totals
        right_footer = tk.Frame(footer_frame, bg="white", padx=20, pady=20, relief="solid", bd=1)
        right_footer.pack(side="right")
        
        self.lbl_ht = self.add_total_row(right_footer, "Total HT:", "0.000", 0)
        self.lbl_tva = self.add_total_row(right_footer, "Total TVA:", "0.000", 1)
        self.entry_timbre = self.add_input_row(right_footer, "Timbre Fiscal:", "1.000", 2)
        
        # RS Section
        tk.Label(right_footer, text="Retenue Source (%):", bg="white").grid(row=3, column=0, sticky="w")
        self.cb_rs_rate = ttk.Combobox(right_footer, values=["0", "1", "1.5", "5", "10", "15"], width=10)
        self.cb_rs_rate.set("0")
        self.cb_rs_rate.grid(row=3, column=1, pady=2)
        self.cb_rs_rate.bind("<<ComboboxSelected>>", lambda e: self.recalculate_totals())

        self.lbl_rs_amt = self.add_total_row(right_footer, "Montant R.S:", "0.000", 4)
        
        tk.Frame(right_footer, height=2, bg="#2c3e50").grid(row=5, column=0, columnspan=2, sticky="ew", pady=10)
        
        tk.Label(right_footer, text="NET À PAYER", font=("Segoe UI", 12, "bold"), bg="white", fg="#e74c3c").grid(row=6, column=0, sticky="w")
        self.lbl_net = tk.Label(right_footer, text="0.000 DT", font=("Segoe UI", 14, "bold"), bg="white", fg="#e74c3c")
        self.lbl_net.grid(row=6, column=1, sticky="e")

        # 4. ACTION BAR
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        
        tk.Button(action_bar, text="Annuler", bg="#e74c3c", fg="white", font=("Segoe UI", 10), relief="flat", padx=20, command=self.window.destroy).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="💾 Enregistrer", bg="#3498db", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=self.save_draft).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="✅ Valider & Payer", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=self.validate_payment).pack(side="right", padx=10, pady=10)
        
        # Consistent Buttons
        tk.Button(action_bar, text="📎 Joindre", bg="#7f8c8d", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=15, command=lambda: messagebox.showinfo("Info", "Joindre Fichier...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="🖨 Imprimer", bg="#f39c12", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=lambda: messagebox.showinfo("Info", "Impression...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="📒 Compta", bg="#8e44ad", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=10, command=lambda: messagebox.showinfo("Info", "Génération Écriture Comptable...")).pack(side="right", padx=10, pady=10)

    def add_total_row(self, parent, label, value, r):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=value, font=("Segoe UI", 10, "bold"), bg="white")
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def add_input_row(self, parent, label, default, r):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white").grid(row=r, column=0, sticky="w", pady=2)
        ent = tk.Entry(parent, width=10, justify="right")
        ent.insert(0, default)
        ent.grid(row=r, column=1, sticky="e", pady=2)
        ent.bind('<KeyRelease>', lambda e: self.recalculate_totals())
        return ent

    def init_new(self):
        self.entries['reference'].insert(0, f"BS-{datetime.now().strftime('%Y%m%d-%H%M')}")
        # DateEntry automatically sets today
        self.entries['user'].insert(0, "Admin") # Should fetch current user

    def add_line_dialog(self):
        # Professional Dialog for new line
        d = tk.Toplevel(self.window)
        d.title("Ajouter Ligne de Dépense")
        d.geometry("500x400")
        d.transient(self.window)
        d.grab_set()
        
        fields = {}
        row = 0
        def add_field(label, var_name):
            nonlocal row
            tk.Label(d, text=label).grid(row=row, column=0, padx=20, pady=10, sticky="w")
            e = tk.Entry(d, width=30)
            e.grid(row=row, column=1, padx=20, pady=10)
            fields[var_name] = e
            row += 1
            
        add_field("Description / Motif:", "desc")
        add_field("Montant HT:", "ht")
        
        tk.Label(d, text="Taux TVA (%):").grid(row=row, column=0, padx=20, pady=10, sticky="w")
        cb_tva = ttk.Combobox(d, values=["0", "7", "13", "19"], width=27)
        cb_tva.set("19")
        cb_tva.grid(row=row, column=1, padx=20, pady=10)
        row += 1
        
        add_field("Compte Comptable:", "account")
        add_field("Centre de Coût:", "center")
        
        def confirm():
            try:
                ht = float((fields['ht'].get() or "0").strip().replace(",", "."))
                tva_rate = float((cb_tva.get() or "0").strip().replace(",", "."))
                tva_amt = ht * (tva_rate / 100)
                ttc = ht + tva_amt
                
                self.tree.insert("", "end", values=(
                    fields['account'].get(),
                    fields['desc'].get(),
                    f"{ht:.3f}",
                    f"{tva_rate:.0f}%",
                    f"{tva_amt:.3f}",
                    f"{ttc:.3f}",
                    f"{ttc:.3f}",
                    fields['center'].get()
                ), tags=('evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow',))
                self.recalculate_totals()
                d.destroy()
            except ValueError:
                messagebox.showerror("Erreur", "Montant invalide")
                
        tk.Button(d, text="Ajouter", bg="#27ae60", fg="white", command=confirm, width=20).grid(row=row, column=1, pady=20)

    def delete_line(self):
        sel = self.tree.selection()
        if not sel:
            return
            
        vals = self.tree.item(sel[0], "values")
        if not messagebox.askyesno("Supprimer Ligne", f"Voulez-vous supprimer l'élément '{vals[1]}' ?", parent=self.window):
            return
            
        self.tree.delete(sel)
        self.recalculate_totals()

    def recalculate_totals(self):
        total_ht = 0
        total_tva = 0
        
        for item in self.tree.get_children():
            vals = self.tree.item(item, 'values')
            total_ht += float(str(vals[2] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            total_tva += float(str(vals[4] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            
        try: timbre = float((self.entry_timbre.get() or "0").strip().replace(",", "."))
        except Exception: timbre = 0
        
        ttc = total_ht + total_tva + timbre
        
        # RS Calculation
        try: rs_rate = float((self.cb_rs_rate.get() or "0").strip().replace(",", "."))
        except Exception: rs_rate = 0
        
        # RS is usually calculated on HT or TTC depending on the nature, but 
        # for standard services it's on the Gross Amount (usually HT for some, TTC for others).
        # In professional ERPs, it's often configured per nature. 
        # Here we'll use a standard RS on the BASE (HT).
        rs_amt = (total_ht) * (rs_rate / 100)
        
        net = ttc - rs_amt
        
        self.lbl_ht.config(text=f"{total_ht:.3f}")
        self.lbl_tva.config(text=f"{total_tva:.3f}")
        self.lbl_rs_amt.config(text=f"{rs_amt:.3f}")
        self.lbl_net.config(text=f"{net:.3f} DT")
        
        self.current_totals = {
            "ht": total_ht, "tva": total_tva, "ttc": ttc, 
            "timbre": timbre, "retenue": rs_amt, "net": net
        }

    def save_draft(self):
        self.save_to_db("Brouillon")

    def validate_payment(self):
        if messagebox.askyesno("Confirmation", "Valider cette dépense ?\nCela va déduire le montant net de la Caisse."):
            self.save_to_db("Validé")

    def save_to_db(self, status):
        # Implementation of full DB Save
        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()
            
            # 1. Header
            ref = self.entries['reference'].get()
            date = self.entries['date'].get()
            
            # Recalculate to be sure
            self.recalculate_totals()
            t = self.current_totals
            
            c.execute("""
                INSERT OR REPLACE INTO caisse_sorties 
                (reference, date_sortie, caisse_type, user_id, beneficiary, beneficiary_type,
                 nature, total_ht, total_tva, total_ttc, timbre, retenue, net_paye,
                 payment_mode, cheque_number, account_audit, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ref, date, self.cb_caisse.get(), 1, self.entries['beneficiary'].get(), "Tiers",
                self.cb_nature.get(), t['ht'], t['tva'], t['ttc'], t['timbre'], t['retenue'], t['net'],
                self.cb_payment.get(), self.entries['cheque_num'].get(), self.entries['account_audit'].get(), status
            ))
            
            sortie_id = c.lastrowid
            
            # 2. Lines
            c.execute("DELETE FROM caisse_sortie_lines WHERE sortie_id=?", (sortie_id,))
            for item in self.tree.get_children():
                v = self.tree.item(item, 'values')
                # ("Compte", "Description", "Montant HT", "TVA %", "Montant TVA", "TTC", "Centre Coût")
                ht = float(v[2])
                tva_r = float(v[3].replace('%', ''))
                tva_a = float(v[4])
                ttc = float(v[5])
                
                c.execute("""
                    INSERT INTO caisse_sortie_lines (sortie_id, account_code, description, amount_ht, tva_rate, tva_amount, amount_ttc, cost_center)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (sortie_id, v[0], v[1], ht, tva_r, tva_a, ttc, v[6]))
                
            # 3. Financial Impact (Only if Validated)
            if status == "Validé":
                # Check for existing transaction to avoid double counting?
                # Ideally, we should have a transaction_id link. For now, simple insert.
                
                amount = t['net']
                desc = f"Dépense: {ref} - {self.entries['beneficiary'].get()}"
                
                # We assume standard 'expense' type for Caisse
                c.execute("""
                    INSERT INTO caisse (date, description, amount, type, category, payment_method)
                    VALUES (?, ?, ?, 'expense', ?, ?)
                """, (date, desc, amount, self.cb_nature.get(), self.cb_payment.get()))
                
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", f"Bon de Sortie {status} enregistré avec succès!")
            if status == "Validé": self.window.destroy()
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def load_data(self, sortie_id):
        # TODO: Load logic
        pass
