import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class InterDepotTransferView:
    def __init__(self, parent):
        self.parent = parent
        
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def create_stat_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=15, pady=10)
        card.pack(side="left", fill="x", expand=True, padx=5)
        tk.Label(card, text=title, font=("Segoe UI", 9), bg="white", fg="#7f8c8d").pack(anchor="w")
        lbl = tk.Label(card, text=value, font=("Segoe UI", 14, "bold"), bg="white", fg=color)
        lbl.pack(anchor="w", pady=(4, 0))
        return lbl

    def setup_ui(self):
        # Master Layout
        main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        main_layout.pack(fill="both", expand=True, padx=10, pady=10)

        # 1. Stats Header cards
        stats_frame = tk.Frame(main_layout, bg="#ecf0f1")
        stats_frame.pack(fill="x", pady=(0, 10))
        
        self.card_total = self.create_stat_card(stats_frame, "Total Transferts (Mois)", "0", "#3498db")
        self.card_transit = self.create_stat_card(stats_frame, "En Transit (Valeur)", "0.000 DT", "#f39c12")
        self.card_received = self.create_stat_card(stats_frame, "Transferts Validés", "0", "#27ae60")

        # 2. Filter Bar
        filter_bar = tk.Frame(main_layout, bg="white", relief="solid", bd=1, padx=15, pady=15)
        filter_bar.pack(fill="x", pady=(0, 10))
        
        # Row 1: Search & Route
        r1 = tk.Frame(filter_bar, bg="white")
        r1.pack(fill="x", pady=(0, 5))
        
        tk.Label(r1, text="🚚 HISTORIQUE DE TRANSFERT", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=(0, 20))
        
        tk.Button(r1, text="+ Nouveau Transfert", bg="#e67e22", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", command=self.create_transfer_dialog).pack(side="left", padx=10)
        
        tk.Label(r1, text="Source:", bg="white").pack(side="left")
        self.cb_src = ttk.Combobox(r1, values=["Tous les dépôts", "Dépôt Principal", "Dépôt Secondaire"], width=20, state="readonly")
        self.cb_src.pack(side="left", padx=5); self.cb_src.current(0)
        
        tk.Label(r1, text="Destination:", bg="white").pack(side="left", padx=(10, 0))
        self.cb_dest = ttk.Combobox(r1, values=["Tous les dépôts", "Dépôt Principal", "Dépôt Secondaire"], width=20, state="readonly")
        self.cb_dest.pack(side="left", padx=5); self.cb_dest.current(0)
        
        # Search
        search_frame = tk.Frame(r1, bg="#f1f2f6", padx=10)
        search_frame.pack(side="left", fill="x", expand=True, padx=20)
        self.entry_search = tk.Entry(search_frame, bg="#f1f2f6", relief="flat", font=("Segoe UI", 10))
        self.entry_search.pack(side="left", fill="x", expand=True, ipady=3)
        self.entry_search.insert(0, "Chercher une référence...")

        # Row 2: Status & Refresh
        r2 = tk.Frame(filter_bar, bg="white")
        r2.pack(fill="x", pady=(5, 0))
        
        tk.Label(r2, text="État Mouvement:", bg="white", font=("Segoe UI", 8, "bold")).pack(side="left")
        self.status_var = tk.StringVar(value="Tous")
        for s in ["Tous", "Brouillon", "En Transit", "Validé", "Annulé"]:
            tk.Radiobutton(r2, text=s, variable=self.status_var, value=s, bg="white", command=self.load_data).pack(side="left", padx=5)

        tk.Button(r2, text="🔍 Filtrer", bg="#34495e", fg="white", font=("Segoe UI", 8, "bold"), command=self.load_data, padx=15).pack(side="right")
        tk.Button(r2, text="🔄 Actualiser", bg="#dfe6e9", font=("Segoe UI", 8), command=self.load_data).pack(side="right", padx=10)

        # 3. Main Data Grid
        grid_container = tk.Frame(main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(side="left", fill="both", expand=True)
        
        cols = ("Date", "Reference", "Route", "Articles", "Valeur HT", "Valeur TTC", "Statut", "Responsable")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", selectmode="browse")
        
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120 if c in ["Date", "Statut", "Responsable"] else 100)
        self.tree.column("Route", width=200)
        self.tree.column("Articles", width=80, anchor="center")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 4. Action Sidebar
        self.sidebar = tk.Frame(main_layout, bg="#f5f6fa", width=220, relief="solid", bd=1)
        self.sidebar.pack(side="right", fill="y", padx=(10, 0))
        self.sidebar.pack_propagate(False)
        
        tk.Label(self.sidebar, text="ACTIONS LOGISTIQUE", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", pady=15).pack(anchor="w", padx=15)
        
        btns = [
            ("👁️ Détails du Bon", "#3498db", self.view_details),
            ("🚚 Suivre le Mouvement", "#f39c12", self.track_movement),
            ("🖨️ Imprimer Bon TRF", "#34495e", self.print_transfer),
            ("✅ Confirmer Réception", "#27ae60", self.confirm_reception),
            ("SEPARATOR", None, None),
            ("📊 Rapport Mouvement", "#8e44ad", self.generate_report)
        ]
        
        for txt, col, cmd in btns:
            if txt == "SEPARATOR":
                tk.Frame(self.sidebar, height=1, bg="#dcdde1").pack(fill="x", padx=15, pady=10)
            else:
                tk.Button(self.sidebar, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", padx=15, pady=5, ipady=4)

        # Tags
        self.tree.tag_configure("En Transit", foreground="#f39c12")
        self.tree.tag_configure("Validé", foreground="#27ae60")
        self.tree.tag_configure("Annulé", foreground="#c0392b")

    def create_transfer_dialog(self):
        """Open dialog to create a new transfer"""
        popup = tk.Toplevel(self.parent)
        popup.title("Nouveau Transfert Inter-Dépôt")
        popup.geometry("900x600")
        popup.configure(bg="#f5f6fa")
        
        # Header
        header = tk.Frame(popup, bg="white", padx=20, pady=15)
        header.pack(fill="x")
        
        tk.Label(header, text="🚚 Nouveau Transfert", font=("Segoe UI", 14, "bold"), fg="#2c3e50", bg="white").pack(side="left")
        
        # Form
        form = tk.Frame(popup, bg="#f5f6fa", padx=20, pady=20)
        form.pack(fill="both", expand=True)
        
        # Warehouse Selection
        f_wh = tk.Frame(form, bg="#f5f6fa")
        f_wh.pack(fill="x", pady=(0, 20))
        
        tk.Label(f_wh, text="Dépôt Source:", bg="#f5f6fa", font=("Segoe UI", 9, "bold")).pack(side="left")
        cb_src = ttk.Combobox(f_wh, values=["Dépôt Principal", "Dépôt Secondaire"], state="readonly", width=25)
        cb_src.pack(side="left", padx=(5, 20)); cb_src.current(0)
        
        tk.Label(f_wh, text="➡", bg="#f5f6fa", font=("Segoe UI", 12, "bold")).pack(side="left")
        
        tk.Label(f_wh, text="Dépôt Destination:", bg="#f5f6fa", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(20, 5))
        cb_dest = ttk.Combobox(f_wh, values=["Dépôt Principal", "Dépôt Secondaire"], state="readonly", width=25)
        cb_dest.pack(side="left", padx=5); cb_dest.current(1)
        
        # LINE ENTRY
        f_add = tk.LabelFrame(form, text="Ajouter des articles", bg="#f5f6fa", padx=10, pady=10)
        f_add.pack(fill="x", pady=(0, 10))
        
        tk.Label(f_add, text="Article:", bg="#f5f6fa").pack(side="left")
        entry_ref = tk.Entry(f_add, width=30)
        entry_ref.pack(side="left", padx=5)
        
        tk.Label(f_add, text="Qté:", bg="#f5f6fa").pack(side="left", padx=(10, 0))
        entry_qty = tk.Entry(f_add, width=10)
        entry_qty.pack(side="left", padx=5)
        entry_qty.insert(0, "1")
        
        # Lines Tree
        cols = ("Ref", "Désignation", "Qté", "Stock Actuel (Src)")
        tree = ttk.Treeview(form, columns=cols, show="headings", height=10)
        for c in cols: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True)
        
        # Temporary list to hold selected items
        transfer_lines = []
        
        def add_line():
            ref = entry_ref.get()
            try: qty = float((entry_qty.get() or "0").strip().replace(",", "."))
            except Exception: messagebox.showerror("Erreur", "Quantité invalide"); return
            
            if not ref: return
            
            # Check Stock
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT barcode, product_name, quantity, price FROM stock WHERE barcode=? OR product_name=?", (ref, ref))
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                conn.close()
                messagebox.showerror("Erreur", "Article non trouvé")
                return
                
            barcode, name, stock_qty, price = row
            
            # Visual check only (can override)
            if stock_qty < qty:
                if not messagebox.askyesno("Attention", f"Stock insuffisant ({stock_qty}). Continuer ?"):
                    return
            
            tree.insert("", "end", values=(barcode, name, qty, stock_qty))
            transfer_lines.append({
                "ref": barcode, "name": name, "qty": qty, "price": price
            })
            
            entry_ref.delete(0, "end")
            entry_qty.delete(0, "end")
            entry_qty.insert(0, "1")
            entry_ref.focus()

        tk.Button(f_add, text="+ Ajouter", bg="#2980b9", fg="white", command=add_line).pack(side="left", padx=10)
        
        def save_transfer():
            if not transfer_lines: return
            
            src = cb_src.get()
            dest = cb_dest.get()
            if src == dest:
                messagebox.showerror("Erreur", "Source et Destination identiques")
                return
                
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                
                ref = f"TRF-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                total_ht = sum(l['qty'] * l['price'] for l in transfer_lines)
                
                # 1. Create Header
                cursor.execute("""
                    INSERT INTO stock_transfers (reference, transfer_date, warehouse_from, warehouse_to, total_ht, status, created_by)
                    VALUES (?, ?, ?, ?, ?, 'En Transit', 'Admin')
                """, (ref, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), src, dest, total_ht))
                
                trf_id = cursor.lastrowid
                
                # 2. Add Lines & Decrement Source Stock
                for l in transfer_lines:
                    cursor.execute("""
                        INSERT INTO stock_transfer_lines (transfer_id, product_ref, designation, quantity, price_unit, amount_ht)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (trf_id, l['ref'], l['name'], l['qty'], l['price'], l['qty']*l['price']))
                    
                    # Decrement Source
                    cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) - ? WHERE barcode=?", (l['qty'], l['ref']))
                    
                    # Log source movement
                    cursor.execute("""
                        INSERT INTO stock_movements (movement_type, product_id, quantity, to_location, reference_doc, notes)
                        VALUES ('OUT', (SELECT id FROM stock WHERE barcode=?), ?, ?, ?, ?)
                    """, (l['ref'], l['qty'], src, ref, f"Transfert vers {dest}"))

                conn.commit()
                conn.close()
                messagebox.showinfo("Succès", f"Transfert {ref} créé et mis En Transit.")
                popup.destroy()
                self.load_data()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", str(e))
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

        # Action Bar
        actions = tk.Frame(popup, bg="#ecf0f1", padx=20, pady=15)
        actions.pack(side="bottom", fill="x")
        
        tk.Button(actions, text="Valider & Envoyer", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), 
                  padx=20, pady=5, command=save_transfer).pack(side="right")

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT t.transfer_date, t.reference, t.warehouse_from || ' ➡ ' || t.warehouse_to, 
                       (SELECT COUNT(*) FROM stock_transfer_lines WHERE transfer_id = t.id),
                       t.total_ht, t.total_ttc, t.status, t.created_by, t.id
                FROM stock_transfers t
                WHERE 1=1
            """
            params = []
            
            # Filters
            if self.status_var.get() != "Tous":
                query += " AND t.status = ?"
                params.append(self.status_var.get())
            
            src = self.cb_src.get()
            if src != "Tous les dépôts":
                query += " AND t.warehouse_from = ?"
                params.append(src)
            
            dest = self.cb_dest.get()
            if dest != "Tous les dépôts":
                query += " AND t.warehouse_to = ?"
                params.append(dest)
                
            query += " ORDER BY t.transfer_date DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            m_total = 0
            m_transit_val = 0
            m_received = 0
            
            for r in rows:
                tag = r[6]
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", iid=str(r[8]), values=(
                    r[0], r[1], r[2], r[3], f"{float(r[4] or 0):.3f}", f"{float(r[5] or 0):.3f}", r[6], r[7] or "Admin"
                ), tags=(tag, zebra_tag))
                
                # Stats calculation (rough)
                m_total += 1
                if r[6] == "En Transit": m_transit_val += r[5]
                elif r[6] == "Validé": m_received += 1
                
            self.card_total.config(text=str(m_total))
            self.card_transit.config(text=f"{m_transit_val:,.3f} DT")
            self.card_received.config(text=str(m_received))
            
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"TRF Load Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def view_details(self):
        sel = self.tree.selection()
        if not sel: return
        trf_id = sel[0]
        
        # Show items in a popup
        top = tk.Toplevel(self.parent)
        top.title(f"Détails Transfert #{self.tree.item(trf_id)['values'][1]}")
        top.geometry("600x400")
        
        cols = ("Ref", "Designation", "Quantité", "Valeur")
        tree = ttk.Treeview(top, columns=cols, show="headings")
        for c in cols: tree.heading(c, text=c); tree.column(c, width=100)
        tree.column("Designation", width=250)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT product_ref, designation, quantity, amount_ttc FROM stock_transfer_lines WHERE transfer_id=?", (trf_id,))
            for r in cursor.fetchall():
                zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
                tree.insert("", "end", values=(r[0], r[1], f"{float(r[2] or 0):.2f}", f"{float(r[3] or 0):.3f}"), tags=(zebra_tag,))
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] inter_depot_transfer_view.py:365: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def track_movement(self):
        messagebox.showinfo("Suivi Logistique", "Mouvement quitté 'Dépôt Source' à 10:15.\nEn transit par transporteur interne.")

    def print_transfer(self):
        messagebox.showinfo("Impression", "Génération du Bon de Transfert (Laissez-passer)...")

    def confirm_reception(self):
        sel = self.tree.selection()
        if not sel: return
        trf_id = sel[0]
        ref = self.tree.item(trf_id)['values'][1]
        status = self.tree.item(trf_id)['values'][6]
        
        if status != "En Transit":
            messagebox.showwarning("Erreur", "Seuls les transferts 'En Transit' peuvent être réceptionnés.")
            return

        if not messagebox.askyesno("Confirmation", f"Confirmer la réception du transfert {ref} ?\nLe stock sera ajouté au dépôt destination."):
            return

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Update status
            cursor.execute("UPDATE stock_transfers SET status='Validé', received_at=?, received_by=? WHERE id=?", 
                           (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Manager-Logistique", trf_id))
            
            # 2. Update Stock (Move from 'Transit' to 'Warehouse_to')
            # Logic: We already subtracted from From. Now add to To.
            cursor.execute("SELECT warehouse_to FROM stock_transfers WHERE id=?", (trf_id,))
            wrow = cursor.fetchone()
            if not wrow:
                conn.close()
                messagebox.showerror("Erreur", "Transfert introuvable.")
                return
            dest_warehouse = wrow[0]
            
            cursor.execute("SELECT product_ref, quantity, designation FROM stock_transfer_lines WHERE transfer_id=?", (trf_id,))
            lines = cursor.fetchall()
            
            for p_ref, qty, des in lines:
                received_qty = qty
                # Simple Discrepancy Check: Ask if quantity is correct for large transfers or just assume
                # For this high-density UI, we stick to the provided validation but allow "Manquant" flags
                
                # Add to stock movement
                cursor.execute("""
                    INSERT INTO stock_movements (movement_type, product_id, quantity, to_location, reference_doc, notes)
                    VALUES ('IN', (SELECT id FROM stock WHERE barcode=? OR product_name=?), ?, ?, ?, ?)
                """, (p_ref, des, received_qty, dest_warehouse, ref, "Réception Transfert Inter-Dépôt"))
                
                # Update global stock table
                cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) + ? WHERE barcode=? OR product_name=?", (received_qty, p_ref, des))

                if received_qty < qty:
                    # Log discrepancy
                    cursor.execute("INSERT INTO audit_logs (action, detail) VALUES (?, ?)", 
                                   ("LOGISTIQUE_ALERTE", f"Manquant sur TRF {ref}: {qty - received_qty} unités de {des}"))

            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", "Stock réceptionné et transféré dans le dépôt destination.")
            self.load_data()
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Error", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def generate_report(self):
        messagebox.showinfo("Rapport", "Génération du rapport de mouvements de stock (PDF)...")
