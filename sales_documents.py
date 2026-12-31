"""
Sales Documents Module
Devis, Orders, Delivery Notes, Invoices, Credit Notes
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class DevisWindow:
    """Manage quotes/estimates"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Devis")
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
        self.load_devis()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#3498db", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📋 Gestion des Devis", font=("Segoe UI", 14, "bold"),
                 bg="#3498db", fg="white").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Toolbar
        toolbar = tk.Frame(content, bg="white")
        toolbar.pack(fill="x", pady=(0, 10))
        
        tk.Button(toolbar, text="+ Nouveau Devis", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), command=self.new_devis).pack(side="left", padx=5)
        tk.Button(toolbar, text="🖨️ Imprimer", bg="#3498db", fg="white",
                  command=self.print_devis).pack(side="left", padx=5)
        
        # Table
        cols = ("N°", "Date", "Client", "Montant TTC", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=200)
        
        self.tree.pack(fill="both", expand=True, pady=(0, 10))
        
        tk.Button(content, text="✕ Fermer", bg="#95a5a6", fg="white",
                  command=self.window.destroy).pack()
    
    def load_devis(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS devis (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    client_name TEXT,
                    total_ttc REAL,
                    status TEXT DEFAULT 'En attente',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("SELECT id, date, client_name, total_ttc, status FROM devis ORDER BY id DESC LIMIT 50")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def new_devis(self):
        from tunisian_business_logic import CreateInvoiceWindow
        CreateInvoiceWindow(self.window) # Reuse form, but ideally it should have a 'doc_type' param
    
    def print_devis(self):
        selected = self.tree.selection()
        if not selected:
            # messagebox.showwarning("Attention", "Sélectionnez un devis.")
            return
        messagebox.showinfo("Impression", "Devis envoyé à l'imprimante!")


class SalesOrdersWindow:
    """Manage sales orders"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Commandes Clients")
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
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Toolbar
        toolbar = tk.Frame(content, bg="white")
        toolbar.pack(fill="x", pady=(0, 10))
        
        tk.Button(toolbar, text="+ Nouvelle Commande", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), command=self.new_order).pack(side="left", padx=5)

        # Table
        cols = ("N°", "Date", "Client", "Montant", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True, pady=10)
        
        self.load_orders()

    def new_order(self):
        from tunisian_business_logic import CreateInvoiceWindow
        CreateInvoiceWindow(self.window)

    def load_orders(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, date, client_name, total_ttc, status FROM sales_documents WHERE doc_type='commande' ORDER BY id DESC LIMIT 50")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] sales_documents.py:158: {_db_err}")


class DeliveryNotesWindow:
    """Manage delivery notes"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Bons de Livraison")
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
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Toolbar
        toolbar = tk.Frame(content, bg="white")
        toolbar.pack(fill="x", pady=(0, 10))
        
        tk.Button(toolbar, text="+ Nouveau BL", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), command=self.new_bl).pack(side="left", padx=5)

        # Table
        cols = ("N°", "Date", "Client", "Montant", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True, pady=10)
        
        self.load_delivery_notes()

    def new_bl(self):
        from tunisian_business_logic import CreateInvoiceWindow
        CreateInvoiceWindow(self.window)

    def load_delivery_notes(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, date, client_name, total_ttc, status FROM sales_documents WHERE doc_type='bl' ORDER BY id DESC LIMIT 50")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] sales_documents.py:212: {_db_err}")


class InvoicesWindow:
    """Manage invoices"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Factures")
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
        # Header
        header = tk.Frame(self.window, bg="#e74c3c", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🧾 Gestion des Factures", font=("Segoe UI", 14, "bold"),
                 bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Toolbar
        toolbar = tk.Frame(content, bg="white")
        toolbar.pack(fill="x", pady=(0, 10))
        
        tk.Button(toolbar, text="+ Nouvelle Facture", bg="#27ae60", fg="white",
                  font=("Segoe UI", 12, "bold"), padx=15, pady=8, command=self.new_invoice).pack(side="left", padx=10)
        tk.Button(toolbar, text="🖨️ Imprimer", bg="#3498db", fg="white",
                  font=("Segoe UI", 12, "bold"), padx=15, pady=8, command=self.print_invoice).pack(side="left", padx=10)
        
        # Table
        cols = ("N°", "Date", "Client", "Montant TTC", "Payé", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=180)
        
        self.tree.pack(fill="both", expand=True, pady=(0, 10))
        
        tk.Button(content, text="✕ Fermer", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 12, "bold"), padx=20, pady=10, command=self.window.destroy).pack(pady=10)
    
    def load_invoices(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Unified table query
            cursor.execute("SELECT id, date, client_name, total_ttc, amount_paid, status FROM sales_documents WHERE doc_type='facture' ORDER BY id DESC LIMIT 50")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def new_invoice(self):
        from tunisian_business_logic import CreateInvoiceWindow
        CreateInvoiceWindow(self.window)
    
    def print_invoice(self):
        selected = self.tree.selection()
        if not selected:
            # messagebox.showwarning("Attention", "Sélectionnez une facture.")
            return
        messagebox.showinfo("Impression", "Facture envoyée à l'imprimante!")



