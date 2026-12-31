import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class StockTransferView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_warehouses()

    def setup_ui(self):
        # Professional Transfer Form
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Header (Config)
        header = tk.LabelFrame(self.main_layout, text="🔄 CONFIGURATION DU TRANSFERT", bg="white", padx=15, pady=15, font=("Segoe UI", 10, "bold"))
        header.pack(fill="x", pady=(0, 20))

        tk.Label(header, text="Dépôt Source:", bg="white").grid(row=0, column=0, sticky="w")
        self.cb_from = ttk.Combobox(header, width=30, state="readonly")
        self.cb_from.grid(row=0, column=1, padx=10)

        tk.Label(header, text="➡", font=("Segoe UI", 16), bg="white").grid(row=1, column=1)

        tk.Label(header, text="Dépôt Destination:", bg="white").grid(row=2, column=0, sticky="w")
        self.cb_to = ttk.Combobox(header, width=30, state="readonly")
        self.cb_to.grid(row=2, column=1, padx=10)

        # 2. Add Line Bar
        add_bar = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=10, pady=10)
        add_bar.pack(fill="x", pady=(0, 10))

        tk.Label(add_bar, text="Article (Ref/Scan):", bg="white").pack(side="left")
        self.ent_ref = tk.Entry(add_bar, width=20, relief="solid", bd=1)
        self.ent_ref.pack(side="left", padx=5)
        self.ent_ref.bind("<Return>", lambda e: self.add_line())

        tk.Label(add_bar, text="Qté:", bg="white").pack(side="left", padx=(10, 0))
        self.ent_qty = tk.Entry(add_bar, width=8, relief="solid", bd=1)
        self.ent_qty.insert(0, "1")
        self.ent_qty.pack(side="left", padx=5)

        tk.Button(add_bar, text="+ Ajouter à la liste", bg="#2980b9", fg="white", font=("Segoe UI", 9, "bold"), command=self.add_line).pack(side="left", padx=10)

        # 3. List Table
        cols = ("Référence", "Désignation", "Qté à Transférer", "Qté Dispo (Source)")
        self.tree = ttk.Treeview(self.main_layout, columns=cols, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=150, anchor="center")
        self.tree.column("Désignation", width=400, anchor="w")
        self.tree.pack(fill="both", expand=True)

        # 4. Action Buttons
        footer = tk.Frame(self.main_layout, bg="#f1f2f6", pady=20)
        footer.pack(fill="x")

        tk.Button(footer, text="🚀 VALIDER LE TRANSFERT", bg="#27ae60", fg="white", font=("Segoe UI", 12, "bold"), padx=30, pady=10, command=self.validate_transfer).pack(side="right")
        tk.Button(footer, text="🗑️ Vider", bg="#7f8c8d", fg="white", font=("Segoe UI", 10), padx=15, pady=10, command=lambda: [self.tree.delete(i) for i in self.tree.get_children()]).pack(side="right", padx=10)

    def load_warehouses(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM depots")
            rows = cursor.fetchall()
            
            if not rows:
                # Seed default depots if empty for demo
                default_whs = [("W-01", "Dépôt Principal", "Principal"), ("W-02", "Point de Vente 1", "Boutique")]
                cursor.executemany("INSERT INTO depots (code, name, type) VALUES (?, ?, ?)", default_whs)
                conn.commit()
                rows = [(w[1],) for w in default_whs]
            
            conn.close()
            wh = [r[0] for r in rows]
            self.cb_from['values'] = wh
            self.cb_to['values'] = wh
            if wh:
                self.cb_from.set(wh[0])
                if len(wh) > 1: self.cb_to.set(wh[1])
                else: self.cb_to.set(wh[0])
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading warehouses: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def add_line(self):
        ref = self.ent_ref.get().strip()
        qty_str = self.ent_qty.get().strip()
        
        if not ref: return
        
        conn = None
        try:
            qty = float(qty_str)
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Get Depot ID for Source
            cursor.execute("SELECT id FROM depots WHERE name=?", (self.cb_from.get(),))
            depot_row = cursor.fetchone()
            if not depot_row:
                conn.close()
                messagebox.showerror("Erreur", "Dépôt source invalide", parent=self.main_layout)
                return
            source_depot_id = depot_row[0]
            
            # 2. Find product
            cursor.execute("SELECT barcode, product_name, purchase_price FROM stock WHERE (barcode=? OR product_name LIKE ?)", (ref, f"%{ref}%"))
            prod = cursor.fetchone()
            
            if prod:
                barcode, name, price = prod
                
                # 3. Check Qty in Source Depot
                cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode=? AND depot_id=?", (barcode, source_depot_id))
                sd_row = cursor.fetchone()
                qty_avail = sd_row[0] if sd_row else 0 # Fallback to 0 if not tracked specifically
                
                # If not in stock_depots yet, maybe check global stock? 
                # For this transition phase, let's treat global stock as "Dépôt Principal" if source is Dépôt Principal
                if not sd_row and self.cb_from.get() == "Dépôt Principal":
                    cursor.execute("SELECT quantity FROM stock WHERE barcode=?", (barcode,))
                    st_row = cursor.fetchone()
                    qty_avail = float(st_row[0] or 0) if st_row else 0.0

                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(barcode, name, qty, f"{qty_avail:.2f}"), tags=(zebra_tag,))
                self.ent_ref.delete(0, tk.END)
                self.ent_qty.delete(0, tk.END)
                self.ent_qty.insert(0, "1")
            else:
                messagebox.showerror("Erreur", "Produit non trouvé.", parent=self.main_layout)
            conn.close()
        except ValueError:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", "Quantité invalide.", parent=self.main_layout)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Une erreur est survenue: {e}", parent=self.main_layout)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def validate_transfer(self):
        if not self.tree.get_children():
            messagebox.showwarning("Vide", "Aucun produit dans la liste de transfert.", parent=self.main_layout)
            return
            
        wh_from = self.cb_from.get()
        wh_to = self.cb_to.get()
        
        if wh_from == wh_to:
            messagebox.showwarning("Erreur", "Le dépôt de destination doit être différent du dépôt source.", parent=self.main_layout)
            return

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get IDs safely
            cursor.execute("SELECT id FROM depots WHERE name=?", (wh_from,))
            f_row = cursor.fetchone()
            cursor.execute("SELECT id FROM depots WHERE name=?", (wh_to,))
            t_row = cursor.fetchone()
            if not f_row or not t_row:
                conn.close()
                messagebox.showerror("Erreur", "Dépôt source ou destination introuvable.", parent=self.main_layout)
                return
            fid, tid = f_row[0], t_row[0]
            
            # Create Transfer Document
            ref = f"TRF-{datetime.now().strftime('%Y%p%d-%H%M%S')}"
            date_s = datetime.now().strftime("%Y-%m-%d")
            user = "Admin" # TODO: current user
            
            cursor.execute("""
                INSERT INTO stock_transfers (reference, transfer_date, warehouse_from, warehouse_to, status, created_by)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (ref, date_s, wh_from, wh_to, "Validé", user))
            trf_id = cursor.lastrowid
            
            for item in self.tree.get_children():
                vals = self.tree.item(item, 'values')
                barcode, name, qty_move = vals[0], vals[1], float(str(vals[2] or 0).replace(",", ".").replace("DT", "").strip() or 0)
                
                # 1. Save Line
                cursor.execute("""
                    INSERT INTO stock_transfer_lines (transfer_id, product_ref, designation, quantity)
                    VALUES (?, ?, ?, ?)
                """, (trf_id, barcode, name, qty_move))
                
                # 2. Update Stock Depots (Deduct Source)
                # Check if exists in stock_depots
                cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode=? AND depot_id=?", (barcode, fid))
                exist_f = cursor.fetchone()
                if exist_f:
                    cursor.execute("UPDATE stock_depots SET quantity = COALESCE(quantity, 0) - ? WHERE product_barcode=? AND depot_id=?", (qty_move, barcode, fid))
                else:
                    # If migrating from global stock:
                    cursor.execute("SELECT quantity FROM stock WHERE barcode=?", (barcode,))
                    ov_row = cursor.fetchone()
                    overall_q = float(ov_row[0] or 0) if ov_row else 0.0
                    cursor.execute("INSERT INTO stock_depots (product_barcode, depot_id, quantity) VALUES (?, ?, ?)", (barcode, fid, overall_q - qty_move))

                # 3. Update Stock Depots (Add Destination)
                cursor.execute("SELECT quantity FROM stock_depots WHERE product_barcode=? AND depot_id=?", (barcode, tid))
                exist_t = cursor.fetchone()
                if exist_t:
                    cursor.execute("UPDATE stock_depots SET quantity = COALESCE(quantity, 0) + ? WHERE product_barcode=? AND depot_id=?", (qty_move, barcode, tid))
                else:
                    cursor.execute("INSERT INTO stock_depots (product_barcode, depot_id, quantity) VALUES (?, ?, ?)", (barcode, tid, qty_move))

                # 4. Log Movement
                cursor.execute("""
                    INSERT INTO stock_logs (product_barcode, product_name, action_type, quantity_change, user, reason)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (barcode, name, "Transfert", -qty_move, user, f"De {wh_from} vers {wh_to} (Ref: {ref})"))
                
                cursor.execute("""
                    INSERT INTO stock_logs (product_barcode, product_name, action_type, quantity_change, user, reason)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (barcode, name, "Transfert", qty_move, user, f"Reçu de {wh_from} (Ref: {ref})"))

            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", f"Transfert {ref} Validé avec succès.", parent=self.main_layout)
            self.tree.delete(*self.tree.get_children())
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e), parent=self.main_layout)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
