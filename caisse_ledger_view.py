import tkinter as tk
from tkinter import ttk
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
from popup_utils import ModernInputForm
import pro_dialog as messagebox

class CaisseLedgerView:
    def __init__(self, parent_frame):
        self.parent = parent_frame
        self.setup_styles()
        self.create_layout()
        self.refresh_all()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.parent)

    def create_layout(self):
        # --- HEADER Section (4 KPI Cards) ---
        kpi_frame = tk.Frame(self.parent, bg="white", padx=20, pady=15)
        kpi_frame.pack(fill="x")
        
        title_f = tk.Frame(kpi_frame, bg="white")
        title_f.pack(side="top", fill="x", pady=10)
        tk.Label(title_f, text="📖 Livre de Caisse (Journal Journalier)", 
                 font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(side="left")

        cards_f = tk.Frame(kpi_frame, bg="white")
        cards_f.pack(fill="x")

        self.kpi_open = self.create_kpi_card(cards_f, "🌅 Solde Ouverture", "0.000", "#7f8c8d")
        self.kpi_open.pack(side="left", fill="x", expand=True, padx=5)
        
        self.kpi_in = self.create_kpi_card(cards_f, "📈 Total Entrées", "0.000", "#27ae60")
        self.kpi_in.pack(side="left", fill="x", expand=True, padx=5)

        self.kpi_out = self.create_kpi_card(cards_f, "📉 Total Sorties", "0.000", "#e74c3c")
        self.kpi_out.pack(side="left", fill="x", expand=True, padx=5)

        self.kpi_balance = self.create_kpi_card(cards_f, "⚖ Solde Actuel", "0.000", "#2980b9")
        self.kpi_balance.pack(side="right", fill="x", expand=True, padx=5)

        # --- MAIN Layout ---
        main_body = tk.Frame(self.parent, bg="white")
        main_body.pack(fill="both", expand=True, padx=20, pady=5)

        # Ledger Table (Left)
        ledger_container = tk.Frame(main_body, bg="white")

        # Action Sidebar (Right)
        sidebar = tk.Frame(main_body, bg="#f8f9fa", width=240, relief="flat", bd=0, padx=10, pady=10)
        sidebar.pack(side="right", fill="y", padx=15)
        sidebar.pack_propagate(False)
        
        ledger_container.pack(side="left", fill="both", expand=True)

        # Secondary Action Bar (Filters above table)
        filters_bar = tk.Frame(ledger_container, bg="#f8f9fa", pady=5, padx=10, relief="flat", bd=1)
        filters_bar.pack(fill="x", pady=10)
        
        tk.Label(filters_bar, text="Filtrer par:", bg="#f8f9fa", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.date_filter = ttk.Combobox(filters_bar, values=["Aujourd'hui", "Hier", "Ce Mois", "Mois Dernier"], width=15)
        self.date_filter.pack(side="left", padx=10)
        self.date_filter.set("Ce Mois")
        
        tk.Label(filters_bar, text="Libellé:", bg="#f8f9fa").pack(side="left", padx=10)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.load_transactions())
        tk.Entry(filters_bar, textvariable=self.search_var, width=25).pack(side="left")

        # The Ledger Grid
        cols = ("Date/Heure", "Piece", "Libellé", "Entrée", "Sortie", "Solde Prog.")
        self.tree = ttk.Treeview(ledger_container, columns=cols, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags, add_placeholder_rows
        apply_zebra_tags(self.tree)
        # Initial placeholders
        add_placeholder_rows(self.tree, 20)
        
        col_widths = [150, 100, 300, 120, 120, 150]
        for c, w in zip(cols, col_widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="e" if "Entrée" in c or "Sortie" in c or "Solde" in c else "w")
            
        self.tree.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(ledger_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=sb.set)
        sb.pack(side="right", fill="y")

        # Summary Footer below ledger
        self.footer = tk.Frame(ledger_container, bg="#34495e", pady=8, padx=15)
        self.footer.pack(fill="x")
        self.lbl_footer = tk.Label(self.footer, text="Chargement...", font=("Segoe UI", 9, "bold"), fg="white", bg="#34495e")
        self.lbl_footer.pack(side="left")

        # Section: ACTIONS
        tk.Label(sidebar, text="ACTIONS", font=("Segoe UI", 8, "bold"), bg="#f8f9fa", fg="#95a5a6").pack(anchor="w", pady=5)
        self.add_sidebar_btn(sidebar, "✏️ Modifier Prix", "#e67e22", self.open_correction)
        self.add_sidebar_btn(sidebar, "🗑️ Supprimer", "#e74c3c", self.delete_transaction)

    def add_sidebar_btn(self, parent, text, color, cmd):
        btn = tk.Button(parent, text=text, bg="white", fg=color, font=("Segoe UI", 9, "bold"),
                        relief="solid", bd=1, pady=8, anchor="w", padx=10, cursor="hand2", command=cmd)
        btn.pack(fill="x", pady=2)

    def create_kpi_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=15, pady=10)
        tk.Label(card, text=title, font=("Segoe UI", 9), bg="white", fg="#7f8c8d").pack(anchor="w")
        lbl = tk.Label(card, text=f"{value} DT", font=("Segoe UI", 16, "bold"), bg="white", fg=color)
        lbl.pack(anchor="w")
        card.lbl_val = lbl
        return card

    def refresh_all(self):
        self.load_transactions()
        self.update_kpis()

    def update_kpis(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Total In
            cursor.execute("SELECT SUM(amount) FROM caisse WHERE type IN ('in', 'IN', 'income', 'entrée', 'recette')")
            total_in = cursor.fetchone()[0] or 0.0
            
            # Total Out
            cursor.execute("SELECT SUM(amount) FROM caisse WHERE type IN ('out', 'OUT', 'expense', 'sortie', 'dépense')")
            total_out = cursor.fetchone()[0] or 0.0
            
            # Balance
            balance = total_in - total_out
            self.current_balance = balance
            
            self.kpi_open.lbl_val.config(text="0.000 DT") # Placeholder or calculated from prev day
            self.kpi_in.lbl_val.config(text=f"{total_in:,.3f} DT")
            self.kpi_out.lbl_val.config(text=f"{total_out:,.3f} DT")
            self.kpi_balance.lbl_val.config(text=f"{balance:,.3f} DT")
            
            conn.close()
        except Exception:
            self.current_balance = 0.0
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def load_transactions(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Base query
            query = "SELECT date, id, description, amount, type FROM caisse WHERE 1=1"
            params = []
            
            # Filter logic
            period = self.date_filter.get()
            now = datetime.now()
            today_str = now.strftime("%Y-%m-%d")
            
            if period == "Aujourd'hui":
                query += " AND date >= ? AND date < ?"
                params.extend([today_str, (now + timedelta(days=1)).strftime("%Y-%m-%d")])
            elif period == "Hier":
                yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
                query += " AND date >= ? AND date < ?"
                params.extend([yesterday, today_str])
            elif period == "Ce Mois":
                month_start = now.strftime("%Y-%m-01")
                query += " AND date >= ?"
                params.append(month_start)
                
            # Search logic
            search = self.search_var.get().strip()
            if search:
                query += " AND description LIKE ?"
                params.append(f"%{search}%")
                
            query += " ORDER BY date DESC, id DESC LIMIT 500"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # To calculate relative progressive balance for the view
            # We sort ascending to calculate then reverse for view? 
            # Or just show the change per row. Ledger usually shows running total.
            
            # For simplicity in this view, we will just calculate the balance within the filtered set
            # starting from 0 (relative) or just showing the row amount.
            
            # Let's do a basic running balance for the loaded rows
            rows_ascending = rows[::-1] # Oldest first
            running_bal = 0.0
            processed_rows = []
            
            for r in rows_ascending:
                date_str, tx_id, desc, amount, tx_type = r
                if tx_type in ['in', 'IN', 'income', 'entrée', 'recette']:
                    running_bal += amount
                else:
                    running_bal -= amount
                processed_rows.append((date_str, tx_id, desc, amount, tx_type, running_bal))
            
            # Now show newest first
            count = 0
            for r in processed_rows[::-1]:
                date_str, tx_id, desc, amount, tx_type, current_bal = r
                
                if tx_type in ['in', 'IN', 'income', 'entrée', 'recette']:
                    entry = f"{amount:.3f}"
                    exit_val = ""
                else:
                    entry = ""
                    exit_val = f"{amount:.3f}"
                    
                tags = ('evenrow',) if count % 2 == 0 else ('oddrow',)
                self.tree.insert("", "end", values=(date_str, f"TX-{tx_id}", desc, entry, exit_val, f"{current_bal:.3f}"), tags=tags)
                count += 1
            
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, 20)
                
            self.lbl_footer.config(text=f"Total: {count} transactions chargées")
            conn.close()
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            self.lbl_footer.config(text=f"Erreur: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass


    def open_correction(self):
        """Edit the selected transaction (Description and Amount)"""
        sel = self.tree.selection()
        if not sel:
            return messagebox.showwarning("Attention", "Veuillez sélectionner une transaction à modifier.", parent=self.parent)
        
        vals = self.tree.item(sel[0])['values']
        tx_id = vals[1].replace("TX-", "")
        desc_old = vals[2]
        # Entry is vals[3], Exit is vals[4]
        amt_old = vals[3] if vals[3] else vals[4]
        
        fields = [
            ("Libellé", "desc", "default", desc_old),
            ("Montant (DT)", "amount", "default", amt_old)
        ]
        dialog = ModernInputForm(self.parent, f"Modification {vals[1]}", fields, icon="✏️", color="#e67e22")
        self.parent.wait_window(dialog)
        
        if dialog.result:
            conn = None
            try:
                new_desc = dialog.result['desc']
                new_amt = float(dialog.result['amount'].replace(",", "."))
                if new_amt < 0:
                    messagebox.showerror("Erreur", "Le montant ne peut pas être négatif.", parent=self.parent)
                    return
                conn = get_db_connection(); c = conn.cursor()
                try:
                    c.execute("UPDATE caisse SET description = ?, amount = ? WHERE id = ?", (new_desc, new_amt, tx_id))
                    conn.commit()
                finally:
                    conn.close()
                from database import log_audit
                log_audit("MODIFICATION_PRIX", "caisse", tx_id, "ADMIN", f"Modif: '{desc_old}' -> '{new_desc}', '{amt_old}' -> '{new_amt}'")
                self.refresh_all()
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", str(e), parent=self.parent)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

    def delete_transaction(self):
        """Delete the selected transaction from caisse table"""
        sel = self.tree.selection()
        if not sel:
            return messagebox.showwarning("Attention", "Veuillez sélectionner une transaction à supprimer.", parent=self.parent)
        
        vals = self.tree.item(sel[0])['values']
        tx_id = vals[1].replace("TX-", "")
        desc = vals[2]
        
        if messagebox.askyesno("Confirmation", f"Voulez-vous vraiment supprimer la transaction {vals[1]} ('{desc}') ?", parent=self.parent):
            conn = None
            try:
                conn = get_db_connection(); c = conn.cursor()
                try:
                    c.execute("DELETE FROM caisse WHERE id = ?", (tx_id,))
                    conn.commit()
                finally:
                    conn.close()
                from database import log_audit
                log_audit("SUPPRESSION", "caisse", tx_id, "ADMIN", f"Supprimé: '{desc}'")
                self.refresh_all()
                messagebox.showinfo("Succès", "Transaction supprimée avec succès.", parent=self.parent)
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", str(e), parent=self.parent)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

