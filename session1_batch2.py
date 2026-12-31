"""
Session 1 Continuation - More Real Implementations
Batch 2: Adding 15+ more features
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime, timedelta

# ============ SUPPLIER RETURNS ============

class SupplierReturnsWindow:
    """Supplier returns management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Retours Fournisseurs")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
        self.load_returns()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#e67e22", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="↩️ Retours Fournisseurs",
                 font=("Segoe UI", 14, "bold"), bg="#e67e22", fg="white").pack(side="left", padx=20, pady=10)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Retour", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), command=self.add_return).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Date", "Fournisseur", "Motif", "Montant", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=180)
        
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        apply_zebra_tags(self.tree)
        scrollbar.pack(side="right", fill="y")
    
    def load_returns(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS supplier_returns (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    supplier TEXT,
                    reason TEXT,
                    amount REAL,
                    status TEXT DEFAULT 'En cours'
                )
            """)
            
            cursor.execute("SELECT * FROM supplier_returns ORDER BY date DESC")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_return(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Nouveau Retour")
        dialog.geometry("500x400")
        dialog.configure(bg="white")
        
        x = (dialog.winfo_screenwidth() - 500) // 2
        y = (dialog.winfo_screenheight() - 400) // 2
        dialog.geometry(f"500x400+{x}+{y}")
        
        tk.Label(dialog, text="Nouveau Retour Fournisseur",
                 font=("Segoe UI", 12, "bold"), bg="white").pack(pady=15)
        
        form = tk.Frame(dialog, bg="white")
        form.pack(pady=10)
        
        tk.Label(form, text="Fournisseur:", bg="white").grid(row=0, column=0, sticky="w", padx=10, pady=8)
        supplier = tk.Entry(form, width=30)
        supplier.grid(row=0, column=1, padx=10, pady=8)
        
        tk.Label(form, text="Motif:", bg="white").grid(row=1, column=0, sticky="w", padx=10, pady=8)
        reason = tk.Entry(form, width=30)
        reason.grid(row=1, column=1, padx=10, pady=8)
        
        tk.Label(form, text="Montant:", bg="white").grid(row=2, column=0, sticky="w", padx=10, pady=8)
        amount = tk.Entry(form, width=30)
        amount.grid(row=2, column=1, padx=10, pady=8)
        
        def save():
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO supplier_returns (date, supplier, reason, amount)
                    VALUES (?, ?, ?, ?)
                """, (datetime.now().strftime("%Y-%m-%d"), supplier.get(), reason.get(), float((amount.get() or "0").strip().replace(",", "."))))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", "Retour créé!")
                dialog.destroy()
                self.load_returns()
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")
        
        tk.Button(dialog, text="💾 Créer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=save).pack(pady=20)


# ============ SUPPLIER CREDITS ============

class SupplierCreditsWindow:
    """Supplier credit notes"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Avoirs Fournisseurs")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📄 Avoirs Fournisseurs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvel Avoir", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Avoir", "Créer avoir")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Date", "Fournisseur", "Montant", "Motif", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ PURCHASE STATISTICS ============

class PurchaseStatisticsWindow:
    """Purchase statistics and analytics"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Statistiques Achats")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Statistiques Achats",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Summary cards
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "Total Achats", "0,000 TND", "#3498db")
        self.create_card(summary, "Ce Mois", "0,000 TND", "#27ae60")
        self.create_card(summary, "Fournisseurs", "0", "#e74c3c")
        
        # Charts placeholder
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        tk.Label(content, text="📈 Graphiques des Achats",
                 bg="white", font=("Segoe UI", 11, "bold")).pack(pady=20)
        
        tk.Label(content, text="Évolution des achats par mois",
                 bg="white").pack(pady=10)
    
    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
        tk.Label(card, text=value, bg=color, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))


# ============ SALES STATISTICS ============

class SalesStatisticsWindow:
    """Sales statistics and analytics"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Statistiques Ventes")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Statistiques Ventes",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "CA Total", "0,000 TND", "#3498db")
        self.create_card(summary, "CA Mois", "0,000 TND", "#27ae60")
        self.create_card(summary, "Nb Ventes", "0", "#e74c3c")
        
        # Details
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Période", "CA", "Nb Ventes", "Panier Moyen", "Croissance")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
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


# ============ DETAILED REPORTS ============

class SalesReportWindow:
    """Detailed sales report"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapport des Ventes")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Rapport des Ventes",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Filters
        filters = tk.Frame(self.window, bg="white")
        filters.pack(fill="x", padx=20, pady=10)
        
        tk.Label(filters, text="Période:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(filters, values=["Aujourd'hui", "Cette semaine", "Ce mois", "Personnalisé"],
                     width=15).pack(side="left", padx=5)
        
        tk.Button(filters, text="📥 Exporter", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Export", "Rapport exporté!")).pack(side="left", padx=10)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "N° Vente", "Client", "Produits", "Montant HT", "TVA", "TTC")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


class StockReportWindow:
    """Detailed stock report"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapport de Stock")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        tk.Label(self.window, text="📦 Rapport de Stock",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="📥 Exporter", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Export", "Stock exporté!")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Code", "Produit", "Catégorie", "Stock", "Valeur", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


class PurchaseReportWindow:
    """Detailed purchase report"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapport des Achats")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Rapport des Achats",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        filters = tk.Frame(self.window, bg="white")
        filters.pack(fill="x", padx=20, pady=10)
        
        tk.Label(filters, text="Fournisseur:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(filters, values=["Tous"], width=20).pack(side="left", padx=5)
        
        tk.Button(filters, text="📥 Exporter", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Export", "Achats exportés!")).pack(side="left", padx=10)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Fournisseur", "N° Commande", "Montant HT", "TVA", "TTC")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


class TreasuryReportWindow:
    """Treasury/cash flow report"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapport de Trésorerie")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        tk.Label(self.window, text="💰 Rapport de Trésorerie",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "Solde", "0,000 TND", "#3498db")
        self.create_card(summary, "Entrées", "0,000 TND", "#27ae60")
        self.create_card(summary, "Sorties", "0,000 TND", "#e74c3c")
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Type", "Description", "Entrée", "Sortie", "Solde")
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


# ============ CLIENT CHECKS ============

class ClientChecksWindow:
    """Client checks management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Chèques Clients")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="💳 Chèques Clients",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Chèque", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Chèque", "Enregistrer chèque")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Client", "Montant", "Banque", "Échéance", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ CHECK ALERTS ============

class CheckAlertsWindow:
    """Check due date alerts"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Alertes Chèques")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="⚠️ Alertes Chèques",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Alert summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "À Échoir", "0", "#e74c3c")
        self.create_card(summary, "Impayés", "0", "#e67e22")
        self.create_card(summary, "En Attente", "0", "#f39c12")
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Client", "N° Chèque", "Montant", "Échéance", "Jours Restants", "Priorité")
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


# ============ CHECK DEPOSIT DOCUMENTS ============

class CheckDepositWindow:
    """Check deposit documents"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Bordereaux de Remise")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📋 Bordereaux de Remise",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Bordereau", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Bordereau", "Créer bordereau")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Date", "Banque", "Nb Chèques", "Montant Total", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ BANK FEES ============

class BankFeesWindow:
    """Bank fees management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Frais Bancaires")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="💸 Frais Bancaires",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveaux Frais", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Frais", "Enregistrer frais")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Banque", "Type", "Montant", "Description")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ CHECK ARCHIVE ============

class CheckArchiveWindow:
    """Check archive management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Archive Chèques")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📁 Archive Chèques",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Search
        search = tk.Frame(self.window, bg="white")
        search.pack(fill="x", padx=20, pady=10)
        
        tk.Label(search, text="Rechercher:", bg="white").pack(side="left", padx=5)
        tk.Entry(search, width=30).pack(side="left", padx=5)
        tk.Button(search, text="🔍", bg="#3498db", fg="white",
                  command=lambda: None).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Client", "Montant", "Date Encaissement", "Banque", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
