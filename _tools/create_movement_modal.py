import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime

class CreateMovementModal:
    def __init__(self, parent, m_type, callback):
        self.parent = parent
        self.m_type = m_type # "SORTIE" or "TRANSFERT"
        self.callback = callback
        
        self.items = [] # List of {barcode, name, qty, price}
        
        self.create_window()
        self.load_depots()
        self.load_products()

    def create_window(self):
        self.top = tk.Toplevel(self.parent)
        title = "Nouvelle Sortie de Stock" if self.m_type == "SORTIE" else "Nouveau Transfert de Stock"
        self.top.title(title)
        self.top.geometry("900x700")
        self.top.configure(bg="#f5f6fa")
        
        # Header
        header = tk.Frame(self.top, bg="#e74c3c" if self.m_type == "SORTIE" else "#3498db", height=60)
        header.pack(fill="x")
        tk.Label(header, text=title, font=("Segoe UI", 16, "bold"), fg="white", bg=header['bg']).pack(pady=10)

        # Form
        form_frame = tk.Frame(self.top, bg="white", padx=20, pady=20)
        form_frame.pack(fill="x", padx=10, pady=10)
        
        # Row 1: Source
        tk.Label(form_frame, text="Dépôt Source:", font=("Segoe UI", 10, "bold"), bg="white").grid(row=0, column=0, sticky="w")
        self.cb_source = ttk.Combobox(form_frame, state="readonly", width=30)
        self.cb_source.grid(row=0, column=1, padx=10, pady=5)
        
        # Row 1: Dest / Motif
        if self.m_type == "TRANSFERT":
            tk.Label(form_frame, text="Dépôt Destination:", font=("Segoe UI", 10, "bold"), bg="white").grid(row=0, column=2, sticky="w")
            self.cb_dest = ttk.Combobox(form_frame, state="readonly", width=30)
            self.cb_dest.grid(row=0, column=3, padx=10, pady=5)
        else:
            tk.Label(form_frame, text="Motif de Sortie:", font=("Segoe UI", 10, "bold"), bg="white").grid(row=0, column=2, sticky="w")
            self.cb_motif = ttk.Combobox(form_frame, values=["Consommation Interne", "Casse / Perte", "Ajustement Stock", "Autre"], width=30)
            self.cb_motif.grid(row=0, column=3, padx=10, pady=5)

        # Product Line Entry
        line_frame = tk.LabelFrame(self.top, text="Ajouter des Articles", bg="white", padx=10, pady=10)
        line_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(line_frame, text="Produit:", bg="white").pack(side="left")
        self.cb_product = ttk.Combobox(line_frame, width=40)
        self.cb_product.pack(side="left", padx=5)
        # Enable searching
        self.cb_product.bind('<KeyRelease>', self.filter_products)
        
        tk.Label(line_frame, text="Quantité:", bg="white").pack(side="left", padx=5)
        self.ent_qty = tk.Entry(line_frame, width=10)
        self.ent_qty.pack(side="left", padx=5)
        
        tk.Button(line_frame, text="➕ Ajouter", bg="#2ecc71", fg="white", command=self.add_item).pack(side="left", padx=10)

        # Treeview
        self.tree = ttk.Treeview(self.top, columns=("code", "name", "qty"), show="headings", height=10)
        self.tree.heading("code", text="Référence")
        self.tree.heading("name", text="Désignation")
        self.tree.heading("qty", text="Quantité")
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        apply_zebra_tags(self.tree)
        
        # Footer
        footer = tk.Frame(self.top, bg="#f5f6fa", pady=10)
        footer.pack(fill="x")
        tk.Button(footer, text="✅ Valider", bg="#27ae60", fg="white", font=("Segoe UI", 12, "bold"), command=self.save).pack(side="right", padx=20)
        tk.Button(footer, text="Annuler", command=self.top.destroy).pack(side="right")

    def load_depots(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM depots")
        self.depots = cursor.fetchall() # List of (id, name)
        names = [d[1] for d in self.depots]
        self.cb_source['values'] = names
        if names: self.cb_source.current(0)
        
        if self.m_type == "TRANSFERT":
            self.cb_dest['values'] = names
        conn.close()

    def load_products(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT barcode, product_name, price FROM stock")
        self.all_products = cursor.fetchall()
        self.product_values = [f"{p[1]} | {p[0]}" for p in self.all_products]
        self.cb_product['values'] = self.product_values
        conn.close()

    def filter_products(self, event):
        typed = self.cb_product.get().lower()
        if typed == '':
            self.cb_product['values'] = self.product_values
        else:
            filtered = [item for item in self.product_values if typed in item.lower()]
            self.cb_product['values'] = filtered
            
    def add_item(self):
        val = self.cb_product.get()
        qty_str = self.ent_qty.get()
        
        if not val or not qty_str: return
        
        try:
            qty = float(qty_str)
        except:
            messagebox.showwarning("Erreur", "Quantité invalide")
            return
            
        # Parse product
        name = val.split(" | ")[0]
        barcode = val.split(" | ")[1] if " | " in val else ""
        
        # Find price (naive)
        price = 0
        for p in self.all_products:
            if p[1] == name:
                price = p[2]
                barcode = p[0]
                break
                
        self.items.append({
            "barcode": barcode,
            "name": name,
            "qty": qty,
            "price": price
        })
        
        self.refresh_tree()
        self.ent_qty.delete(0, 'end')
        self.cb_product.set('')
        
    def refresh_tree(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for i, item in enumerate(self.items):
            self.tree.insert("", "end", values=(item['barcode'], item['name'], f"{item['qty']:.3f}"), tags=('evenrow' if i % 2 == 0 else 'oddrow',))

    def save(self):
        if not self.items:
            messagebox.showwarning("Attention", "Aucun article ajouté.")
            return

        source_name = self.cb_source.get()
        source_id = next((d[0] for d in self.depots if d[1] == source_name), None)
        
        dest_id = None
        motif = ""
        
        if self.m_type == "TRANSFERT":
            dest_name = self.cb_dest.get()
            if not dest_name:
                messagebox.showwarning("Erreur", "Veuillez sélectionner un dépôt destination.")
                return
            if source_name == dest_name:
                messagebox.showwarning("Erreur", "La source et la destination doivent être différentes.")
                return
            dest_id = next((d[0] for d in self.depots if d[1] == dest_name), None)
        else:
            motif = self.cb_motif.get()
            if not motif:
                messagebox.showwarning("Erreur", "Veuillez indiquer un motif.")
                return

        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Generate Ref
            prefix = "TR" if self.m_type == "TRANSFERT" else "BS"
            year = datetime.now().year
            cursor.execute(f"SELECT COUNT(*) FROM stock_movements WHERE reference LIKE '{prefix}-{year}-%'")
            count = cursor.fetchone()[0]
            ref = f"{prefix}-{year}-{count+1:04d}"
            
            # Totals
            total_items = sum(i['qty'] for i in self.items)
            total_val = sum(i['qty'] * i['price'] for i in self.items)
            
            # Insert Movement
            cursor.execute("""
                INSERT INTO stock_movements (reference, type, source_depot_id, dest_depot_id, 
                                           date_created, created_by, status, motif, total_items, total_value)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (ref, self.m_type, source_id, dest_id, datetime.now(), "ADMIN", "En transit" if self.m_type == "TRANSFERT" else "Validé", motif, total_items, total_val))
            
            m_id = cursor.lastrowid
            
            # Insert Lines & Update Stock
            for item in self.items:
                cursor.execute("""
                    INSERT INTO stock_movement_lines (movement_id, product_barcode, product_name, quantity, unit_price, total_line)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (m_id, item['barcode'], item['name'], item['qty'], item['price'], item['qty']*item['price']))
                
                # 1. Deduct from Global (Legacy support & Aggregate)
                cursor.execute("""
                    UPDATE stock SET quantity = quantity - ? WHERE barcode = ?
                """, (item['qty'], item['barcode']))

                # 2. Deduct from Source Depot (Specific)
                # Ensure entry exists (it should if validation passed, but for safety)
                cursor.execute("""
                    INSERT OR IGNORE INTO stock_depots (product_barcode, depot_id, quantity)
                    VALUES (?, ?, 0)
                """, (item['barcode'], source_id))
                
                cursor.execute("""
                    UPDATE stock_depots 
                    SET quantity = quantity - ?, last_updated = CURRENT_TIMESTAMP
                    WHERE product_barcode = ? AND depot_id = ?
                """, (item['qty'], item['barcode'], source_id))
                
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", f"Document {ref} créé avec succès.")
            self.callback()
            self.top.destroy()
            
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
