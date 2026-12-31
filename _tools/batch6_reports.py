"""
BATCH 6: Reports, Statistics, Settings
Complete business intelligence and configuration
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime

# ============ BALANCE SHEET ============

class BalanceSheetWindow:
    """Balance sheet report"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Bilan Comptable")
        self.window.geometry("1300x800")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1300x800+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📊 Bilan Comptable",
                 font=("Segoe UI", 16, "bold"), bg="#2c3e50", fg="white").pack(side="left", padx=20, pady=15)
        
        # Period
        period_frame = tk.Frame(self.window, bg="white")
        period_frame.pack(fill="x", padx=20, pady=10)
        
        tk.Label(period_frame, text="Au:", bg="white").pack(side="left", padx=5)
        date_entry = tk.Entry(period_frame, width=15)
        current_date_str = datetime.now().strftime("%d/%m/%Y")
        date_entry.insert(0, current_date_str)
        date_entry.pack(side="left", padx=5)
        
        tk.Button(period_frame, text="🔄 Actualiser", bg="#3498db", fg="white").pack(side="left", padx=10)
        tk.Button(period_frame, text="📥 Exporter", bg="#27ae60", fg="white").pack(side="left", padx=5)
        
        # Main container
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Assets (left)
        assets_frame = tk.LabelFrame(main, text="ACTIF", bg="white",
                                     font=("Segoe UI", 12, "bold"))
        assets_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        assets_tree = ttk.Treeview(assets_frame, columns=("Compte", "Montant"), show="tree headings", height=25)
        assets_tree.heading("Compte", text="Compte")
        assets_tree.heading("Montant", text="Montant (TND)")
        assets_tree.column("#0", width=30)
        assets_tree.column("Compte", width=300)
        assets_tree.column("Montant", width=150)
        
        apply_zebra_tags(assets_tree)
        
        # No sample data
        # immob = assets_tree.insert("", "end", text="", values=("ACTIF IMMOBILISÉ", "0.000"))
        # assets_tree.insert(immob, "end", text="", values=("Immobilisations corporelles", "0.000"))
        # assets_tree.insert(immob, "end", text="", values=("Immobilisations incorporelles", "0.000"))
        
        # current = assets_tree.insert("", "end", text="", values=("ACTIF CIRCULANT", "0.000"))
        # assets_tree.insert(current, "end", text="", values=("Stocks", "0.000"))
        # assets_tree.insert(current, "end", text="", values=("Clients", "0.000"))
        # assets_tree.insert(current, "end", text="", values=("Banque", "0.000"))
        # assets_tree.insert(current, "end", text="", values=("Caisse", "0.000"))
        
        # assets_tree.insert("", "end", text="", values=("TOTAL ACTIF", "0.000"))
        
        assets_tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Liabilities (right)
        liab_frame = tk.LabelFrame(main, text="PASSIF", bg="white",
                                   font=("Segoe UI", 12, "bold"))
        liab_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        liab_tree = ttk.Treeview(liab_frame, columns=("Compte", "Montant"), show="tree headings", height=25)
        liab_tree.heading("Compte", text="Compte")
        liab_tree.heading("Montant", text="Montant (TND)")
        liab_tree.column("#0", width=30)
        liab_tree.column("Compte", width=300)
        liab_tree.column("Montant", width=150)
        
        apply_zebra_tags(liab_tree)
        
        # Sample data
        # equity = liab_tree.insert("", "end", text="", values=("CAPITAUX PROPRES", "0.000"))
        # liab_tree.insert(equity, "end", text="", values=("Capital", "0.000"))
        # liab_tree.insert(equity, "end", text="", values=("Résultat", "0.000"))
        
        # debt = liab_tree.insert("", "end", text="", values=("DETTES", "0.000"))
        # liab_tree.insert(debt, "end", text="", values=("Fournisseurs", "0.000"))
        # liab_tree.insert(debt, "end", text="", values=("Emprunts", "0.000"))
        # liab_tree.insert(debt, "end", text="", values=("TVA à payer", "0.000"))
        
        # liab_tree.insert("", "end", text="", values=("TOTAL PASSIF", "0.000"))
        
        liab_tree.pack(fill="both", expand=True, padx=10, pady=10)


# ============ PROFIT & LOSS ============

class ProfitLossWindow:
    """Profit & Loss statement"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Compte de Résultat")
        self.window.geometry("1000x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1000x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#16a085", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📈 Compte de Résultat",
                 font=("Segoe UI", 16, "bold"), bg="#16a085", fg="white").pack(side="left", padx=20, pady=15)
        
        # Period
        period_frame = tk.Frame(self.window, bg="white")
        period_frame.pack(fill="x", padx=20, pady=10)
        
        tk.Label(period_frame, text="Période:", bg="white").pack(side="left", padx=5)
        current_year = datetime.now().year
        period = ttk.Combobox(period_frame, values=[str(current_year), str(current_year-1)], width=10)
        period.set(str(current_year))
        period.pack(side="left", padx=5)
        
        tk.Button(period_frame, text="🔄 Calculer", bg="#3498db", fg="white").pack(side="left", padx=10)
        
        # Main content
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=10)
        
        tree = ttk.Treeview(main, columns=("Libellé", "Montant"), show="tree headings", height=22)
        tree.heading("Libellé", text="Libellé")
        tree.heading("Montant", text="Montant (TND)")
        tree.column("#0", width=30)
        tree.column("Libellé", width=500)
        tree.column("Montant", width=200)
        apply_zebra_tags(tree)
        
        prod = tree.insert("", "end", text="", values=("PRODUITS", "0.000"))
        tree.insert(prod, "end", text="", values=("Ventes de marchandises", "0.000"))
        tree.insert(prod, "end", text="", values=("Prestations de services", "0.000"))
        
        charges = tree.insert("", "end", text="", values=("CHARGES", "0.000"))
        tree.insert(charges, "end", text="", values=("Achats", "0.000"))
        tree.insert(charges, "end", text="", values=("Salaires", "0.000"))
        tree.insert(charges, "end", text="", values=("Charges sociales", "0.000"))
        # No hardcoded rows
        
        tree.insert("", "end", text="", values=("RÉSULTAT NET", "0.000"))
        
        tree.pack(fill="both", expand=True, padx=10, pady=10)


# ============ SALES STATISTICS ============

class SalesStatisticsWindow:
    """Sales statistics dashboard"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Statistiques Ventes")
        self.window.geometry("1300x800")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1300x800+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#e74c3c", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📊 Statistiques Ventes",
                 font=("Segoe UI", 16, "bold"), bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=15)
        
        # KPIs
        kpi_frame = tk.Frame(self.window, bg="white")
        kpi_frame.pack(fill="x", padx=20, pady=10)
        
        kpis = [
            ("CA Aujourd'hui", "0.000 TND", "#3498db"),
            ("CA Ce Mois", "0.000 TND", "#27ae60"),
            ("CA Cette Année", "0.000 TND", "#e67e22"),
            ("Nb Ventes", "0", "#9b59b6"),
        ]
        
        for title, value, color in kpis:
            card = tk.Frame(kpi_frame, bg=color, relief="solid", bd=1)
            card.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
            tk.Label(card, text=value, bg=color, fg="white",
                     font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))
        
        # Charts area
        charts = tk.Frame(self.window, bg="white")
        charts.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Top products
        top_frame = tk.LabelFrame(charts, text="🏆 Top 10 Produits", bg="white",
                                  font=("Segoe UI", 11, "bold"))
        top_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        cols = ("Produit", "Qté", "CA")
        top_tree = ttk.Treeview(top_frame, columns=cols, show="headings", height=20)
        for col in cols:
            top_tree.heading(col, text=col)
        top_tree.pack(fill="both", expand=True, padx=10, pady=10)
        apply_zebra_tags(top_tree)
        
        # Sales by category
        cat_frame = tk.LabelFrame(charts, text="📦 Ventes par Catégorie", bg="white",
                                  font=("Segoe UI", 11, "bold"))
        cat_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        cols = ("Catégorie", "CA", "%")
        cat_tree = ttk.Treeview(cat_frame, columns=cols, show="headings", height=20)
        for col in cols:
            cat_tree.heading(col, text=col)
        cat_tree.pack(fill="both", expand=True, padx=10, pady=10)
        apply_zebra_tags(cat_tree)


# ============ SYSTEM SETTINGS ============

class SystemSettingsWindow:
    """Complete system settings"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Paramètres Système")
        self.window.geometry("900x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"900x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#34495e", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="⚙️ Paramètres Système",
                 font=("Segoe UI", 16, "bold"), bg="#34495e", fg="white").pack(side="left", padx=20, pady=15)
        
        # Tabs
        notebook = ttk.Notebook(self.window)
        notebook.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Company tab
        company_tab = tk.Frame(notebook, bg="white")
        notebook.add(company_tab, text="🏢 Entreprise")
        
        company_grid = tk.Frame(company_tab, bg="white")
        company_grid.pack(fill="both", expand=True, padx=20, pady=20)
        
        fields = [
            ("Raison Sociale:", "company_name"),
            ("MF:", "mf"),
            ("Code TVA:", "tva"),
            ("Adresse:", "address"),
            ("Téléphone:", "phone"),
            ("Email:", "email"),
            ("Site Web:", "website"),
        ]
        
        for i, (label, key) in enumerate(fields):
            tk.Label(company_grid, text=label, bg="white",
                     font=("Segoe UI", 9, "bold")).grid(row=i, column=0, sticky="w", pady=5)
            entry = tk.Entry(company_grid, width=40)
            entry.grid(row=i, column=1, sticky="w", padx=10, pady=5)
        
        # General tab
        general_tab = tk.Frame(notebook, bg="white")
        notebook.add(general_tab, text="⚙️ Général")
        
        general_grid = tk.Frame(general_tab, bg="white")
        general_grid.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Checkbutton(general_grid, text="Activer notifications", bg="white").pack(anchor="w", pady=5)
        tk.Checkbutton(general_grid, text="Sauvegarde automatique", bg="white").pack(anchor="w", pady=5)
        tk.Checkbutton(general_grid, text="Mode sombre", bg="white").pack(anchor="w", pady=5)
        
        # Save button
        tk.Button(self.window, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10).pack(pady=10)


# ============ USER MANAGEMENT ============

class UserManagementWindow:
    """User management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Utilisateurs")
        self.window.geometry("1000x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"1000x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#9b59b6", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="👥 Gestion Utilisateurs",
                 font=("Segoe UI", 16, "bold"), bg="#9b59b6", fg="white").pack(side="left", padx=20, pady=15)
        
        # Toolbar
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvel Utilisateur", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        # Table
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Nom", "Login", "Rôle", "Email", "Statut", "Dernière Connexion")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
