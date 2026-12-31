import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders

class StockBulkWindow:
    """Professional Management for Bulk/Loose Items (Article Vrac)"""
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Articles Vrac")
        self.window.geometry("1100x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        w, h = 1100, 700
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        self.create_layout()
        self.load_items()

    def create_layout(self):
        # 1. Header
        header = tk.Frame(self.window, bg="#1e3799", height=80)
        header.pack(fill="x")
        
        title_frame = tk.Frame(header, bg="#1e3799")
        title_frame.pack(side="left", padx=30, pady=20)
        tk.Label(title_frame, text="🥬", font=("Segoe UI", 28), bg="#1e3799", fg="white").pack(side="left")
        
        text_frame = tk.Frame(title_frame, bg="#1e3799")
        text_frame.pack(side="left", padx=15)
        tk.Label(text_frame, text="Articles Vrac / Sans Code-barres", font=("Segoe UI", 16, "bold"), 
                 bg="#1e3799", fg="white", anchor="w").pack(fill="x")
        tk.Label(text_frame, text="Gestion des produits pesables ou en vrac", font=("Segoe UI", 10), 
                 bg="#1e3799", fg="#aec6cf", anchor="w").pack(fill="x")

        # 2. Controls & Search
        ctrl_frame = tk.Frame(self.window, bg="white", padx=20, pady=15)
        ctrl_frame.pack(fill="x", padx=20, pady=20)
        
        # Search
        tk.Label(ctrl_frame, text="Recherche rapide:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left")
        self.search_ent = tk.Entry(ctrl_frame, font=("Segoe UI", 10), width=30, bd=1, relief="solid")
        self.search_ent.pack(side="left", padx=10)
        self.search_ent.bind("<Return>", lambda e: self.load_items())
        
        tk.Button(ctrl_frame, text="🔍", command=self.load_items, bg="#3498db", fg="white", 
                 relief="flat", padx=10).pack(side="left")
        
        # Add Button
        tk.Button(ctrl_frame, text="➕ Nouvel Article Vrac", command=self.add_bulk_item,
                  bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), 
                  relief="flat", padx=20, pady=5).pack(side="right")
        
        # 3. Main Data Table
        # Columns tailored for bulk: ID (Internal), Name, Unit (Kg/L), Price/Unit, Stock
        cols = ("ID Interne", "Désignation", "Unité", "Prix / Unité", "Stock Actuel", "Valeur Stock")
        widths = [80, 400, 80, 100, 100, 120]
        
        self.tree, vsb, hsb, container = create_styled_table(self.window, cols, widths, height=15)
        container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        add_placeholder_rows(self.tree, 20)
        self.tree.bind("<Double-1>", self.on_double_click)

        # 4. Footer Help
        footer = tk.Frame(self.window, bg="#f5f6fa", pady=10)
        footer.pack(fill="x", padx=20)
        tk.Label(footer, text="💡 Double-cliquez sur une ligne pour modifier. Ces articles utilisent des codes internes (VRAC-XXX).", 
                 font=("Segoe UI", 9, "italic"), bg="#f5f6fa", fg="#7f8c8d").pack(side="left")

    def load_items(self):
        clear_and_fill_placeholders(self.tree, 20)
        term = self.search_ent.get().strip()
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # We assume bulk items have a special category or flag. 
            # For now, let's filter by barcode starting with "VRAC-" OR category="Vrac"
            query = """
                SELECT barcode, product_name, category, price, quantity 
                FROM stock 
                WHERE (barcode LIKE 'VRAC-%' OR category = 'Vrac')
            """
            params = []
            
            if term:
                query += " AND (product_name LIKE ? OR barcode LIKE ?)"
                params.append(f"%{term}%")
                params.append(f"%{term}%")
                
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            if not rows:
                add_placeholder_rows(self.tree, 20)
                return
                
            # Clear placeholders
            for item in self.tree.get_children(): self.tree.delete(item)
            
            for idx, row in enumerate(rows):
                bc, name, cat, price, qty = row
                price = price or 0.0
                qty = qty or 0
                val = price * qty
                
                # Unit logic (simple inference)
                unit = "Kg" if "kg" in name.lower() else "Unit"
                
                tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                self.tree.insert("", "end", values=(
                    bc, name, unit, f"{price:.3f}", f"{qty:.3f}", f"{val:.3f}"
                ), tags=(tag,))
                
            if len(rows) < 20: add_placeholder_rows(self.tree, 20-len(rows))
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading bulk: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def add_bulk_item(self):
        # Professional Dialog
        diag = tk.Toplevel(self.window)
        diag.title("Nouveau Vrac")
        diag.geometry("450x400")
        diag.configure(bg="white")
        
        tk.Label(diag, text="🥬 Nouvel Article Vrac", font=("Segoe UI", 14, "bold"), 
                 bg="#27ae60", fg="white").pack(fill="x", pady=10)
                 
        f = tk.Frame(diag, bg="white", padx=20, pady=20)
        f.pack(fill="both", expand=True)
        
        tk.Label(f, text="Désignation (ex: Tomates):", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        e_name = tk.Entry(f, width=40, font=("Segoe UI", 10), bd=1, relief="solid")
        e_name.pack(pady=5)
        
        tk.Label(f, text="Prix de Vente (TND):", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10,0))
        e_price = tk.Entry(f, width=20, font=("Segoe UI", 10), bd=1, relief="solid")
        e_price.pack(anchor="w", pady=5)
        
        tk.Label(f, text="Code Interne (Auto-généré si vide):", bg="white", font=("Segoe UI", 9)).pack(anchor="w", pady=(10,0))
        e_code = tk.Entry(f, width=30, font=("Segoe UI", 10), bd=1, relief="solid")
        e_code.pack(anchor="w", pady=5)
        
        def save():
            name = e_name.get().strip()
            price = e_price.get().strip()
            code = e_code.get().strip()
            
            if not name or not price:
                messagebox.showerror("Erreur", "Nom et Prix requis.")
                return
                
            # Auto-generate code if empty
            if not code:
                import random
                code = f"VRAC-{random.randint(1000,9999)}"
                
            conn = None
            try:
                p_val = float(price)
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Check exist
                cursor.execute("SELECT id FROM stock WHERE barcode=?", (code,))
                if cursor.fetchone():
                    conn.close()
                    messagebox.showerror("Erreur", "Code déjà utilisé!")
                    return
                    
                cursor.execute("""
                    INSERT INTO stock (product_name, barcode, price, purchase_price, quantity, category, unit)
                    VALUES (?, ?, ?, ?, 0, 'Vrac', 'Kg')
                """, (name, code, p_val, p_val*0.8)) # Estimating purchase price
                
                conn.commit()
                conn.close()
                diag.destroy()
                self.load_items()
                messagebox.showinfo("Succès", f"Article '{name}' créé avec code {code}")
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", str(e))
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        tk.Button(diag, text="Enregistrer", command=save, bg="#27ae60", fg="white", 
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10).pack(pady=20)

    def on_double_click(self, event):
        sel = self.tree.selection()
        if not sel: return
        vals = self.tree.item(sel[0], "values")
        if not vals or vals[0] == "": return
        
        messagebox.showinfo("Info", f"Modification de '{vals[1]}' à venir dans la prochaine mise à jour.")
