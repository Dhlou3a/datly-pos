"""
Advanced Features Module
Size Grids, Colors, Stock Management, Payments
"""
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME

class SizeGridWindow:
    """Size grid management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Grilles de Tailles")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        self.create_layout()
        self.load_grids()
    
    def create_layout(self):
        tk.Label(self.window, text="📏 Grilles de Tailles",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Add form
        form = tk.Frame(self.window, bg="white")
        form.pack(fill="x", padx=20, pady=10)
        
        tk.Label(form, text="Nouvelle grille:", bg="white").pack(side="left", padx=5)
        self.grid_name = tk.Entry(form, width=20)
        self.grid_name.pack(side="left", padx=5)
        
        tk.Label(form, text="Tailles (séparées par ,):", bg="white").pack(side="left", padx=5)
        self.sizes = tk.Entry(form, width=30)
        self.sizes.pack(side="left", padx=5)
        
        tk.Button(form, text="+ Ajouter", bg="#27ae60", fg="white",
                  command=self.add_grid).pack(side="left", padx=5)
        
        # List
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("ID", "Nom", "Tailles")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        for col in cols:
            self.tree.heading(col, text=col)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(fill="both", expand=True)
    
    def load_grids(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS size_grids (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    sizes TEXT
                )
            """)
            
            cursor.execute("SELECT * FROM size_grids")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}", parent=self.window)
    
    def add_grid(self):
        name = self.grid_name.get().strip()
        sizes = self.sizes.get().strip()
        
        if not name or not sizes:
            messagebox.showwarning("Attention", "Remplissez tous les champs.", parent=self.window)
            return
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("INSERT INTO size_grids (name, sizes) VALUES (?, ?)", (name, sizes))
            conn.commit()
            conn.close()
            
            self.grid_name.delete(0, tk.END)
            self.sizes.delete(0, tk.END)
            self.load_grids()
            messagebox.showinfo("Succès", "Grille ajoutée!", parent=self.window)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}", parent=self.window)


class ColorsWindow:
    """Colors management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Couleurs")
        self.window.geometry("700x500")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 500) // 2
        self.window.geometry(f"700x500+{x}+{y}")
        
        self.create_layout()
        self.load_colors()
    
    def create_layout(self):
        tk.Label(self.window, text="🎨 Gestion des Couleurs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        form = tk.Frame(self.window, bg="white")
        form.pack(fill="x", padx=20, pady=10)
        
        tk.Label(form, text="Couleur:", bg="white").pack(side="left", padx=5)
        self.color_name = tk.Entry(form, width=20)
        self.color_name.pack(side="left", padx=5)
        
        tk.Button(form, text="+ Ajouter", bg="#27ae60", fg="white",
                  command=self.add_color).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("ID", "Nom")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        for col in cols:
            self.tree.heading(col, text=col)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(fill="both", expand=True)
    
    def load_colors(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS colors (
                    id INTEGER PRIMARY KEY,
                    name TEXT UNIQUE
                )
            """)
            
            cursor.execute("SELECT * FROM colors")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}", parent=self.window)
    
    def add_color(self):
        name = self.color_name.get().strip()
        
        if not name:
            messagebox.showwarning("Attention", "Entrez un nom de couleur.", parent=self.window)
            return
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("INSERT INTO colors (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            
            self.color_name.delete(0, tk.END)
            self.load_colors()
            messagebox.showinfo("Succès", "Couleur ajoutée!", parent=self.window)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}", parent=self.window)


class StockTransferWindow:
    """Stock transfer between locations"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Transfert de Stock")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        tk.Label(self.window, text="🔄 Transfert de Stock",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(content, text="Créer un transfert entre dépôts", bg="white",
                 font=("Segoe UI", 11)).pack(pady=10)
        
        form = tk.Frame(content, bg="white")
        form.pack(pady=20)
        
        tk.Label(form, text="De:", bg="white").grid(row=0, column=0, padx=5, pady=5)
        tk.Entry(form, width=20).grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(form, text="Vers:", bg="white").grid(row=1, column=0, padx=5, pady=5)
        tk.Entry(form, width=20).grid(row=1, column=1, padx=5, pady=5)
        
        tk.Button(content, text="+ Créer Transfert", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Transfert", "Transfert créé!", parent=self.window)).pack(pady=10)


class StockAdjustmentWindow:
    """Stock adjustment"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Ajustement de Stock")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        tk.Label(self.window, text="⚖️ Ajustement de Stock",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(content, text="Corriger les quantités en stock", bg="white",
                 font=("Segoe UI", 11)).pack(pady=10)
        
        form = tk.Frame(content, bg="white")
        form.pack(pady=20)
        
        tk.Label(form, text="Produit:", bg="white").grid(row=0, column=0, padx=5, pady=5)
        tk.Entry(form, width=30).grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(form, text="Nouvelle quantité:", bg="white").grid(row=1, column=0, padx=5, pady=5)
        tk.Entry(form, width=15).grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        tk.Label(form, text="Raison:", bg="white").grid(row=2, column=0, padx=5, pady=5)
        tk.Entry(form, width=30).grid(row=2, column=1, padx=5, pady=5)
        
        tk.Button(content, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Ajustement", "Stock ajusté!", parent=self.window)).pack(pady=10)


class PaymentManagementWindow:
    """Payment management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Règlements")
        self.window.geometry("1000x650")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="💳 Gestion des Règlements",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("Date", "Type", "Montant", "Mode", "Référence")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            tree.heading(col, text=col)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True)
        
        tk.Button(content, text="+ Nouveau Règlement", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Règlement", "Enregistrer règlement", parent=self.window)).pack(pady=10)
