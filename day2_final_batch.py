"""
Day 2 Final Batch - Completing More Features
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
from table_styling import apply_global_style, apply_zebra_tags

# ============ SUBSCRIPTION MANAGEMENT ============

class SubscriptionManagementWindow:
    """Recurring subscription management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Abonnements")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
        self.load_subscriptions()
    
    def create_layout(self):
        tk.Label(self.window, text="🔄 Gestion des Abonnements",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvel Abonnement", bg="#27ae60", fg="white",
                  command=self.add_subscription).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Client", "Service", "Montant", "Fréquence", "Prochain Paiement", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)
        apply_zebra_tags(self.tree)
    
    def load_subscriptions(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS subscriptions (
                    id INTEGER PRIMARY KEY,
                    client_name TEXT,
                    service TEXT,
                    amount REAL,
                    frequency TEXT,
                    next_payment TEXT,
                    status TEXT DEFAULT 'Actif'
                )
            """)
            
            cursor.execute("SELECT client_name, service, amount, frequency, next_payment, status FROM subscriptions")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_subscription(self):
        messagebox.showinfo("Abonnement", "Formulaire d'abonnement")


# ============ TASK MANAGEMENT ============

class TaskManagementWindow:
    """Task and to-do management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Tâches")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        self.create_layout()
        self.load_tasks()
    
    def create_layout(self):
        tk.Label(self.window, text="✓ Gestion des Tâches",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Tâche", bg="#27ae60", fg="white",
                  command=self.add_task).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Tâche", "Assigné à", "Priorité", "Échéance", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)
        apply_zebra_tags(self.tree)
    
    def load_tasks(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY,
                    title TEXT,
                    assigned_to TEXT,
                    priority TEXT,
                    due_date TEXT,
                    status TEXT DEFAULT 'En cours'
                )
            """)
            
            cursor.execute("SELECT title, assigned_to, priority, due_date, status FROM tasks")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row)
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_task(self):
        messagebox.showinfo("Tâche", "Formulaire de tâche")


# ============ DOCUMENT TEMPLATES ============

class DocumentTemplatesWindow:
    """Document template management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Modèles de Documents")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        tk.Label(self.window, text="📄 Modèles de Documents",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        templates = [
            ("Facture Standard", "Modèle de facture par défaut"),
            ("Devis Commercial", "Modèle de devis"),
            ("Bon de Livraison", "Modèle de bon de livraison"),
            ("Reçu de Paiement", "Modèle de reçu"),
            ("Contrat Client", "Modèle de contrat")
        ]
        
        for title, desc in templates:
            frame = tk.Frame(content, bg="white", relief="solid", bd=1)
            frame.pack(fill="x", pady=5)
            
            tk.Label(frame, text=title, bg="white",
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=15, pady=5)
            tk.Label(frame, text=desc, bg="white").pack(anchor="w", padx=15)
            
            btn_frame = tk.Frame(frame, bg="white")
            btn_frame.pack(anchor="e", padx=15, pady=10)
            
            tk.Button(btn_frame, text="✏️ Modifier", bg="#3498db", fg="white",
                      command=lambda: messagebox.showinfo("Modèle", "Éditeur de modèle")).pack(side="left", padx=5)
            tk.Button(btn_frame, text="👁️ Aperçu", bg="#95a5a6", fg="white",
                      command=lambda: messagebox.showinfo("Aperçu", "Aperçu du modèle")).pack(side="left")


# ============ QUALITY CONTROL ============

class QualityControlWindow:
    """Quality control and inspection"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Contrôle Qualité")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="✓ Contrôle Qualité",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Inspection", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Inspection", "Formulaire d'inspection")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Produit", "Lot", "Inspecteur", "Résultat", "Actions")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ SHIPPING INTEGRATION ============

class ShippingIntegrationWindow:
    """Shipping and logistics integration"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Intégration Livraison")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        tk.Label(self.window, text="🚚 Intégration Livraison",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Shipping providers
        providers = tk.Frame(self.window, bg="white")
        providers.pack(fill="x", padx=20, pady=10)
        
        tk.Label(providers, text="Transporteurs Configurés:", bg="white",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=5)
        
        for provider in ["Standard", "Express", "Interne", "Autre"]:
            frame = tk.Frame(providers, bg="#f8f9fa", relief="solid", bd=1)
            frame.pack(fill="x", pady=3)
            
            tk.Label(frame, text=provider, bg="#f8f9fa").pack(side="left", padx=15, pady=8)
            tk.Button(frame, text="⚙️ Configurer", bg="#3498db", fg="white",
                      command=lambda: messagebox.showinfo("Config", "Configuration transporteur")).pack(side="right", padx=15)
        
        # Shipments
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N° Suivi", "Client", "Transporteur", "Statut", "Date Envoi")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)
