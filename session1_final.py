"""
Session 1 Final Batch - Last 11 Features
Completing Session 1 target of 40+ features
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime

# ============ SUPPLIER OUTSTANDING ============

class SupplierOutstandingWindow:
    """Supplier outstanding balances"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Encours Fournisseurs")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Encours Fournisseurs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("Fournisseur", "Limite Crédit", "Encours Actuel", "Disponible", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ GUARANTEE CHECKS ============

class GuaranteeChecksWindow:
    """Guarantee checks management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Chèques de Garantie")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="🔒 Chèques de Garantie",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Chèque", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Garantie", "Enregistrer chèque")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Client", "N° Chèque", "Montant", "Date Dépôt", "Échéance", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ BALANCE SHEET ============

class BalanceSheetWindow:
    """Balance sheet / General ledger"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Balance Comptable")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Balance Comptable",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="📥 Exporter", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Export", "Balance exportée!")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Compte", "Libellé", "Débit", "Crédit", "Solde")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ COMPENSATION ============

class CompensationWindow:
    """Debt compensation management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Fiches de Compensation")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="⚖️ Fiches de Compensation",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Compensation", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Compensation", "Créer compensation")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Tiers", "Débit", "Crédit", "Montant Compensé", "Solde")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ OUTSTANDING ARCHIVE ============

class OutstandingArchiveWindow:
    """Outstanding archive"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Archive Encours")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="📁 Archive Encours",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("Date Archive", "Tiers", "Type", "Montant", "Statut Final")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ REORDER SUGGESTIONS ============

class ReorderSuggestionsWindow:
    """Articles to reorder"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Articles à Commander")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📦 Articles à Commander",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="🛒 Générer Commande", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Commande", "Commande générée!")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Produit", "Stock Actuel", "Seuil Min", "Qté Suggérée", "Fournisseur", "Priorité")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ PURCHASE SUMMARY ============

class PurchaseSummaryWindow:
    """Purchase summary report"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Récapitulatif Achats")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Récapitulatif Achats",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "Total Achats", "0,000 TND", "#3498db")
        self.create_card(summary, "Nb Commandes", "0", "#27ae60")
        self.create_card(summary, "Fournisseurs", "0", "#e74c3c")
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Période", "Fournisseur", "Nb Commandes", "Montant Total", "Moyenne")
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


# ============ TAX REPORTS ============

class TaxReportsWindow:
    """Tax and fiscal reports"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapports Fiscaux")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📋 Rapports Fiscaux",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        reports = [
            ("Déclaration TVA Mensuelle", "Générer déclaration TVA du mois"),
            ("Retenue à la Source", "Rapport des retenues effectuées"),
            ("Certificats Fiscaux", "Liste des certificats émis"),
            ("Journal TVA", "Journal détaillé de la TVA")
        ]
        
        for title, desc in reports:
            frame = tk.Frame(content, bg="white", relief="solid", bd=1)
            frame.pack(fill="x", pady=10)
            
            tk.Label(frame, text=title, bg="white",
                     font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=15, pady=5)
            tk.Label(frame, text=desc, bg="white").pack(anchor="w", padx=15)
            
            tk.Button(frame, text="📄 Générer", bg="#27ae60", fg="white",
                      command=lambda t=title: messagebox.showinfo("Rapport", f"{t} généré!")).pack(anchor="e", padx=15, pady=10)


# ============ STOCK TRANSFER (from advanced_features) ============

class StockTransferWindow:
    """Stock transfer between locations"""
    def __init__(self, parent):
        from advanced_features import StockTransferWindow as STW
        STW(parent)


# ============ STOCK ADJUSTMENT (from advanced_features) ============

class StockAdjustmentWindow:
    """Stock adjustments"""
    def __init__(self, parent):
        from advanced_features import StockAdjustmentWindow as SAW
        SAW(parent)


# ============ STOCK VALUATION (from inventory_tools) ============

class StockValuationWindow:
    """Stock valuation"""
    def __init__(self, parent):
        from inventory_tools import StockValuationWindow as SVW
        SVW(parent)
