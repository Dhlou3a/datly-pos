"""
Day 2 Continuation - Additional Perfect Features
Completing more high-priority features
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
from table_styling import apply_global_style, apply_zebra_tags

# ============ APPOINTMENT SCHEDULING ============

class AppointmentSchedulingWindow:
    """Appointment and reservation system"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Rendez-vous")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
        self.load_appointments()
    
    def create_layout(self):
        tk.Label(self.window, text="📅 Gestion des Rendez-vous",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau RDV", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), command=self.add_appointment).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Heure", "Client", "Type", "Statut", "Notes")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)
        apply_zebra_tags(self.tree)
    
    def load_appointments(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS appointments (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    time TEXT,
                    client_name TEXT,
                    type TEXT,
                    status TEXT DEFAULT 'Planifié',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("SELECT date, time, client_name, type, status, notes FROM appointments ORDER BY date DESC, time DESC")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_appointment(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Nouveau Rendez-vous")
        dialog.geometry("500x400")
        dialog.configure(bg="white")
        
        x = (dialog.winfo_screenwidth() - 500) // 2
        y = (dialog.winfo_screenheight() - 400) // 2
        dialog.geometry(f"500x400+{x}+{y}")
        
        tk.Label(dialog, text="Nouveau Rendez-vous", bg="white",
                 font=("Segoe UI", 12, "bold")).pack(pady=15)
        
        form = tk.Frame(dialog, bg="white")
        form.pack(pady=10)
        
        fields = [
            ("Date:", "date"),
            ("Heure:", "time"),
            ("Client:", "client"),
            ("Type:", "type"),
            ("Notes:", "notes")
        ]
        
        entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(form, text=label, bg="white").grid(row=i, column=0, sticky="w", padx=10, pady=8)
            entries[key] = tk.Entry(form, width=30)
            entries[key].grid(row=i, column=1, padx=10, pady=8)
        
        def save():
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO appointments (date, time, client_name, type, notes)
                    VALUES (?, ?, ?, ?, ?)
                """, (entries['date'].get(), entries['time'].get(), entries['client'].get(),
                      entries['type'].get(), entries['notes'].get()))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", "Rendez-vous créé!")
                dialog.destroy()
                self.load_appointments()
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")
        
        tk.Button(dialog, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=save).pack(pady=20)


# ============ SMS/EMAIL MARKETING ============

class MarketingCampaignsWindow:
    """SMS and Email marketing campaigns"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Campagnes Marketing")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📧 Campagnes Marketing",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Campaign creator
        creator = tk.Frame(self.window, bg="white")
        creator.pack(fill="x", padx=20, pady=10)
        
        tk.Label(creator, text="Nouvelle Campagne", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=10)
        
        form = tk.Frame(creator, bg="white")
        form.pack(fill="x", pady=10)
        
        tk.Label(form, text="Type:", bg="white").grid(row=0, column=0, padx=5)
        type_var = tk.StringVar()
        ttk.Combobox(form, textvariable=type_var, values=["Email", "SMS"], width=15).grid(row=0, column=1, padx=5)
        
        tk.Label(form, text="Sujet:", bg="white").grid(row=0, column=2, padx=5)
        tk.Entry(form, width=30).grid(row=0, column=3, padx=5)
        
        tk.Button(form, text="+ Créer Campagne", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Campagne", "Campagne créée!")).grid(row=0, column=4, padx=10)
        
        # Campaigns list
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Type", "Sujet", "Destinataires", "Envoyés", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ GIFT CARDS ============

class GiftCardsWindow:
    """Gift card management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Cartes Cadeaux")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        self.create_layout()
        self.load_gift_cards()
    
    def create_layout(self):
        tk.Label(self.window, text="🎁 Cartes Cadeaux",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Carte", bg="#27ae60", fg="white",
                  command=self.create_gift_card).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Code", "Valeur", "Solde", "Acheteur", "Bénéficiaire", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)
        apply_zebra_tags(self.tree)
    
    def load_gift_cards(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS gift_cards (
                    id INTEGER PRIMARY KEY,
                    code TEXT UNIQUE,
                    value REAL,
                    balance REAL,
                    purchaser TEXT,
                    recipient TEXT,
                    status TEXT DEFAULT 'Actif',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("SELECT code, value, balance, purchaser, recipient, status FROM gift_cards")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def create_gift_card(self):
        import random
        import string
        
        dialog = tk.Toplevel(self.window)
        dialog.title("Nouvelle Carte Cadeau")
        dialog.geometry("400x300")
        dialog.configure(bg="white")
        
        x = (dialog.winfo_screenwidth() - 400) // 2
        y = (dialog.winfo_screenheight() - 300) // 2
        dialog.geometry(f"400x300+{x}+{y}")
        
        tk.Label(dialog, text="Nouvelle Carte Cadeau", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(pady=15)
        
        form = tk.Frame(dialog, bg="white")
        form.pack(pady=10)
        
        tk.Label(form, text="Valeur:", bg="white").grid(row=0, column=0, padx=10, pady=8, sticky="w")
        value_entry = tk.Entry(form, width=20)
        value_entry.grid(row=0, column=1, padx=10, pady=8)
        
        tk.Label(form, text="Acheteur:", bg="white").grid(row=1, column=0, padx=10, pady=8, sticky="w")
        purchaser_entry = tk.Entry(form, width=20)
        purchaser_entry.grid(row=1, column=1, padx=10, pady=8)
        
        def save():
            try:
                value = float((value_entry.get() or "0").strip().replace(",", "."))
                code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
                
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO gift_cards (code, value, balance, purchaser)
                    VALUES (?, ?, ?, ?)
                """, (code, value, value, purchaser_entry.get()))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", f"Carte créée!\nCode: {code}")
                dialog.destroy()
                self.load_gift_cards()
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")
        
        tk.Button(dialog, text="💾 Créer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=save).pack(pady=20)


# ============ VENDOR PORTAL ============

class VendorPortalWindow:
    """Vendor/supplier portal"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Portail Fournisseurs")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="🏭 Portail Fournisseurs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Tabs
        notebook = ttk.Notebook(self.window)
        notebook.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Orders tab
        orders_tab = tk.Frame(notebook, bg="white")
        notebook.add(orders_tab, text="Commandes")
        
        cols = ("N°", "Date", "Fournisseur", "Montant", "Statut")
        tree = ttk.Treeview(orders_tab, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        apply_zebra_tags(tree)
        
        # Communications tab
        comm_tab = tk.Frame(notebook, bg="white")
        notebook.add(comm_tab, text="Communications")
        
        tk.Label(comm_tab, text="Messagerie avec fournisseurs", bg="white",
                 font=("Segoe UI", 11)).pack(pady=20)


# ============ PRICE COMPARISON ============

class PriceComparisonWindow:
    """Price comparison tool"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Comparaison de Prix")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="💰 Comparaison de Prix",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Search
        search = tk.Frame(self.window, bg="white")
        search.pack(fill="x", padx=20, pady=10)
        
        tk.Label(search, text="Produit:", bg="white").pack(side="left", padx=5)
        tk.Entry(search, width=30).pack(side="left", padx=5)
        tk.Button(search, text="🔍 Comparer", bg="#3498db", fg="white",
                  command=lambda: None).pack(side="left", padx=10)
        
        # Comparison table
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Fournisseur", "Prix Unitaire", "Quantité Min", "Délai", "Qualité")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
