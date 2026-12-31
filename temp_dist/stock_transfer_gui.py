import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
from database import DB_NAME

class StockTransferWindow:
    def __init__(self, parent, transfer_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Bon de Transfert Inter-Dépôts")
        self.window.geometry("1100x850")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.transfer_id = transfer_id
        
        self.ensure_tables_exist()
        self.create_layout()
        
        if transfer_id:
            self.load_data(transfer_id)
        else:
            self.init_new()

    def ensure_tables_exist(self):
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        # Header Table
        c.execute("""
            CREATE TABLE IF NOT EXISTS stock_transfers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reference TEXT UNIQUE,
                transfer_date DATE,
                status TEXT DEFAULT 'Brouillon', -- Brouillon, Validé, Comptabilisé
                user_id INTEGER,
                warehouse_from TEXT,
                warehouse_to TEXT,
                internal_ref TEXT,
                total_ht REAL DEFAULT 0,
                total_tva REAL DEFAULT 0,
                total_ttc REAL DEFAULT 0,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Lines Table
        c.execute("""
            CREATE TABLE IF NOT EXISTS stock_transfer_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transfer_id INTEGER,
                product_ref TEXT,
                designation TEXT,
                quantity REAL,
                unit TEXT,
                price_ht REAL,
                tva_rate REAL,
                amount_ht REAL,
                amount_ttc REAL,
                cost_center TEXT,
                FOREIGN KEY(transfer_id) REFERENCES stock_transfers(id)
            )
        """)
        conn.commit()
        conn.close()

    def create_layout(self):
        # 1. HEADER (Identity)
        header_frame = tk.Frame(self.window, bg="white", padx=20, pady=15, relief="raised", bd=1)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        # Title
        tk.Label(header_frame, text="🚚 BON DE TRANSFERT", font=("Segoe UI", 16, "bold"), fg="#2980b9", bg="white").grid(row=0, column=0, columnspan=2, sticky="w")
        
        # Grid Info
        fields = [
            ("N° Bon:", "reference", 1, 0),
            ("Date:", "date", 1, 2),
            ("Statut:", "status", 1, 4),
            ("Utilisateur:", "user", 2, 0),
            ("Réf Interne:", "internal_ref", 2, 2)
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=2, padx=(0,5))
            
            if key == "status":
                self.lbl_status = tk.Label(header_frame, text="Brouillon", font=("Segoe UI", 9, "bold"), bg="#f1c40f", fg="white", padx=10, pady=2)
                self.lbl_status.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "date":
                import tkcalendar
                entry = tkcalendar.DateEntry(header_frame, background='darkblue',
                                           foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry

        # Source / Dest Section (Row 3)
        tk.Label(header_frame, text="Dépôt Source:", font=("Segoe UI", 9, "bold"), bg="white", fg="#e74c3c").grid(row=3, column=0, sticky="w", pady=(10,0))
        self.cb_from = ttk.Combobox(header_frame, values=["Dépôt Principal", "Dépôt Secondaire"], state="readonly", width=25)
        self.cb_from.grid(row=3, column=1, sticky="w", padx=5, pady=(10,0))
        self.cb_from.set("Dépôt Principal")
        
        tk.Label(header_frame, text="➡", font=("Segoe UI", 14), bg="white").grid(row=3, column=2, padx=10, pady=(10,0))
        
        tk.Label(header_frame, text="Dépôt Destination:", font=("Segoe UI", 9, "bold"), bg="white", fg="#27ae60").grid(row=3, column=3, sticky="w", pady=(10,0))
        self.cb_to = ttk.Combobox(header_frame, values=["Dépôt Principal", "Dépôt Secondaire"], state="readonly", width=25)
        self.cb_to.grid(row=3, column=4, sticky="w", padx=5, pady=(10,0))
        self.cb_to.set("Dépôt Secondaire")

        # 2. LINES TABLE
        table_frame = tk.Frame(self.window, bg="white", padx=10, pady=10, relief="flat")
        table_frame.pack(fill="both", expand=True, padx=10)
        
        # Toolbar
        toolbar = tk.Frame(table_frame, bg="white")
        toolbar.pack(fill="x", pady=(0, 5))
        tk.Button(toolbar, text="+ Ajouter Produit", bg="#2980b9", fg="white", relief="flat", padx=10, command=self.add_product_dialog).pack(side="left")
        tk.Button(toolbar, text="- Supprimer", bg="#e74c3c", fg="white", relief="flat", padx=10, command=self.delete_line).pack(side="left", padx=5)

        cols = ("Référence", "Désignation", "Qté", "Unité", "P.U. HT", "TVA %", "Total HT", "Total TTC", "Centre Coût")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=10)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        widths = [100, 250, 60, 60, 80, 60, 100, 100, 100]
        for i, col in enumerate(cols):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=widths[i])
            
        self.tree.pack(fill="both", expand=True)

        # 3. FOOTER (Totals & Stock)
        footer_frame = tk.Frame(self.window, bg="#ecf0f1", padx=10, pady=10)
        footer_frame.pack(fill="x", padx=10, pady=10)
        
        # Left: Options
        left_footer = tk.LabelFrame(footer_frame, text="Impact Stock & Compta", bg="#ecf0f1", font=("Segoe UI", 9, "bold"))
        left_footer.pack(side="left", fill="both", expand=True, padx=(0,10))
        
        tk.Checkbutton(left_footer, text="Mouvement Auto (Débiter Source / Créditer Dest)", bg="#ecf0f1", variable=tk.BooleanVar(value=True)).pack(anchor="w", padx=10, pady=5)
        tk.Checkbutton(left_footer, text="Générer Écriture Comptable", bg="#ecf0f1", variable=tk.BooleanVar(value=True)).pack(anchor="w", padx=10)

        # Right: Totals
        right_footer = tk.Frame(footer_frame, bg="white", padx=20, pady=20, relief="raised")
        right_footer.pack(side="right")
        
        self.lbl_ht = self.add_total_row(right_footer, "Total Valorisé HT:", "0.000", 0)
        # Optional TVA display if internal transfer is taxed (rare but requested)
        self.lbl_tva = self.add_total_row(right_footer, "Total TVA:", "0.000", 1)
        
        tk.Frame(right_footer, height=2, bg="#2980b9").grid(row=2, column=0, columnspan=2, sticky="ew", pady=10)
        
        tk.Label(right_footer, text="NET TRANSFÉRÉ", font=("Segoe UI", 12, "bold"), bg="white", fg="#2980b9").grid(row=3, column=0, sticky="w")
        self.lbl_net = tk.Label(right_footer, text="0.000 DT", font=("Segoe UI", 14, "bold"), bg="white", fg="#2980b9")
        self.lbl_net.grid(row=3, column=1, sticky="e")

        # 4. ACTION BAR
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        
        tk.Button(action_bar, text="Annuler", bg="#95a5a6", fg="white", font=("Segoe UI", 10), relief="flat", padx=20, command=self.window.destroy).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="💾 Enregistrer", bg="#3498db", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=self.save_draft).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="✅ Valider Transfert", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=self.validate_transfer).pack(side="right", padx=10, pady=10)
        
        # New Requested Buttons
        tk.Button(action_bar, text="📎 Joindre", bg="#7f8c8d", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=15, command=lambda: messagebox.showinfo("Info", "Joindre Fichier...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="🖨 Imprimer", bg="#f39c12", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=lambda: messagebox.showinfo("Info", "Impression...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="🖨 Sans Prix", bg="#d35400", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=10, command=lambda: messagebox.showinfo("Info", "Impression Sans Prix...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="📒 Compta", bg="#8e44ad", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=10, command=lambda: messagebox.showinfo("Info", "Génération Écriture Comptable...")).pack(side="right", padx=10, pady=10)

    def add_total_row(self, parent, label, value, r):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=value, font=("Segoe UI", 10, "bold"), bg="white")
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def init_new(self):
        self.entries['reference'].insert(0, f"TRF-{datetime.now().strftime('%Y%m%d-%H%M')}")
        self.entries['user'].insert(0, "Admin")

    def add_product_dialog(self):
        d = tk.Toplevel(self.window)
        d.title("Ajouter Produit au Transfert")
        d.geometry("500x450")
        
        fields = {}
        row = 0
        def add_field(label, var_name, default=""):
            nonlocal row
            tk.Label(d, text=label).grid(row=row, column=0, padx=20, pady=10, sticky="w")
            e = tk.Entry(d, width=30)
            e.insert(0, default)
            e.grid(row=row, column=1, padx=20, pady=10)
            fields[var_name] = e
            row += 1
            
        tk.Label(d, text="Article:").grid(row=row, column=0, padx=20, pady=10, sticky="w")
        fields['ref'] = tk.Entry(d, width=20)
        fields['ref'].grid(row=row, column=1, padx=20, pady=10, sticky="w")
        tk.Button(d, text="🔍", command=lambda: messagebox.showinfo("Simulé", "Recherche...")).grid(row=row, column=1, padx=(150,0))
        row += 1
        
        add_field("Désignation:", "name")
        add_field("Quantité:", "qty", "1")
        add_field("Unité:", "unit", "U")
        add_field("Prix Unitaire HT (Valorisation):", "pu") # Valuation price
        
        tk.Label(d, text="Taux TVA (% - Info seulement):").grid(row=row, column=0, padx=20, pady=10, sticky="w")
        cb_tva = ttk.Combobox(d, values=["0", "7", "13", "19"], width=27)
        cb_tva.set("19")
        cb_tva.grid(row=row, column=1, padx=20, pady=10)
        row += 1
        
        add_field("Centre Coût:", "center", "General")
        
        def confirm():
            try:
                qty = float(fields['qty'].get())
                pu = float(fields['pu'].get())
                tva_rate = float(cb_tva.get())
                
                ht_total = qty * pu
                tva_amt = ht_total * (tva_rate / 100)
                ttc = ht_total + tva_amt
                
                self.tree.insert("", "end", values=(
                    fields['ref'].get(),
                    fields['name'].get(),
                    f"{qty:.2f}",
                    fields['unit'].get(),
                    f"{pu:.3f}",
                    f"{tva_rate:.0f}",
                    f"{ht_total:.3f}",
                    f"{ttc:.3f}",
                    fields['center'].get()
                ), tags=("evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow",))
                self.recalculate_totals()
                d.destroy()
            except ValueError:
                messagebox.showerror("Erreur", "Valeurs numériques invalides")
                
        tk.Button(d, text="Ajouter", bg="#2980b9", fg="white", command=confirm, width=20).grid(row=row, column=1, pady=20)

    def delete_line(self):
        sel = self.tree.selection()
        if sel:
            self.tree.delete(sel)
            self.recalculate_totals()

    def recalculate_totals(self):
        total_ht = 0
        total_tva = 0
        total_ttc = 0
        
        for item in self.tree.get_children():
            # values: (Ref, Des, Qty, Unit, PU, TVA, HT, TTC)
            vals = self.tree.item(item, 'values')
            total_ht += float(vals[6])
            total_ttc += float(vals[7])
            
        total_tva = total_ttc - total_ht
        
        self.lbl_ht.config(text=f"{total_ht:.3f}")
        self.lbl_tva.config(text=f"{total_tva:.3f}")
        self.lbl_net.config(text=f"{total_ttc:.3f} DT")
        
        self.current_totals = {"ht": total_ht, "tva": total_tva, "ttc": total_ttc}

    def save_draft(self):
        self.save_to_db("Brouillon")

    def validate_transfer(self):
        if not self.tree.get_children():
            messagebox.showwarning("Incomplet", "Ajoutez au moins un produit.")
            return

        if not messagebox.askyesno("Confirmation", "Valider le départ de ce transfert ?\nLe stock sera déduit du dépôt source."):
            return
            
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            ref = self.entries['reference'].get()
            date = self.entries['date'].get()
            self.recalculate_totals()
            t = self.current_totals
            
            # 1. Update/Insert Header with 'En Transit' status
            cursor.execute("""
                INSERT OR REPLACE INTO stock_transfers 
                (reference, transfer_date, status, user_id, warehouse_from, warehouse_to, internal_ref,
                 total_ht, total_tva, total_ttc, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ref, date, "En Transit", 1, self.cb_from.get(), self.cb_to.get(), self.entries['internal_ref'].get(),
                t['ht'], t['tva'], t['ttc'], self.entries['user'].get()
            ))
            
            xfer_id = cursor.lastrowid or self.transfer_id
            
            # 2. Lines & Stock Impact (Subtraction from Source)
            cursor.execute("DELETE FROM stock_transfer_lines WHERE transfer_id=?", (xfer_id,))
            for item in self.tree.get_children():
                v = self.tree.item(item, 'values')
                # cols = ("Ref", "Des", "Qty", "Unit", "PU", "TVA", "HT", "TTC")
                p_ref = v[0]
                qty = float(v[2])
                des = v[1]
                
                cursor.execute("""
                    INSERT INTO stock_transfer_lines (transfer_id, product_ref, designation, quantity, unit, price_ht, tva_rate, amount_ht, amount_ttc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (xfer_id, p_ref, des, qty, v[3], float(v[4]), float(v[5]), float(v[6]), float(v[7])))
                
                # STOCK MOVEMENT: OUT from Source
                cursor.execute("""
                    INSERT INTO stock_movements (movement_type, product_id, quantity, warehouse_from, reference, reason)
                    VALUES ('OUT', (SELECT id FROM stock WHERE barcode=? OR product_name=?), ?, ?, ?, ?)
                """, (p_ref, des, qty, self.cb_from.get(), ref, "Départ Transfert Inter-Dépôt"))
                
                # Update global stock (subtracting from 'available')
                cursor.execute("UPDATE stock SET quantity = quantity - ? WHERE barcode=? OR product_name=?", (qty, p_ref, des))

            conn.commit()
            conn.close()
            messagebox.showinfo("Logistique", f"Transfert {ref} validé.\nÉtat: EN TRANSIT.")
            self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def save_to_db(self, status):
        try:
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            
            ref = self.entries['reference'].get()
            date = self.entries['date'].get()
            self.recalculate_totals()
            t = self.current_totals
            
            c.execute("""
                INSERT OR REPLACE INTO stock_transfers 
                (reference, transfer_date, status, user_id, warehouse_from, warehouse_to, internal_ref,
                 total_ht, total_tva, total_ttc, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ref, date, status, 1, self.cb_from.get(), self.cb_to.get(), self.entries['internal_ref'].get(),
                t['ht'], t['tva'], t['ttc'], self.entries['user'].get()
            ))
            
            xfer_id = c.lastrowid or self.transfer_id
            
            c.execute("DELETE FROM stock_transfer_lines WHERE transfer_id=?", (xfer_id,))
            for item in self.tree.get_children():
                v = self.tree.item(item, 'values')
                c.execute("""
                    INSERT INTO stock_transfer_lines (transfer_id, product_ref, designation, quantity, unit, price_ht, tva_rate, amount_ht, amount_ttc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (xfer_id, v[0], v[1], float(v[2]), v[3], float(v[4]), float(v[5]), float(v[6]), float(v[7])))
                
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", f"Transfert {status} enregistré!")
            if status == "Validé": self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def load_data(self, transfer_id):
        pass
