
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import get_db_connection

DB_NAME = "datly.db"

class LegacyProductForm:
    def __init__(self, parent, product_id=None, callback=None):
        self.parent = parent
        self.product_id = product_id
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Editer Fiche Article" if product_id else "Nouvelle Fiche Article")
        self.window.geometry("900x650") # Slightly wider for better layout
        self.window.configure(bg="white")
        
        # Center window
        try:
             self.window.update_idletasks()
             x = (self.window.winfo_screenwidth() - 900) // 2
             y = (self.window.winfo_screenheight() - 650) // 2
             self.window.geometry(f"+{x}+{y}")
        except Exception: pass

        self.create_widgets()
        
        if product_id:
            self.load_product_data()

    def create_widgets(self):
        # Main container with scrollbar
        main_frame = tk.Frame(self.window, bg="white")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Left column - Main fields
        left_col = tk.Frame(main_frame, bg="white")
        left_col.pack(side="left", fill="both", expand=True, padx=5)
        
        # Checkboxes at top
        self.hors_stock_var = tk.IntVar()
        self.compose_var = tk.IntVar()
        tk.Checkbutton(left_col, text="Hors Stock (Service, Ligne texte...)", bg="white", variable=self.hors_stock_var).pack(anchor="w")
        tk.Checkbutton(left_col, text="Composé", bg="white", variable=self.compose_var).pack(anchor="w")
        
        # Price fields
        self.entries = {}
        
        fields_left = [
            ("Prix / Tarif UNT", "price"),         # Mapping to 'price' (Retail?)
            ("Prix d'Achat", "purchase_price"),    # Mapping to 'purchase_price'
            ("Prix HT Brut", "ht_brut"),           # Custom
            ("Remise Achat (Auto)", "remise_achat"), # Custom
            ("Divers", "divers"),                  # Custom
            ("Taux TVA", "tva")                    # Custom/Tax
        ]
        
        for label, key in fields_left:
            frame = tk.Frame(left_col, bg="white")
            frame.pack(fill="x", pady=2)
            tk.Label(frame, text=label, bg="white", width=20, anchor="w").pack(side="left")
            entry = tk.Entry(frame, width=15)
            entry.pack(side="left", padx=5)
            self.entries[key] = entry
        
        # Checkboxes 2
        self.droit_cons_var = tk.IntVar()
        self.fodec_var = tk.IntVar()
        self.tpe_var = tk.IntVar()
        self.ce_ach_var = tk.IntVar()
        
        tk.Checkbutton(left_col, text="Droit Cons", bg="white", variable=self.droit_cons_var).pack(anchor="w", pady=2)
        tk.Checkbutton(left_col, text="FODEC (Achat)", bg="white", variable=self.fodec_var).pack(anchor="w")
        tk.Checkbutton(left_col, text="TPE (Achat)", bg="white", variable=self.tpe_var).pack(anchor="w")
        tk.Checkbutton(left_col, text="(Ce.Ach)", bg="white", variable=self.ce_ach_var).pack(anchor="w")
        
        # More price fields
        more_fields = [
            ("Prix TTC S.T", "ttc_st"),
            ("Transport", "transport"),
            ("Prix Bors TTC", "bors_ttc"),
            ("Le-compte", "le_compte"),
            ("Prix Net HT (G.Ach)", "net_ht_g_ach"),
            ("Prix Net (G.Ach)", "net_g_ach"),
            ("Droit Prix % (Bors TTC)", "droit_prix_pct"),
            ("Prix Bors % (Bors TTC)", "prix_bors_pct"),
            ("Bénéfice Brut", "benefice_brut"),
            ("Bénéfice Brut %", "benefice_brut_pct")
        ]
        
        for label, key in more_fields:
            frame = tk.Frame(left_col, bg="white")
            frame.pack(fill="x", pady=2)
            tk.Label(frame, text=label, bg="white", width=20, anchor="w", font=("Segoe UI", 8)).pack(side="left")
            entry = tk.Entry(frame, width=15)
            entry.pack(side="left", padx=5)
            self.entries[key] = entry
        
        # Right column - Additional fields
        right_col = tk.Frame(main_frame, bg="white")
        right_col.pack(side="right", fill="both", expand=True, padx=5)
        
        # Tabs Style Buttons
        tabs_frame = tk.Frame(right_col, bg="white")
        tabs_frame.pack(fill="x")
        tk.Button(tabs_frame, text="Divers", bg="#ecf0f1", relief="flat", padx=10).pack(side="left")
        tk.Button(tabs_frame, text="Photo / Description", bg="white", relief="flat", padx=10).pack(side="left")
        tk.Button(tabs_frame, text="Fournisseur", bg="white", relief="flat", padx=10).pack(side="left")
        
        # Tags and Designation (Critical)
        tk.Label(right_col, text="#Tags / Code-barres", bg="white").pack(anchor="w", pady=5)
        self.entries["barcode"] = tk.Entry(right_col)
        self.entries["barcode"].pack(fill="x", pady=2)
        
        tk.Label(right_col, text="Désignation", bg="white").pack(anchor="w", pady=5)
        self.entries["product_name"] = tk.Entry(right_col)
        self.entries["product_name"].pack(fill="x", pady=2)
         
        # Category
        tk.Label(right_col, text="Catégorie", bg="white").pack(anchor="w", pady=5)
        self.category_combo = ttk.Combobox(right_col)
        self.category_combo.pack(fill="x", pady=2)
        # Populate Categories
        try:
             conn = get_db_connection()
             cursor = conn.cursor()
             cursor.execute("SELECT DISTINCT category FROM stock WHERE category IS NOT NULL AND category != ''")
             cats = [r[0] for r in cursor.fetchall()]
             self.category_combo['values'] = cats
             conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] legacy_product_form.py:133: {_db_err}")

        # TVA section checkboxes
        tva_frame = tk.Frame(right_col, bg="white")
        tva_frame.pack(fill="x", pady=5)
        self.tva_achat_var = tk.IntVar()
        self.tva_vente_var = tk.IntVar()
        tk.Checkbutton(tva_frame, text="TVA Achat", bg="white", variable=self.tva_achat_var).pack(side="left")
        tk.Checkbutton(tva_frame, text="TVA Vente", bg="white", variable=self.tva_vente_var).pack(side="left")
        
        # Tax fields placeholder (Visual mostly)
        tax_fields = [
            ("H.Tax", "H.Tax", "H.Tax"),
            ("Prix TTC", "Prix TTC", "Prix TTC"),
        ]
        for f1, f2, f3 in tax_fields:
            frame = tk.Frame(right_col, bg="white")
            frame.pack(fill="x", pady=2)
            tk.Entry(frame, width=10).pack(side="left", padx=2)
            tk.Entry(frame, width=10).pack(side="left", padx=2)
            tk.Entry(frame, width=10).pack(side="left", padx=2)
        
        # Stock fields
        tk.Label(right_col, text="Base de poids", bg="white").pack(anchor="w", pady=5)
        tk.Entry(right_col).pack(fill="x", pady=2)
        
        tk.Label(right_col, text="Quantité Stock", bg="white").pack(anchor="w", pady=5)
        self.entries["quantity"] = tk.Entry(right_col)
        self.entries["quantity"].pack(fill="x", pady=2)
        
        # Price fields with buttons
        price_fields = [
            ("Prix moyenne pondérée", "pmp"),
            ("Réévaluation marge", "reeval"),
            ("Prix De Gros", "prix_gros") # Mapped to prix_gros
        ]
        
        for label, key in price_fields:
            frame = tk.Frame(right_col, bg="white")
            frame.pack(fill="x", pady=2)
            tk.Label(frame, text=label, bg="white", width=20, anchor="w", font=("Segoe UI", 8)).pack(side="left")
            self.entries[key] = tk.Entry(frame, width=10)
            self.entries[key].pack(side="left", padx=2)
            tk.Button(frame, text="📋", relief="flat", width=2).pack(side="left")
        
        # Checkboxes at bottom
        tk.Checkbutton(right_col, text="Hors état (TVA Achat)", bg="white").pack(anchor="w")
        tk.Checkbutton(right_col, text="À vendre en article disponible", bg="white").pack(anchor="w")
        tk.Checkbutton(right_col, text="Divers (Prix en vente = Prix d'achat)", bg="white").pack(anchor="w")
        
        # Bottom buttons
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", side="bottom", pady=10)
        
        tk.Button(btn_frame, text="Enregistrer", bg="#27ae60", fg="white", 
                 font=("Segoe UI", 10, "bold"), padx=20, pady=5,
                 command=self.save).pack(side="right", padx=5)
        tk.Button(btn_frame, text="Annuler", bg="#95a5a6", fg="white",
                 padx=20, pady=5, command=self.window.destroy).pack(side="right", padx=5)

    def load_product_data(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM stock WHERE id=?", (self.product_id,))
            row = cursor.fetchone()
            
            # Get column names
            col_names = [description[0] for description in cursor.description]
            data = dict(zip(col_names, row)) if row else {}
            conn.close()
            
            if not data: return
            
            # Map known columns to entries
            # Mappings: 'product_name', 'barcode', 'category', 'quantity', 'price', 'purchase_price', 'prix_gros'
            
            if "product_name" in data and "product_name" in self.entries: self.entries["product_name"].insert(0, str(data["product_name"]))
            if "barcode" in data and "barcode" in self.entries: self.entries["barcode"].insert(0, str(data["barcode"]))
            if "quantity" in data and "quantity" in self.entries: self.entries["quantity"].insert(0, str(data["quantity"]))
            if "price" in data and "price" in self.entries: self.entries["price"].insert(0, str(data["price"]))
            if "purchase_price" in data and "purchase_price" in self.entries: self.entries["purchase_price"].insert(0, str(data["purchase_price"]))
            if "prix_gros" in data and "prix_gros" in self.entries: self.entries["prix_gros"].insert(0, str(data["prix_gros"]))
            
            if "category" in data: self.category_combo.set(str(data["category"]))
            
        except Exception as e:
            print(f"Error loading product: {e}")

    def save(self):
        # Basic save logic to map the main fields to the stock table
        name = self.entries["product_name"].get()
        if not name:
            messagebox.showerror("Erreur", "Le nom du produit est obligatoire.")
            return
            
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            data = {
                "product_name": name,
                "barcode": self.entries["barcode"].get(),
                "category": self.category_combo.get(),
                "quantity": float(self.entries["quantity"].get() or 0),
                "price": float(self.entries["price"].get() or 0),
                "purchase_price": float(self.entries["purchase_price"].get() or 0),
                "prix_gros": float(self.entries["prix_gros"].get() or 0)
            }
            
            if self.product_id:
                # Update
                cursor.execute("""
                    UPDATE stock SET 
                        product_name=?, barcode=?, category=?, quantity=?, 
                        price=?, purchase_price=?, prix_gros=?
                    WHERE id=?
                """, (data["product_name"], data["barcode"], data["category"], 
                      data["quantity"], data["price"], data["purchase_price"], 
                      data["prix_gros"], self.product_id))
            else:
                # Insert
                cursor.execute("""
                    INSERT INTO stock (product_name, barcode, category, quantity, price, purchase_price, prix_gros)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (data["product_name"], data["barcode"], data["category"], 
                      data["quantity"], data["price"], data["purchase_price"], 
                      data["prix_gros"]))
                
            conn.commit()
            conn.close()
            
            if self.callback:
                self.callback()
                
            self.window.destroy()
            messagebox.showinfo("Succès", "Produit enregistré avec succès!")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {e}")

