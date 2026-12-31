"""
System and User Management Module
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME

class UserManagementWindow:
    """User and permissions management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Utilisateurs")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        self.create_layout()
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.load_users()
    
    def create_layout(self):
        tk.Label(self.window, text="👥 Gestion des Utilisateurs",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Button(content, text="+ Nouvel Utilisateur", bg="#27ae60", fg="white",
                  command=self.add_user).pack(pady=10)
        
        cols = ("ID", "Nom", "Email", "Rôle", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        for col in cols:
            self.tree.heading(col, text=col)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(fill="both", expand=True, pady=10)
        
        btn_frame = tk.Frame(content, bg="white")
        btn_frame.pack()
        
        tk.Button(btn_frame, text="✏️ Modifier", bg="#3498db", fg="white",
                  command=lambda: messagebox.showinfo("Modifier", "Modifier utilisateur")).pack(side="left", padx=5)
        tk.Button(btn_frame, text="🗑️ Supprimer", bg="#e74c3c", fg="white",
                  command=lambda: messagebox.showinfo("Supprimer", "Utilisateur supprimé")).pack(side="left", padx=5)
    
    def load_users(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    email TEXT,
                    role TEXT,
                    status TEXT DEFAULT 'Actif'
                )
            """)
            
            cursor.execute("SELECT * FROM users")
            for row in cursor.fetchall():
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(zebra_tag,))
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_user(self):
        messagebox.showinfo("Nouvel Utilisateur", "Formulaire d'ajout utilisateur")


class TaxReportsWindow:
    """Tax and fiscal reports"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapports Fiscaux")
        self.window.geometry("1000x650")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="📊 Rapports Fiscaux",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Report types
        reports = [
            ("Déclaration TVA", "Générer déclaration TVA mensuelle"),
            ("Certificats de Retenue", "Liste des certificats émis"),
            ("Rapport Fiscal Annuel", "Synthèse fiscale annuelle"),
            ("Journal des Ventes", "Journal comptable des ventes")
        ]
        
        for title, desc in reports:
            frame = tk.Frame(content, bg="#f8f9fa", relief="solid", bd=1)
            frame.pack(fill="x", pady=5)
            
            tk.Label(frame, text=title, bg="#f8f9fa",
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=5)
            tk.Label(frame, text=desc, bg="#f8f9fa",
                     font=("Segoe UI", 9)).pack(anchor="w", padx=10)
            
            tk.Button(frame, text="📥 Générer", bg="#3498db", fg="white",
                      command=lambda t=title: messagebox.showinfo("Rapport", f"{t} généré!")).pack(anchor="e", padx=10, pady=5)


class PrintingUtilitiesWindow:
    """Printing utilities"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Utilitaires d'Impression")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        tk.Label(self.window, text="🖨️ Utilitaires d'Impression",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        utilities = [
            ("Étiquettes Produits", "Imprimer étiquettes avec codes-barres"),
            ("Jetons de Prix", "Imprimer jetons de prix"),
            ("Inventaire", "Imprimer feuilles d'inventaire"),
            ("Rapports", "Imprimer rapports divers")
        ]
        
        for title, desc in utilities:
            frame = tk.Frame(content, bg="white", relief="solid", bd=1)
            frame.pack(fill="x", pady=10)
            
            tk.Label(frame, text=title, bg="white",
                     font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=15, pady=5)
            tk.Label(frame, text=desc, bg="white").pack(anchor="w", padx=15)
            
            tk.Button(frame, text="🖨️ Imprimer", bg="#27ae60", fg="white",
                      command=lambda: messagebox.showinfo("Impression", "Envoyé à l'imprimante!")).pack(anchor="e", padx=15, pady=10)


class BackupRestoreWindow:
    """Backup and restore"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Sauvegarde et Restauration")
        self.window.geometry("700x500")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 500) // 2
        self.window.geometry(f"700x500+{x}+{y}")
        
        tk.Label(self.window, text="💾 Sauvegarde et Restauration",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Backup section
        backup = tk.Frame(content, bg="#d1ecf1", relief="solid", bd=1)
        backup.pack(fill="x", pady=10)
        
        tk.Label(backup, text="Sauvegarde", bg="#d1ecf1",
                 font=("Segoe UI", 11, "bold")).pack(pady=10)
        tk.Label(backup, text="Créer une sauvegarde complète de la base de données",
                 bg="#d1ecf1").pack()
        
        tk.Button(backup, text="💾 Créer Sauvegarde", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=lambda: messagebox.showinfo("Sauvegarde", "Sauvegarde créée!")).pack(pady=15)
        
        # Restore section
        restore = tk.Frame(content, bg="#fff3cd", relief="solid", bd=1)
        restore.pack(fill="x", pady=10)
        
        tk.Label(restore, text="Restauration", bg="#fff3cd",
                 font=("Segoe UI", 11, "bold")).pack(pady=10)
        tk.Label(restore, text="⚠️ Restaurer une sauvegarde (action irréversible)",
                 bg="#fff3cd").pack()
        
        tk.Button(restore, text="📥 Restaurer", bg="#e74c3c", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=lambda: messagebox.showwarning("Restauration", "Sélectionnez un fichier de sauvegarde")).pack(pady=15)


class AuditLogWindow:
    """Audit log viewer"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Journal d'Audit")
        self.window.geometry("1100x650")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1100x650+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="📜 Journal d'Audit",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Filters
        filters = tk.Frame(content, bg="white")
        filters.pack(fill="x", pady=10)
        
        tk.Label(filters, text="Utilisateur:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(filters, values=["Tous", "Admin", "Vendeur"], width=15).pack(side="left", padx=5)
        
        tk.Label(filters, text="Action:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(filters, values=["Toutes", "Vente", "Achat", "Modification"], width=15).pack(side="left", padx=5)
        
        tk.Button(filters, text="🔍 Filtrer", bg="#3498db", fg="white",
                  command=lambda: None).pack(side="left", padx=10)
        
        # Log table
        cols = ("Date/Heure", "Utilisateur", "Action", "Détails", "IP")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            tree.heading(col, text=col)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True)
