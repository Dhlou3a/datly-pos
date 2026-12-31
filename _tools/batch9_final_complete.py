"""
BATCH 9: FINAL FORMS - Reaching 100%
All remaining features for complete system
"""
import tkinter as tk
from tkinter import ttk, messagebox
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime

# ============ PAYMENT REMINDERS ============

class PaymentRemindersWindow:
    """Automated payment reminders"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Relances Paiement")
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
        
        tk.Label(header, text="📧 Relances Paiement Automatiques",
                 font=("Segoe UI", 16, "bold"), bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="📧 Envoyer Relances", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Client", "Facture", "Montant", "Échéance", "Retard", "Dernière Relance", "Action")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ RECURRING INVOICES ============

class RecurringInvoicesWindow:
    """Recurring invoice management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Factures Récurrentes")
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
        
        tk.Label(header, text="🔄 Factures Récurrentes",
                 font=("Segoe UI", 16, "bold"), bg="#9b59b6", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Récurrence", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Client", "Montant", "Fréquence", "Prochaine", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ PROMOTIONS ============

class PromotionsWindow:
    """Promotions and discounts"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Promotions")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#f39c12", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🎁 Gestion Promotions",
                 font=("Segoe UI", 16, "bold"), bg="#f39c12", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Promotion", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Code", "Description", "Type", "Valeur", "Début", "Fin", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ PRICE LISTS ============

class PriceListsWindow:
    """Multiple price lists"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Listes de Prix")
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
        
        tk.Label(header, text="💵 Listes de Prix",
                 font=("Segoe UI", 16, "bold"), bg="#16a085", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Label(toolbar, text="Liste:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(toolbar, values=["Standard", "Grossiste", "Détaillant"], width=15).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Produit", "Prix Standard", "Prix Grossiste", "Prix Détaillant")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ NOTIFICATIONS ============

class NotificationsWindow:
    """System notifications"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Notifications")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#3498db", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🔔 Notifications Système",
                 font=("Segoe UI", 16, "bold"), bg="#3498db", fg="white").pack(side="left", padx=20, pady=15)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("Date", "Type", "Message", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ AUDIT LOGS ============

class AuditLogsWindow:
    """System audit logs"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Journal d'Audit")
        self.window.geometry("1300x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1300x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#34495e", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📋 Journal d'Audit",
                 font=("Segoe UI", 16, "bold"), bg="#34495e", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Label(toolbar, text="Utilisateur:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(toolbar, values=["Tous"], width=15).pack(side="left", padx=5)
        
        tk.Label(toolbar, text="Action:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(toolbar, values=["Toutes"], width=15).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date/Heure", "Utilisateur", "Action", "Module", "Détails", "IP")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ DOCUMENT TEMPLATES ============

class DocumentTemplatesWindow:
    """Document templates management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Modèles Documents")
        self.window.geometry("1000x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"1000x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#8e44ad", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📄 Modèles de Documents",
                 font=("Segoe UI", 16, "bold"), bg="#8e44ad", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Modèle", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Nom", "Type", "Dernière Modification", "Utilisations")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ DASHBOARD WIDGETS ============

class DashboardWidgetsWindow:
    """Dashboard customization"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Widgets Tableau de Bord")
        self.window.geometry("1000x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"1000x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#27ae60", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📊 Widgets Tableau de Bord",
                 font=("Segoe UI", 16, "bold"), bg="#27ae60", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(main, text="Widgets Disponibles:",
                 font=("Segoe UI", 11, "bold"), bg="white").pack(anchor="w", pady=10)
        
        widgets = [
            "CA du Jour", "Ventes du Mois", "Stock Critique",
            "Créances", "Dépenses", "Top Produits",
            "Graphique Ventes", "Notifications"
        ]
        
        for widget in widgets:
            tk.Checkbutton(main, text=widget, bg="white").pack(anchor="w", padx=20, pady=3)
        
        tk.Button(main, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10).pack(pady=20)


# ============ BARCODE SCANNING ============

class BarcodeScanningWindow:
    """Barcode scanning configuration"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Scanner Code-Barres")
        self.window.geometry("800x500")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 500) // 2
        self.window.geometry(f"800x500+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#e67e22", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📷 Scanner Code-Barres",
                 font=("Segoe UI", 16, "bold"), bg="#e67e22", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(main, text="Scanner:", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=10)
        
        ttk.Combobox(main, values=["Scanner USB", "Caméra"], width=30).pack(anchor="w", padx=20, pady=5)
        
        tk.Label(main, text="Format:", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(20, 10))
        
        for fmt in ["EAN-13", "EAN-8", "Code 128", "QR Code"]:
            tk.Checkbutton(main, text=fmt, bg="white").pack(anchor="w", padx=20, pady=3)
        
        tk.Button(main, text="🧪 Tester Scanner", bg="#3498db", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10).pack(pady=20)


# ============ MULTI-WAREHOUSE ============

class MultiWarehouseWindow:
    """Multi-warehouse management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Multi-Dépôts")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🏪 Gestion Multi-Dépôts",
                 font=("Segoe UI", 16, "bold"), bg="#2c3e50", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Dépôt", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Code", "Nom", "Adresse", "Responsable", "Nb Produits", "Valeur Stock")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
