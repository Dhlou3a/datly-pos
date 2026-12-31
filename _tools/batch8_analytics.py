"""
BATCH 8: High-Priority Remaining Forms
Customer/Supplier Analytics, Cash Flow, Expenses, Assets
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from tunisian_business_logic import TunisianTaxCalculator
from table_styling import apply_global_style, apply_zebra_tags

# ============ CUSTOMER ANALYTICS ============

class CustomerAnalyticsWindow:
    """Customer analytics dashboard"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Analyse Clients")
        self.window.geometry("1300x800")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1300x800+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#3498db", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="👥 Analyse Clients",
                 font=("Segoe UI", 16, "bold"), bg="#3498db", fg="white").pack(side="left", padx=20, pady=15)
        
        # KPIs
        kpi_frame = tk.Frame(self.window, bg="white")
        kpi_frame.pack(fill="x", padx=20, pady=10)
        
        kpis = [
            ("Total Clients", "0", "#3498db"),
            ("CA Total", "0.000 TND", "#27ae60"),
            ("Créances", "0.000 TND", "#e67e22"),
            ("Clients Actifs", "0", "#9b59b6"),
        ]
        
        for title, value, color in kpis:
            card = tk.Frame(kpi_frame, bg=color, relief="solid", bd=1)
            card.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
            tk.Label(card, text=value, bg=color, fg="white",
                     font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))
        
        # Charts
        charts = tk.Frame(self.window, bg="white")
        charts.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Top customers
        top_frame = tk.LabelFrame(charts, text="🏆 Top 20 Clients", bg="white",
                                  font=("Segoe UI", 11, "bold"))
        top_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        cols = ("Client", "CA", "Nb Ventes", "Dernière Vente")
        tree = ttk.Treeview(top_frame, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        apply_zebra_tags(tree)


# ============ SUPPLIER ANALYTICS ============

class SupplierAnalyticsWindow:
    """Supplier analytics"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Analyse Fournisseurs")
        self.window.geometry("1300x800")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1300x800+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#8e44ad", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🏭 Analyse Fournisseurs",
                 font=("Segoe UI", 16, "bold"), bg="#8e44ad", fg="white").pack(side="left", padx=20, pady=15)
        
        # KPIs
        kpi_frame = tk.Frame(self.window, bg="white")
        kpi_frame.pack(fill="x", padx=20, pady=10)
        
        kpis = [
            ("Total Fournisseurs", "0", "#8e44ad"),
            ("Achats Total", "0.000 TND", "#27ae60"),
            ("Dettes", "0.000 TND", "#e74c3c"),
            ("Fournisseurs Actifs", "0", "#16a085"),
        ]
        
        for title, value, color in kpis:
            card = tk.Frame(kpi_frame, bg=color, relief="solid", bd=1)
            card.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
            tk.Label(card, text=value, bg=color, fg="white",
                     font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))
        
        # Table
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Fournisseur", "Achats", "Nb Commandes", "Dernier Achat", "Solde")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=22)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ CASH FLOW REPORT ============

class CashFlowReportWindow:
    """Cash flow analysis"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Flux de Trésorerie")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#16a085", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="💰 Flux de Trésorerie",
                 font=("Segoe UI", 16, "bold"), bg="#16a085", fg="white").pack(side="left", padx=20, pady=15)
        
        # Period
        period_frame = tk.Frame(self.window, bg="white")
        period_frame.pack(fill="x", padx=20, pady=10)
        
        tk.Label(period_frame, text="Période:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(period_frame, values=["Ce mois", "Ce trimestre", "Cette année"], width=15).pack(side="left", padx=5)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        items = [
            ("Encaissements", "0.000 TND", "#27ae60"),
            ("Décaissements", "0.000 TND", "#e74c3c"),
            ("Solde Net", "0.000 TND", "#3498db"),
        ]
        
        for title, value, color in items:
            card = tk.Frame(summary, bg=color, relief="solid", bd=1)
            card.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(card, text=title, bg=color, fg="white",
                     font=("Segoe UI", 11, "bold")).pack(pady=(15, 5))
            tk.Label(card, text=value, bg=color, fg="white",
                     font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))
        
        # Details
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Type", "Libellé", "Encaissement", "Décaissement", "Solde")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ EXPENSE TRACKING ============

class ExpenseTrackingWindow:
    """Expense management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Dépenses")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#e74c3c", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="💸 Gestion Dépenses",
                 font=("Segoe UI", 16, "bold"), bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Dépense", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        for title, value in [("Ce Mois", "0.000 TND"), ("Cette Année", "0.000 TND")]:
            card = tk.Frame(summary, bg="#e74c3c")
            card.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(card, text=title, bg="#e74c3c", fg="white").pack(pady=(10, 5))
            tk.Label(card, text=value, bg="#e74c3c", fg="white",
                     font=("Segoe UI", 12, "bold")).pack(pady=(0, 10))
        
        # Table
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Catégorie", "Description", "Montant", "Mode Paiement", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ ASSET MANAGEMENT ============

class AssetManagementWindow:
    """Fixed assets management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Immobilisations")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#34495e", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🏢 Gestion Immobilisations",
                 font=("Segoe UI", 16, "bold"), bg="#34495e", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Immobilisation", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Code", "Désignation", "Catégorie", "Valeur Achat", "Amortissement", "Valeur Nette")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ RETURNS MANAGEMENT ============

class ReturnsManagementWindow:
    """Product returns"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Retours")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#e67e22", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="↩️ Gestion Retours",
                 font=("Segoe UI", 16, "bold"), bg="#e67e22", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Retour", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "N° Facture", "Client", "Produit", "Qté", "Montant", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ CREDIT NOTES ============

class CreditNotesWindow:
    """Credit notes management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Avoirs Clients")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#9b59b6", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📝 Avoirs Clients",
                 font=("Segoe UI", 16, "bold"), bg="#9b59b6", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvel Avoir", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N° Avoir", "Date", "Client", "Facture Origine", "Montant", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
