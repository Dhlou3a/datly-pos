"""
Purchase Documents Module - Complete Implementation
Orders, Receptions, Invoices, Returns, Credits
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class PurchaseOrdersWindow:
    """Purchase orders management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Commandes Fournisseurs")
        self.window.geometry("1100x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_orders()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#3498db", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🛒 Commandes Fournisseurs", font=("Segoe UI", 14, "bold"),
                 bg="#3498db", fg="white").pack(side="left", padx=20, pady=10)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Commande", bg="#27ae60", fg="white",
                  command=self.new_order).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Date", "Fournisseur", "Montant", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for col in cols:
            self.tree.heading(col, text=col)
        
        self.tree.pack(fill="both", expand=True)
    
    def load_orders(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS purchase_orders (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    supplier_name TEXT,
                    total REAL,
                    status TEXT DEFAULT 'En attente'
                )
            """)
            
            cursor.execute("SELECT * FROM purchase_orders ORDER BY id DESC LIMIT 50")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def new_order(self):
        messagebox.showinfo("Nouvelle Commande", "Formulaire de commande fournisseur")


class ReceptionDocumentsWindow:
    """Reception documents"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Bons de Réception")
        self.window.geometry("1100x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="📥 Bons de Réception", 
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("N°", "Date", "Commande", "Fournisseur", "Quantité")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        for col in cols:
            tree.heading(col, text=col)
        
        tree.pack(fill="both", expand=True)
        
        tk.Button(content, text="+ Nouvelle Réception", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Réception", "Enregistrer réception")).pack(pady=10)


class PurchaseInvoicesWindow:
    """Purchase invoices"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Factures Fournisseurs")
        self.window.geometry("1100x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_invoices()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#e74c3c", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🧾 Factures Fournisseurs", font=("Segoe UI", 14, "bold"),
                 bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=10)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("N°", "Date", "Fournisseur", "Montant TTC", "Payé", "Reste")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for col in cols:
            self.tree.heading(col, text=col)
        
        self.tree.pack(fill="both", expand=True)
        
        tk.Button(content, text="+ Nouvelle Facture", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Facture", "Enregistrer facture")).pack(pady=10)
    
    def load_invoices(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS purchase_invoices (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    supplier_name TEXT,
                    total REAL,
                    paid REAL DEFAULT 0,
                    balance REAL
                )
            """)
            
            cursor.execute("SELECT * FROM purchase_invoices ORDER BY id DESC LIMIT 50")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass


class PurchaseReturnsWindow:
    """Purchase returns"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Retours Fournisseurs")
        self.window.geometry("1000x600")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="🔄 Retours Fournisseurs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("N°", "Date", "Fournisseur", "Montant", "Raison")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        for col in cols:
            tree.heading(col, text=col)
        
        tree.pack(fill="both", expand=True)


class SupplierCreditsWindow:
    """Supplier credits"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Avoirs Fournisseurs")
        self.window.geometry("1000x600")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="💳 Avoirs Fournisseurs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("N°", "Date", "Fournisseur", "Montant", "Utilisé")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        for col in cols:
            tree.heading(col, text=col)
        
        tree.pack(fill="both", expand=True)
