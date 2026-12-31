import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
from table_styling import apply_global_style, apply_zebra_tags

class AccountsPayableView:
    def __init__(self, parent, controller=None):
        self.parent = parent
        self.controller = controller
        self.setup_ui()
        apply_global_style(self.parent)
        self.load_data()

    def setup_ui(self):
        # Main container
        self.main_container = tk.Frame(self.parent, bg="#f5f6fa")
        self.main_container.pack(fill="both", expand=True)

        # 1. Financial Health Header (Summary Cards)
        self.header_frame = tk.Frame(self.main_container, bg="#f5f6fa", pady=10)
        self.header_frame.pack(fill="x", padx=15)
        
        self.cards = {}
        card_data = [
            ("Total Dû", "0.000", "#34495e", "💸"),
            ("Échéances du Jour", "0.000", "#2980b9", "📅"),
            ("Retards de Paiement", "0.000", "#c0392b", "⚠️"),
            ("Nombre de Factures", "0", "#27ae60", "🧾")
        ]
        
        for i, (title, val, color, icon) in enumerate(card_data):
            card = tk.Frame(self.header_frame, bg="white", relief="solid", bd=1, width=220, height=80)
            card.pack(side="left", padx=5, expand=True, fill="both")
            card.pack_propagate(False)
            
            tk.Label(card, text=f"{icon} {title}", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w", padx=10, pady=(5,0))
            lbl_val = tk.Label(card, text=val, font=("Segoe UI", 14, "bold"), bg="white", fg=color)
            lbl_val.pack(anchor="w", padx=10)
            self.cards[title] = lbl_val

        # 2. Advanced Filtering Bar
        filter_bar = tk.Frame(self.main_container, bg="white", relief="solid", bd=1, pady=10)
        filter_bar.pack(fill="x", padx=20, pady=10)
        
        tk.Label(filter_bar, text="🔍 Filtres:", font=("Segoe UI", 9, "bold"), bg="white").pack(side="left", padx=(15, 10))
        
        self.ent_search = tk.Entry(filter_bar, width=30, relief="flat", bg="#ecf0f1", font=("Segoe UI", 10))
        self.ent_search.pack(side="left", padx=5, ipady=3)
        self.ent_search.insert(0, "Rechercher fournisseur...")
        self.ent_search.bind("<KeyRelease>", lambda e: self.load_data())
        
        tk.Label(filter_bar, text="Tri:", bg="white").pack(side="left", padx=(20, 5))
        self.combo_sort = ttk.Combobox(filter_bar, values=["Par Échéance (Urgent)", "Par Montant (Gros)", "Par Date Facture"], width=20, state="readonly")
        self.combo_sort.pack(side="left", padx=5)
        self.combo_sort.current(0)
        self.combo_sort.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        tk.Label(filter_bar, text="Montant >", bg="white").pack(side="left", padx=(20, 5))
        self.ent_min_amt = tk.Entry(filter_bar, width=10, bg="#ecf0f1", relief="flat")
        self.ent_min_amt.pack(side="left", padx=5, ipady=2)
        self.ent_min_amt.insert(0, "0")
        self.ent_min_amt.bind("<KeyRelease>", lambda e: self.load_data())

        # 3. Main Content Area (Grid + Sidebar)
        content_frame = tk.Frame(self.main_container, bg="#f5f6fa")
        content_frame.pack(fill="both", expand=True, padx=20, pady=5)
        
        # Grid Container
        grid_frame = tk.Frame(content_frame, bg="white", relief="solid", bd=1)
        grid_frame.pack(side="left", fill="both", expand=True)
        
        cols = ("Ref", "Fournisseur", "Date", "Echeance", "Jours", "Total", "Reste", "Statut")
        widths_list = [100, 200, 90, 90, 60, 100, 100, 100]
        
        from table_styling import create_styled_table
        self.tree, vsb, hsb, container = create_styled_table(grid_frame, cols, widths_list)
        container.pack(fill="both", expand=True)
        
        # Custom anchors (consistent with accounting standards)
        for c in ["Jours", "Statut"]:
            self.tree.column(c, anchor="center")
        for c in ["Total", "Reste"]:
            self.tree.column(c, anchor="e")
        
        # 4. Action Sidebar
        self.sidebar = tk.Frame(content_frame, bg="#f1f2f6", width=180, padx=10)
        self.sidebar.pack(side="right", fill="y", padx=(10, 0))
        self.sidebar.pack_propagate(False)
        
        tk.Label(self.sidebar, text="ACTIONS", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", fg="#7f8c8d").pack(pady=15)
        
        actions = [
            ("💰 Régler Maintenant", "#27ae60", self.pay_now),
            ("📅 Reporter Échéance", "#2980b9", self.postpone_deadline),
            ("📊 Exporter l'État", "#8e44ad", self.export_pdf)
        ]
        
        for text, color, cmd in actions:
            btn = tk.Button(self.sidebar, text=text, bg=color, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=8, command=cmd, cursor="hand2")
            btn.pack(fill="x", pady=5)
            
        # 5. Tunisian Context Logic (Timbre Fiscal)
        self.info_box = tk.Frame(self.sidebar, bg="white", relief="groove", bd=1, padx=10, pady=10)
        self.info_box.pack(side="bottom", fill="x", pady=20)
        tk.Label(self.info_box, text="DÉTAILS SÉLECTION", font=("Segoe UI", 7, "bold"), bg="white", fg="gray").pack(anchor="w")
        self.lbl_timbre = tk.Label(self.info_box, text="Timbre: -", font=("Segoe UI", 9), bg="white", fg="#2c3e50")
        self.lbl_timbre.pack(anchor="w")
        self.lbl_aging = tk.Label(self.info_box, text="Âge: - jours", font=("Segoe UI", 9), bg="white", fg="#c0392b")
        self.lbl_aging.pack(anchor="w")
        
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def load_data(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        
        search = self.ent_search.get().lower()
        if search == "rechercher fournisseur...": search = ""
        
        min_amt = 0
        try: min_amt = float((self.ent_min_amt.get() or "0").strip().replace(",", "."))
        except Exception as _err:
            print(f"[WARN] accounts_payable_view.py:124: {_err}")
        
        sort_mode = self.combo_sort.get()
        order_by = "doc_date ASC"
        if "Montant" in sort_mode: order_by = "total_ttc DESC"
        elif "Date Facture" in sort_mode: order_by = "doc_date DESC"
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Fetch pending documents with correct column names
            cursor.execute(f"""
                SELECT id, reference, supplier_name, doc_date,
                       COALESCE(revised_deadline, ''), total_ttc,
                       COALESCE(amount_paid, 0), status,
                       COALESCE(timbre_fiscal, 0)
                FROM purchase_documents 
                WHERE doc_type IN ('Facture', 'facture', 'facture_achat', 'Bon de Réception')
                AND status != 'Payé'
                AND (LOWER(COALESCE(supplier_name,'')) LIKE ? OR LOWER(COALESCE(reference,'')) LIKE ?)
                AND (total_ttc - COALESCE(amount_paid,0)) >= ?
                ORDER BY {order_by}
            """, (f"%{search}%", f"%{search}%", min_amt))
            
            rows = cursor.fetchall()
            
            total_owed = 0
            today_total = 0
            overdue_total = 0
            count = 0
            today_str = datetime.now().strftime("%Y-%m-%d")
            
            for i, r in enumerate(rows):
                did, ref, tier, dt, dead, total, paid, status, timbre = r
                remaining = total - paid
                total_owed += remaining
                
                # Aging Logic
                overdue_days = 0
                if dead:
                    try:
                        dead_dt = datetime.strptime(str(dead)[:10], "%Y-%m-%d")
                        delta = (datetime.now() - dead_dt).days
                        overdue_days = delta
                        if dead == today_str:
                            today_total += remaining
                        elif delta > 0:
                            overdue_total += remaining
                    except Exception as _err:
                        print(f"[WARN] accounts_payable_view.py:173: {_err}")
                
                # Visual Badges logic in Statut
                display_status = status
                if overdue_days > 0: display_status = f"En Retard (+{overdue_days}j)"
                
                zebra_tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.tree.insert("", "end", values=(
                    ref, tier, dt, dead, overdue_days, f"{total:.3f}", f"{remaining:.3f}", display_status
                ), iid=str(did), tags=(zebra_tag,))
                count += 1
                
            # Update summary cards
            self.cards["Total Dû"].config(text=f"{total_owed:,.3f} TND")
            self.cards["Échéances du Jour"].config(text=f"{today_total:,.3f} TND")
            self.cards["Retards de Paiement"].config(text=f"{overdue_total:,.3f} TND")
            self.cards["Nombre de Factures"].config(text=str(count))
            
            if count == 0:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, count=15)
                
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading AP: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def on_select(self, event):
        sel = self.tree.selection()
        if not sel: return
        
        did = sel[0]
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Use correct column names; gracefully handle missing optional cols
            cursor.execute("""
                SELECT COALESCE(timbre_fiscal, 0),
                       COALESCE(revised_deadline, '')
                FROM purchase_documents WHERE id=?
            """, (did,))
            row = cursor.fetchone()
            if not row:
                conn.close()
                return
            timbre, dead = row
            
            self.lbl_timbre.config(text=f"Timbre: {float(timbre):.3f} DT" if timbre else "Timbre: Non inclus")
            
            if dead:
                try:
                    dead_dt = datetime.strptime(str(dead)[:10], "%Y-%m-%d")
                    delta = (datetime.now() - dead_dt).days
                    self.lbl_aging.config(text=f"Âge: {delta} jours", fg="#c0392b" if delta > 0 else "#27ae60")
                except Exception:
                    self.lbl_aging.config(text="Âge: -")
            else:
                self.lbl_aging.config(text="Âge: - jours")
            
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] accounts_payable_view.py:232: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def pay_now(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Veuillez sélectionner une facture à régler.", parent=self.main_container)
            return
        
        did = sel[0]
        # Open OrdrePaiementView in a dedicated window
        try:
            from ordre_paiement_view import OrdrePaiementView
            win = tk.Toplevel(self.main_container)
            win.title("Ordre de Paiement")
            win.geometry("1100x700")
            try:
                win.state("zoomed")
            except Exception:
                pass
            OrdrePaiementView(win)
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'ouvrir le module de règlement:\n{e}", parent=self.main_container)

    def postpone_deadline(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Veuillez sélectionner une facture.", parent=self.main_container)
            return
        
        did = sel[0]
        from tkinter import simpledialog
        new_date = simpledialog.askstring("Échéance", "Nouvelle date (échéance) YYYY-MM-DD:")
        if new_date:
            conn = None
            try:
                datetime.strptime(str(new_date)[:10], "%Y-%m-%d")
                conn = get_db_connection()
                # Use deadline if column exists, else try adding it
                try:
                    conn.execute("UPDATE purchase_documents SET revised_deadline = ? WHERE id = ?", (new_date, did))
                except Exception:
                    conn.execute("ALTER TABLE purchase_documents ADD COLUMN revised_deadline TEXT")
                    conn.execute("UPDATE purchase_documents SET revised_deadline = ? WHERE id = ?", (new_date, did))
                conn.commit()
                conn.close()
                messagebox.showinfo("Succès", f"Échéance reportée au {new_date}", parent=self.main_container)
                self.load_data()
            except Exception:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", "Format de date invalide (YYYY-MM-DD)", parent=self.main_container)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

    def view_doc(self):
        messagebox.showinfo("Document", "Chargement du document numérisé...", parent=self.main_container)

    def toggle_dispute(self):
        sel = self.tree.selection()
        if not sel: return
        
        did = sel[0]
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT is_disputed FROM purchase_documents WHERE id = ?", (did,))
            row = cursor.fetchone()
            if not row:
                conn.close()
                return
            current = row[0] or 0
            new_val = 1 if current == 0 else 0
            
            cursor.execute("UPDATE purchase_documents SET is_disputed = ? WHERE id = ?", (new_val, did))
            conn.commit()
            conn.close()
            
            msg = "Facture mise en LITIGE. Relances bloquées." if new_val else "Litige levé."
            messagebox.showinfo("Litige", msg, parent=self.main_container)
            self.load_data()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Error", str(e), parent=self.main_container)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def export_pdf(self):
        from purchase_report_gen import show_print_preview
        rows = []
        for i in self.tree.get_children():
            v = self.tree.item(i)['values']
            rows.append([v[0], v[1], v[2], v[3], v[6], v[7]]) # Ref, Supp, Date, Echeance, Reste, Statut
            
        data = {
            'header': {
                'Document': 'ÉTAT DES DETTES FOURNISSEURS',
                'Date': datetime.now().strftime("%d/%m/%Y %H:%M"),
                'Total Dû': self.cards["Total Dû"].cget("text")
            },
            'table': {
                'cols': ["Réf Facture", "Fournisseur", "Date", "Échéance", "Reste à Payer", "Statut"],
                'rows': rows
            },
            'footer': {
                'NOMBRE DE FACTURES': self.cards["Nombre de Factures"].cget("text")
            }
        }
        show_print_preview("Etat Dettes Fournisseurs", data)
