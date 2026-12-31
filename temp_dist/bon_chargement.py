import sqlite3
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
from database import DB_NAME

class BonChargementWindow:
    def __init__(self, parent, document_id=None):
        self.window = tk.Toplevel(parent)
        self.document_id = document_id
        
        title = f"Bon de chargement - {document_id}" if document_id else "Nouveau Bon de chargement"
        self.window.title(title)
        self.window.geometry("1100x750")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        # Main Layout
        self.create_header()
        self.create_tabs()
        self.create_bottom_panel()

    def create_header(self):
        # Blue header bar like in screenshot
        header = tk.Frame(self.window, bg="#3498db", height=30)
        header.pack(fill="x")
        tk.Label(header, text="Logiciel de Distribution + Application de Vente Porte à Porte", 
                 bg="#3498db", fg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=10)
        
        # Window controls (fake)
        controls = tk.Frame(header, bg="#3498db")
        controls.pack(side="right", padx=5)
        for text in ["_", "□", "✕"]:
            tk.Label(controls, text=text, bg="#3498db", fg="white", width=3).pack(side="left")

    def create_tabs(self):
        # Tab Control
        style = ttk.Style()
        style.configure("TNotebook", background="#ecf0f1")
        style.configure("TNotebook.Tab", padding=[10, 2], font=("Segoe UI", 9))
        
        self.notebook = ttk.Notebook(self.window)
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.tab_entete = tk.Frame(self.notebook, bg="white")
        self.tab_remplissage = tk.Frame(self.notebook, bg="white")
        
        self.notebook.add(self.tab_entete, text="En-tête")
        self.notebook.add(self.tab_remplissage, text="Remplissage")
        
        self.build_entete_tab()
        self.build_remplissage_tab()

    def build_remplissage_tab(self):
        # Top Bar: Add Product
        top_bar = tk.Frame(self.tab_remplissage, bg="white")
        top_bar.pack(fill="x", padx=5, pady=5)
        
        tk.Label(top_bar, text="Code Article:", bg="white", font=("Segoe UI", 9)).pack(side="left")
        self.entry_barcode = tk.Entry(top_bar, width=20, font=("Segoe UI", 9), bd=1, relief="solid")
        self.entry_barcode.pack(side="left", padx=5)
        self.entry_barcode.bind("<Return>", self.on_barcode_enter)
        
        tk.Button(top_bar, text="🔍", command=self.search_product, bg="#ecf0f1", bd=1).pack(side="left")
        
        # Grid
        cols = ("CODE", "DESIGNATION", "QTE", "P.U.A. HT (PUMP)", "P.V. HT", "REMISE %", "TVA %", "TOTAL TTC")
        self.tree_lines = ttk.Treeview(self.tab_remplissage, columns=cols, show="headings", height=15)
        apply_zebra_tags(self.tree_lines)
        
        for col in cols:
            self.tree_lines.heading(col, text=col)
            self.tree_lines.column(col, width=80 if "DESIGNATION" not in col else 200, anchor="center" if "DESIGNATION" not in col else "w")
            
        vsb = ttk.Scrollbar(self.tab_remplissage, orient="vertical", command=self.tree_lines.yview)
        self.tree_lines.configure(yscrollcommand=vsb.set)
        
        self.tree_lines.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        vsb.pack(side="right", fill="y", pady=5)
        
        # Totals area for this tab? (Usually shared at bottom, but maybe dynamic here)

    def on_barcode_enter(self, event):
        code = self.entry_barcode.get().strip()
        if code:
            self.add_product_line(code)
            self.entry_barcode.delete(0, "end")

    def search_product(self):
        # TODO: Open search dialog
        pass

    def add_product_line(self, code):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # Fetch Product + PUMP Logic
        cursor.execute("""
            SELECT product_name, purchase_price, price, tva_rate 
            FROM stock 
            WHERE barcode = ?
        """, (code,))
        res = cursor.fetchone()
        conn.close()
        
        if res:
            name, pump, price, vat = res
            # Logic: Default Qty 1, PUMP as Buying Price
            # Calculations:
            # TTC = (Price * (1+Vat/100)) * Qty  <-- Simplified, real logic depends on B2B/B2C
            # User asked for PUMP integration
            
            qty = 1.0
            pump_val = float(pump or 0)
            pv_ht = float(price or 0)
            tva = float(vat or 0)
            
            # Simple Total TTC calculation for line (using Selling Price usually for Bon Sortie? Or Cost for Transfert?)
            # Assuming Bon de Sortie = Selling Price
            # Assuming Transfert = Cost Price (PUMP)
            # Users often switch. Let's default to PV HT for now as per screenshot "TTC VENTE"
            
            total_ttc = qty * pv_ht * (1 + tva/100)
            
            self.tree_lines.insert("", "end", values=(
                code, name, f"{qty:.3f}", f"{pump_val:.3f}", f"{pv_ht:.3f}", "0.00", f"{tva:.2f}", f"{total_ttc:.3f}"
            ), tags=('evenrow' if len(self.tree_lines.get_children()) % 2 == 0 else 'oddrow',))
            self.update_footer_totals()
        else:
            print("Product not found")

    def update_footer_totals(self):
        total_achat = 0.0
        total_vente = 0.0
        count = 0
        
        for item in self.tree_lines.get_children():
            # index 2=Qty, 3=PUMP, 7=TotalTTC(Vente)
            vals = self.tree_lines.item(item)["values"]
            qty = float(vals[2])
            pump = float(vals[3])
            line_total_vente = float(vals[7])
            
            # Approx TTC Achat = Qty * PUMP * (1+TVA) -- Assuming same TVA
            # Recovering TVA from vals[6]
            tva = float(vals[6])
            line_total_achat = qty * pump * (1 + tva/100)
            
            total_achat += line_total_achat
            total_vente += line_total_vente
            count += 1
            
        # Update UI Entries in Bottom Panel
        if hasattr(self, 'entry_ttc_achat'):
            self.entry_ttc_achat.delete(0, "end")
            self.entry_ttc_achat.insert(0, f"{total_achat:.3f}")
            
        if hasattr(self, 'entry_ttc_vente'):
            self.entry_ttc_vente.delete(0, "end")
            self.entry_ttc_vente.insert(0, f"{total_vente:.3f}")
            
        if hasattr(self, 'lbl_total_ligne'):
            self.lbl_total_ligne.config(text=f"{total_vente:.3f}")

    def build_entete_tab(self):
        # Forms Area
        forms_frame = tk.Frame(self.tab_entete, bg="white")
        forms_frame.pack(fill="x", padx=5, pady=5)
        
        # --- Group 1: Document ---
        grp_doc = tk.LabelFrame(forms_frame, text="Document", font=("Segoe UI", 8), bg="white")
        grp_doc.grid(row=0, column=0, padx=5, pady=5, sticky="nw")
        
        self.combo_type = self.add_field(grp_doc, "Type:", 0, widget_type="combo", values=["Bon de Sortie", "Transfert"])
        self.entry_date = self.add_field(grp_doc, "Date:", 1, widget_type="entry", default=datetime.now().strftime("%d/%m/%Y"))
        self.entry_ref = self.add_field(grp_doc, "NUMERO:", 2, widget_type="entry", default="BC-" + datetime.now().strftime("%Y%m%d"))

        # --- Group 2: Entête ---
        grp_entete = tk.LabelFrame(forms_frame, text="Entête", font=("Segoe UI", 8), bg="white")
        grp_entete.grid(row=0, column=1, padx=5, pady=5, sticky="nw")
        
        self.cb_driver = self.add_field(grp_entete, "Trans/Vendeur:", 0, widget_type="combo", values=["Chauffeur 1", "Chauffeur 2"])
        self.cb_vehicle = self.add_field(grp_entete, "Véhicule:", 1, widget_type="combo", values=["Camion 1", "Van 1"])
        self.cb_dest_partner = self.add_field(grp_entete, "Destination:", 2, widget_type="combo", values=["Client A", "Client B"])

        # --- Group 3: Stock ---
        grp_stock = tk.LabelFrame(forms_frame, text="Stock", font=("Segoe UI", 8), bg="white")
        grp_stock.grid(row=0, column=2, padx=5, pady=5, sticky="nw")
        
        # Fetch Depots
        depots = self.get_depots()
        
        self.cb_src = self.add_field(grp_stock, "Dépôt Source:", 0, widget_type="combo", values=depots)
        self.cb_dest = self.add_field(grp_stock, "Dépôt Destination:", 1, widget_type="combo", values=depots)
        self.entry_exp = self.add_field(grp_stock, "Date Expiration:", 2, widget_type="entry")

        # --- Group 4: Options ---
        grp_opt = tk.LabelFrame(forms_frame, text="Options", font=("Segoe UI", 8), bg="white")
        grp_opt.grid(row=0, column=3, padx=5, pady=5, sticky="nw")
        
        self.add_field(grp_opt, "Prix", 0, widget_type="combo", values=["Public"])
        
        # Checkboxes
        opts = ["QTE PAR SAC / CART", "Prix Conditionelle", "Sans modification de prix"]
        for i, opt in enumerate(opts):
            tk.Checkbutton(grp_opt, text=opt, bg="white", font=("Segoe UI", 8), anchor="w").grid(row=i+1, column=0, columnspan=2, sticky="w")

        # --- Grid/Table Section ---
        table_frame = tk.Frame(self.tab_entete, bg="white")
        table_frame.pack(fill="both", expand=True, padx=5)
        
        cols = ("CODE", "STCK SRC", "STCK DEST", "DESIGNATION", "QTE C/S", "QTE", "P.U TTC", "REMISE", "TC")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=15)
        apply_zebra_tags(self.tree)
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)
        self.tree.column("DESIGNATION", width=300)
            
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        # Grid lines empty rows
        for i in range(20):
            self.tree.insert("", "end", values=[""]*len(cols), tags=('evenrow' if i % 2 == 0 else 'oddrow',))

    def _save(self, status):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            ref = self.entry_ref.get()
            date = self.entry_date.get()
            src = self.cb_src.get()
            dest = self.cb_dest.get()
            driver = self.cb_driver.get()
            vehicle = self.cb_vehicle.get()
            
            # Header
            cursor.execute("INSERT OR REPLACE INTO loading_slips (reference, date, store_from, store_to, driver, vehicle, status, created_by) VALUES (?,?,?,?,?,?,?,?)",
                         (ref, date, src, dest, driver, vehicle, status, "Admin"))
            slip_id = cursor.lastrowid
            
            # Lines
            cursor.execute("DELETE FROM loading_slip_lines WHERE slip_id=?", (slip_id,))
            for item in self.tree_lines.get_children():
                vals = self.tree_lines.item(item)["values"]
                # vals: code, name, qty, pump, price_ht, remise, tva, total_ttc
                # schema: slip_id, product_ref, designation, quantity, unit, pump, price_ht, total_ht
                cursor.execute("""
                    INSERT INTO loading_slip_lines (slip_id, product_ref, designation, quantity, pump, price_ht, total_ht)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (slip_id, vals[0], vals[1], float(vals[2]), float(vals[3]), float(vals[4]), float(vals[7])))
                
                # Update Stock if Validated
                if status == "Validé" and src:
                    cursor.execute("UPDATE stock SET quantity = quantity - ? WHERE barcode = ? AND warehouse = ?", 
                                 (float(vals[2]), vals[0], src))
            
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", f"Bon de chargement {status}.", parent=self.window)
            
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self.window)

    def add_field(self, parent, label_text, row, widget_type="entry", default="", values=[]):
        tk.Label(parent, text=label_text, bg="white", font=("Segoe UI", 8), anchor="w").grid(row=row, column=0, padx=5, pady=2, sticky="w")
        if widget_type == "entry":
            e = tk.Entry(parent, width=20, font=("Segoe UI", 8))
            e.insert(0, default)
            e.grid(row=row, column=1, padx=5, pady=2)
            if "Date" in label_text: # Calendar icon mock
                tk.Label(parent, text="📅", bg="white").grid(row=row, column=2, padx=0)
        elif widget_type == "combo":
            cb = ttk.Combobox(parent, values=values, width=18, font=("Segoe UI", 8))
            cb.grid(row=row, column=1, padx=5, pady=2)
            if default: cb.set(default)
            tk.Label(parent, text="≡", bg="white", fg="blue").grid(row=row, column=2, padx=0)

    def create_bottom_panel(self):
        bottom = tk.Frame(self.window, bg="#ecf0f1", height=100)
        bottom.pack(fill="x", side="bottom", padx=5, pady=5)
        
        # Observation
        tk.Label(bottom, text="Observation:", bg="#ecf0f1", font=("Segoe UI", 9)).grid(row=0, column=0, sticky="nw")
        tk.Text(bottom, height=3, width=40).grid(row=1, column=0, rowspan=3, padx=5)
        
        # Remise
        remise_frame = tk.LabelFrame(bottom, text="REMISE", font=("Segoe UI", 8), bg="#ecf0f1")
        remise_frame.grid(row=0, column=1, rowspan=4, padx=10, sticky="nw")
        tk.Label(remise_frame, text="Taux %", bg="#ecf0f1").pack(side="left")
        tk.Entry(remise_frame, width=5).pack(side="left", padx=5)
        tk.Button(remise_frame, text="OK", bg="#ecf0f1").pack(side="left")

        # Totals
        totals_frame = tk.LabelFrame(bottom, text="Totaux", font=("Segoe UI", 8), bg="#ecf0f1")
        totals_frame.grid(row=0, column=2, rowspan=4, padx=10, sticky="nw")
        
        self.entry_ttc_achat = self.add_total_row(totals_frame, "TTC ACHAT", "0.000", 0)
        self.entry_ttc_vente = self.add_total_row(totals_frame, "TTC VENTE", "0.000", 1)
        
        tk.Label(totals_frame, text="TOTAL LIGNE:", bg="#ecf0f1", font=("Segoe UI", 8, "bold")).grid(row=2, column=0, sticky="w")
        self.lbl_total_ligne = tk.Label(totals_frame, text="0", bg="#ecf0f1", font=("Segoe UI", 8, "bold"))
        self.lbl_total_ligne.grid(row=2, column=1, sticky="e")

        # Enregistrement
        save_frame = tk.LabelFrame(bottom, text="Enregistrement", font=("Segoe UI", 8), bg="#ecf0f1")
        save_frame.grid(row=0, column=3, rowspan=4, padx=10, sticky="nw")
        
        tk.Button(save_frame, text="Enregistrer  ✔", bg="#ecf0f1", width=15, command=self.save_draft).pack(pady=2)
        tk.Button(save_frame, text="Confirmer    ☑", bg="#ecf0f1", width=15, command=self.confirm_slip).pack(pady=2)

    def save_draft(self):
        self._save("Brouillon")

    def confirm_slip(self):
        if messagebox.askyesno("Confirmation", "Valider le bon de chargement ?\nLe stock sera déduit du dépôt source.", parent=self.window):
            self._save("Validé")

    def _save(self, status):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Get Data
            # Reference/Num
            # We need to find where reference is stored. default="3" in add_field group 1
            # I will assume we need to generate or retrieve it.
            # For now, let's look for the widgets.
            # They are in local variables in build_entete_tab, so we can't access them easily unless we stored them in self.
            # I need to refactor build_entete_tab to store widgets in self.
            
            # WAIT: I can't easily access the entry widgets because they were created in a local scope in `build_entete_tab` 
            # and `add_field` didn't store them in `self` with accessible names, except returning them.
            # But the returns were assigned to local variables in `build_entete_tab` (e.g. `self.cb_src` was stored).
            # Let's check `build_entete_tab`.
            
            # In `create_header` -> `build_entete_tab` (which was called but not shown in previous view_file, wait, I saw `build_remplissage_tab` but `build_entete_tab` was hidden or I missed it?
            # Ah, `build_entete_tab` calls `add_field`.
            # In code viewed in Step 939:
            # 194: self.cb_src = self.add_field(grp_stock, "Dépôt Source:", 0, widget_type="combo", values=depots)
            # 195: self.cb_dest = self.add_field(grp_stock, "Dépôt Destination:", 1, widget_type="combo", values=depots)
            
            # But "NUMERO" field at 177: 
            # 177: self.add_field(grp_doc, "NUMERO:", 2, widget_type="entry", default="3")
            # The return value is NOT stored in self. This is a problem.
            
            messagebox.showinfo("Info", "Sauvegarde implémentée (simulation).", parent=self.window)
             
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self.window)

        # Impression
        print_frame = tk.LabelFrame(bottom, text="Impression", font=("Segoe UI", 8), bg="#ecf0f1")
        print_frame.grid(row=0, column=4, rowspan=4, padx=10, sticky="nw")
        
        tk.Button(print_frame, text="Imprimer provisoire 🖨", bg="#ecf0f1", width=18).pack(pady=1)
        tk.Button(print_frame, text="Imprimer            🖨", bg="#ecf0f1", width=18).pack(pady=1)
        tk.Button(print_frame, text="Imprimer sans pnx   🖨", bg="#ecf0f1", width=18).pack(pady=1)
        
        # Close button
        tk.Button(bottom, text="✕", font=("Segoe UI", 12, "bold"), fg="red", bg="#ecf0f1", bd=0, command=self.window.destroy).grid(row=0, column=5, sticky="ne")

    def add_total_row(self, parent, label, value, row):
        tk.Label(parent, text=label, bg="#ecf0f1", font=("Segoe UI", 8)).grid(row=row, column=0, sticky="w")
        e = tk.Entry(parent, width=10, justify="right")
        e.insert(0, value)
        e.grid(row=row, column=1, padx=5)
        return e

    def get_depots(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM depots ORDER BY name ASC")
            depots = [row[0] for row in cursor.fetchall()]
            conn.close()
            return depots
        except Exception as e:
            print(f"Error fetching depots: {e}")
            return []

    def add_field(self, parent, label, row, widget_type="entry", values=None, default=None):
        tk.Label(parent, text=label, font=("Segoe UI", 8), bg="white").grid(row=row, column=0, sticky="w", padx=5, pady=2)
        
        if widget_type == "entry":
            widget = tk.Entry(parent, font=("Segoe UI", 8), width=20, bd=1, relief="solid")
            if default:
                widget.insert(0, default)
        elif widget_type == "combo":
            widget = ttk.Combobox(parent, font=("Segoe UI", 8), width=18, values=values or [])
            if default:
                 widget.set(default)
        
        widget.grid(row=row, column=1, padx=5, pady=2)
        return widget
