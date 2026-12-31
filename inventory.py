import tkinter as tk
from tkinter import ttk, simpledialog
import pro_dialog as messagebox
from datetime import datetime
import sqlite3
import tkcalendar
from database import DB_NAME, get_db_connection

class InventoryWindow(tk.Toplevel):
    def __init__(self, master, inventory_id=None, callback=None):
        super().__init__(master)
        self.title("Inventaire du stock" if not inventory_id else f"Inventaire #{inventory_id}")
        self.geometry("1100x700")
        self.configure(bg="#ecf0f1")
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.inventory_lines = [] 
        self.current_inv_id = inventory_id
        self.callback = callback # Function to call on update
        
        self.create_header()
        self.create_action_bar()
        self.create_table()
        self.create_footer()
        
        self.populate_depots()
        
        if self.current_inv_id:
            self.load_existing_inventory(self.current_inv_id)

    # ... [Rest of code] ...

    # Removed duplicated save/confirm methods - see end of file
    
    def show_options_menu(self):
        """Show options menu for depot management"""
        try:
            menu = tk.Menu(self, tearoff=0)
            menu.add_command(label="📦 Gérer les dépôts", command=self.manage_depots)
            menu.add_command(label="🔄 Actualiser la liste", command=self.populate_depots)
            menu.add_separator()
            menu.add_command(label="❌ Fermer", command=menu.destroy)
            
            # Show menu at button location
            menu.post(self.winfo_pointerx(), self.winfo_pointery())
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur menu: {e}", parent=self)
    
    def manage_depots(self):
        """Open depot management window"""
        messagebox.showinfo("Info", "📦 Gestion des dépôts\n\nCette fonctionnalité permet de gérer les différents dépôts de stock.\n\nÀ implémenter selon vos besoins.", parent=self)
    
    def load_from_terminal(self):
        """Load inventory data from POS terminal"""
        conn = None
        try:
            # Check if there's POS sales data to import
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get products sold today from POS
            from datetime import datetime
            today = datetime.now().strftime("%Y-%m-%d")
            
            cursor.execute("""
                SELECT sl.designation, SUM(sl.quantity) as total_sold
                FROM sales_lines sl
                JOIN sales_documents sd ON sl.doc_id = sd.id
                WHERE sd.date >= ? AND sd.date <= ?
                GROUP BY sl.designation
            """, (today, today + " 23:59:59"))
            
            pos_data = cursor.fetchall()
            conn.close()
            
            if not pos_data:
                messagebox.showinfo("Info", "📊 Aucune donnée POS trouvée pour aujourd'hui.\n\nVendez des produits en caisse pour voir les données ici.", parent=self)
                return
            
            # Ask for confirmation
            if not messagebox.askyesno("Confirmation", 
                f"✅ {len(pos_data)} produits trouvés dans les ventes POS d'aujourd'hui.\n\nVoulez-vous charger ces données dans l'inventaire?", parent=self):
                return
            
            # Load the data
            loaded_count = 0
            for product_name, qty_sold in pos_data:
                # Try to find matching product in stock
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT barcode, quantity, purchase_price FROM stock WHERE product_name = ?", (product_name,))
                stock_data = cursor.fetchone()
                conn.close()
                
                if stock_data:
                    barcode, stock_qty, price = stock_data
                    # Add to inventory with stock qty - sold qty as actual
                    actual_qty = max(0, stock_qty - qty_sold)
                    self.add_line(barcode or "?", product_name, stock_qty, actual_qty, price or 0.0)
                    loaded_count += 1
            
            self.calculate_totals()
            self.show_status(f"✅ {loaded_count} produits chargés depuis le terminal POS!", error=False)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"❌ Erreur lors du chargement depuis le terminal:\n\n{str(e)}\n\nVérifiez que la base de données est accessible.", parent=self)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

            
    def load_existing_inventory(self, inv_id):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Load Header
            cursor.execute("SELECT titre, date_creation, depot_source, base_calcul, observation, status FROM inventaires WHERE id=?", (inv_id,))
            row = cursor.fetchone()
            if not row:
                conn.close()
                messagebox.showerror("Erreur", "Inventaire introuvable", parent=self)
                return

            titre, date_c, depot, base, obs, status = row
            
            # Populate Header Fields
            self.title_entry.delete(0, tk.END)
            self.title_entry.insert(0, titre)
            
            self.date_entry.delete(0, tk.END)
            self.date_entry.insert(0, date_c)
            
            self.depot_cb.set(depot)
            self.calc_base.set(base)
            
            self.obs_text.delete("1.0", tk.END)
            self.obs_text.insert("1.0", obs)
            
            # If validated, disable editing? (Maybe in future)
            if status == 'Validé':
                self.title(f"Inventaire #{inv_id} (VALIDÉ - Lecture Seule)")
                # potentially disable buttons
            
            # Load Lines
            cursor.execute("SELECT code_produit, designation, qte_theorique, qte_physique, prix_unitaire FROM lignes_inventaire WHERE inventaire_id=?", (inv_id,))
            lines = cursor.fetchall()
            conn.close()
            
            for line in lines:
                barcode, name, qty_theo, qty_phy, price = line
                self.add_line(barcode, name, qty_theo, qty_phy, price)
                
            self.calculate_totals()
            
            # Switch buttons
            self.save_btn.config(text="Mettre à jour 💾")
            self.save_btn.pack(padx=20, pady=5)
            self.confirm_btn.pack(padx=20, pady=5) # Allow validaton if not already
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Erreur chargement inventaire: {e}", parent=self)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def create_header(self):
        # Main Container
        main_header = tk.Frame(self, bg="#f0f2f5", padx=5, pady=5)
        main_header.pack(fill="x")
        
        self.search_var = tk.StringVar()
        
        # Row 1: Numéro, Titre, Date, Dépôt
        r1 = tk.Frame(main_header, bg="#f0f2f5")
        r1.pack(fill="x", pady=2)
        
        # Group 1 (Left)
        f_left = tk.Frame(r1, bg="#f0f2f5")
        f_left.pack(side="left", fill="x", expand=True)
        
        # Line 1: Numéro & Titre
        l1 = tk.Frame(f_left, bg="#f0f2f5")
        l1.pack(fill="x", pady=2)
        
        tk.Label(l1, text="Numéro:", width=10, anchor="w", bg="#f0f2f5").pack(side="left")
        self.num_entry = tk.Entry(l1, width=15, bg="#e0e0e0") # Grayish
        self.num_entry.pack(side="left", padx=5)
        
        tk.Label(l1, text="Titre:", width=5, anchor="w", bg="#f0f2f5").pack(side="left", padx=10)
        self.title_entry = tk.Entry(l1, width=40, font=("Segoe UI", 9, "bold"))
        self.title_entry.insert(0, f"Inventaire_{datetime.now().strftime('%Y%m%d')}")
        self.title_entry.pack(side="left", fill="x", expand=True)
        
        # Line 2: Date & Dépôt
        l2 = tk.Frame(f_left, bg="#f0f2f5")
        l2.pack(fill="x", pady=2)
        
        tk.Label(l2, text="Date:", width=10, anchor="w", bg="#f0f2f5").pack(side="left")
        self.date_entry = tkcalendar.DateEntry(l2, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='dd/mm/yyyy')
        self.date_entry.pack(side="left", padx=5)
        
        tk.Label(l2, text="Dépôt Source", width=12, anchor="w", bg="#f0f2f5").pack(side="left", padx=5)
        self.depot_cb = ttk.Combobox(l2, width=30)
        self.depot_cb.pack(side="left", padx=5)
        tk.Button(l2, text="≡", bg="#007bff", fg="white", width=3, bd=0, command=self.show_options_menu).pack(side="left", padx=2)
        
        # Checkbox Right
        self.qte_sac_var = tk.BooleanVar()
        tk.Checkbutton(r1, text="QTE PAR SAC / CART", variable=self.qte_sac_var, bg="#f0f2f5", font=("Segoe UI", 8, "bold")).pack(side="right", anchor="n", padx=10)
        
        # Row 2: Base de calcul (Variable kept for logic, UI removed per user request)
        self.calc_base = tk.StringVar(value="ACHAT")

        # Row 2: Search bar
        # Row 3: Search bar
        search_row = tk.Frame(main_header, bg="#f0f2f5")
        search_row.pack(fill="x", pady=2)
        
        tk.Label(search_row, text="Rechercher par code:", bg="#f0f2f5", font=("Segoe UI", 9)).pack(side="left", padx=5)
        self.search_entry = tk.Entry(search_row, textvariable=self.search_var, font=("Segoe UI", 11), width=50)
        self.search_entry.pack(side="left", padx=5, fill="x", expand=True)
        self.search_entry.bind("<Return>", self.on_barcode_scanned)
        
        # Debounce/Filter is still on trace for filtering LOADED items
        self.search_var.trace_add("write", self.filter_table)

    def on_barcode_scanned(self, event=None):
        code = self.search_var.get().strip()
        if not code: return
        
        # 1. Check if already in the list
        found_in_list = False
        for line in self.inventory_lines:
            if str(line.get('barcode')) == code:
                found_in_list = True
                break
        
        if found_in_list:
            # It's already there, filter_table (triggered by trace) will show it.
            # We just clear the search to allow next scan after a brief moment?
            # User might want to see it first.
            return

        # 2. Search in Database
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Search by exact barcode first, then like designation
            cursor.execute("""
                SELECT barcode, product_name, quantity, purchase_price 
                FROM stock 
                WHERE barcode = ? OR product_name = ?
            """, (code, code))
            row = cursor.fetchone()
            
            if not row:
                # Try LIKE for designation if not exact match found
                cursor.execute("SELECT barcode, product_name, quantity, purchase_price FROM stock WHERE product_name LIKE ?", (f"%{code}%",))
                row = cursor.fetchone()
                
            conn.close()
            
            if row:
                barcode, name, theory_qty, price = row
                self.add_line(barcode or code, name or "Sans nom", theory_qty or 0, 0, price or 0.0)
                self.search_var.set("") # Clear for next scan
                self.show_status(f"Produit ajouté: {name}", error=False)
            else:
                self.show_not_found_message(code)
        except Exception as e:
            print(f"Inventory Search Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def show_not_found_message(self, code):
        """Custom styled message for product not found"""
        msg_box = tk.Toplevel(self)
        msg_box.title("Produit non trouvé")
        msg_box.geometry("450x200")
        msg_box.configure(bg="white")
        msg_box.transient(self)
        msg_box.grab_set()
        
        # Center the window
        # ... logic to center ...
        
        content = tk.Frame(msg_box, bg="white", padx=20, pady=20)
        content.pack(expand=True, fill="both")
        
        tk.Label(content, text="⚠️ Produit Absente", font=("Segoe UI", 16, "bold"), fg="#e74c3c", bg="white").pack(pady=(0,10))
        tk.Label(content, text=f"L'article avec le code ou nom :\n'{code}'\nn'existe pas dans la base de données.", 
                 font=("Segoe UI", 10), bg="white", justify="center").pack()
        
        tk.Button(content, text="D'accord", command=msg_box.destroy, bg="#2c3e50", fg="white", 
                  font=("Segoe UI", 10, "bold"), width=15, bd=0, pady=5).pack(pady=(15,0))
        
        # Self destruct after 5 seconds too
        msg_box.after(5000, msg_box.destroy)

    def filter_table(self, *args):
        """Filter table rows by search term"""
        search_term = self.search_var.get().lower()
        
        # Clear current display
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Re-add filtered items
        for line in self.inventory_lines:
            barcode = str(line.get('barcode', '')).lower()
            name = str(line.get('name', '')).lower()
            if search_term in barcode or search_term in name:
                theory_qty = line['theory_qty']
                actual_qty = line['actual_qty']
                price = line['price']
                total_line = actual_qty * price
                ecart = actual_qty - theory_qty
                tot_ecart = ecart * price
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", iid=line['id'], values=(
                    line['barcode'], theory_qty, line['name'], 0, actual_qty,
                    f"{price:.3f}", f"{total_line:.3f}", ecart, f"{tot_ecart:.3f}", "[ ]"
                ), tags=(zebra_tag,))
        
        # No more empty placeholder rows - keep it clean as requested
        pass

    def create_action_bar(self):
        bar = tk.Frame(self, bg="white", height=40)
        bar.pack(fill="x", padx=5)
        
        # Left Side: Charger depuis dépôt button
        tk.Button(bar, text="Charger depuis dépôt >>", bg="#ffe0b2", fg="#d35400", bd=0, font=("Segoe UI", 9, "bold"), command=self.load_from_depot).pack(side="left", padx=5, fill="y")

        # Right Side
        f_right = tk.Frame(bar, bg="white")
        f_right.pack(side="right", fill="y")
        
        # Charger depuis Terminal (PV) removed per user request
        
        # Icons Blue, Red, and Green
        tk.Button(f_right, text="TOUT [X]", bg="#6c5ce7", fg="white", bd=0, width=8, height=2, font=("Segoe UI", 9, "bold"), command=self.toggle_all_pointage).pack(side="left", padx=2, fill="y")
        tk.Button(f_right, text="EDIT", bg="#007bff", fg="white", bd=0, width=6, height=2, font=("Segoe UI", 10, "bold"), command=self.edit_selected_qty).pack(side="left", padx=2, fill="y")
        tk.Button(f_right, text="DEL", bg="#dc3545", fg="white", bd=0, width=6, height=2, font=("Segoe UI", 10, "bold"), command=self.delete_selected_row).pack(side="left", padx=2, fill="y")

    def create_table(self):
        # Apply Global Styling
        from table_styling import apply_global_style, apply_zebra_tags
        apply_global_style(self)
        
        self.table_container = tk.Frame(self, bg="white")
        self.table_container.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("CODE", "EN STOCK", "DESIGNATION", "QTE C/S", "QTE", "P.U", "TOTAL", "ECART", "TOT ECART", "POINTAGE")
        
        self.tree = ttk.Treeview(self.table_container, columns=columns, show="headings", selectmode="browse")
        apply_zebra_tags(self.tree)
        
        self.tree.column("CODE", width=100)
        self.tree.column("EN STOCK", width=80, anchor="e")
        self.tree.column("DESIGNATION", width=300)
        self.tree.column("QTE C/S", width=80, anchor="e")
        self.tree.column("QTE", width=80, anchor="e")
        self.tree.column("P.U", width=80, anchor="e")
        self.tree.column("TOTAL", width=100, anchor="e")
        self.tree.column("ECART", width=80, anchor="e")
        self.tree.column("TOT ECART", width=100, anchor="e")
        self.tree.column("POINTAGE", width=40, anchor="center")
        
        for col in columns:
            self.tree.heading(col, text=col)
            
        scrollbar = ttk.Scrollbar(self.table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<ButtonRelease-1>", self.on_click)
        self.tree.bind("<Double-1>", self.on_double_click)

    def create_footer(self):
        footer = tk.Frame(self, bg="white", padx=2, pady=2)
        footer.pack(fill="x", padx=5, pady=5)
        
        # Style for labels
        lbl_font = ("Segoe UI", 8)
        
        # Group 1: Totaux
        f1 = tk.LabelFrame(footer, text="Totaux", font=("Segoe UI", 8, "bold"), bg="white")
        f1.pack(side="left", padx=2, fill="y")
        
        self.total_ligne_var = tk.StringVar(value="0")
        self.t_achat_stock_var = tk.StringVar(value="0,000")
        self.t_achat_inv_var = tk.StringVar(value="0,000")
        
        def add_row(parent, label, var):
            f = tk.Frame(parent, bg="white", pady=1)
            f.pack(fill="x")
            tk.Label(f, text=label, width=15, anchor="w", bg="#f0f0f0", font=lbl_font).pack(side="left", padx=1)
            tk.Entry(f, width=12, justify="right", textvariable=var, state="readonly", bg="#f9f9f9").pack(side="right")
            
        add_row(f1, "TOTAL LIGNE", self.total_ligne_var)
        add_row(f1, "T.ACHAT.STOCK", self.t_achat_stock_var)
        add_row(f1, "T.ACHAT.INV", self.t_achat_inv_var)
        
        # Group 2: ECART
        f2 = tk.LabelFrame(footer, text="ECART", font=("Segoe UI", 8, "bold"), bg="white")
        f2.pack(side="left", padx=2, fill="y")
        
        self.total_stock_var = tk.StringVar(value="0,000")
        self.total_inv_var = tk.StringVar(value="0,000")
        self.total_ecart_var = tk.StringVar(value="0,000")
        
        add_row(f2, "TOTAL STOCK", self.total_stock_var)
        add_row(f2, "TOTAL INV.", self.total_inv_var)
        add_row(f2, "TOTAL ECART", self.total_ecart_var)
        
        # Group 3: Observation
        f3 = tk.LabelFrame(footer, text="Observation", font=("Segoe UI", 8, "bold"), bg="white")
        f3.pack(side="left", padx=2, fill="both", expand=True)
        self.obs_text = tk.Text(f3, height=5, width=20, bd=1, relief="solid")
        self.obs_text.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Group 4: ENREGISTREMENT
        f4 = tk.LabelFrame(footer, text="ENREGISTREMENT", font=("Segoe UI", 8, "bold"), bg="white")
        f4.pack(side="left", padx=2, fill="y")
        
        # Purple button for Save
        self.save_btn = tk.Button(f4, text="Enregistrer", bg="#e1bee7", fg="black", font=("Segoe UI", 9, "bold"), width=15, height=2, command=self.save_inventory)
        self.save_btn.pack(padx=10, pady=10)
        
        # Status Label inside Enregistrement
        self.status_var = tk.StringVar()
        self.status_lbl = tk.Label(f4, textvariable=self.status_var, fg="#27ae60", bg="white", font=("Segoe UI", 8))
        self.status_lbl.pack(pady=0)
        
        self.confirm_btn = tk.Button(f4, text="Confirmer ✓", bg="#0088cc", fg="white", font=("Segoe UI", 9, "bold"), width=15, height=2, command=self.confirm_inventory)
        self.confirm_btn.pack_forget()

        # Group 5: IMPRESSION
        f5 = tk.LabelFrame(footer, text="IMPRESSION", font=("Segoe UI", 8, "bold"), bg="white")
        f5.pack(side="left", padx=2, fill="y")
        
        
        green_bg = "#c8e6c9"
        tk.Button(f5, text="Imprimer Fiche Inv.", bg=green_bg, width=22, anchor="w", bd=1, command=self.print_fiche).pack(pady=1, padx=2)
        tk.Button(f5, text="Imprimer Inventaire", bg=green_bg, width=22, anchor="w", bd=1, command=self.print_inventory).pack(pady=1, padx=2)
        tk.Button(f5, text="Imprimer Inv. Sans Prix", bg=green_bg, width=22, anchor="w", bd=1, command=self.print_inventory_no_price).pack(pady=1, padx=2)
        tk.Button(f5, text="Imprimer Fiche Inv. ðŸ–¨ï¸", bg=green_bg, width=22, anchor="w", bd=1, command=self.print_fiche).pack(pady=1, padx=2)
    def print_fiche(self):
        """Print inventory summary sheet with logo"""
        import os
        import webbrowser
        import tempfile
        from datetime import datetime
        
        if not self.current_inv_id:
            messagebox.showwarning("Attention", "Veuillez d'abord enregistrer l'inventaire.", parent=self)
            return
            
        titre = self.title_entry.get()
        date_creation = self.date_entry.get()
        depot = self.depot_cb.get()
        base = self.calc_base.get()
        obs = self.obs_text.get("1.0", "end-1c")
        
        # Get logo path
        logo_path = os.path.join(os.path.dirname(__file__), "datly_logo.png")
        logo_exists = os.path.exists(logo_path)
        logo_url = logo_path.replace('\\', '/')
        
        html = f"""
        <html>
        <head>
            <meta charset="utf-8">
            <title>Fiche Inventaire - {titre}</title>
            <style>
                body {{ font-family: 'Segoe UI', sans-serif; padding: 20px; }}
                .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
                .logo {{ max-width: 200px; max-height: 60px; }}
                .company-name {{ font-size: 24px; font-weight: bold; color: #2c3e50; }}
                .doc-title {{ text-align: center; font-size: 20px; font-weight: bold; color: #2c3e50; margin: 20px 0; }}
                .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 20px 0; }}
                .info-item {{ padding: 8px; background: #ecf0f1; border-radius: 4px; }}
                .info-label {{ font-weight: bold; color: #7f8c8d; }}
                .totals-section {{ margin: 30px 0; padding: 20px; background: #f8f9fa; border-radius: 8px; }}
                .total-row {{ display: flex; justify-content: space-between; padding: 8px; border-bottom: 1px solid #dee2e6; }}
                .total-label {{ font-weight: bold; }}
                .total-value {{ font-weight: bold; color: #27ae60; }}
                .observation {{ margin: 20px 0; padding: 15px; background: #fff3cd; border-left: 4px solid #ffc107; }}
                @media print {{ .no-print {{ display: none; }} }}
            </style>
        </head>
        <body>
            <div class="header">
                {'<img src="file:///' + logo_url + '" class="logo">' if logo_exists else '<div class="company-name">DATLY</div>'}
                <div style="text-align: right;">
                    <div style="font-size: 12px; color: #7f8c8d;">ImprimÃ© le: {datetime.now().strftime("%d/%m/%Y %H:%M")}</div>
                </div>
            </div>
            
            <div class="doc-title">FICHE D'INVENTAIRE</div>
            
            <div class="info-grid">
                <div class="info-item"><span class="info-label">Titre:</span> {titre}</div>
                <div class="info-item"><span class="info-label">Date:</span> {date_creation}</div>
                <div class="info-item"><span class="info-label">DÃ©pÃ´t:</span> {depot}</div>
                <div class="info-item"><span class="info-label">Base de calcul:</span> {base}</div>
            </div>
            
            <div class="totals-section">
                <h3 style="margin-top: 0;">Totaux</h3>
                <div class="total-row">
                    <span class="total-label">Total lignes:</span>
                    <span class="total-value">{self.total_ligne_var.get()}</span>
                </div>
                <div class="total-row">
                    <span class="total-label">Total Achat Stock:</span>
                    <span class="total-value">{self.t_achat_stock_var.get()} TND</span>
                </div>
                <div class="total-row">
                    <span class="total-label">Total Achat Inventaire:</span>
                    <span class="total-value">{self.t_achat_inv_var.get()} TND</span>
                </div>
                <div class="total-row" style="border-top: 2px solid #2c3e50; margin-top: 10px; padding-top: 10px;">
                    <span class="total-label" style="font-size: 18px;">Ã‰CART TOTAL:</span>
                    <span class="total-value" style="font-size: 18px; color: {'#e74c3c' if float(self.total_ecart_var.get().replace(',', '.')) < 0 else '#27ae60'};">{self.total_ecart_var.get()} TND</span>
                </div>
            </div>
            
            {f'<div class="observation"><strong>Observation:</strong><br>{obs}</div>' if obs.strip() else ''}
            
            <script>
                window.onload = function() {{ window.print(); }}
            </script>
        </body>
        </html>
        """
        
        # Save and open
        filename = f"fiche_inventaire_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        filepath = os.path.join(tempfile.gettempdir(), filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)
            
        webbrowser.open(f"file:///{filepath}")

    def print_inventory(self):
        """Print full inventory with all details and prices"""
        self._generate_inventory_print(include_prices=True)

    def print_inventory_no_price(self):
        """Print inventory without price information"""
        self._generate_inventory_print(include_prices=False)
    
    def _generate_inventory_print(self, include_prices=True):
        """Generate HTML inventory report"""
        import os
        import webbrowser
        import tempfile
        from datetime import datetime
        
        if not self.inventory_lines:
            messagebox.showwarning("Attention", "Aucune ligne d'inventaire à imprimer.", parent=self)
            return
            
        titre = self.title_entry.get()
        date_creation = self.date_entry.get()
        depot = self.depot_cb.get()
        base = self.calc_base.get()
        
        # Get logo path
        logo_path = os.path.join(os.path.dirname(__file__), "datly_logo.png")
        logo_exists = os.path.exists(logo_path)
        logo_url = logo_path.replace('\\', '/')
        
        # Build table headers
        if include_prices:
            headers = "<th>Code</th><th>DÃ©signation</th><th>QtÃ© Stock</th><th>QtÃ© Inv.</th><th>P.U</th><th>Total</th><th>Ã‰cart</th><th>Tot. Ã‰cart</th>"
        else:
            headers = "<th>Code</th><th>DÃ©signation</th><th>QtÃ© Stock</th><th>QtÃ© Inv.</th><th>Ã‰cart</th>"
        
        # Build table rows
        rows_html = ""
        for line in self.inventory_lines:
            barcode = line['barcode']
            name = line['name']
            theory_qty = line['theory_qty']
            actual_qty = line['actual_qty']
            price = line['price']
            total = actual_qty * price
            ecart = actual_qty - theory_qty
            tot_ecart = ecart * price
            
            if include_prices:
                rows_html += f"""
                <tr>
                    <td>{barcode}</td>
                    <td>{name}</td>
                    <td style="text-align: right;">{theory_qty}</td>
                    <td style="text-align: right;">{actual_qty}</td>
                    <td style="text-align: right;">{price:.3f}</td>
                    <td style="text-align: right;">{total:.3f}</td>
                    <td style="text-align: right;">{ecart}</td>
                    <td style="text-align: right;">{tot_ecart:.3f}</td>
                </tr>
                """
            else:
                rows_html += f"""
                <tr>
                    <td>{barcode}</td>
                    <td>{name}</td>
                    <td style="text-align: right;">{theory_qty}</td>
                    <td style="text-align: right;">{actual_qty}</td>
                    <td style="text-align: right;">{ecart}</td>
                </tr>
                """
        
        html = f"""
        <html>
        <head>
            <meta charset="utf-8">
            <title>Inventaire - {titre}</title>
            <style>
                body {{ font-family: 'Segoe UI', sans-serif; padding: 20px; }}
                .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
                .logo {{ max-width: 200px; max-height: 60px; }}
                .company-name {{ font-size: 24px; font-weight: bold; color: #2c3e50; }}
                .doc-title {{ text-align: center; font-size: 18px; font-weight: bold; color: #2c3e50; margin: 15px 0; }}
                .info-line {{ margin: 5px 0; color: #7f8c8d; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 20px; font-size: 11px; }}
                th {{ background-color: #6c8ebf; color: white; padding: 8px; text-align: left; font-weight: bold; }}
                td {{ border-bottom: 1px solid #dee2e6; padding: 6px; }}
                tr:nth-child(even) {{ background-color: #f8f9fa; }}
                .totals {{ margin-top: 20px; padding: 15px; background: #ecf0f1; border-radius: 4px; }}
                @media print {{ .no-print {{ display: none; }} body {{ padding: 10px; }} }}
            </style>
        </head>
        <body>
            <div class="header">
                {'<img src="file:///' + logo_url + '" class="logo">' if logo_exists else '<div class="company-name">DATLY</div>'}
                <div style="text-align: right;">
                    <div style="font-size: 12px; color: #7f8c8d;">ImprimÃ© le: {datetime.now().strftime("%d/%m/%Y %H:%M")}</div>
                </div>
            </div>
            
            <div class="doc-title">INVENTAIRE {'COMPLET' if include_prices else '(SANS PRIX)'}</div>
            
            <div class="info-line"><strong>Titre:</strong> {titre}</div>
            <div class="info-line"><strong>Date:</strong> {date_creation}</div>
            <div class="info-line"><strong>DÃ©pÃ´t:</strong> {depot}</div>
            <div class="info-line"><strong>Base de calcul:</strong> {base}</div>
            
            <table>
                <thead>
                    <tr>{headers}</tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
            
            {f'''<div class="totals">
                <strong>Total lignes:</strong> {self.total_ligne_var.get()}<br>
                <strong>Total Stock:</strong> {self.t_achat_stock_var.get()} TND<br>
                <strong>Total Inventaire:</strong> {self.t_achat_inv_var.get()} TND<br>
                <strong style="font-size: 14px;">Ã‰CART:</strong> <strong style="font-size: 14px; color: {'#e74c3c' if float(self.total_ecart_var.get().replace(',', '.')) < 0 else '#27ae60'};">{self.total_ecart_var.get()} TND</strong>
            </div>''' if include_prices else ''}
            
            <script>
                window.onload = function() {{ window.print(); }}
            </script>
        </body>
        </html>
        """
        
        # Save and open
        suffix = "complet" if include_prices else "sans_prix"
        filename = f"inventaire_{suffix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        filepath = os.path.join(tempfile.gettempdir(), filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)
            
        webbrowser.open(f"file:///{filepath}")

    def populate_depots(self):
        try:
             # Supermarket only has one location
             self.depot_cb['values'] = ["Dépôt Principal"]
             self.depot_cb.current(0)
             self.depot_cb.config(state="disabled") # No need to choose if only one
        except Exception as _err:
            print(f"[WARN] inventory.py:690: {_err}")

    def load_from_depot(self):
        # Clear existing
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.inventory_lines = []
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT barcode, product_name, quantity, purchase_price FROM stock")
            rows = cursor.fetchall()
            conn.close()
            
            if not rows:
                messagebox.showinfo("Info", "Aucun produit trouvé dans le stock.", parent=self)
                return

            for i, row in enumerate(rows):
                barcode, name, qty, iprice = row
                
                # Check for None values and handle safely
                if barcode is None: barcode = "?"
                if name is None: name = "Produit sans nom"
                if qty is None: qty = 0
                if iprice is None: iprice = 0.0

                try:
                    qty = float(qty)
                except Exception:
                    qty = 0.0
                    
                try:
                    iprice = float(iprice)
                except Exception:
                    iprice = 0.0

                actual_qty = 0 # Start with 0 for a clean count
                self.add_line(barcode, name, qty, actual_qty, iprice, idx=i)
                
            self.calculate_totals()
            # Removed success popup to avoid blocking
            self.show_status(f"{len(rows)} produits chargés.", error=False)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du chargement: {e}", parent=self)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def add_manual_line(self):
        # Add an empty/default line for manual entry
        self.add_line("?", "Nouveau Produit", 0, 0, 0.0)
        # Scroll to bottom
        self.tree.yview_moveto(1)

    def add_line(self, barcode, name, theory_qty, actual_qty, price, idx=0):
        total_line = actual_qty * price 
        ecart = actual_qty - theory_qty
        tot_ecart = ecart * price
        
        # Use default colors if tags not defined, or rely on Theme
        
        zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
        item_id = self.tree.insert("", "end", values=(
            barcode, 
            theory_qty, 
            name, 
            0,
            actual_qty, 
            f"{price:.3f}", 
            f"{total_line:.3f}", 
            ecart, 
            f"{tot_ecart:.3f}", 
            "[ ]" 
        ), tags=(zebra_tag,))
        
        self.inventory_lines.append({
            'id': item_id,
            'barcode': barcode,
            'name': name,
            'theory_qty': theory_qty,
            'actual_qty': actual_qty,
            'price': price
        })
        
        self.calculate_totals() # FIX: Ensure totals update when line is added

    def on_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            column = self.tree.identify_column(event.x)
            item_id = self.tree.identify_row(event.y)
            if not item_id: return
            
            # 1. Selection handling (Standard behavior)
            # Treeview handles basic selection.
            
            # 2. Pointage (Single click is fine for toggle)
            if column == "#10": # Pointage Column
                 # Ensure it's a real line
                 if not any(l['id'] == item_id for l in self.inventory_lines): return
                 
                 current = self.tree.item(item_id, "values")[9]
                 new_val = "[X]" if current == "[ ]" else "[ ]"
                 vals = list(self.tree.item(item_id, "values"))
                 vals[9] = new_val
                 self.tree.item(item_id, values=vals)

    def on_double_click(self, event):
        """Open editor on double click to avoid accidental triggers"""
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            column = self.tree.identify_column(event.x)
            item_id = self.tree.identify_row(event.y)
            if not item_id: return
            
            # Check if row exists in inventory_lines (don't allow editing empty space)
            if not any(l['id'] == item_id for l in self.inventory_lines): return

            # Col #1 is CODE (barcode)
            if column == "#1": # CODE Column
                 self.create_entry_popup(item_id, column, 0, field_type='barcode')
            # Col #3 is DESIGNATION
            elif column == "#3": # DESIGNATION Column
                 self.create_entry_popup(item_id, column, 2, field_type='name')
            # Col #5 is QTE
            elif column == "#5": # QTE Column
                 self.create_entry_popup(item_id, column, 4, field_type='qty')


    def toggle_all_pointage(self):
        """Toggle all visible rows as pointed [X]"""
        items = self.tree.get_children()
        if not items: return
        
        # Determine if we should check all or uncheck all
        # Logic: If any is unchecked, check all. Else (all checked), uncheck all.
        any_unchecked = any(self.tree.item(i, "values")[9] == "[ ]" for i in items if self.tree.item(i, "values")[0] != "" or self.tree.item(i, "values")[2] != "")
        target = "[X]" if any_unchecked else "[ ]"
        
        for item_id in items:
            vals = list(self.tree.item(item_id, "values"))
            # Skip empty placeholder rows
            if vals[0] == "" and vals[2] == "": continue
            
            vals[9] = target
            self.tree.item(item_id, values=vals)
        
        self.show_status(f"✓ {'Tous les articles pointés' if target == '[X]' else 'Pointage annulé'}")

    def create_entry_popup(self, item_id, column, value_index, field_type='qty'):
        """Create an Excel-style inline editor directly in the cell"""
        # Clean up any existing entries
        for widget in self.tree.winfo_children():
            if isinstance(widget, tk.Entry):
                widget.destroy()

        try:
            x, y, w, h = self.tree.bbox(item_id, column)
        except Exception:
            return
            
        # Create Entry that fills the entire cell (Excel-style)
        entry = tk.Entry(self.tree, font=("Segoe UI", 9), bg="white", fg="black", 
                        relief="flat", bd=0, highlightthickness=1, highlightbackground="#3498db")
        # Position exactly within cell boundaries
        entry.place(x=x+1, y=y+1, width=w-2, height=h-2)
        
        current_val = self.tree.item(item_id, "values")[value_index]
        entry.insert(0, str(current_val))
        entry.select_range(0, tk.END)
        entry.focus()
        
        def save_edit(event=None):
            new_val = entry.get()
            try:
                if field_type == 'qty':
                    new_qty = float(new_val) if new_val else 0
                    self.update_line_qty(item_id, new_qty)
                elif field_type == 'barcode':
                    self.update_line_barcode(item_id, new_val)
                elif field_type == 'name':
                    self.update_line_name(item_id, new_val)
            except ValueError:
                if field_type != 'qty':
                    # For text fields, still update
                    if field_type == 'barcode':
                        self.update_line_barcode(item_id, new_val)
                    elif field_type == 'name':
                        self.update_line_name(item_id, new_val)
            finally:
                entry.destroy()
                
        def cancel_edit(event=None):
            entry.destroy()

        entry.bind("<Return>", save_edit)
        entry.bind("<Tab>", save_edit)  # Excel-style: Tab to next cell
        entry.bind("<FocusOut>", save_edit)
        entry.bind("<Escape>", cancel_edit)

    def edit_selected_qty(self):
        # Simulate click on QTE column of selected row
        item = self.tree.selection()
        if item:
             # Need to find coord of QTE column?
             # Easier to just call create_entry_popup if we know it's selected
             self.create_entry_popup(item[0], "#5", 4)

    def delete_selected_row(self):
         item = self.tree.selection()
         if item:
             self.inventory_lines = [l for l in self.inventory_lines if l['id'] != item[0]]
             self.tree.delete(item[0])
             self.calculate_totals()

    def update_line_qty(self, item_id, new_qty):
        line_data = next((l for l in self.inventory_lines if l['id'] == item_id), None)
        if not line_data: return
        
        line_data['actual_qty'] = new_qty
        
        price = line_data['price']
        theory_qty = line_data['theory_qty']
        
        total_line = new_qty * price
        ecart = new_qty - theory_qty
        tot_ecart = ecart * price
        
        # Preserve Pointage value
        current_pointage = self.tree.item(item_id, "values")[9]
        
        self.tree.item(item_id, values=(
            line_data['barcode'],
            theory_qty,
            line_data['name'],
            0,
            new_qty,
            f"{price:.3f}",
            f"{total_line:.3f}",
            ecart,
            f"{tot_ecart:.3f}",
            current_pointage
        ))
        self.calculate_totals()

    def update_line_barcode(self, item_id, new_barcode):
        line_data = next((l for l in self.inventory_lines if l['id'] == item_id), None)
        if not line_data: return
        line_data['barcode'] = new_barcode
        # AUTO-FILL: Check if barcode exists in stock
        if new_barcode.strip():
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT product_name, quantity, purchase_price FROM stock WHERE barcode=?", (new_barcode,))
                result = cursor.fetchone()
                conn.close()
                if result:
                    product_name, stock_qty, purchase_price = result
                    line_data['name'] = product_name or ''
                    line_data['theory_qty'] = float(stock_qty) if stock_qty else 0
                    line_data['price'] = float(purchase_price) if purchase_price else 0.0
                else:
                    if messagebox.askyesno("Article Inexistant", f"L'article avec le code '{new_barcode}' n'existe pas.\nVoulez-vous le créer maintenant ?", parent=self):
                        try:
                            from comprehensive_product_form import ComprehensiveProductForm
                            ComprehensiveProductForm(self)
                        except Exception as e:
                            messagebox.showerror("Erreur", f"Impossible d'ouvrir le formulaire de création: {e}", parent=self)
            except Exception as e:
                print(f"Error looking up barcode: {e}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        price = line_data['price']
        theory_qty = line_data['theory_qty']
        actual_qty = line_data['actual_qty']
        total_line = actual_qty * price
        ecart = actual_qty - theory_qty
        tot_ecart = ecart * price
        current_pointage = self.tree.item(item_id, "values")[9]
        self.tree.item(item_id, values=(new_barcode, theory_qty, line_data['name'], 0, actual_qty, f"{price:.3f}", f"{total_line:.3f}", ecart, f"{tot_ecart:.3f}", current_pointage))
        self.calculate_totals()


    def update_line_name(self, item_id, new_name):
        line_data = next((l for l in self.inventory_lines if l['id'] == item_id), None)
        if not line_data: return
        line_data['name'] = new_name
        price = line_data['price']
        theory_qty = line_data['theory_qty']
        actual_qty = line_data['actual_qty']
        total_line = actual_qty * price
        ecart = actual_qty - theory_qty
        tot_ecart = ecart * price
        current_pointage = self.tree.item(item_id, "values")[9]
        self.tree.item(item_id, values=(line_data['barcode'], theory_qty, new_name, 0, actual_qty, f"{price:.3f}", f"{total_line:.3f}", ecart, f"{tot_ecart:.3f}", current_pointage))


    def calculate_totals(self):
        total_lines = len(self.inventory_lines)
        
        val_theory = sum(l['theory_qty'] * l['price'] for l in self.inventory_lines)
        val_actual = sum(l['actual_qty'] * l['price'] for l in self.inventory_lines)
        val_ecart = val_actual - val_theory
        
        # Updating all fields
        self.total_ligne_var.set(str(total_lines))
        self.t_achat_stock_var.set(f"{val_theory:.3f}")
        self.t_achat_inv_var.set(f"{val_actual:.3f}")
        
        self.total_stock_var.set(f"{val_theory:.3f}") 
        self.total_inv_var.set(f"{val_actual:.3f}")   
        self.total_ecart_var.set(f"{val_ecart:.3f}")

    def show_status(self, message, error=False, duration=3000):
        self.status_var.set(message)
        self.status_lbl.config(fg="red" if error else "#27ae60")
        if duration:
            self.after(duration, lambda: self.status_var.set(""))

    def save_inventory(self):
        if not self.inventory_lines:
            messagebox.showwarning("Attention", "Aucune ligne d'inventaire à enregistrer.", parent=self)
            return

        titre = self.title_entry.get()
        date_creation = self.date_entry.get()
        depot = self.depot_cb.get()
        base = self.calc_base.get()
        obs = self.obs_text.get("1.0", "end-1c")
        
        # Ensure totals are fresh before saving
        self.calculate_totals()
        
        t_stock = float(self.total_stock_var.get().replace(',', ''))
        t_inv = float(self.total_inv_var.get().replace(',', ''))
        t_ecart = float(self.total_ecart_var.get().replace(',', ''))
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            if self.current_inv_id:
                # Update existing
                cursor.execute("""
                    UPDATE inventaires SET titre=?, date_creation=?, depot_source=?, base_calcul=?, observation=?, total_stock=?, total_inv=?, total_ecart=?
                    WHERE id=?
                """, (titre, date_creation, depot, base, obs, t_stock, t_inv, t_ecart, self.current_inv_id))
                
                # Delete old lines and re-insert 
                cursor.execute("DELETE FROM lignes_inventaire WHERE inventaire_id=?", (self.current_inv_id,))
                inv_id = self.current_inv_id
            else:
                # Insert New
                cursor.execute("""
                    INSERT INTO inventaires (titre, date_creation, depot_source, base_calcul, observation, total_stock, total_inv, total_ecart, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Brouillon')
                """, (titre, date_creation, depot, base, obs, t_stock, t_inv, t_ecart))
                inv_id = cursor.lastrowid
                self.current_inv_id = inv_id
            
            for line in self.inventory_lines:
                cursor.execute("""
                    INSERT INTO lignes_inventaire (inventaire_id, code_produit, designation, qte_theorique, qte_physique, prix_unitaire)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (inv_id, line['barcode'], line['name'], line['theory_qty'], line['actual_qty'], line['price']))
                
            conn.commit()
            conn.close()
            
            self.show_status("✅ Brouillon enregistré avec succès!")
            # Ensure confirm button is visible
            self.confirm_btn.pack(padx=20, pady=5)
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {e}", parent=self)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def confirm_inventory(self):
        if not self.current_inv_id: 
            messagebox.showwarning("Attention", "Veuillez d'abord enregistrer l'inventaire avant de confirmer.", parent=self)
            return
        
        confirm = messagebox.askyesno("Validation Définitive", 
            "⚠️ Voulez-vous VALIDER cet inventaire?\n\nCette action va mettre à jour votre stock réel immédiatement.\nLes articles non comptés (Qté=0) seront mis à zéro.\nC'est irréversible.", parent=self)
        
        if confirm:
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # 1. Update Inventory Status atomically (prevent re-validation of already Validé inventories)
                cursor.execute("UPDATE inventaires SET status='Validé' WHERE id=? AND COALESCE(status, '') != 'Validé'", (self.current_inv_id,))
                if cursor.rowcount != 1:
                    conn.rollback()
                    messagebox.showwarning("Déjà Validé", "Cet inventaire a déjà été validé.", parent=self)
                    return
                
                # 2. Update Stock quantities & Log movements
                updated_count = 0
                for line in self.inventory_lines:
                    barcode = line.get('barcode')
                    if not barcode or barcode == "?": continue
                    
                    new_qty = max(0.0, float(line.get('actual_qty', 0) or 0))
                    
                    # Fetch old status to compare and log
                    cursor.execute("SELECT quantity, product_name FROM stock WHERE barcode=?", (barcode,))
                    stock_row = cursor.fetchone()
                    
                    if stock_row:
                        old_qty, p_name = float(stock_row[0] or 0), stock_row[1]
                        change = new_qty - old_qty
                        
                        # Apply Truth from Inventory to Stock
                        cursor.execute("UPDATE stock SET quantity=? WHERE barcode=?", (new_qty, barcode))
                        
                        # Log the movement for audit trail
                        cursor.execute("""
                            INSERT INTO stock_logs (product_barcode, product_name, action_type, quantity_change, old_quantity, new_quantity, user, reason)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (barcode, p_name, "Inventaire", change, old_qty, new_qty, "Gestionnaire", f"Validation Inventaire #{self.current_inv_id}"))
                        updated_count += 1
                
                conn.commit()
                
                # 3. UI Update
                self.title(f"Inventaire #{self.current_inv_id} (VALIDÉ)")
                self.show_status(f"✅ {updated_count} articles synchronisés au stock!", duration=None)
                self.confirm_btn.config(state="disabled", text="Déjà Validé")
                self.save_btn.config(state="disabled")
                
                # 4. Success feedback and keep window open as requested
                messagebox.showinfo("Succès", f"L'inventaire a été validé.\n{updated_count} articles ont été mis à jour dans le stock réel.", parent=self)
                
                # 5. Refresh parent view if callback provided
                if self.callback:
                    try: self.callback()
                    except Exception as _err:
                        print(f"[WARN] inventory.py:1127: {_err}")
                    
            except Exception as e:
                if conn:
                    conn.rollback()
                messagebox.showerror("Erreur Validation", f"Une erreur est survenue lors de la synchronisation: {e}", parent=self)
            finally:
                if conn:
                    conn.close()

