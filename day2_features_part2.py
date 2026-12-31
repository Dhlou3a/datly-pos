"""
Day 2 Continuation - More Perfect Features
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
from table_styling import apply_global_style, apply_zebra_tags

# ============ WARRANTY MANAGEMENT ============

class WarrantyManagementWindow:
    """Product warranty tracking"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Garanties")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
        self.load_warranties()
    
    def create_layout(self):
        tk.Label(self.window, text="🛡️ Gestion des Garanties",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Garantie", bg="#27ae60", fg="white",
                  command=self.add_warranty).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Produit", "Client", "Date Achat", "Expiration", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)
        apply_zebra_tags(self.tree)
    
    def load_warranties(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS warranties (
                    id INTEGER PRIMARY KEY,
                    product_name TEXT,
                    client_name TEXT,
                    purchase_date TEXT,
                    expiry_date TEXT,
                    status TEXT DEFAULT 'Actif'
                )
            """)
            
            cursor.execute("SELECT id, product_name, client_name, purchase_date, expiry_date, status FROM warranties")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_warranty(self):
        messagebox.showinfo("Garantie", "Formulaire d'ajout de garantie")


# ============ RENTAL MANAGEMENT ============

class RentalManagementWindow:
    """Product rental system"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Locations")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="🔑 Gestion des Locations",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Location", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Location", "Créer location")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Article", "Client", "Début", "Fin", "Prix/Jour", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ COMMISSION TRACKING ============

class CommissionTrackingWindow:
    """Sales commission tracking"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Suivi des Commissions")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="💵 Suivi des Commissions",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "Total Ce Mois", "0,000 TND", "#3498db")
        self.create_card(summary, "Payées", "0,000 TND", "#27ae60")
        self.create_card(summary, "En Attente", "0,000 TND", "#e74c3c")
        
        # Details
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Vendeur", "Ventes", "Commission %", "Montant", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
    
    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
        tk.Label(card, text=value, bg=color, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))


# ============ ASSET MANAGEMENT ============

class AssetManagementWindow:
    """Company asset tracking"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Actifs")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        self.create_layout()
        self.load_assets()
    
    def create_layout(self):
        tk.Label(self.window, text="🏢 Gestion des Actifs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvel Actif", bg="#27ae60", fg="white",
                  command=self.add_asset).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("ID", "Nom", "Catégorie", "Valeur", "Date Acquisition", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)
        apply_zebra_tags(self.tree)
    
    def load_assets(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS assets (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    category TEXT,
                    value REAL,
                    acquisition_date TEXT,
                    status TEXT DEFAULT 'En service'
                )
            """)
            
            cursor.execute("SELECT * FROM assets")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_asset(self):
        messagebox.showinfo("Actif", "Formulaire d'ajout d'actif")


# ============ BUDGET PLANNING ============

class BudgetPlanningWindow:
    """Budget planning and tracking"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Planification Budgétaire")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Planification Budgétaire",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Budget overview
        overview = tk.Frame(self.window, bg="white")
        overview.pack(fill="x", padx=20, pady=10)
        
        self.create_card(overview, "Budget Total", "0,000 TND", "#3498db")
        self.create_card(overview, "Dépensé", "0,000 TND", "#e74c3c")
        self.create_card(overview, "Restant", "0,000 TND", "#27ae60")
        
        # Budget by category
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        tk.Label(content, text="Budget par Catégorie", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=10)
        
        cols = ("Catégorie", "Budget", "Dépensé", "Restant", "% Utilisé")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
    
    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
        tk.Label(card, text=value, bg=color, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))
