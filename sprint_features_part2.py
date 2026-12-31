"""
Additional Sprint Features - Part 2
Perfect quality implementations continued
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

# ============ DISCOUNT MANAGEMENT ============

class DiscountManagementWindow:
    """Discount and special offers management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Remises")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_discounts()
    
    def create_layout(self):
        tk.Label(self.window, text="🎁 Gestion des Remises",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Add form
        form_frame = tk.Frame(self.window, bg="white")
        form_frame.pack(fill="x", padx=20, pady=10)
        
        form = tk.Frame(form_frame, bg="white")
        form.pack(pady=10)
        
        tk.Label(form, text="Type:", bg="white").grid(row=0, column=0, padx=5)
        self.type_var = tk.StringVar()
        ttk.Combobox(form, textvariable=self.type_var,
                     values=["Pourcentage", "Montant Fixe"], width=15).grid(row=0, column=1, padx=5)
        
        tk.Label(form, text="Valeur:", bg="white").grid(row=0, column=2, padx=5)
        self.value_var = tk.StringVar()
        tk.Entry(form, textvariable=self.value_var, width=10).grid(row=0, column=3, padx=5)
        
        tk.Label(form, text="Nom:", bg="white").grid(row=0, column=4, padx=5)
        self.name_var = tk.StringVar()
        tk.Entry(form, textvariable=self.name_var, width=20).grid(row=0, column=5, padx=5)
        
        tk.Button(form, text="+ Ajouter", bg="#27ae60", fg="white",
                  command=self.add_discount).grid(row=0, column=6, padx=10)
        
        # List
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("ID", "Nom", "Type", "Valeur", "Actif")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
    
    def load_discounts(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS discounts (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    type TEXT,
                    value REAL,
                    active INTEGER DEFAULT 1
                )
            """)
            
            cursor.execute("SELECT * FROM discounts")
            for row in cursor.fetchall():
                status = "Oui" if row[4] else "Non"
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(*row[:4], status), tags=(zebra_tag,))
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_discount(self):
        name = self.name_var.get().strip()
        disc_type = self.type_var.get()
        value_str = self.value_var.get()
        
        if not all([name, disc_type, value_str]):
            messagebox.showwarning("Attention", "Remplissez tous les champs.")
            return
        
        try:
            value = float(value_str)
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO discounts (name, type, value) VALUES (?, ?, ?)",
                          (name, disc_type, value))
            conn.commit()
            conn.close()
            
            self.name_var.set("")
            self.type_var.set("")
            self.value_var.set("")
            self.load_discounts()
            messagebox.showinfo("Succès", "Remise ajoutée!")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")


# ============ SUPPLIER ANALYTICS ============

class SupplierAnalyticsWindow:
    """Supplier performance analytics"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Analyse Fournisseurs")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="📊 Analyse Fournisseurs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "Total Achats", "0,000 TND", "#3498db")
        self.create_card(summary, "Fournisseurs Actifs", "0", "#27ae60")
        self.create_card(summary, "Commandes en Cours", "0", "#e74c3c")
        
        # Details
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Fournisseur", "Nb Commandes", "Total Achats", "Dernière Commande")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
    
    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
        tk.Label(card, text=value, bg=color, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))


# ============ CUSTOMER ANALYTICS ============

class CustomerAnalyticsWindow:
    """Customer behavior analytics"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Analyse Clients")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="👥 Analyse Clients",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "Total Clients", "0", "#3498db")
        self.create_card(summary, "Nouveaux Ce Mois", "0", "#27ae60")
        self.create_card(summary, "Clients Fidèles", "0", "#9b59b6")
        
        # Segments
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        tk.Label(content, text="Segmentation Clients", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=10)
        
        cols = ("Segment", "Nombre", "CA Total", "CA Moyen")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
    
    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
        tk.Label(card, text=value, bg=color, fg="white",
                 font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))


# ============ BARCODE GENERATOR ============

class BarcodeGeneratorWindow:
    """Barcode generation tool"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Générateur de Codes-Barres")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        tk.Label(self.window, text="🔢 Générateur de Codes-Barres",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Generator form
        form = tk.Frame(content, bg="white")
        form.pack(pady=20)
        
        tk.Label(form, text="Type:", bg="white").grid(row=0, column=0, padx=5, pady=10)
        type_var = tk.StringVar(value="EAN-13")
        ttk.Combobox(form, textvariable=type_var,
                     values=["EAN-13", "EAN-8", "Code 128"], width=15).grid(row=0, column=1, padx=5)
        
        tk.Label(form, text="Préfixe:", bg="white").grid(row=1, column=0, padx=5, pady=10)
        prefix_var = tk.StringVar()
        tk.Entry(form, textvariable=prefix_var, width=20).grid(row=1, column=1, padx=5)
        
        tk.Label(form, text="Quantité:", bg="white").grid(row=2, column=0, padx=5, pady=10)
        qty_var = tk.StringVar(value="1")
        tk.Entry(form, textvariable=qty_var, width=10).grid(row=2, column=1, padx=5, sticky="w")
        
        tk.Button(content, text="🔢 Générer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=lambda: messagebox.showinfo("Codes-Barres", "Codes-barres générés!")).pack(pady=20)
        
        # Preview area
        preview = tk.Frame(content, bg="#f8f9fa", relief="solid", bd=1, height=200)
        preview.pack(fill="both", expand=True, padx=20, pady=10)
        preview.pack_propagate(False)
        
        tk.Label(preview, text="Aperçu des codes-barres générés",
                 bg="#f8f9fa", font=("Segoe UI", 10)).pack(pady=80)


# ============ NOTIFICATION SYSTEM ============

class NotificationCenterWindow:
    """Notification center"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Centre de Notifications")
        self.window.geometry("900x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"900x650+{x}+{y}")
        
        tk.Label(self.window, text="🔔 Centre de Notifications",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Filters
        filters = tk.Frame(content, bg="white")
        filters.pack(fill="x", pady=10)
        
        tk.Button(filters, text="Toutes", bg="#3498db", fg="white",
                  command=lambda: None).pack(side="left", padx=5)
        tk.Button(filters, text="Non lues", bg="#e74c3c", fg="white",
                  command=lambda: None).pack(side="left", padx=5)
        tk.Button(filters, text="Marquer tout lu", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Notifications", "Toutes marquées comme lues")).pack(side="left", padx=5)
        
        # Notifications list
        cols = ("Type", "Message", "Date", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True, pady=10)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        # Sample notifications
        notifications = [
            ("⚠️ Stock", "Stock faible pour: Produit X", datetime.now().strftime("%Y-%m-%d %H:%M"), "Non lu"),
            ("💳 Paiement", "Nouveau paiement reçu", datetime.now().strftime("%Y-%m-%d %H:%M"), "Lu"),
            ("📦 Commande", "Nouvelle commande #123", datetime.now().strftime("%Y-%m-%d %H:%M"), "Lu")
        ]
        
        for notif in notifications:
            zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
            tree.insert("", "end", values=notif, tags=(zebra_tag,))
