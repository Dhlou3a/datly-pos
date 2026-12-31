"""
Product Return Module
Allows users to return products and update stock/caisse
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class RetourArticleWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Retour Article")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        self.selected_product = None
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#e74c3c", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📦 Retour Article", font=("Segoe UI", 14, "bold"),
                 bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Search section
        search_frame = tk.Frame(content, bg="white")
        search_frame.pack(fill="x", pady=(0, 20))
        
        tk.Label(search_frame, text="Rechercher produit:", bg="white",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        
        search_input_frame = tk.Frame(search_frame, bg="white")
        search_input_frame.pack(fill="x")
        
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_input_frame, textvariable=self.search_var,
                                font=("Segoe UI", 11), width=40)
        search_entry.pack(side="left", padx=(0, 10))
        search_entry.bind("<Return>", lambda e: self.search_product())
        
        tk.Button(search_input_frame, text="🔍 Rechercher", bg="#3498db", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=15, pady=5,
                  command=self.search_product).pack(side="left")
        
        # Product display
        product_frame = tk.Frame(content, bg="#ecf0f1", relief="solid", bd=1)
        product_frame.pack(fill="x", pady=(0, 20))
        
        self.product_info = tk.Label(product_frame, text="Aucun produit sélectionné",
                                     bg="#ecf0f1", font=("Segoe UI", 10), pady=20)
        self.product_info.pack()
        
        # Return details
        details_frame = tk.Frame(content, bg="white")
        details_frame.pack(fill="x", pady=(0, 20))
        
        # Quantity
        qty_frame = tk.Frame(details_frame, bg="white")
        qty_frame.pack(fill="x", pady=5)
        
        tk.Label(qty_frame, text="Quantité à retourner:", bg="white",
                 font=("Segoe UI", 10)).pack(side="left", padx=(0, 10))
        
        self.qty_var = tk.StringVar(value="1")
        qty_spinbox = tk.Spinbox(qty_frame, from_=1, to=1000, textvariable=self.qty_var,
                                 width=10, font=("Segoe UI", 10))
        qty_spinbox.pack(side="left")
        
        # Reason
        reason_frame = tk.Frame(details_frame, bg="white")
        reason_frame.pack(fill="x", pady=5)
        
        tk.Label(reason_frame, text="Raison du retour:", bg="white",
                 font=("Segoe UI", 10)).pack(side="left", padx=(0, 10))
        
        self.reason_var = tk.StringVar()
        reason_combo = ttk.Combobox(reason_frame, textvariable=self.reason_var,
                                    values=["Défectueux", "Erreur de commande", "Client insatisfait",
                                            "Produit endommagé", "Autre"], width=30)
        reason_combo.pack(side="left")
        reason_combo.set("Défectueux")
        
        # Buttons
        button_frame = tk.Frame(content, bg="white")
        button_frame.pack(fill="x", pady=20)
        
        tk.Button(button_frame, text="✓ Confirmer Retour", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), relief="flat", padx=30, pady=10,
                  command=self.confirm_return).pack(side="left", padx=(0, 10))
        
        tk.Button(button_frame, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), relief="flat", padx=30, pady=10,
                  command=self.window.destroy).pack(side="left")
    
    def search_product(self):
        """Search for product by barcode or name"""
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("Attention", "Veuillez entrer un code barre ou nom de produit.")
            return
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Search by barcode or name
            cursor.execute("""
                SELECT barcode, product_name, price, quantity
                FROM stock
                WHERE barcode LIKE ? OR product_name LIKE ?
                LIMIT 10
            """, (f"%{query}%", f"%{query}%"))
            
            results = cursor.fetchall()
            conn.close()
            
            if not results:
                if messagebox.askyesno("Article Inexistant", f"Aucun article trouvÃ© pour '{query}'.\nVoulez-vous crÃ©er cet article d'abord ?"):
                    try:
                        from comprehensive_product_form import ComprehensiveProductForm
                        ComprehensiveProductForm(self.window)
                    except Exception as e:
                        messagebox.showerror("Erreur", f"Impossible d'ouvrir le formulaire de crÃ©ation: {e}")
                
                self.selected_product = None
                self.product_info.config(text="Aucun produit sÃ©lectionnÃ©")
                return
            
            if len(results) == 1:
                # Single result, select it
                self.select_product(results[0])
            else:
                # Multiple results, show selection dialog
                self.show_product_selection(results)
                
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la recherche: {e}")
    
    def show_product_selection(self, products):
        """Show dialog to select from multiple products"""
        dialog = tk.Toplevel(self.window)
        dialog.title("Sélectionner un produit")
        dialog.geometry("600x400")
        dialog.configure(bg="white")
        
        tk.Label(dialog, text="Plusieurs produits trouvés. Sélectionnez-en un:",
                 bg="white", font=("Segoe UI", 10, "bold")).pack(pady=10)
        
        # Table
        cols = ("Code Barre", "Nom", "Prix", "Stock")
        tree = ttk.Treeview(dialog, columns=cols, show="headings", height=10)
        
        # Apply Global Styling and Zebra Tags
        from table_styling import apply_global_style, apply_zebra_tags
        apply_global_style(dialog)
        apply_zebra_tags(tree)
        
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=140)
        
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        for product in products:
            zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
            tree.insert("", "end", values=product, tags=(zebra_tag,))
        
        def on_select():
            selected = tree.selection()
            if selected:
                values = tree.item(selected[0])['values']
                self.select_product(values)
                dialog.destroy()
        
        tk.Button(dialog, text="Sélectionner", bg="#3498db", fg="white",
                  command=on_select).pack(pady=10)
    
    def select_product(self, product_data):
        """Set selected product and display info"""
        self.selected_product = {
            'barcode': product_data[0],
            'name': product_data[1],
            'price': product_data[2],
            'stock': product_data[3]
        }
        
        info_text = f"""
Produit: {self.selected_product['name']}
Code Barre: {self.selected_product['barcode']}
Prix: {self.selected_product['price']:.3f} TND
Stock actuel: {self.selected_product['stock']}
        """
        
        self.product_info.config(text=info_text, fg="#2c3e50")
    
    def confirm_return(self):
        """Process the product return"""
        if not self.selected_product:
            messagebox.showwarning("Attention", "Veuillez sélectionner un produit.")
            return
        
        try:
            qty = int(float((self.qty_var.get() or "0").strip().replace(",", ".")))
            if qty <= 0:
                messagebox.showwarning("Attention", "La quantité doit être supérieure à 0.")
                return
        except ValueError:
            messagebox.showwarning("Attention", "Quantité invalide.")
            return
        
        reason = self.reason_var.get()
        
        # Confirm with user
        confirm_msg = f"""
Confirmer le retour:

Produit: {self.selected_product['name']}
Quantité: {qty}
Raison: {reason}
Montant: {qty * self.selected_product['price']:.3f} TND

Cette opération va:
- Ajouter {qty} unité(s) au stock
- Enregistrer le retour dans le journal
        """
        
        if not messagebox.askyesno("Confirmation", confirm_msg):
            return
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Create returns table if not exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS returns (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    product_ref TEXT,
                    product_name TEXT,
                    quantity INTEGER,
                    price REAL,
                    total REAL,
                    reason TEXT,
                    user TEXT
                )
            """)
            
            # Update stock
            cursor.execute("""
                UPDATE stock
                SET quantity = COALESCE(quantity, 0) + ?
                WHERE barcode = ?
            """, (qty, self.selected_product['barcode']))
            
            # Record return
            total = qty * self.selected_product['price']
            cursor.execute("""
                INSERT INTO returns (date, product_ref, product_name, quantity, price, total, reason, user)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                  self.selected_product['barcode'],
                  self.selected_product['name'],
                  qty,
                  self.selected_product['price'],
                  total,
                  reason,
                  "ADMIN"))
            
            # Update caisse (expense for return)
            cursor.execute("""
                INSERT INTO caisse (type, amount, description, date, category, payment_method)
                VALUES (?, ?, ?, ?, ?, ?)
            """, ("OUT", total, f"Retour: {self.selected_product['name']}", 
                  datetime.now().strftime("%Y-%m-%d"), "Retour", "Espèce"))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", f"Retour enregistré!\n\nStock mis à jour: +{qty} unité(s)")
            
            # Reset form
            self.selected_product = None
            self.product_info.config(text="Aucun produit sélectionné")
            self.search_var.set("")
            self.qty_var.set("1")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du retour: {e}")
