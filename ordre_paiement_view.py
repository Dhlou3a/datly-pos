import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
import tkcalendar

class OrdrePaiementView:
    def __init__(self, parent):
        self.parent = parent
        self.conn = None
        self.documents = []
        self.current_op_id = None
        
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_list()

    def setup_ui(self):
        # 1. Main Container
        main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        main_layout.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 2. Right Actions Panel
        right_panel = tk.Frame(main_layout, bg="#f1f2f6", width=200, relief="solid", bd=1)
        right_panel.pack(side="right", fill="y", padx=(10, 0))
        right_panel.pack_propagate(False)
        
        # 3. Left List Panel
        left_frame = tk.Frame(main_layout, bg="white", width=320, relief="solid", bd=1)
        left_frame.pack(side="left", fill="y", padx=(0, 10))
        left_frame.pack_propagate(False)
        
        # 4. Center Form Panel
        center_frame = tk.Frame(main_layout, bg="#f5f6fa")
        center_frame.pack(side="left", fill="both", expand=True)
        
        # === LEFT PANEL CONTENT ===
        header_l = tk.Frame(left_frame, bg="#34495e", height=40)
        header_l.pack(fill="x")
        header_l.pack_propagate(False)
        tk.Label(header_l, text="🗂 Historique O.P", bg="#34495e", fg="white", font=("Segoe UI", 11, "bold")).place(relx=0.5, rely=0.5, anchor="center")
        
        filter_box = tk.Frame(left_frame, bg="#ecf0f1", pady=5, padx=5)
        filter_box.pack(fill="x")
        
        self.entry_search = tk.Entry(filter_box, bg="white", relief="flat", font=("Segoe UI", 10))
        self.entry_search.pack(fill="x", ipady=4)
        self.entry_search.insert(0, "🔍 Rechercher O.P...")
        self.entry_search.bind("<KeyRelease>", self.on_search)
        self.entry_search.bind("<FocusIn>", lambda e: self.entry_search.delete(0, tk.END) if "Rechercher" in self.entry_search.get() else None)
        
        # Treeview
        cols = ("Num", "Date", "Montant", "Status")
        self.tree = ttk.Treeview(left_frame, columns=cols, show="headings", selectmode="browse")
        sb = ttk.Scrollbar(left_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        
        self.tree.heading("Num", text="N° Dossier")
        self.tree.heading("Date", text="Date")
        self.tree.heading("Montant", text="Mnt (TND)")
        self.tree.heading("Status", text="Etat")
        self.tree.column("Num", width=90); self.tree.column("Date", width=70)
        self.tree.column("Montant", width=80, anchor="e"); self.tree.column("Status", width=60, anchor="center")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # === RIGHT PANEL CONTENT ===
        tk.Label(right_panel, text="ACTIONS & OUTILS", font=("Segoe UI", 11, "bold"), bg="#f1f2f6", fg="#7f8c8d", pady=15).pack(anchor="w", padx=15)
        
        btns = [
             ("➕ Nouvel Ordre", "#2ecc71", self.new_order),
             ("💾 Enregistrer", "#3498db", self.save_order),
             ("✅ Valider & Signer", "#27ae60", self.sign_order),
             ("SEPARATOR", None, None),
             ("🖨️ Imprimer O.P", "#34495e", self.print_op),
             ("🏦 Générer Virement", "#9b59b6", lambda: messagebox.showinfo("Info", "Génération banque...")),
             ("📂 Pièces Jointes", "#f39c12", self.attach_file),
             ("SEPARATOR", None, None),
             ("🗑️ Supprimer", "#c0392b", self.delete_order),
        ]
        for txt, col, cmd in btns:
            if txt == "SEPARATOR":
                tk.Frame(right_panel, height=2, bg="#dcdde1").pack(fill="x", padx=10, pady=5)
            else:
                tk.Button(right_panel, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", padx=10, pady=4, ipady=3)
        
        b_frame = tk.Frame(right_panel, bg="white", relief="solid", bd=1, padx=10, pady=10)
        b_frame.pack(side="bottom", fill="x", padx=10, pady=20)
        tk.Label(b_frame, text="💰 BUDGET MENSUEL", font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w")
        tk.Label(b_frame, text="24,500.000 TND", font=("Segoe UI", 10, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", pady=(2,5))
        ttk.Progressbar(b_frame, value=65, length=100).pack(fill="x")
        tk.Label(b_frame, text="65% Consommé", font=("Segoe UI", 7), bg="white", fg="gray").pack(anchor="e")

        # === CENTER FORM CONTENT ===
        head_card = tk.Frame(center_frame, bg="white", relief="solid", bd=1)
        head_card.pack(fill="x", padx=5, pady=0)
        h_title = tk.Frame(head_card, bg="white", pady=15, padx=20); h_title.pack(fill="x")
        tk.Label(h_title, text="ORDRE DE PAIEMENT", font=("Segoe UI", 18, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        self.lbl_status = tk.Label(h_title, text="BROUILLON", font=("Segoe UI", 9, "bold"), bg="#95a5a6", fg="white", padx=15, pady=5)
        self.lbl_status.pack(side="right")
        
        info_grid = tk.Frame(head_card, bg="white", padx=20, pady=10); info_grid.pack(fill="x")
        def add_field(parent, label, r, c, width=15, color="#ecf0f1", highlight=False, is_date=False):
            tk.Label(parent, text=label, bg="white", fg="#7f8c8d", font=("Segoe UI", 9)).grid(row=r, column=c, sticky="w")
            if is_date:
                e = tkcalendar.DateEntry(parent, width=width, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
            else:
                e = tk.Entry(parent, width=width, bg=color, relief="flat", font=("Segoe UI", 10, "bold" if highlight else "normal"))
            e.grid(row=r+1, column=c, sticky="w", padx=(0, 20), pady=(0, 10), ipady=3)
            return e

        self.entry_num = add_field(info_grid, "N° Dossier", 0, 0, width=20, highlight=True)
        self.entry_date = add_field(info_grid, "Date Émission", 0, 1, is_date=True)
        self.entry_target = add_field(info_grid, "Date Exécution", 0, 2, is_date=True)
        
        ben_card = tk.Frame(center_frame, bg="white", relief="solid", bd=1, pady=10)
        ben_card.pack(fill="x", padx=5, pady=10)
        tk.Label(ben_card, text="👤 BÉNÉFICIAIRE", bg="#f1f2f6", font=("Segoe UI", 10, "bold"), anchor="w", padx=10).pack(fill="x")
        b_body = tk.Frame(ben_card, bg="white", padx=20, pady=10); b_body.pack(fill="x")
        self.combo_type = ttk.Combobox(b_body, values=["Fournisseur", "Employé"], width=15, state="readonly"); self.combo_type.pack(side="left"); self.combo_type.current(0)
        self.combo_ben = ttk.Combobox(b_body, width=40); self.combo_ben.pack(side="left", padx=10, fill="x", expand=True)
        self.combo_ben.bind("<<ComboboxSelected>>", self.on_ben_change)
        
        r_bank = tk.Frame(b_body, bg="white", pady=10); r_bank.pack(fill="x")
        self.entry_bank = add_field(r_bank, "Banque", 0, 0, width=30)
        self.entry_rib = add_field(r_bank, "RIB", 0, 1, width=30)

        fin_card = tk.Frame(center_frame, bg="white", relief="solid", bd=1, pady=10)
        fin_card.pack(fill="x", padx=5)
        tk.Label(fin_card, text="💳 DÉTAILS FINANCIERS", bg="#f1f2f6", font=("Segoe UI", 10, "bold"), anchor="w", padx=10).pack(fill="x")
        f_body = tk.Frame(fin_card, bg="white", padx=20, pady=10); f_body.pack(fill="x")
        tk.Label(f_body, text="Montant (TND):", bg="white").pack(side="left")
        self.entry_amt = tk.Entry(f_body, font=("Segoe UI", 16, "bold"), width=15, fg="#c0392b", justify="right", bg="#f5f6fa")
        self.entry_amt.pack(side="left", padx=10)
        self.entry_amt.bind("<KeyRelease>", self.update_text_amount)
        self.lbl_text_amt = tk.Label(f_body, text="---", font=("Segoe UI", 9, "italic"), bg="white", fg="gray")
        self.lbl_text_amt.pack(side="left", padx=10)
        
        tk.Label(f_body, text="\nMotif:", bg="white").pack(anchor="w")
        self.entry_motif = tk.Entry(f_body, bg="#ecf0f1", font=("Segoe UI", 10)); self.entry_motif.pack(fill="x")

    def on_search(self, event):
        q = self.entry_search.get().lower()
        if "rechercher" in q: return
        for i in self.tree.get_children(): self.tree.delete(i)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, op_number, creation_date, amount, status FROM payment_orders WHERE LOWER(op_number) LIKE ? OR LOWER(beneficiary_name) LIKE ?", (f"%{q}%", f"%{q}%"))
            for i, r in enumerate(cursor.fetchall()):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(r[1], r[2], f"{float(r[3] or 0):.3f}", r[4]), iid=str(r[0]), tags=(zebra_tag,))
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] ordre_paiement_view.py:165: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def load_list(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, op_number, creation_date, amount, status FROM payment_orders ORDER BY id DESC")
            for i, r in enumerate(cursor.fetchall()):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(r[1], r[2], f"{float(r[3] or 0):.3f}", r[4]), iid=str(r[0]), tags=(zebra_tag,))
            cursor.execute("SELECT raison_sociale FROM fournisseurs")
            self.combo_ben['values'] = [r[0] for r in cursor.fetchall()]
            if not self.tree.get_children():
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, count=15)
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] ordre_paiement_view.py:182: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def save_order(self):
        op_num = self.entry_num.get().strip()
        if not op_num:
            op_num = f"OP-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            self.entry_num.delete(0, "end")
            self.entry_num.insert(0, op_num)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            amt = float((self.entry_amt.get() or "0").strip().replace(",", "."))
            if self.current_op_id:
                cursor.execute("UPDATE payment_orders SET beneficiary_name=?, amount=?, purpose=?, rib=?, bank_name=?, status=? WHERE id=?",
                             (self.combo_ben.get(), amt, self.entry_motif.get(), self.entry_rib.get(), self.entry_bank.get(), "En Attente", self.current_op_id))
            else:
                cursor.execute("INSERT INTO payment_orders (op_number, beneficiary_name, amount, purpose, rib, bank_name, creation_date, status) VALUES (?,?,?,?,?,?,?,?)",
                             (op_num, self.combo_ben.get(), amt, self.entry_motif.get(), self.entry_rib.get(), self.entry_bank.get(), self.entry_date.get(), "En Attente"))
                self.current_op_id = cursor.lastrowid
            conn.commit(); conn.close()
            conn = None
            
            # Audit Log
            try:
                from database import log_audit_event
                action = "OP_UPDATED" if self.current_op_id else "OP_CREATED"
                log_audit_event(action, "payment_orders", self.current_op_id, "Admin", 
                               f"Ordre de Paiement {self.entry_num.get()} enregistré.")
            except Exception as _err:
                print(f"[WARN] ordre_paiement_view.py:207: {_err}")
            
            messagebox.showinfo("Succès", "Enregistré."); self.load_list(); self.update_status_ui("En Attente")
        except Exception as e: messagebox.showerror("Error", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def sign_order(self):
        if not self.current_op_id:
            messagebox.showwarning("Attention", "Veuillez d'abord enregistrer ou sélectionner un ordre.")
            return
            
        if self.lbl_status.cget("text") == "VALIDÉ":
            messagebox.showinfo("Info", "Cet ordre est déjà validé.")
            return

        if messagebox.askyesno("Confirmation", "Voulez-vous valider et signer cet ordre de paiement ?\nCette action est irréversible."):
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                # Mark payment order as Validé in DB to prevent double-signing / double-disbursement!
                cursor.execute("UPDATE payment_orders SET status = 'Validé' WHERE id = ?", (self.current_op_id,))
                # Insert into Caisse Ledger as a disbursement
                try:
                    # Get details again to be safe
                    cursor.execute("SELECT op_number, beneficiary_name, amount, purpose, bank_name FROM payment_orders WHERE id = ?", (self.current_op_id,))
                    op = cursor.fetchone()
                    if op:
                        op_num, ben, amt, motif, bank = op
                        cursor.execute("""
                            INSERT INTO caisse (date, description, amount, type, category, reference, partner, payment_method, status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 
                             f"O.P {op_num}: {motif}", 
                             amt, 'expense', 'Achat', op_num, ben, 'Virement', 'Validé'))
                except Exception as e:
                    print(f"Sync Caisse Error: {e}")

                conn.commit()
                conn.close()
                
                # Audit Log
                try:
                    from database import log_audit_event
                    log_audit_event("OP_SIGNED", "payment_orders", self.current_op_id, "Admin", 
                                   f"Ordre de Paiement {self.entry_num.get()} signé et validé.")
                except Exception as _err:
                    print(f"[WARN] ordre_paiement_view.py:250: {_err}")
                
                messagebox.showinfo("Succès", "Ordre validé avec succès.")
                self.load_list()
                self.update_status_ui("Validé")
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", str(e))
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

    def on_select(self, event):
        sel = self.tree.selection()
        if sel: self.load_op(int(sel[0]))

    def load_op(self, oid):
        conn = None
        try:
            conn = get_db_connection(); cursor = conn.cursor()
            cursor.execute("SELECT * FROM payment_orders WHERE id=?", (oid,)); r = cursor.fetchone()
            if r:
                self.current_op_id = oid
                self.entry_num.delete(0, tk.END); self.entry_num.insert(0, r[1])
                self.combo_ben.set(r[2] or ""); 
                # r[3] amount, r[4] purpose, r[5] rib, r[6] bank, r[7] creation, r[8] exec
                self.entry_amt.delete(0, tk.END); self.entry_amt.insert(0, f"{float(r[3] or 0):.3f}")
                self.entry_motif.delete(0, tk.END); self.entry_motif.insert(0, r[4] or "")
                self.entry_rib.delete(0, tk.END); self.entry_rib.insert(0, r[5] or "")
                self.entry_bank.delete(0, tk.END); self.entry_bank.insert(0, r[6] or "")
                self.entry_date.set_date(r[7])
                self.update_status_ui(r[9])
                self.update_text_amount()
            conn.close()
        except Exception as e: print(e)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def update_status_ui(self, status):
        self.lbl_status.config(text=status.upper())
        colors = {"Brouillon": "#95a5a6", "En Attente": "#f39c12", "Signature Partielle": "#2980b9", "Validé": "#27ae60"}
        self.lbl_status.config(bg=colors.get(status, "#34495e"))

    def update_text_amount(self, event=None):
        try:
            val = float((self.entry_amt.get() or "0").strip().replace(",", "."))
            self.lbl_text_amt.config(text=f"{val:.3f} TND") # Placeholder for number-to-text
        except Exception:
            self.lbl_text_amt.config(text="---")
    
    def on_ben_change(self, event):
        """Fetch RIB and Bank details for selected beneficiary"""
        name = self.combo_ben.get()
        if not name: return
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT rib, bank_name FROM fournisseurs WHERE raison_sociale = ?", (name,))
            res = cursor.fetchone()
            conn.close()
            if res:
                self.entry_rib.delete(0, tk.END)
                self.entry_rib.insert(0, res[0] or "")
                self.entry_bank.delete(0, tk.END)
                self.entry_bank.insert(0, res[1] or "")
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error fetching bank details: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def new_order(self):
        self.current_op_id = None; self.entry_num.delete(0, tk.END); self.entry_num.insert(0, f"OP-{datetime.now().strftime('%Y%m%d%H%M')}")
        self.entry_date.set_date(datetime.now())
        self.update_status_ui("Brouillon")

    def delete_order(self):
        if self.current_op_id and messagebox.askyesno("Confirm", "Delete?"):
            conn = None
            try:
                conn = get_db_connection()
                conn.execute("DELETE FROM payment_orders WHERE id=?", (self.current_op_id,))
                conn.commit()
                self.new_order(); self.load_list()
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Suppression impossible: {e}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

    def print_op(self):
        if not self.current_op_id: return
        from purchase_report_gen import show_print_preview
        
        data = {
            'header': {
                'Type': 'ORDRE DE PAIEMENT',
                'N° Dossier': self.entry_num.get(),
                'Bénéficiaire': self.combo_ben.get(),
                'Date Émission': self.entry_date.get(),
                'État': self.lbl_status.cget("text")
            },
            'table': {
                'cols': ["Désignation", "Détails", "Montant (TND)"],
                'rows': [[self.entry_motif.get() or "Règlement Fournisseur", f"RIB: {self.entry_rib.get()}", self.entry_amt.get()]]
            },
            'footer': {
                'TOTAL A PAYER': f"{self.entry_amt.get()} TND",
                'Mention': 'Bon pour exécution'
            }
        }
        show_print_preview(f"Ordre Paiement - {self.entry_num.get()}", data)
    def attach_file(self):
        """Simple implementation of file attachment: store path in notes"""
        path = filedialog.askopenfilename(title="Sélectionner un document")
        if path:
            if messagebox.askyesno("Attacher", f"Attacher le fichier: {os.path.basename(path)} ?"):
                # For now, we'll store the path in the 'notes' field (not currently in form but in DB)
                # Or just show a notification. Real implementation would copy to a central folder.
                conn = None
                try:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("UPDATE payment_orders SET notes = ? WHERE id = ?", (path, self.current_op_id))
                    conn.commit()
                    conn.close()
                    messagebox.showinfo("Succès", "Fichier attaché (chemin sauvegardé).")
                except Exception as e:
                    if conn:
                        try: conn.rollback()
                        except Exception: pass
                    messagebox.showerror("Erreur", str(e))
                finally:
                    if conn:
                        try: conn.close()
                        except Exception: pass
