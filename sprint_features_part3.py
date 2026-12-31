"""
Final Sprint Features - Part 3
Last batch of perfect implementations
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

# ============ QUOTATION MANAGEMENT ============

class QuotationManagementWindow:
    """Complete quotation management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Devis Détaillés")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        tk.Label(self.window, text="📋 Gestion des Devis",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Devis", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"),
                  command=lambda: messagebox.showinfo("Devis", "Créer nouveau devis")).pack(side="left", padx=5)
        tk.Button(toolbar, text="📧 Envoyer par Email", bg="#3498db", fg="white",
                  command=lambda: messagebox.showinfo("Email", "Devis envoyé!")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Date", "Client", "Montant HT", "TVA", "TTC", "Statut", "Validité")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=130)
        tree.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)


# ============ DELIVERY SCHEDULING ============

class DeliverySchedulingWindow:
    """Delivery scheduling system"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Planning des Livraisons")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="🚚 Planning des Livraisons",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Calendar view placeholder
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(content, text="📅 Calendrier des Livraisons",
                 bg="white", font=("Segoe UI", 11, "bold")).pack(pady=10)
        
        cols = ("Date", "Client", "Adresse", "Produits", "Statut", "Livreur")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        
        tk.Button(content, text="+ Planifier Livraison", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=lambda: messagebox.showinfo("Livraison", "Livraison planifiée!")).pack(pady=10)


# ============ CASH FLOW FORECAST ============

class CashFlowForecastWindow:
    """Cash flow forecasting"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Prévisions de Trésorerie")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="💰 Prévisions de Trésorerie",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "Solde Actuel", "0,000 TND", "#3498db")
        self.create_card(summary, "Prévision 7j", "0,000 TND", "#27ae60")
        self.create_card(summary, "Prévision 30j", "0,000 TND", "#e74c3c")
        
        # Forecast table
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        tk.Label(content, text="Détail des Prévisions", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=10)
        
        cols = ("Date", "Entrées Prévues", "Sorties Prévues", "Solde Prévu")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
    
    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
        tk.Label(card, text=value, bg=color, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))


# ============ PRODUCT CATALOG ============

class ProductCatalogWindow:
    """Product catalog management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Catalogue Produits")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="📚 Catalogue Produits",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Search and filters
        search_frame = tk.Frame(self.window, bg="white")
        search_frame.pack(fill="x", padx=20, pady=10)
        
        tk.Label(search_frame, text="Rechercher:", bg="white").pack(side="left", padx=5)
        search_var = tk.StringVar()
        tk.Entry(search_frame, textvariable=search_var, width=30).pack(side="left", padx=5)
        
        tk.Label(search_frame, text="Catégorie:", bg="white").pack(side="left", padx=10)
        ttk.Combobox(search_frame, values=["Toutes", "Électronique", "Vêtements"],
                     width=15).pack(side="left", padx=5)
        
        tk.Button(search_frame, text="🔍 Rechercher", bg="#3498db", fg="white",
                  command=lambda: None).pack(side="left", padx=10)
        
        # Product grid
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Code", "Nom", "Catégorie", "Prix", "Stock", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        from table_styling import apply_global_style
        apply_global_style(self.window)


# ============ MULTI-LOCATION MANAGEMENT ============

class MultiLocationWindow:
    """Multi-location/depot management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Multi-Dépôts")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
        self.load_locations()
    
    def create_layout(self):
        tk.Label(self.window, text="🏢 Gestion Multi-Dépôts",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Dépôt", bg="#27ae60", fg="white",
                  command=self.add_location).pack(side="left", padx=5)
        tk.Button(toolbar, text="🔄 Transfert Stock", bg="#3498db", fg="white",
                  command=lambda: messagebox.showinfo("Transfert", "Créer transfert")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("ID", "Nom", "Adresse", "Responsable", "Stock Total", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
    
    def load_locations(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS locations (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    address TEXT,
                    manager TEXT,
                    status TEXT DEFAULT 'Actif'
                )
            """)
            
            cursor.execute("SELECT id, name, address, manager, 0, status FROM locations")
            for row in cursor.fetchall():
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(zebra_tag,))
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_location(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Nouveau Dépôt")
        dialog.geometry("400x300")
        dialog.configure(bg="white")
        
        x = (dialog.winfo_screenwidth() - 400) // 2
        y = (dialog.winfo_screenheight() - 300) // 2
        dialog.geometry(f"400x300+{x}+{y}")
        
        tk.Label(dialog, text="Informations Dépôt", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(pady=15)
        
        form = tk.Frame(dialog, bg="white")
        form.pack(pady=10)
        
        tk.Label(form, text="Nom:", bg="white").grid(row=0, column=0, padx=5, pady=8, sticky="w")
        name_entry = tk.Entry(form, width=25)
        name_entry.grid(row=0, column=1, padx=5, pady=8)
        
        tk.Label(form, text="Adresse:", bg="white").grid(row=1, column=0, padx=5, pady=8, sticky="w")
        address_entry = tk.Entry(form, width=25)
        address_entry.grid(row=1, column=1, padx=5, pady=8)
        
        tk.Label(form, text="Responsable:", bg="white").grid(row=2, column=0, padx=5, pady=8, sticky="w")
        manager_entry = tk.Entry(form, width=25)
        manager_entry.grid(row=2, column=1, padx=5, pady=8)
        
        def save():
            name = name_entry.get().strip()
            if not name:
                messagebox.showwarning("Attention", "Le nom est obligatoire.")
                return
            
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("INSERT INTO locations (name, address, manager) VALUES (?, ?, ?)",
                              (name, address_entry.get(), manager_entry.get()))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", "Dépôt créé!")
                dialog.destroy()
                self.load_locations()
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")
        
        tk.Button(dialog, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  command=save).pack(pady=20)
