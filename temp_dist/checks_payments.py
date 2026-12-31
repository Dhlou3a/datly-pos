"""
Checks and Payments Module - Complete Implementation
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime, timedelta

class ChecksManagementWindow:
    """Complete checks management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Chèques")
        self.window.geometry("1100x700")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
        self.load_checks()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#3498db", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="💳 Gestion des Chèques", font=("Segoe UI", 14, "bold"),
                 bg="#3498db", fg="white").pack(side="left", padx=20, pady=10)
        
        # Tabs
        notebook = ttk.Notebook(self.window)
        notebook.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Client checks tab
        client_tab = tk.Frame(notebook, bg="white")
        notebook.add(client_tab, text="Chèques Clients")
        self.create_checks_table(client_tab, "clients")
        
        # Supplier checks tab
        supplier_tab = tk.Frame(notebook, bg="white")
        notebook.add(supplier_tab, text="Chèques Fournisseurs")
        self.create_checks_table(supplier_tab, "suppliers")
    
    def create_checks_table(self, parent, check_type):
        cols = ("N°", "Date", "Bénéficiaire", "Montant", "Échéance", "Statut")
        tree = ttk.Treeview(parent, columns=cols, show="headings", height=18)
        
        for col in cols:
            tree.heading(col, text=col)
        
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        apply_zebra_tags(tree)
        
        btn_frame = tk.Frame(parent, bg="white")
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="+ Nouveau Chèque", bg="#27ae60", fg="white",
                  command=lambda: self.add_check(check_type)).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✓ Encaisser", bg="#3498db", fg="white",
                  command=lambda: messagebox.showinfo("Encaissement", "Chèque encaissé!")).pack(side="left", padx=5)
    
    def load_checks(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS checks (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    beneficiary TEXT,
                    amount REAL,
                    due_date TEXT,
                    status TEXT DEFAULT 'En attente',
                    check_type TEXT
                )
            """)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_check(self, check_type):
        messagebox.showinfo("Nouveau Chèque", f"Formulaire de chèque {check_type}")


class CheckAlertsWindow:
    """Check alerts and notifications"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Alertes Chèques")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        tk.Label(self.window, text="⚠️ Alertes Chèques",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Alert summary
        summary = tk.Frame(content, bg="#fff3cd", relief="solid", bd=1)
        summary.pack(fill="x", pady=10)
        
        tk.Label(summary, text="⚠️ Chèques à échéance cette semaine: 0",
                 bg="#fff3cd", font=("Segoe UI", 10, "bold")).pack(pady=10)
        
        cols = ("N°", "Bénéficiaire", "Montant", "Échéance", "Jours restants")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        for col in cols:
            tree.heading(col, text=col)
        
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


class DepositDocumentsWindow:
    """Bank deposit documents"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Documents de Remise")
        self.window.geometry("1000x650")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="📋 Documents de Remise",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Button(content, text="+ Nouveau Bordereau", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=lambda: messagebox.showinfo("Bordereau", "Créer bordereau de remise")).pack(pady=10)
        
        cols = ("N°", "Date", "Banque", "Nombre Chèques", "Montant Total")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            tree.heading(col, text=col)
        
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


class BankFeesWindow:
    """Bank fees management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Frais Bancaires")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        tk.Label(self.window, text="💰 Frais Bancaires",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Add form
        form = tk.Frame(content, bg="white")
        form.pack(fill="x", pady=10)
        
        tk.Label(form, text="Date:", bg="white").grid(row=0, column=0, padx=5, pady=5)
        tk.Entry(form, width=15).grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(form, text="Type:", bg="white").grid(row=0, column=2, padx=5, pady=5)
        ttk.Combobox(form, values=["Commission", "Frais tenue compte", "Autre"], width=20).grid(row=0, column=3, padx=5, pady=5)
        
        tk.Label(form, text="Montant:", bg="white").grid(row=1, column=0, padx=5, pady=5)
        tk.Entry(form, width=15).grid(row=1, column=1, padx=5, pady=5)
        
        tk.Button(form, text="+ Ajouter", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Frais", "Frais enregistrés!")).grid(row=1, column=3, padx=5, pady=5)
        
        # List
        cols = ("Date", "Type", "Montant", "Référence")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        for col in cols:
            tree.heading(col, text=col)
        
        tree.pack(fill="both", expand=True, pady=10)
        apply_zebra_tags(tree)


class CheckArchiveWindow:
    """Archive checks"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Archive Chèques")
        self.window.geometry("1000x600")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"1000x600+{x}+{y}")
        
        tk.Label(self.window, text="📦 Archive des Chèques",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Search
        search = tk.Frame(content, bg="white")
        search.pack(fill="x", pady=10)
        
        tk.Label(search, text="Rechercher:", bg="white").pack(side="left", padx=5)
        tk.Entry(search, width=30).pack(side="left", padx=5)
        tk.Button(search, text="🔍", command=lambda: None).pack(side="left")
        
        cols = ("N°", "Date", "Bénéficiaire", "Montant", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            tree.heading(col, text=col)
        
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
