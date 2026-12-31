import tkinter as tk
from tkinter import ttk, simpledialog
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from inventory import InventoryWindow
from activity_logger import log_activity
from stock_tax_report import StockTaxReportWindow
from stock_depot_views import StockParDepotsWindow, StockTousLesDepotsWindow
from serial_number_ui import SerialNumberTrackingWindow
from stock_by_invoice_gui import StockByInvoiceWindow
from stock_history_gui import StockHistoryWindow
from stock_movements_ui import StockMovementsWindow

from bon_chargement import BonChargementWindow
from stock_loss_gui import StockLossWindow
from stock_alerts_gui import StockAlertsWindow
from stock_labels_gui import StockLabelsWindow
from article_management import ManageMarquesWindow, ManageFamillesWindow, ManageRayonsWindow, ManageSubFamiliesWindow, ManageGammesWindow
from comprehensive_product_form import ComprehensiveProductForm

class StockTab:
    def __init__(self, master):
        self.master = master
        self.frame = tk.Frame(master, bg="white")
        self.frame.pack(fill="both", expand=True)

        # === LEFT SIDEBAR ===
        self.sidebar_container = tk.Frame(self.frame, bg="#f5f6fa", width=250, bd=1, relief="solid")
        self.sidebar_container.pack(side="left", fill="y")
        self.sidebar_container.pack_propagate(False)

        # Scrollable area for sidebar
        self.sidebar_canvas = tk.Canvas(self.sidebar_container, bg="#f5f6fa", highlightthickness=0, width=250)
        self.sidebar_scrollbar = ttk.Scrollbar(self.sidebar_container, orient="vertical", command=self.sidebar_canvas.yview)
        self.sidebar = tk.Frame(self.sidebar_canvas, bg="#f5f6fa", width=250)

        self.sidebar.bind(
            "<Configure>",
            lambda e: self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox("all"))
        )

        self.sidebar_canvas.create_window((0, 0), window=self.sidebar, anchor="nw", width=250)
        self.sidebar_canvas.configure(yscrollcommand=self.sidebar_scrollbar.set)

        self.sidebar_canvas.pack(side="left", fill="both", expand=True)
        self.sidebar_scrollbar.pack(side="right", fill="y")

        # Sidebar Title
        tk.Label(self.sidebar, text="Stock", font=("Segoe UI", 12, "bold"), bg="#f5f6fa", fg="#2d3436", anchor="w").pack(fill="x", padx=10, pady=10)

        # Sidebar Buttons
        menu_items = [
            ("📦", "Stock principal", lambda: self.switch_view("stock")),
            ("📊", "Etat de stock par TAX", lambda: StockTaxReportWindow(self.master)),
            ("📑", "Etat de stock / NS", lambda: SerialNumberTrackingWindow(self.master)),
            ("🧾", "Etat de stock par facture", lambda: StockByInvoiceWindow(self.master)),
            ("📅", "Stock à une date", lambda: StockHistoryWindow(self.master)),
        ]

        for icon, text, cmd in menu_items:
             self.create_sidebar_btn(icon, text, cmd)

        # Divider
        tk.Frame(self.sidebar, bg="#bdc3c7", height=1).pack(fill="x", pady=5)
        
        # Second Group
        tk.Label(self.sidebar, text="Inventaire", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", anchor="w").pack(fill="x", padx=10, pady=5)
        
        inv_items = [
            ("➕", "Saisie d'inventaire", self.open_inventory_entry),
            ("📋", "Liste inventaires", lambda: self.switch_view("inventory_list"))
        ]
        for icon, text, cmd in inv_items:
             self.create_sidebar_btn(icon, text, cmd)

        # Divider
        tk.Frame(self.sidebar, bg="#bdc3c7", height=1).pack(fill="x", pady=5)
        
         # Documents Group
        tk.Label(self.sidebar, text="Documents", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", anchor="w").pack(fill="x", padx=10, pady=5)
        
        doc_items = [
            # ("⬆️", "Bon de sortie", lambda: StockMovementsWindow(self.master)), # Masqué pour Retail

            # ("🚚", "Bons de chargement", lambda: BonChargementWindow(self.master)), # Masqué pour Retail
            ("🗑️", "Pertes", lambda: StockLossWindow(self.master)),
            ("🖊️", "Correction Manuelle", self.show_adjustment),
            # ("🔄", "Transfert Inter-Dépôts", self.show_transfert) # Masqué pour Retail
        ]
        for icon, text, cmd in doc_items:
             self.create_sidebar_btn(icon, text, cmd)
             
         # Operations Group
        tk.Label(self.sidebar, text="Opérations", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", anchor="w").pack(fill="x", padx=10, pady=5)
        
        op_items = [
            ("🏷️", "Etiquettes", lambda: StockLabelsWindow(self.master)),
            ("🔔", "Stock Alerte", lambda: StockAlertsWindow(self.master)),
            ("💎", "Consommation Interne", self.open_internal_consumption)
        ]
        for icon, text, cmd in op_items:
             self.create_sidebar_btn(icon, text, cmd)

        # Données de base removed as per user request (present in Articles)



        # === MAIN CONTENT AREA ===
        self.content_area = tk.Frame(self.frame, bg="white")
        self.content_area.pack(side="left", fill="both", expand=True)

        # We will maintain the current view frame here
        self.current_view_frame = None
        
        # Initialize with Stock View
        self.switch_view("stock")


    def create_sidebar_btn(self, icon, text, command=None):
        btn = tk.Frame(self.sidebar, bg="#f5f6fa", cursor="hand2", highlightthickness=0)
        btn.pack(fill="x", pady=1)
        
        lbl_icon = tk.Label(btn, text=icon, font=("Segoe UI", 10), bg="#f5f6fa", width=3, highlightthickness=0)
        lbl_icon.pack(side="left", padx=(10, 5), pady=5)
        
        lbl_text = tk.Label(btn, text=text, font=("Segoe UI", 9), bg="#f5f6fa", fg="#2d3436", anchor="w", highlightthickness=0)
        lbl_text.pack(side="left", fill="x", expand=True, pady=5)

        def on_enter(e):
            for w in [btn, lbl_icon, lbl_text]:
                w.config(bg="#dfe6e9")
        def on_leave(e):
            # Only revert color if the mouse has actually left the whole button area
            x, y = btn.winfo_pointerxy()
            widget = btn.winfo_containing(x, y)
            if widget not in [btn, lbl_icon, lbl_text]:
                for w in [btn, lbl_icon, lbl_text]:
                    w.config(bg="#f5f6fa")

        for w in [btn, lbl_icon, lbl_text]:
            if command:
                w.bind("<Button-1>", lambda e: command())
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

    def on_hover(self, btn, icon, text, entering):
        color = "#dfe6e9" if entering else "#f5f6fa"
        btn.config(bg=color)
        icon.config(bg=color)
        text.config(bg=color)

    def switch_view(self, view_name):
        # Destroy current view contents
        if self.current_view_frame:
            self.current_view_frame.destroy()
            
        self.current_view_frame = tk.Frame(self.content_area, bg="white")
        self.current_view_frame.pack(fill="both", expand=True)
        
        if view_name == "stock":
            self.create_stock_view(self.current_view_frame)
        elif view_name == "inventory_list":
            self.create_inventory_list_view(self.current_view_frame)
        elif view_name == "transfert":
            from stock_transfer_ui import StockTransferView
            StockTransferView(self.current_view_frame)
        elif view_name == "adjustment":
            from stock_adjustment_ui import StockAdjustmentView
            StockAdjustmentView(self.current_view_frame)
        elif view_name == "consumption":
            from internal_consumption_view import InternalConsumptionView
            InternalConsumptionView(self.current_view_frame)


    def show_transfert(self):
        self.switch_view("transfert")

    def open_internal_consumption(self):
        self.switch_view("consumption")

    def show_adjustment(self):
        import tkinter as tk
        from stock_adjustment_ui import StockAdjustmentView
        top = tk.Toplevel(self.master)
        top.title("Correction Manuelle du Stock — Datly")
        sw = top.winfo_screenwidth()
        sh = top.winfo_screenheight()
        top.geometry(f"{sw}x{max(sh - 60, 720)}+0+0")
        try:
            top.state("zoomed")
        except Exception:
            pass
        StockAdjustmentView(top)


    # ================= STOCK VIEW =================
    # ================= STOCK VIEW =================
    def create_stock_view(self, parent):
        # Filters Bar
        filters_frame = tk.Frame(parent, bg="white", pady=10, padx=10)
        filters_frame.pack(fill="x")

        def create_filter(p, label, is_combobox=False):
            f = tk.Frame(p, bg="white")
            f.pack(side="left", padx=5)
            tk.Label(f, text=label, font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w")
            
            if is_combobox:
                widget = ttk.Combobox(f, width=15, font=("Segoe UI", 9), state="readonly")
                widget.bind("<<ComboboxSelected>>", lambda e: self.load_products()) 
            else:
                widget = tk.Entry(f, width=15, relief="solid", bd=1)
                
            widget.pack(pady=(2,0))
            return widget

        self.rayon_filter = create_filter(filters_frame, "Filtre par Rayon", is_combobox=True)
        self.famille_filter = create_filter(filters_frame, "Filtre par Famille", is_combobox=True)
        create_filter(filters_frame, "Filtre par Référence")
        
        f_desig = tk.Frame(filters_frame, bg="white")
        f_desig.pack(side="left", padx=5, fill="x", expand=True)
        tk.Label(f_desig, text="Recherche (Code/Désignation)", font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w")
        
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.on_search_change)
        
        tk.Entry(f_desig, textvariable=self.search_var, width=30, relief="solid", bd=1).pack(fill="x", pady=(2,0))

        tk.Button(filters_frame, text="Filtrer", bg="#2563eb", fg="white", font=("Segoe UI", 10, "bold"),
                  bd=0, relief="flat", padx=16, pady=8, cursor="hand2", command=self.load_products).pack(side="left", padx=10, pady=(12, 0))

        # Table
        table_container = tk.Frame(parent, bg="white")
        table_container.pack(fill="both", expand=True, padx=10, pady=5)

        # Style is now managed globally in main.py
        from table_styling import apply_global_style, apply_zebra_tags
        apply_global_style()

        columns = ("CODE", "DESIGNATION", "QTE", "P.ACHAT", "P.DETAIL", "P.GROS", "TOTAL", "CATEGORIE")
        self.tree = ttk.Treeview(table_container, columns=columns, show="headings", height=20)
        apply_zebra_tags(self.tree)
        self.tree.bind("<Double-1>", self.edit_product)
        self.tree.bind("<Double-1>", self.edit_product)

        
        
        self.tree.column("CODE", width=100)
        self.tree.column("DESIGNATION", width=300)
        self.tree.column("QTE", width=60, anchor="e")
        self.tree.column("P.ACHAT", width=80, anchor="e")
        self.tree.column("P.DETAIL", width=80, anchor="e")
        self.tree.column("P.GROS", width=80, anchor="e")
        self.tree.column("TOTAL", width=100, anchor="e")
        self.tree.column("CATEGORIE", width=120)

        for col in columns:
            self.tree.heading(col, text=col)

        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Footer
        footer = tk.Frame(parent, bg="white", height=40)
        footer.pack(fill="x", side="bottom")
        tk.Label(footer, text="VALEUR TOTALE STOCK (P.ACHAT):", font=("Segoe UI", 9, "bold"), bg="white").pack(side="left", padx=10, pady=10)
        self.lbl_total_value = tk.Label(footer, text="0.000 TND", font=("Segoe UI", 11, "bold"), bg="white", fg="#27ae60")
        self.lbl_total_value.pack(side="left", padx=10)
        
        # Load Data
        self.load_filter_options()
        self.load_products()


    def on_search_change(self, *args):
        # Debounce logic
        if hasattr(self, '_after_id'):
            self.master.after_cancel(self._after_id)
        
        self.current_search_term = self.search_var.get()
        self._after_id = self.master.after(500, self.load_products)

    def open_product_modal(self):
        """Modal to add a new product - Restoring TicTaac Comprehensive Form"""
        try:
            from comprehensive_product_form import ComprehensiveProductForm
            # ComprehensiveProductForm handles its own window
            ComprehensiveProductForm(self.master)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'ouverture du formulaire: {e}", parent=self.master)

    def edit_product(self, event=None):
        """Open product for editing"""
        if not hasattr(self, 'tree') or not self.tree.selection(): return
        
        conn = None
        try:
            item = self.tree.selection()[0]
            values = self.tree.item(item, 'values')
            # Look up by barcode or name since ID is not in columns
            barcode = values[0]
            name = values[1]
            
            conn = get_db_connection()
            cursor = conn.cursor()
            if barcode:
                cursor.execute("SELECT id FROM stock WHERE barcode=?", (barcode,))
            else:
                cursor.execute("SELECT id FROM stock WHERE product_name=?", (name,))
                
            row = cursor.fetchone()
            conn.close()
            
            if row:
                from comprehensive_product_form import ComprehensiveProductForm
                ComprehensiveProductForm(self.master, product_id=row[0])
            else:
                messagebox.showerror("Erreur", "Article non trouvé dans la base", parent=self.master)
                
        except Exception as e:
            print(f"Edit error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass


    # ================= INVENTORY LIST VIEW =================
    def create_inventory_list_view(self, parent):
        # Search / Date Filter
        search_frame = tk.Frame(parent, bg="white", pady=10, padx=10)
        search_frame.pack(fill="x")
        
        tk.Entry(search_frame, width=15).pack(side="left", padx=2) # Date 1
        tk.Entry(search_frame, width=15).pack(side="left", padx=2) # Date 2
        
        ttk.Combobox(search_frame, values=["Période"], width=10).pack(side="left", padx=5)
        
        tk.Button(search_frame, text="Rechercher", bg="#f1f5f9", fg="#1e293b", font=("Segoe UI", 10, "bold"),
                  relief="flat", bd=0, padx=16, pady=9, cursor="hand2", command=self.search_inventory).pack(side="left", padx=10)
        
        # Right buttons (touch-sized Datly palette)
        tk.Button(search_frame, text="Consulter", bg="#f1f5f9", fg="#1e293b", font=("Segoe UI", 10),
                  relief="flat", bd=0, padx=16, pady=9, cursor="hand2", command=self.open_selected_inventory).pack(side="right", padx=5)
        tk.Button(search_frame, text="Appliquer au Stock", bg="#2563eb", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", bd=0, padx=18, pady=9, cursor="hand2", command=self.apply_inventory_to_stock).pack(side="right", padx=5)
        tk.Button(search_frame, text="Imprimer", bg="#f1f5f9", fg="#1e293b", font=("Segoe UI", 10),
                  relief="flat", bd=0, padx=16, pady=9, cursor="hand2", command=self.print_inventory_list).pack(side="right", padx=5)
        
        # Table
        table_container = tk.Frame(parent, bg="white")
        table_container.pack(fill="both", expand=True, padx=10, pady=5)
        
        from table_styling import apply_global_style, apply_zebra_tags
        apply_global_style()
        
        columns = ("hidden_id", "CheckBox", "Date", "Libellé", "Total TTC", "ECART", "Réajustement")
        tree = ttk.Treeview(table_container, columns=columns, show="headings")
        apply_zebra_tags(tree)
        
        
        tree.column("hidden_id", width=0, stretch=False) # Hide it
        tree.column("CheckBox", width=30)
        tree.column("Date", width=100)
        tree.column("Libellé", width=400)
        tree.column("Total TTC", width=100, anchor="e")
        tree.column("ECART", width=100, anchor="e")
        tree.column("Réajustement", width=120, anchor="center")
        
        tree.heading("hidden_id", text="")
        tree.heading("CheckBox", text="☐")
        for col in columns[2:]:
            tree.heading(col, text=col)
            
        tree.pack(fill="both", expand=True)
        
        # Load Inventory Data
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, date_creation, titre, total_inv, total_ecart, status FROM inventaires ORDER BY id DESC")
            rows = cursor.fetchall()
            conn.close()
            
            for i, row in enumerate(rows):
                i_id, date, titre, total, ecart, status = row
                
                # Use checkmark for Validated
                status_icon = "✔️" if status == "Validé" else "Draft"
                
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                tree.insert("", "end", values=(i_id, "☐", date, titre, f"{total:.3f}", f"{ecart:.3f}", status_icon), tags=(tag,))
            
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(tree, 20)
                
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading inventories: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
            
        self.tree = tree # Save ref for selection

    def load_filter_options(self):
        """Fetch distinct categories from database and populate Comboboxes"""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Load from shelves (Rayons)
            cursor.execute("SELECT name FROM shelves WHERE name IS NOT NULL AND name != '' ORDER BY name")
            rayons = [row[0] for row in cursor.fetchall()]
            rayons.insert(0, "")
            
            # Load from families (Familles)
            cursor.execute("SELECT name FROM families WHERE name IS NOT NULL AND name != '' ORDER BY name")
            familles = [row[0] for row in cursor.fetchall()]
            familles.insert(0, "")
            
            conn.close()
            
            if hasattr(self, 'rayon_filter'): self.rayon_filter['values'] = rayons
            if hasattr(self, 'famille_filter'): self.famille_filter['values'] = familles
                
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading filters: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def load_products(self):
        """Load products from database into the treeview"""
        if not hasattr(self, 'tree'): return

        # Check if we are potentially on the inventory tab by mistake
        try:
           if "hidden_id" in self.tree['columns']: return
        except Exception as _err:
            print(f"[WARN] stock.py:427: {_err}")

        for item in self.tree.get_children():
            self.tree.delete(item)
            
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            where_clause = " WHERE 1=1"
            params = []
            
            rayon = self.rayon_filter.get() if hasattr(self, 'rayon_filter') else ""
            famille = self.famille_filter.get() if hasattr(self, 'famille_filter') else ""
            
            # Use self.search_term if available (from debounce)
            search_query = getattr(self, 'current_search_term', "")

            if rayon:
                where_clause += " AND TRIM(rayon) = ?"
                params.append(rayon.strip())
            if famille:
                where_clause += " AND TRIM(famille) = ?"
                params.append(famille.strip())
            
            if search_query:
                where_clause += " AND (product_name LIKE ? OR barcode LIKE ?)"
                params.append(f"%{search_query}%")
                params.append(f"%{search_query}%")

            # Exact totals across ALL matching products (even if >1000 SKUs)
            cursor.execute(
                "SELECT COALESCE(SUM(quantity), 0), COALESCE(SUM(quantity * COALESCE(purchase_price, 0)), 0) FROM stock" + where_clause,
                params,
            )
            tot_row = cursor.fetchone() or (0, 0.0)
            total_qty = float(tot_row[0] or 0)
            total_stock_value = float(tot_row[1] or 0.0)

            query = (
                "SELECT id, product_name, barcode, quantity, price, purchase_price, prix_gros, category, numero_serie, seuil "
                "FROM stock" + where_clause + " ORDER BY id DESC LIMIT 1000"
            )
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            for row in rows:
                p_id = row[0]
                name = row[1] or "Sans nom"
                barcode = row[2] or ""
                qty = float(row[3] or 0)
                retail_price = float(row[4] or 0.0)
                purchase_price = float(row[5] or 0.0)
                wholesale_price = float(row[6] or 0.0)
                category = row[7] or ""
                imei = row[8] or ""
                seuil = float(row[9] or 0) # Min Stock
                
                row_total = qty * purchase_price
                
                # Determine tag
                tag = 'evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow'
                if qty <= seuil and seuil > 0:
                    tag = 'low_stock'

                self.tree.insert("", "end", values=(
                    barcode, 
                    name, 
                    qty, 
                    f"{purchase_price:.3f}",
                    f"{retail_price:.3f}",
                    f"{wholesale_price:.3f}",
                    f"{row_total:.3f}",
                    category
                ), tags=(tag,))
                 
            # Update Footer
            if hasattr(self, 'lbl_total_value'):
                self.lbl_total_value.config(text=f"{total_stock_value:,.3f} TND")

            # Apply Low Stock Style
            self.tree.tag_configure('low_stock', background='#ffcccc') # Light Red
                    
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading products: {e}")
            messagebox.showerror("Erreur chargement", f"Erreur: {e}", parent=self.master)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def open_inventory_entry(self):
        """Opens the Saisie d'inventaire Window"""
        win = InventoryWindow(self.master, callback=self.load_products)

    def open_selected_inventory(self):
        """Opens InventoryWindow with the selected inventory loaded"""
        # Ensure we are on the inventory list view and have access to the tree
        if not hasattr(self, 'tree') or not self.tree.winfo_exists() or not self.tree.selection():
             # messagebox.showwarning("Attention", "Veuillez sélectionner un inventaire.")
             return
             
        item = self.tree.selection()[0]
        vals = self.tree.item(item, "values")
        if vals:
            inv_id = vals[0]
            win = InventoryWindow(self.master, inventory_id=inv_id, callback=self.load_products)
    
    def apply_inventory_to_stock(self):
        """Directly applies the selected inventory counts to the real stock"""
        if not hasattr(self, 'tree') or not self.tree.winfo_exists() or not self.tree.selection():
            messagebox.showwarning("Attention", "Veuillez sélectionner un inventaire dans la liste.", parent=self.master)
            return

        item = self.tree.selection()[0]
        vals = self.tree.item(item, "values")
        if not vals: return
        
        inv_id = vals[0]
        titre = vals[3]
        status = vals[6]

        if status == "✔️":
             if not messagebox.askyesno("Attention", f"L'inventaire '{titre}' est déjà validé.\n\nVoulez-vous ré-appliquer ces quantités au stock quand même ?", parent=self.master):
                 return

        if not messagebox.askyesno("Confirmation", f"Voulez-vous synchroniser le stock avec l'inventaire '{titre}' ?\n\nCela écrasera les quantités actuelles par celles de l'inventaire.", parent=self.master):
            return

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Fetch inventory lines
            cursor.execute("SELECT code_produit, designation, qte_physique FROM lignes_inventaire WHERE inventaire_id=?", (inv_id,))
            lines = cursor.fetchall()
            
            if not lines:
                messagebox.showwarning("Vide", "Cet inventaire ne contient aucune ligne de produit.", parent=self.master)
                conn.close()
                return

            updated_count = 0
            for barcode, name, new_qty in lines:
                if not barcode or barcode == "?": continue
                
                # Fetch old qty for logging
                cursor.execute("SELECT quantity, product_name FROM stock WHERE barcode=?", (barcode,))
                stock_row = cursor.fetchone()
                
                if stock_row:
                    old_qty, p_name = stock_row
                    change = new_qty - old_qty
                    
                    # Apply
                    cursor.execute("UPDATE stock SET quantity=? WHERE barcode=?", (new_qty, barcode))
                    
                    # Log movement
                    cursor.execute("""
                        INSERT INTO stock_logs (product_barcode, product_name, action_type, quantity_change, old_quantity, new_quantity, user, reason)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (barcode, p_name, "Inventaire", change, old_qty, new_qty, "Direct", f"Sync depuis Liste Inventaire #{inv_id}"))
                    updated_count += 1
            
            # Update status
            cursor.execute("UPDATE inventaires SET status='Validé' WHERE id=?", (inv_id,))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", f"Synchronisation terminée !\n{updated_count} articles mis à jour dans le stock.", parent=self.master)
            
            # Refresh both list and optionally products if they are visible
            self.search_inventory()
            if hasattr(self, 'load_products'):
                self.load_products()

        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Erreur lors de la synchronisation: {e}", parent=self.master)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def search_inventory(self):
        """Search/filter inventory list"""
        try:
            # Simple search implementation - could be enhanced
            if not hasattr(self, 'tree'):
                messagebox.showwarning("Attention", "Aucune liste d'inventaire à rechercher.", parent=self.master)
                return
            
            # Get search criteria (you could add date filters here)
            search_term = simpledialog.askstring("Rechercher", "Entrez le titre ou la date à rechercher:")
            
            if not search_term:
                return
            
            # Filter the tree
            search_term = search_term.lower()
            for item in self.tree.get_children():
                values = self.tree.item(item, "values")
                # Search in title (index 3)
                if len(values) > 3:
                    title = str(values[3]).lower()
                    date = str(values[2]).lower()
                    
                    if search_term in title or search_term in date:
                        self.tree.selection_set(item)
                        self.tree.see(item)
                        messagebox.showinfo("Trouvé", f"✅ Inventaire trouvé: {values[3]}", parent=self.master)
                        return
            
            messagebox.showinfo("Non trouvé", f"Aucun inventaire trouvé pour: {search_term}", parent=self.master)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la recherche:\n{str(e)}", parent=self.master)
    
    def print_inventory_list(self):
        """Print the inventory list"""
        try:
            import os
            import webbrowser
            import tempfile
            from datetime import datetime
            
            if not hasattr(self, 'tree'):
                messagebox.showwarning("Attention", "Aucune liste d'inventaire à imprimer.", parent=self.master)
                return
            
            # Get all inventory items
            items = []
            for item_id in self.tree.get_children():
                values = self.tree.item(item_id, "values")
                if values and values[0]:  # Has ID
                    items.append(values)
            
            if not items:
                messagebox.showinfo("Info", "Aucun inventaire à imprimer.", parent=self.master)
                return
            
            # Generate HTML
            rows_html = ""
            for vals in items:
                inv_id, checkbox, date, title, total, ecart, status = vals
                rows_html += f"""
                <tr>
                    <td>{inv_id}</td>
                    <td>{date}</td>
                    <td>{title}</td>
                    <td style="text-align: right;">{total}</td>
                    <td style="text-align: right;">{ecart}</td>
                    <td style="text-align: center;">{status}</td>
                </tr>
                """
            
            html = f"""
            <html>
            <head>
                <meta charset="utf-8">
                <title>Liste des Inventaires</title>
                <style>
                    body {{ font-family: 'Segoe UI', sans-serif; padding: 20px; }}
                    .header {{ text-align: center; margin-bottom: 30px; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
                    .company-name {{ font-size: 24px; font-weight: bold; color: #2c3e50; }}
                    .doc-title {{ font-size: 20px; font-weight: bold; color: #2c3e50; margin: 20px 0; }}
                    table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                    th {{ background-color: #6c8ebf; color: white; padding: 10px; text-align: left; font-weight: bold; }}
                    td {{ border-bottom: 1px solid #dee2e6; padding: 8px; }}
                    tr:nth-child(even) {{ background-color: #f8f9fa; }}
                    .footer {{ margin-top: 30px; text-align: center; color: #7f8c8d; font-size: 12px; }}
                    @media print {{ .no-print {{ display: none; }} }}
                </style>
            </head>
            <body>
                <div class="header">
                    <div class="company-name">DATLY</div>
                    <div class="doc-title">LISTE DES INVENTAIRES</div>
                    <div style="font-size: 12px; color: #7f8c8d;">Imprimé le: {datetime.now().strftime("%d/%m/%Y %H:%M")}</div>
                </div>
                
                <table>
                    <thead>
                        <tr>
                            <th>N°</th>
                            <th>Date</th>
                            <th>Libellé</th>
                            <th>Total TTC</th>
                            <th>ÉCART</th>
                            <th>Statut</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
                
                <div class="footer">
                    <p>Total inventaires: {len(items)}</p>
                </div>
                
                <script>
                    window.onload = function() {{ window.print(); }}
                </script>
            </body>
            </html>
            """
            
            # Save and open
            filename = f"liste_inventaires_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            filepath = os.path.join(tempfile.gettempdir(), filename)
            
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(html)
                
            webbrowser.open(f"file:///{filepath}")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'impression:\n{str(e)}", parent=self.master)

    def show(self):
        self.frame.pack(fill="both", expand=True)

    def hide(self):
        self.frame.pack_forget()
    
    # ========== RICH FORM INTEGRATIONS ==========
    # Methods are now directly mapped in the menus via lambdas using imported classes.
    # This keeps the code cleaner and connects directly to the restored modules.
