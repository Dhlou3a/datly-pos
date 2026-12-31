import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
from database import DB_NAME, get_db_connection
from datetime import datetime

class GestionChequesWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Comptes et Souches - Datly Supermarket")
        self.window.geometry("1300x850")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f1f2f6")
        
        self.selected_account_id = None
        self._search_job = None
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.setup_ui()
        self.load_accounts()
        self.update_button_states()

    def setup_ui(self):
        # Master Container
        main_container = tk.Frame(self.window, bg="#f1f2f6")
        main_container.pack(fill="both", expand=True, padx=15, pady=10)

        # 1. TOP FILTER BAR
        filter_bar = tk.Frame(main_container, bg="white", relief="flat", bd=0, padx=15, pady=12)
        filter_bar.pack(fill="x", pady=(0, 15))
        
        # Add subtle border/shadow effect
        filter_bar.configure(highlightbackground="#dfe4ea", highlightthickness=1)

        # Filter Fields logic
        def on_filter_change(*args):
            if self._search_job: self.window.after_cancel(self._search_job)
            self._search_job = self.window.after(300, self.load_accounts)

        # Filter UI
        tk.Label(filter_bar, text="Type Compte", bg="white", font=("Segoe UI", 8, "bold"), fg="#747d8c").grid(row=0, column=0, sticky="w", padx=5)
        self.cb_filter_type = ttk.Combobox(filter_bar, values=["Tous", "Caisse", "Banque", "Ticket Resto"], width=15, state="readonly")
        self.cb_filter_type.set("Tous")
        self.cb_filter_type.grid(row=1, column=0, padx=5)
        self.cb_filter_type.bind("<<ComboboxSelected>>", on_filter_change)

        tk.Label(filter_bar, text="Numéro", bg="white", font=("Segoe UI", 8, "bold"), fg="#747d8c").grid(row=0, column=1, sticky="w", padx=5)
        self.ent_filter_num = tk.Entry(filter_bar, width=20, relief="solid", bd=1, font=("Segoe UI", 9))
        self.ent_filter_num.grid(row=1, column=1, padx=5, ipady=3)
        self.ent_filter_num.bind("<KeyRelease>", on_filter_change)

        tk.Label(filter_bar, text="Propriétaire", bg="white", font=("Segoe UI", 8, "bold"), fg="#747d8c").grid(row=0, column=2, sticky="w", padx=5)
        self.ent_filter_prop = tk.Entry(filter_bar, width=20, relief="solid", bd=1, font=("Segoe UI", 9))
        self.ent_filter_prop.grid(row=1, column=2, padx=5, ipady=3)
        self.ent_filter_prop.bind("<KeyRelease>", on_filter_change)

        tk.Label(filter_bar, text="Banque", bg="white", font=("Segoe UI", 8, "bold"), fg="#747d8c").grid(row=0, column=3, sticky="w", padx=5)
        self.ent_filter_bank = tk.Entry(filter_bar, width=20, relief="solid", bd=1, font=("Segoe UI", 9))
        self.ent_filter_bank.grid(row=1, column=3, padx=5, ipady=3)
        self.ent_filter_bank.bind("<KeyRelease>", on_filter_change)

        btn_reset = tk.Button(filter_bar, text="Vider", bg="#f1f5f9", fg="#1e293b", font=("Segoe UI", 10, "bold"), relief="flat", bd=0, padx=16, pady=8, cursor="hand2", command=self.reset_filters)
        btn_reset.grid(row=1, column=4, padx=15)

        # 2. ACCOUNTS SECTION (Master)
        acc_frame = tk.Frame(main_container, bg="#f1f2f6")
        acc_frame.pack(fill="both", expand=True)

        # Table Sub-container
        acc_table_frame = tk.Frame(acc_frame, bg="white", relief="flat", bd=0)
        acc_table_frame.pack(side="left", fill="both", expand=True)
        acc_table_frame.configure(highlightbackground="#dfe4ea", highlightthickness=1)

        acc_cols = ("ID", "Type", "Numéro", "Banque", "Propriétaire", "Solde")
        self.tree_acc = ttk.Treeview(acc_table_frame, columns=acc_cols, show="headings", height=12)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_acc)
        
        for c in acc_cols:
            self.tree_acc.heading(c, text=c.upper())
            anchor = "center" if c not in ["Propriétaire", "Banque"] else "w"
            self.tree_acc.column(c, width=100 if c != "Propriétaire" else 250, anchor=anchor)
        
        self.tree_acc.pack(side="left", fill="both", expand=True)
        
        acc_sb = ttk.Scrollbar(acc_table_frame, orient="vertical", command=self.tree_acc.yview)
        self.tree_acc.configure(yscrollcommand=acc_sb.set)
        acc_sb.pack(side="right", fill="y")
        
        self.tree_acc.bind("<<TreeviewSelect>>", self.on_account_select)
        self.tree_acc.bind("<Double-1>", lambda e: self.edit_account())

        # Sidebar for Account Actions (Clean Datly slate sidebar)
        self.acc_sidebar = tk.Frame(acc_frame, bg="#0f172a", width=190)
        self.acc_sidebar.pack(side="right", fill="y", padx=(15, 0))
        self.acc_sidebar.pack_propagate(False)

        tk.Label(self.acc_sidebar, text="ACTIONS COMPTE", font=("Segoe UI", 9, "bold"), bg="#0f172a", fg="#94a3b8", pady=14).pack()
        
        self.btn_acc_add = self.create_action_button(self.acc_sidebar, "+ Nouveau", "#2563eb", self.add_account)
        self.btn_acc_edit = self.create_action_button(self.acc_sidebar, "Modifier", "#1e293b", self.edit_account)
        self.btn_acc_statement = self.create_action_button(self.acc_sidebar, "Extrait", "#1e293b", self.show_account_statement)
        self.btn_acc_default = self.create_action_button(self.acc_sidebar, "Défaut CB", "#1e293b", self.set_default_account)
        self.btn_acc_print = self.create_action_button(self.acc_sidebar, "Exporter", "#1e293b", self.export_accounts)
        self.btn_acc_del = self.create_action_button(self.acc_sidebar, "Supprimer", "#991b1b", self.delete_account)

        # 3. SOUCHES SECTION (Detail)
        souche_header_frame = tk.Frame(main_container, bg="#f1f2f6")
        souche_header_frame.pack(fill="x", pady=(20, 5))
        
        tk.Label(souche_header_frame, text="SOUCHES DE CHÉQUIER", font=("Segoe UI", 11, "bold"), bg="#f1f2f6", fg="#2f3542").pack(side="left")
        self.lbl_selected_acc = tk.Label(souche_header_frame, text="(Veuillez sélectionner un compte)", font=("Segoe UI", 9, "italic"), bg="#f1f2f6", fg="#7f8c8d")
        self.lbl_selected_acc.pack(side="left", padx=15)

        souche_frame = tk.Frame(main_container, bg="#f1f2f6")
        souche_frame.pack(fill="both", expand=True)

        # Souche Table
        souche_table_frame = tk.Frame(souche_frame, bg="white", relief="flat", bd=0)
        souche_table_frame.pack(side="left", fill="both", expand=True)
        souche_table_frame.configure(highlightbackground="#dfe4ea", highlightthickness=1)

        souche_cols = ("ID", "Libellé", "Date", "N° Départ", "Nb Chèques", "Utilisés", "Status")
        self.tree_souche = ttk.Treeview(souche_table_frame, columns=souche_cols, show="headings", height=8)
        apply_zebra_tags(self.tree_souche)
        
        for c in souche_cols:
            self.tree_souche.heading(c, text=c.upper())
            self.tree_souche.column(c, width=100, anchor="center")
        self.tree_souche.column("Libellé", width=350, anchor="w")
        self.tree_souche.pack(side="left", fill="both", expand=True)
        
        souche_sb = ttk.Scrollbar(souche_table_frame, orient="vertical", command=self.tree_souche.yview)
        self.tree_souche.configure(yscrollcommand=souche_sb.set)
        souche_sb.pack(side="right", fill="y")
        
        self.tree_souche.bind("<<TreeviewSelect>>", lambda e: self.update_button_states())
        self.tree_souche.bind("<Double-1>", lambda e: self.edit_souche())

        # Sidebar for Souche Actions (Clean Datly slate sidebar)
        self.souche_sidebar = tk.Frame(souche_frame, bg="#0f172a", width=190)
        self.souche_sidebar.pack(side="right", fill="both", padx=(15, 0))
        self.souche_sidebar.pack_propagate(False)

        tk.Label(self.souche_sidebar, text="ACTIONS SOUCHE", font=("Segoe UI", 9, "bold"), bg="#0f172a", fg="#94a3b8", pady=14).pack()
        
        self.btn_sou_add = self.create_action_button(self.souche_sidebar, "+ Nouveau", "#2563eb", self.add_souche)
        self.btn_sou_edit = self.create_action_button(self.souche_sidebar, "Modifier", "#1e293b", self.edit_souche)
        self.btn_sou_close = self.create_action_button(self.souche_sidebar, "Fermer", "#1e293b", self.close_souche)
        self.btn_sou_del = self.create_action_button(self.souche_sidebar, "Supprimer", "#991b1b", self.delete_souche)

    def create_action_button(self, parent, text, color, command):
        btn = tk.Button(parent, text=text, bg=color, fg="white", font=("Segoe UI", 9, "bold"), 
                      relief="flat", cursor="hand2", command=command, state="disabled")
        btn.pack(fill="x", padx=15, pady=6, ipady=6)
        return btn

    def update_button_states(self):
        # Account buttons
        acc_sel = self.tree_acc.selection()
        state = "normal" if acc_sel else "disabled"
        for b in [self.btn_acc_edit, self.btn_acc_statement, self.btn_acc_default, self.btn_acc_del]:
            b.config(state=state)
        
        # Souche buttons
        sou_sel = self.tree_souche.selection()
        sou_state = "normal" if sou_sel else "disabled"
        for b in [self.btn_sou_edit, self.btn_sou_close, self.btn_sou_del]:
            b.config(state=sou_state)
            
        # Always allow adding a new account
        self.btn_acc_add.config(state="normal")
        self.btn_acc_print.config(state="normal")
        
        # Adding souche only if account is selected
        self.btn_sou_add.config(state="normal" if acc_sel else "disabled")

    def reset_filters(self):
        self.cb_filter_type.set("Tous")
        self.ent_filter_num.delete(0, tk.END)
        self.ent_filter_prop.delete(0, tk.END)
        self.ent_filter_bank.delete(0, tk.END)
        self.load_accounts()

    # --- DATABASE OPERATIONS ---

    def load_accounts(self):
        self._search_job = None
        for item in self.tree_acc.get_children(): self.tree_acc.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = "SELECT id, type, numero, banque, proprietaire, solde FROM comptes_bancaires WHERE 1=1"
            params = []
            
            acc_type = self.cb_filter_type.get()
            if acc_type != "Tous":
                query += " AND type = ?"
                params.append(acc_type)
                
            for field, val in [("numero", self.ent_filter_num.get()), 
                               ("proprietaire", self.ent_filter_prop.get()), 
                               ("banque", self.ent_filter_bank.get())]:
                if val:
                    query += f" AND {field} LIKE ?"
                    params.append(f"%{val}%")
                
            cursor.execute(query, params)
            for i, r in enumerate(cursor.fetchall()):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree_acc.insert("", "end", values=(r[0], r[1], r[2], r[3], r[4], f"{r[5]:,.3f}"), tags=(zebra_tag,))
            conn.close()
        except Exception as e:
            print(f"Error loading accounts: {e}")
        self.update_button_states()

    def load_souches(self, account_id):
        for item in self.tree_souche.get_children(): self.tree_souche.delete(item)
        if not account_id: 
            self.lbl_selected_acc.config(text="(Veuillez sélectionner un compte)")
            return
        
        # Update label
        acc_info = self.tree_acc.item(self.tree_acc.selection()[0], 'values')
        self.lbl_selected_acc.config(text=f"Propriétaire: {acc_info[4]} | Banque: {acc_info[3]}", fg="#2f3542", font=("Segoe UI", 9, "bold"))
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, start_number, end_number, creation_date, total_checks, status 
                FROM cheque_books WHERE account_id = ?
                ORDER BY creation_date DESC
            """, (account_id,))
            
            for i, r in enumerate(cursor.fetchall()):
                # Libellé simulation
                libelle = f"Souche N°[{r[0]}], compte: {acc_info[3]}"
                
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree_souche.insert("", "end", values=(
                    r[0], libelle, r[3], r[1], r[4], "0", r[5]
                ), tags=(zebra_tag,))
            conn.close()
        except Exception as e:
            print(f"Error loading souches: {e}")
        self.update_button_states()

    def on_account_select(self, event):
        sel = self.tree_acc.selection()
        if not sel: 
            self.selected_account_id = None
            self.load_souches(None)
            return
        self.selected_account_id = self.tree_acc.item(sel[0], 'values')[0]
        self.load_souches(self.selected_account_id)

    # --- ACTIONS ---

    def add_account(self):
        self.open_account_dialog()

    def edit_account(self):
        sel = self.tree_acc.selection()
        if not sel: return
        vals = self.tree_acc.item(sel[0], 'values')
        self.open_account_dialog(account_id=vals[0], initial_vals=vals)

    def delete_account(self):
        sel = self.tree_acc.selection()
        if not sel: return
        vals = self.tree_acc.item(sel[0], 'values')
        
        if messagebox.askyesno("Confirmation", f"Voulez-vous vraiment supprimer le compte de {vals[4]} ({vals[3]}) ?\nCette action est irréversible."):
            conn = None
            try:
                conn = get_db_connection()
                # Check for souches first
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM cheque_books WHERE account_id=?", (vals[0],))
                if cursor.fetchone()[0] > 0:
                    if not messagebox.askyesno("Attention", "Ce compte possède des souches de chèques. Elles seront également supprimées. Continuer ?"):
                        return
                
                cursor.execute("DELETE FROM cheque_books WHERE account_id=?", (vals[0],))
                cursor.execute("DELETE FROM comptes_bancaires WHERE id=?", (vals[0],))
                conn.commit()
                self.load_accounts()
                messagebox.showinfo("Succès", "Compte supprimé.")
            except Exception as e:
                if conn:
                    conn.rollback()
                messagebox.showerror("Erreur", str(e))
            finally:
                if conn:
                    conn.close()

    def open_account_dialog(self, account_id=None, initial_vals=None):
        dialog = tk.Toplevel(self.window)
        dialog.title("🏦 Fiche Compte" if not account_id else "📝 Modifier Compte")
        dialog.geometry("450x520")
        dialog.configure(bg="white")
        dialog.transient(self.window)
        dialog.grab_set()

        header = tk.Frame(dialog, bg="#3498db" if not account_id else "#2980b9", pady=12)
        header.pack(fill="x")
        tk.Label(header, text="🏦 FICHE COMPTE BANCAIRE", font=("Segoe UI", 12, "bold"), bg=header.cget("bg"), fg="white").pack()

        form = tk.Frame(dialog, bg="white", padx=40, pady=25)
        form.pack(fill="both", expand=True)

        # Fields
        tk.Label(form, text="Type Compte", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=(10, 2))
        cb_type = ttk.Combobox(form, values=["Caisse", "Banque", "Ticket Resto"], width=35, state="readonly")
        cb_type.grid(row=1, column=0, pady=2)
        cb_type.set("Banque")

        tk.Label(form, text="Banque / Libellé", bg="white", font=("Segoe UI", 9, "bold")).grid(row=2, column=0, sticky="w", pady=(10, 2))
        ent_bank = tk.Entry(form, width=38, relief="solid", bd=1, font=("Segoe UI", 10))
        ent_bank.grid(row=3, column=0, pady=2, ipady=3)

        tk.Label(form, text="Numéro de Compte / RIB", bg="white", font=("Segoe UI", 9, "bold")).grid(row=4, column=0, sticky="w", pady=(10, 2))
        ent_num = tk.Entry(form, width=38, relief="solid", bd=1, font=("Segoe UI", 10))
        ent_num.grid(row=5, column=0, pady=2, ipady=3)

        tk.Label(form, text="Propriétaire", bg="white", font=("Segoe UI", 9, "bold")).grid(row=6, column=0, sticky="w", pady=(10, 2))
        ent_prop = tk.Entry(form, width=38, relief="solid", bd=1, font=("Segoe UI", 10))
        ent_prop.grid(row=7, column=0, pady=2, ipady=3)

        tk.Label(form, text="Solde Initial (DT)", bg="white", font=("Segoe UI", 9, "bold")).grid(row=8, column=0, sticky="w", pady=(10, 2))
        ent_solde = tk.Entry(form, width=38, relief="solid", bd=1, font=("Segoe UI", 10), fg="#27ae60")
        ent_solde.grid(row=9, column=0, pady=2, ipady=3)
        ent_solde.insert(0, "0.000")

        if initial_vals:
            cb_type.set(initial_vals[1])
            ent_num.insert(0, initial_vals[2])
            ent_bank.insert(0, initial_vals[3])
            ent_prop.insert(0, initial_vals[4])
            ent_solde.delete(0, tk.END)
            ent_solde.insert(0, initial_vals[5].replace(",", ""))

        def save():
            t = cb_type.get()
            b = ent_bank.get().strip().upper()
            n = ent_num.get().strip()
            p = ent_prop.get().strip()
            try:
                s = float((ent_solde.get() or "0").strip().replace(" ", "").replace(",", ".") or 0)
            except ValueError:
                messagebox.showerror("Erreur", "Le solde doit être un nombre valide.", parent=dialog)
                return
                
            if not b or not n:
                messagebox.showwarning("Attention", "Veuillez remplir au moins la banque et le numéro.", parent=dialog)
                return

            now = datetime.now().strftime("%Y-%m-%d")
            
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                if not account_id:
                    cursor.execute("""
                        INSERT INTO comptes_bancaires (type, numero, date_creation, banque, proprietaire, solde)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (t, n, now, b, p, s))
                else:
                    cursor.execute("""
                        UPDATE comptes_bancaires SET type=?, numero=?, banque=?, proprietaire=?, solde=?
                        WHERE id=?
                    """, (t, n, b, p, s, account_id))
                conn.commit()
                messagebox.showinfo("Succès", "Compte sauvegardé avec succès.", parent=dialog)
                dialog.destroy()
                self.load_accounts()
            except Exception as e:
                if conn is not None:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                messagebox.showerror("Erreur", str(e), parent=dialog)
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass

        btn_box = tk.Frame(dialog, bg="#f1f2f6", pady=15)
        btn_box.pack(fill="x", side="bottom")
        tk.Button(btn_box, text="💾 SAUVEGARDER", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=25, pady=8, command=save).pack(side="right", padx=20)
        tk.Button(btn_box, text="Annuler", bg="#95a5a6", fg="white", relief="flat", padx=15, command=dialog.destroy).pack(side="right")

    # --- SOUCHES ---

    def add_souche(self):
        if not self.selected_account_id: return
        self.open_souche_dialog()

    def edit_souche(self):
        sel = self.tree_souche.selection()
        if not sel: return
        vals = self.tree_souche.item(sel[0], 'values')
        self.open_souche_dialog(souche_id=vals[0], initial_vals=vals)

    def delete_souche(self):
        sel = self.tree_souche.selection()
        if not sel: return
        val = self.tree_souche.item(sel[0], 'values')
        if messagebox.askyesno("Confirmation", f"Supprimer cette souche (ID: {val[0]}) ?"):
            try:
                conn = get_db_connection()
                conn.execute("DELETE FROM cheque_books WHERE id=?", (val[0],))
                conn.commit()
                conn.close()
                self.load_souches(self.selected_account_id)
            except Exception as e: messagebox.showerror("Erreur", str(e))

    def open_souche_dialog(self, souche_id=None, initial_vals=None):
        dialog = tk.Toplevel(self.window)
        dialog.title("📗 Souche" if not souche_id else "✏️ Modifier Souche")
        dialog.geometry("400x420")
        dialog.configure(bg="white")
        dialog.transient(self.window)
        dialog.grab_set()

        header = tk.Frame(dialog, bg="#27ae60", pady=12)
        header.pack(fill="x")
        tk.Label(header, text="📗 SOUCHE DE CHÉQUIER", font=("Segoe UI", 12, "bold"), bg="#27ae60", fg="white").pack()

        form = tk.Frame(dialog, bg="white", padx=40, pady=25)
        form.pack(fill="both", expand=True)

        tk.Label(form, text="Numéro de Départ", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        ent_start = tk.Entry(form, width=35, relief="solid", bd=1, font=("Segoe UI", 10))
        ent_start.pack(pady=2, ipady=3)

        tk.Label(form, text="Nombre de Chèques", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        ent_count = tk.Entry(form, width=35, relief="solid", bd=1, font=("Segoe UI", 10))
        ent_count.pack(pady=2, ipady=3)

        if initial_vals:
            ent_start.insert(0, initial_vals[3])
            ent_count.insert(0, initial_vals[4])

        def save():
            try:
                s = int(ent_start.get().strip() or 0)
                c = int(ent_count.get().strip() or 0)
            except ValueError:
                messagebox.showerror("Erreur", "Veuillez entrer des nombres entiers.")
                return
                
            e = s + c - 1
            now = datetime.now().strftime("%Y-%m-%d")
            
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                if not souche_id:
                    cursor.execute("""
                        INSERT INTO cheque_books (account_id, start_number, end_number, current_number, total_checks, creation_date)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (self.selected_account_id, s, e, s, c, now))
                else:
                    cursor.execute("""
                        UPDATE cheque_books SET start_number=?, end_number=?, total_checks=?
                        WHERE id=?
                    """, (s, e, c, souche_id))
                conn.commit()
                conn.close()
                messagebox.showinfo("Succès", "Souche enregistrée.")
                dialog.destroy()
                self.load_souches(self.selected_account_id)
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

        btn_box = tk.Frame(dialog, bg="#f1f2f6", pady=15)
        btn_box.pack(fill="x", side="bottom")
        tk.Button(btn_box, text="💾 VALIDER", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=25, pady=8, command=save).pack(side="right", padx=20)
        tk.Button(btn_box, text="Fermer", bg="#95a5a6", fg="white", relief="flat", padx=15, command=dialog.destroy).pack(side="right")

    def close_souche(self):
        sel = self.tree_souche.selection()
        if not sel: return
        sid = self.tree_souche.item(sel[0], 'values')[0]
        if messagebox.askyesno("Confirmation", "Fermer cette souche définitivement ? Elle ne pourra plus être utilisée."):
            try:
                conn = get_db_connection()
                conn.execute("UPDATE cheque_books SET status='Closed' WHERE id=?", (sid,))
                conn.commit()
                conn.close()
                self.load_souches(self.selected_account_id)
                messagebox.showinfo("Succès", "Souche fermée.")
            except Exception as e: messagebox.showerror("Erreur", str(e))

    # --- ADVANCED FEATURES ---

    def show_account_statement(self):
        sel = self.tree_acc.selection()
        if not sel: return
        acc_info = self.tree_acc.item(sel[0], 'values')
        
        stmt_win = tk.Toplevel(self.window)
        stmt_win.title(f"Extrait de Compte: {acc_info[4]} ({acc_info[3]})")
        stmt_win.geometry("1000x700")
        stmt_win.configure(bg="white")
        stmt_win.grab_set()

        # Header
        top = tk.Frame(stmt_win, bg="#2c3e50", pady=15)
        top.pack(fill="x")
        tk.Label(top, text=f"EXTRAIT: {acc_info[4]} - {acc_info[3]}", font=("Segoe UI", 12, "bold"), bg="#2c3e50", fg="white").pack()
        tk.Label(top, text=f"RIB: {acc_info[2]}", font=("Segoe UI", 9), bg="#2c3e50", fg="#ecf0f1").pack()

        # Controls
        ctrls = tk.Frame(stmt_win, bg="#ecf0f1", pady=10, padx=20)
        ctrls.pack(fill="x")
        tk.Label(ctrls, text="Période: Toutes les transactions", bg="#ecf0f1", font=("Segoe UI", 9, "italic")).pack(side="left")
        
        # Table
        tbl_fr = tk.Frame(stmt_win, bg="white", padx=10, pady=10)
        tbl_fr.pack(fill="both", expand=True)
        
        cols = ("Date", "Désignation", "Mode", "Débit", "Crédit", "Solde Progressif")
        tree = ttk.Treeview(tbl_fr, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c.upper())
            tree.column(c, width=120, anchor="center")
        tree.column("Désignation", width=300, anchor="w")
        tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(tbl_fr, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        
        # Load Data from Caisse
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # We filter by payment_method if it's a bank account, or just show all if it's Caisse
            q = "SELECT date, description, payment_method, amount, type FROM caisse"
            params = []
            
            # Smart filter based on account type
            if acc_info[1] == "Banque":
                q += " WHERE payment_method IN ('Chèque', 'Virement', 'CB')"
            elif acc_info[1] == "Caisse":
                q += " WHERE payment_method = 'Espèce'"
            elif acc_info[1] == "Ticket Resto":
                q += " WHERE payment_method = 'Ticket Resto'"
                
            q += " ORDER BY date ASC"
            cursor.execute(q, params)
            
            progress = 0.0
            # Initial Solde row (start from 0.0 before applying full chronological history)
            tree.insert("", "end", values=("---", "SOLDE INITIAL", "INIT", "---", "---", f"{progress:,.3f}"), tags=("evenrow",))
            
            for r in cursor.fetchall():
                d, desc, meth, amt, ttype = r
                amt_val = abs(float(amt or 0))
                debit = amt_val if ttype in ("expense", "OUT", "out") else 0
                credit = amt_val if ttype in ("income", "IN", "in", "entrée", "recette") else 0
                progress += (credit - debit)
                
                tree.insert("", "end", values=(
                    d, desc, meth, 
                    f"{debit:,.3f}" if debit else "0.000", 
                    f"{credit:,.3f}" if credit else "0.000", 
                    f"{progress:,.3f}"
                ))
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] gestion_cheques.py:576: {_db_err}")

        tk.Button(stmt_win, text="🖨️ Imprimer cet extrait", bg="#34495e", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=20, pady=8, command=lambda: messagebox.showinfo("Impression", "Préparation du PDF...")).pack(pady=15)

    def set_default_account(self):
        sel = self.tree_acc.selection()
        if not sel: return
        acc_id = self.tree_acc.item(sel[0], 'values')[0]
        acc_name = self.tree_acc.item(sel[0], 'values')[3]
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT, description TEXT)")
            cursor.execute("INSERT OR REPLACE INTO settings (key, value, description) VALUES ('default_bank_account_id', ?, 'ID du compte bancaire par défaut pour les paiements')", (acc_id,))
            conn.commit()
            conn.close()
            messagebox.showinfo("Défaut", f"Le compte '{acc_name}' est désormais configuré comme compte par défaut.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def export_accounts(self):
        filename = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")], title="Exporter la liste des comptes")
        if not filename: return
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow(["ID", "TYPE", "NUMERO", "BANQUE", "PROPRIETAIRE", "SOLDE"])
                for item in self.tree_acc.get_children():
                    writer.writerow(self.tree_acc.item(item)['values'])
            messagebox.showinfo("Succès", f"Fichier exporté : {filename}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
