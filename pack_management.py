import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags

class PackManagementWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Packs Promo")
        self.window.geometry("1100x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        apply_global_style(self.window)
        
        self.pack_components = [] # List of tuples (code, name, qty, price)
        
        self.create_layout()
        self.load_products()

    def create_layout(self):
        # Configure Styles for Touch (Increased for Digipos)
        style = ttk.Style()
        style.configure("Pack.Treeview", rowheight=45, font=("Segoe UI", 11)) # Taller rows
        style.configure("Pack.Treeview.Heading", font=("Segoe UI", 11, "bold"), rowheight=40)
        
        # Header
        header = tk.Frame(self.window, bg="white", height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        icon_frame = tk.Frame(header, bg="#e67e22", width=50, height=50) # Orange brand color
        icon_frame.pack(side="left", padx=(25, 15), pady=15)
        icon_frame.pack_propagate(False)
        tk.Label(icon_frame, text="📦", font=("Segoe UI", 24), bg="#e67e22", fg="white").place(relx=0.5, rely=0.5, anchor="center")
        
        title_frame = tk.Frame(header, bg="white")
        title_frame.pack(side="left", pady=15)
        tk.Label(title_frame, text="Gestion des Packs Promo", font=("Segoe UI", 18, "bold"), bg="white", fg="#2c3e50").pack(anchor="w")
        tk.Label(title_frame, text="Créez des offres groupées attractives", font=("Segoe UI", 10), bg="white", fg="#7f8c8d").pack(anchor="w")
        
        tk.Frame(self.window, bg="#bdc3c7", height=1).pack(fill="x")

        # Main Split
        main = tk.Frame(self.window, bg="#f5f6fa", padx=30, pady=30)
        main.pack(fill="both", expand=True)

        # === LEFT COLUMN: Product Selection ===
        left_card = tk.Frame(main, bg="white", padx=20, pady=20) # Card style
        left_card.pack(side="left", fill="both", expand=True, padx=(0, 15))
        
        tk.Label(left_card, text="1. Sélectionner les articles", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", pady=(0, 15))
        
        # Search Bar
        search_frame = tk.Frame(left_card, bg="#f8f9fa", pady=8, padx=10, bd=1, relief="solid")
        search_frame.pack(fill="x", pady=(0, 15))
        
        
        tk.Label(search_frame, text="🔍", font=("Segoe UI", 12), bg="#f8f9fa", fg="#7f8c8d").pack(side="left", padx=(0, 10))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.load_products())
        entry = tk.Entry(search_frame, textvariable=self.search_var, relief="flat", bg="#f8f9fa", font=("Segoe UI", 11))
        entry.pack(side="left", fill="both", expand=True) # Fill both ensures vertical centering if frame is taller

        # Add Button (Bottom)
        btn_add = tk.Button(left_card, text="Ajouter au Pack  ➡️", bg="#3498db", fg="white", 
                            font=("Segoe UI", 12, "bold"), relief="flat", pady=15, cursor="hand2", # Larger for touch
                            command=self.add_to_pack)
        btn_add.pack(side="bottom", fill="x", pady=(15, 0))

        # Source Table Container
        table_frame = tk.Frame(left_card, bg="white")
        table_frame.pack(fill="both", expand=True)

        cols = ("Code", "Nom", "Prix")
        self.tree_src = ttk.Treeview(table_frame, columns=cols, show="headings", style="Pack.Treeview")
        apply_zebra_tags(self.tree_src)
        
        self.tree_src.heading("Code", text="Code")
        self.tree_src.heading("Nom", text="Désignation")
        self.tree_src.heading("Prix", text="Prix Unit")
        
        self.tree_src.column("Code", width=80)
        self.tree_src.column("Nom", width=250)
        self.tree_src.column("Prix", width=80, anchor="e")
        
        scrollbar_src = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree_src.yview)
        self.tree_src.configure(yscroll=scrollbar_src.set)
        
        self.tree_src.pack(side="left", fill="both", expand=True)
        scrollbar_src.pack(side="right", fill="y")

        # === RIGHT COLUMN: Pack Definition ===
        right_card = tk.Frame(main, bg="white", padx=20, pady=20)
        right_card.pack(side="right", fill="both", expand=True)
        
        tk.Label(right_card, text="2. Définition du Pack", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", pady=(0, 15))

        # Pack Info Inputs Grid
        info_grid = tk.Frame(right_card, bg="white")
        info_grid.pack(fill="x", pady=(0, 20))
        
        # Row 1: Name and Code
        tk.Label(info_grid, text="Nom du Pack", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=0, column=0, sticky="w", pady=(0, 5))
        self.pack_name = tk.Entry(info_grid, width=25, relief="solid", bd=1, font=("Segoe UI", 11))
        self.pack_name.grid(row=1, column=0, sticky="ew", padx=(0, 15), pady=(0, 15))
        
        tk.Label(info_grid, text="Code Pack (Réf)", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=0, column=1, sticky="w", pady=(0, 5))
        self.pack_code = tk.Entry(info_grid, width=15, relief="solid", bd=1, font=("Segoe UI", 11))
        self.pack_code.grid(row=1, column=1, sticky="ew", pady=(0, 15))
        
        # Row 2: Prices Split
        price_frame = tk.Frame(right_card, bg="white")
        price_frame.pack(fill="x", pady=(0, 15))
        
        # Public Price
        p_frame = tk.Frame(price_frame, bg="white")
        p_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
        tk.Label(p_frame, text="Prix Vente Public (TND)", font=("Segoe UI", 9, "bold"), bg="white", fg="#e74c3c").pack(anchor="w")
        self.pack_price = tk.Entry(p_frame, width=15, relief="solid", bd=1, font=("Segoe UI", 14, "bold"), fg="#e74c3c", justify="right")
        self.pack_price.pack(fill="x", pady=(5,0))
        self.pack_price.insert(0, "0.000")
        
        # Real Price (Readonly)
        r_frame = tk.Frame(price_frame, bg="white")
        r_frame.pack(side="left", fill="x", expand=True)
        tk.Label(r_frame, text="Prix Total Réel", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w")
        self.real_price_entry = tk.Entry(r_frame, width=15, relief="flat", bg="#ecf0f1", font=("Segoe UI", 14, "bold"), fg="#7f8c8d", justify="right")
        self.real_price_entry.pack(fill="x", pady=(5,0))
        self.real_price_entry.insert(0, "0.000")

        # Components List
        tk.Label(right_card, text="Contenu:", font=("Segoe UI", 10, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w", pady=(10, 5))
        
        # Table Frame for Right Side
        right_table_frame = tk.Frame(right_card, bg="white")
        right_table_frame.pack(fill="both", expand=True)
        
        cols_pack = ("Code", "Nom", "Qté", "Sous-total", "Action")
        self.tree_pack = ttk.Treeview(right_table_frame, columns=cols_pack, show="headings", style="Pack.Treeview")
        apply_zebra_tags(self.tree_pack)
        
        self.tree_pack.heading("Code", text="Code")
        self.tree_pack.heading("Nom", text="Article")
        self.tree_pack.heading("Qté", text="Qté")
        self.tree_pack.heading("Sous-total", text="S.Total")
        self.tree_pack.heading("Action", text="") # For Trash Icon
        
        self.tree_pack.column("Code", width=60)
        self.tree_pack.column("Nom", width=150)
        self.tree_pack.column("Qté", width=40, anchor="center")
        self.tree_pack.column("Sous-total", width=70, anchor="e")
        self.tree_pack.column("Action", width=40, anchor="center")
        
        self.tree_pack.bind("<ButtonRelease-1>", self.on_pack_click) # Bind click for delete
        
        scrollbar_pack = ttk.Scrollbar(right_table_frame, orient="vertical", command=self.tree_pack.yview)
        self.tree_pack.configure(yscroll=scrollbar_pack.set)
        
        self.tree_pack.pack(side="left", fill="both", expand=True)
        scrollbar_pack.pack(side="right", fill="y")

        # Footer Actions
        footer = tk.Frame(right_card, bg="#f8f9fa", pady=20, padx=20) # Light gray footer
        footer.pack(fill="x", side="bottom", pady=(20, 0))
        
        self.lbl_economy = tk.Label(footer, text="Économie: 0.000 TND", font=("Segoe UI", 11, "bold"), bg="#f8f9fa", fg="#27ae60")
        self.lbl_economy.pack(side="left")
        
        tk.Button(footer, text="💾 Enregistrer le Pack", bg="#27ae60", fg="white", 
                  font=("Segoe UI", 12, "bold"), relief="flat", padx=30, pady=12, cursor="hand2", # Larger button
                  command=self.save_pack).pack(side="right")

        # Status Bar
        self.statusbar = tk.Label(self.window, text="", bd=0, relief=tk.FLAT, anchor="center", bg="#2c3e50", fg="white", font=("Segoe UI", 10, "bold"))
        self.statusbar.pack(side="bottom", fill="x")
        self.statusbar.pack_forget()

    def show_inline_message(self, message, is_error=True):
        color = "#e74c3c" if is_error else "#27ae60"
        self.statusbar.config(text=message, bg=color)
        self.statusbar.pack(side="bottom", fill="x")
        self.window.after(3000, lambda: self.statusbar.pack_forget() if self.statusbar.winfo_exists() else None)

    def load_products(self):
        for i in self.tree_src.get_children(): self.tree_src.delete(i)
        query = self.search_var.get().strip().lower()
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = "SELECT barcode, product_name, price FROM stock"
            params = []
            if query:
                sql += " WHERE product_name LIKE ? OR barcode LIKE ?"
                params = [f"%{query}%", f"%{query}%"]
            cursor.execute(sql, params)
            for i, row in enumerate(cursor.fetchall()):
                tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree_src.insert("", "end", values=row, tags=(tag,))
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] pack_management.py:212: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def add_to_pack(self):
        sel = self.tree_src.selection()
        if not sel: 
            self.show_inline_message("⚠️ Sélectionnez d'abord un article à gauche")
            return
        item = self.tree_src.item(sel[0])
        vals = item['values'] # code, name, price
        
        # Check if already added
        for comp in self.pack_components:
            if str(comp.get("code")) == str(vals[0]):
                self.show_inline_message("⚠️ Article déjà dans le pack")
                return

        # Ask qty
        from tkinter import simpledialog
        qty = simpledialog.askinteger("Quantité", f"Quantité de '{vals[1]}' ?", parent=self.window, minvalue=1, initialvalue=1)
        if not qty: return
        
        subtotal = float(str(vals[2] or 0).replace(",", ".").replace("DT", "").strip() or 0) * qty
        self.pack_components.append({
            "code": vals[0],
            "name": vals[1],
            "price": float(str(vals[2] or 0).replace(",", ".").replace("DT", "").strip() or 0),
            "qty": qty,
            "subtotal": subtotal
        })
        self.refresh_pack_tree()

    def on_pack_click(self, event):
        region = self.tree_pack.identify("region", event.x, event.y)
        if region == "cell":
            col = self.tree_pack.identify_column(event.x)
            if col == "#5": # Action column (5th visible)
                item_id = self.tree_pack.identify_row(event.y)
                if item_id:
                     vals = self.tree_pack.item(item_id, "values")
                     code = vals[0]
                     # Remove from list
                     self.pack_components = [c for c in self.pack_components if str(c["code"]) != str(code)]
                     self.refresh_pack_tree()
                     self.show_inline_message("Article retiré", is_error=False)

    def refresh_pack_tree(self):
        for i in self.tree_pack.get_children(): self.tree_pack.delete(i)
        
        total_real = 0.0
        for i, comp in enumerate(self.pack_components):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree_pack.insert("", "end", values=(comp["code"], comp["name"], comp["qty"], f"{comp['subtotal']:.3f}", "🗑️"), tags=(tag,))
            total_real += comp["subtotal"]
            
        self.real_price_entry.config(state="normal")
        self.real_price_entry.delete(0, tk.END)
        self.real_price_entry.insert(0, f"{total_real:.3f}")
        self.real_price_entry.config(state="readonly")
        
        # Auto-suggest price if empty or zero
        try:
            val = float((self.pack_price.get().strip() or "0").replace(",", "."))
            if val == 0:
                self.pack_price.delete(0, tk.END)
                self.pack_price.insert(0, f"{total_real:.3f}")
        except Exception as _err:
            print(f"[WARN] pack_management.py:278: {_err}")
        
        # Calculate Economy
        try:
             public = float((self.pack_price.get().strip() or "0").replace(",", "."))
             econ = total_real - public
             if econ > 0:
                 self.lbl_economy.config(text=f"Économie: {econ:.3f} TND", fg="#27ae60")
             else:
                 self.lbl_economy.config(text="Pas d'économie", fg="#7f8c8d")
        except Exception:
             self.lbl_economy.config(text="Économie: -", fg="#7f8c8d")

    def save_pack(self):
        name = self.pack_name.get().strip()
        code = self.pack_code.get().strip()
        price_str = self.pack_price.get().strip()
        
        if not name or not code or not price_str:
            self.show_inline_message("⚠️ Veuillez remplir Nom, Code et Prix")
            return
            
        if not self.pack_components:
            self.show_inline_message("⚠️ Le pack doit contenir au moins un article")
            return
            
        conn = None
        try:
            price = float(price_str.replace(",", "."))
            if price <= 0:
                self.show_inline_message("⚠️ Le prix du pack doit être strictement positif")
                return
            for comp in self.pack_components:
                if comp["code"] == code:
                    self.show_inline_message("⚠️ Un pack ne peut pas se contenir lui-même")
                    return
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Create Pack as Product in Stock
            try:
                cursor.execute("""
                    INSERT INTO stock (product_name, barcode, quantity, price, category)
                    VALUES (?, ?, ?, ?, 'PACK')
                """, (name, code, 0, price))
            except sqlite3.IntegrityError:
                self.show_inline_message("⚠️ Ce code existe déjà")
                conn.close()
                return
                
            # 2. Add Components
            cursor.execute("CREATE TABLE IF NOT EXISTS product_components (id INTEGER PRIMARY KEY, pack_barcode TEXT, component_barcode TEXT, quantity REAL)")
            
            for comp in self.pack_components:
                cursor.execute("INSERT INTO product_components (pack_barcode, component_barcode, quantity) VALUES (?, ?, ?)",
                               (code, comp["code"], comp["qty"]))
                               
            conn.commit()
            conn.close()

            self.show_inline_message("✅ Pack créé avec succès !", is_error=False)
            self.window.after(1500, self.window.destroy)
            
        except ValueError:
            if conn:
                try: conn.rollback()
                except Exception: pass
            self.show_inline_message("⚠️ Prix invalide")
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            self.show_inline_message(f"Erreur DB: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
