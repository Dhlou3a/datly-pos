import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class ProcurementPlanningView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Master Layout
        main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        main_layout.pack(fill="both", expand=True, padx=10, pady=10)

        # 1. Procurement Intelligence Header
        stats_frame = tk.Frame(main_layout, bg="#ecf0f1")
        stats_frame.pack(fill="x", pady=(0, 10))
        
        self.card_rupture = self.create_stat_card(stats_frame, "Total Articles en Rupture", "0", "#c0392b")
        self.card_alert = self.create_stat_card(stats_frame, "Sous Seuil d'Alerte", "0", "#f39c12")
        self.card_budget = self.create_stat_card(stats_frame, "Estimation Budget Achat", "0.000 DT", "#2980b9")

        # 2. Controls Bar
        control_bar = tk.Frame(main_layout, bg="white", relief="solid", bd=1, padx=15, pady=15)
        control_bar.pack(fill="x", pady=(0, 10))
        
        tk.Label(control_bar, text="📋 PLANIFICATION DES ACHATS", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=(0, 20))
        
        # Filters
        tk.Label(control_bar, text="Fournisseur:", bg="white").pack(side="left")
        self.cb_supp = ttk.Combobox(control_bar, width=25)
        self.cb_supp.pack(side="left", padx=5)
        
        tk.Label(control_bar, text="Catégorie:", bg="white", padx=10).pack(side="left")
        self.cb_cat = ttk.Combobox(control_bar, width=20)
        self.cb_cat.pack(side="left", padx=5)
        
        tk.Button(control_bar, text="🔍 Calculer Besoins", bg="#34495e", fg="white", font=("Segoe UI", 9, "bold"), padx=15, command=self.load_data).pack(side="right")

        # 3. Data Grid
        grid_container = tk.Frame(main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(side="left", fill="both", expand=True)
        
        cols = ("Ref", "Désignation", "Stock Actuel", "Mini", "Maxi", "En cours", "Suggestion", "Fournisseur", "Dernier P.U")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", selectmode="extended")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120 if c == "Désignation" else 80, anchor="center" if c not in ["Ref", "Désignation"] else "w")
        self.tree.column("Désignation", width=250)
        self.tree.column("Suggestion", width=100)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 4. Action Sidebar
        self.sidebar = tk.Frame(main_layout, bg="#f5f6fa", width=220, relief="solid", bd=1)
        self.sidebar.pack(side="right", fill="y", padx=(10, 0))
        self.sidebar.pack_propagate(False)
        
        tk.Label(self.sidebar, text="LOGISTIQUE", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", pady=15).pack(anchor="w", padx=15)
        
        btns = [
            ("📝 Générer Commande", "#2ecc71", self.generate_po),
            ("📊 Analyse des Ventes", "#3498db", self.analyze_sales),
            ("⚠️ Ignorer l'Alerte", "#7f8c8d", self.ignore_alert),
            ("🖨️ Imprimer Liste", "#34495e", self.print_list),
            ("⚙️ Ajuster Seuils", "#8e44ad", self.adjust_thresholds)
        ]
        
        for txt, col, cmd in btns:
            tk.Button(self.sidebar, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", padx=15, pady=5, ipady=4)

        # Tags
        self.tree.tag_configure("Rupture", background="#fee7e6", foreground="#c0392b")
        self.tree.tag_configure("Alert", background="#fff9db", foreground="#d35400")

    def create_stat_card(self, parent, label, value, color):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, width=280, height=80, padx=15, pady=10)
        card.pack(side="left", padx=(0, 20))
        card.pack_propagate(False)
        tk.Label(card, text=label, bg="white", font=("Segoe UI", 8, "bold"), fg="#7f8c8d").pack(anchor="w")
        lbl_val = tk.Label(card, text=value, bg="white", font=("Segoe UI", 14, "bold"), fg=color)
        lbl_val.pack(anchor="w")
        return lbl_val

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Fetch "En cours" quantities
            cursor.execute("""
                SELECT product_id, SUM(quantity) 
                FROM purchase_order_lines pol
                JOIN purchase_orders po ON pol.po_id = po.id
                WHERE po.status IN ('En attente', 'En réception')
                GROUP BY product_id
            """)
            en_cours_map = dict(cursor.fetchall())
            
            # 2. Query stock for items requiring attention
            query = """
                SELECT id, barcode, product_name, quantity, seuil, seuil_max, fournisseur, purchase_price 
                FROM stock 
                WHERE quantity < seuil OR quantity <= 0
            """
            params = []
            
            # Combine filters
            if self.cb_supp.get():
                query += " AND fournisseur = ?"
                params.append(self.cb_supp.get())
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            ruptures = 0
            alerts = 0
            total_budget = 0
            
            for r in rows:
                p_id, bar, name, qty, mini, maxi, supp, price = r
                pending = en_cours_map.get(p_id, 0)
                
                # Formula: Suggested = Max - (Current + Pending)
                # Ensure we round to nearest whole number or logic
                suggested = maxi - (qty + pending)
                if suggested < 0: suggested = 0
                
                tag = ""
                if qty <= 0:
                    ruptures += 1
                    tag = "Rupture"
                elif qty < mini:
                    alerts += 1
                    tag = "Alert"
                
                budget_impact = suggested * price
                total_budget += budget_impact
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    bar, name, f"{qty:.0f}", f"{mini:.0f}", f"{maxi:.0f}", f"{pending:.0f}", 
                    f"{suggested:.0f}", supp, f"{price:.3f}"
                ), tags=(tag, zebra_tag), iid=str(p_id))

            self.card_rupture.config(text=str(ruptures))
            self.card_alert.config(text=str(alerts))
            self.card_budget.config(text=f"{total_budget:,.3f} DT")
            
            # Load comboboxes if empty
            if not self.cb_supp['values']:
                cursor.execute("SELECT DISTINCT fournisseur FROM stock WHERE fournisseur IS NOT NULL")
                self.cb_supp['values'] = [x[0] for x in cursor.fetchall()]
            
            conn.close()
        except Exception as e:
            print(f"Procurement Error: {e}")

    def generate_po(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Incomplet", "Sélectionnez les articles à ajouter à la commande.")
            return
        
        # Group by supplier
        orders = {}
        for iid in sel:
            vals = self.tree.item(iid)['values']
            supp = vals[7]
            if supp not in orders: orders[supp] = []
            orders[supp].append({
                'id': iid,
                'name': vals[1],
                'qty': float(str(vals[6] or 0).replace(",", ".").replace("DT", "").strip() or 0),
                'price': float(str(vals[8] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            })
            
        if messagebox.askyesno("Commande", f"Générer {len(orders)} bons de commandes groupés par fournisseur?"):
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                for supp, items in orders.items():
                    # Create PO Header (correct 4 bindings for 4 placeholders)
                    ref = f"PO-AUTO-{datetime.now().strftime('%m%d%H%M%S')}"
                    total_ht = sum(item['qty'] * item['price'] for item in items)
                    cursor.execute("""
                        INSERT INTO purchase_orders (order_number, supplier_name, status, total_ht, total_ttc, created_by)
                        VALUES (?, ?, 'En attente', ?, ?, 'System-Auto')
                    """, (ref, supp, total_ht, total_ht * 1.19))
                    po_id = cursor.lastrowid
                    
                    # Create Lines using actual purchase_order_lines schema
                    for item in items:
                        cursor.execute("""
                            INSERT INTO purchase_order_lines (order_id, product_id, product_name, quantity_ordered, unit_price_ht, total_line)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (po_id, item['id'], item['name'], item['qty'], item['price'], item['qty'] * item['price']))
                conn.commit()
                messagebox.showinfo("Succès", f"{len(orders)} Commandes générées en brouillon.")
                self.load_data()
            except Exception as e:
                if conn:
                    conn.rollback()
                messagebox.showerror("Error", str(e))
            finally:
                if conn:
                    conn.close()

    def analyze_sales(self):
        from datetime import timedelta
        sel = self.tree.selection()
        if not sel:
            # Global analysis
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
                cursor.execute("SELECT COUNT(*), SUM(quantity) FROM sales WHERE sale_date >= ?", (thirty_days_ago,))
                orders, total_qty = cursor.fetchone()
                conn.close()
                messagebox.showinfo("📊 Analyse Globale (30j)", 
                                  f"Commandes traitées: {orders or 0}\n"
                                  f"Volume total vendu: {total_qty or 0:.0f} unités\n"
                                  f"Moyenne Quotidienne: {(total_qty or 0)/30:.1f} unités")
            except Exception as _db_err:
                print(f"[DB WARN] procurement_planning_view.py:244: {_db_err}")
            return
        
        iid = sel[0]
        vals = self.tree.item(iid)['values']
        bar, name = vals[0], vals[1]
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            cursor.execute("SELECT SUM(quantity) FROM sales WHERE product_barcode = ? AND sale_date >= ?", (str(bar), thirty_days_ago))
            qty = cursor.fetchone()[0] or 0
            conn.close()
            
            messagebox.showinfo("📈 Analyse Article", 
                              f"Article: {name}\n"
                              f"Ventes (30 jours): {qty:.0f} unités\n"
                              f"Moyenne: {qty/30:.1f} / jour")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def ignore_alert(self):
        sel = self.tree.selection()
        if not sel: return
        if messagebox.askyesno("Ignorer", f"Ignorer l'alerte pour {len(sel)} articles pour cette session?"):
            for i in sel: self.tree.delete(i)

    def print_list(self):
        from purchase_report_gen import show_print_preview
        
        rows = []
        for i in self.tree.get_children():
            v = self.tree.item(i)['values']
            rows.append([v[0], v[1], v[2], v[3], v[4], v[6], v[7]])
            
        data = {
            'header': {
                'Document': 'PLAN D\'APPROVISIONNEMENT',
                'Date': datetime.now().strftime("%d/%m/%Y %H:%M"),
                'Fournisseur': self.cb_supp.get() or "Tous",
                'Source': 'Analyse des seuils de stock'
            },
            'table': {
                'cols': ["Ref", "Désignation", "Stock", "Mini", "Maxi", "Sugg.", "Fournisseur"],
                'rows': rows
            },
            'footer': {
                'BUDGET ESTIMÉ': self.card_budget.cget("text")
            }
        }
        show_print_preview("Planification Achat", data)

    def adjust_thresholds(self):
        sel = self.tree.selection()
        if not sel: 
            messagebox.showwarning("Sélection", "Sélectionnez un article pour ajuster ses seuils.")
            return
            
        iid = sel[0]
        vals = self.tree.item(iid)['values']
        name = vals[1]
        
        top = tk.Toplevel(self.parent)
        top.title(f"Ajuster Seuils: {name}")
        top.geometry("350x250")
        top.configure(bg="#f5f6fa")
        
        container = tk.Frame(top, bg="white", padx=20, pady=20, relief="solid", bd=1)
        container.pack(expand=True, fill="both", padx=10, pady=10)
        
        tk.Label(container, text=f"Paramètres: {name}", font=("Segoe UI", 9, "bold"), bg="white", fg="#2c3e50").pack(pady=(0, 15))
        
        f1 = tk.Frame(container, bg="white")
        f1.pack(fill="x", pady=5)
        tk.Label(f1, text="Stock Minimum:", bg="white", width=15, anchor="w").pack(side="left")
        e_min = tk.Entry(f1, bg="#ecf0f1", relief="flat", width=10)
        e_min.pack(side="left")
        e_min.insert(0, vals[3])
        
        f2 = tk.Frame(container, bg="white")
        f2.pack(fill="x", pady=5)
        tk.Label(f2, text="Stock Maximum:", bg="white", width=15, anchor="w").pack(side="left")
        e_max = tk.Entry(f2, bg="#ecf0f1", relief="flat", width=10)
        e_max.pack(side="left")
        e_max.insert(0, vals[4])
        
        def save():
            try:
                v_min = int(float((e_min.get() or "0").strip().replace(",", ".")))
                v_max = int(float((e_max.get() or "0").strip().replace(",", ".")))
                if v_min > v_max:
                    messagebox.showerror("Error", "Mini ne peut pas être > Maxi")
                    return
                    
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("UPDATE stock SET seuil=?, seuil_max=? WHERE id=?", (v_min, v_max, iid))
                conn.commit()
                conn.close()
                top.destroy()
                self.load_data()
                messagebox.showinfo("Succès", "Seuils mis à jour.")
            except ValueError:
                messagebox.showerror("Error", "Veuillez entrer des nombres entiers.")
            except Exception as e:
                messagebox.showerror("Error", str(e))
            
        tk.Button(container, text="ENREGISTRER", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", padx=20, pady=8, command=save).pack(pady=15)
