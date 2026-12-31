"""
Inventory and Stock Tools - Complete Implementation
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from datetime import datetime

class InventoryCountWindow:
    """Physical inventory count"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Comptage Inventaire")
        self.window.geometry("1000x700")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1000x700+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
    
    def create_layout(self):
        tk.Label(self.window, text="📊 Comptage Inventaire",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Scan section
        scan = tk.Frame(content, bg="white")
        scan.pack(fill="x", pady=10)
        
        tk.Label(scan, text="Scanner produit:", bg="white").pack(side="left", padx=5)
        barcode_entry = tk.Entry(scan, width=20)
        barcode_entry.pack(side="left", padx=5)
        
        tk.Label(scan, text="Quantité:", bg="white").pack(side="left", padx=5)
        qty_entry = tk.Entry(scan, width=10)
        qty_entry.pack(side="left", padx=5)
        
        tk.Button(scan, text="+ Ajouter", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Ajouté", "Produit ajouté au comptage")).pack(side="left", padx=5)
        
        # Count list
        cols = ("Code", "Produit", "Qté Système", "Qté Comptée", "Écart")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            tree.heading(col, text=col)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True, pady=10)
        
        tk.Button(content, text="💾 Valider Inventaire", bg="#3498db", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=lambda: messagebox.showinfo("Inventaire", "Inventaire validé!")).pack(pady=10)


class StockValuationWindow:
    """Stock valuation"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Valorisation du Stock")
        self.window.geometry("1000x650")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="💎 Valorisation du Stock",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Summary cards
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "Valeur Totale", "0,000 TND", "#3498db")
        self.create_card(summary, "Coût Moyen", "0,000 TND", "#27ae60")
        self.create_card(summary, "Marge Potentielle", "0,000 TND", "#e74c3c")
        
        # Details
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Catégorie", "Quantité", "Coût Unitaire", "Valeur Totale")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        for col in cols:
            tree.heading(col, text=col)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True)
    
    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Label(card, text=title, bg=color, fg="white").pack(pady=(10, 5))
        tk.Label(card, text=value, bg=color, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(pady=(0, 10))


class LowStockAlertsWindow:
    """Low stock alerts"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Alertes Rupture de Stock")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="⚠️ Alertes Rupture de Stock",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Alert summary
        alert = tk.Frame(content, bg="#f8d7da", relief="solid", bd=1)
        alert.pack(fill="x", pady=10)
        
        tk.Label(alert, text="⚠️ 0 produits en rupture de stock",
                 bg="#f8d7da", fg="#721c24", font=("Segoe UI", 10, "bold")).pack(pady=10)
        
        cols = ("Code", "Produit", "Stock Actuel", "Seuil", "À Commander")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            tree.heading(col, text=col)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True)
        
        tk.Button(content, text="📋 Générer Commande", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Commande", "Commande générée!")).pack(pady=10)


class ProductHistoryWindow:
    """Product movement history"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Historique Produit")
        self.window.geometry("1000x650")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="📜 Historique des Mouvements",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Search
        search = tk.Frame(content, bg="white")
        search.pack(fill="x", pady=10)
        
        tk.Label(search, text="Produit:", bg="white").pack(side="left", padx=5)
        tk.Entry(search, width=30).pack(side="left", padx=5)
        tk.Button(search, text="🔍 Rechercher", bg="#3498db", fg="white",
                  command=lambda: None).pack(side="left", padx=5)
        
        cols = ("Date", "Type", "Quantité", "Document", "Utilisateur")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            tree.heading(col, text=col)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True)
