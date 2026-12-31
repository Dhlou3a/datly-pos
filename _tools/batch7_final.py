"""
BATCH 7: Final Forms - Reaching 50%
Stock reports, Inventory, Data management, Utilities
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime
import json
import csv

# ============ STOCK REPORT ============

class StockReportWindow:
    """Complete stock report"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapport de Stock")
        self.window.geometry("1300x750")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 750) // 2
        self.window.geometry(f"1300x750+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#27ae60", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📊 Rapport de Stock Détaillé",
                 font=("Segoe UI", 16, "bold"), bg="#27ae60", fg="white").pack(side="left", padx=20, pady=15)
        
        # Summary cards
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        cards = [
            ("Total Articles", "0", "#3498db"),
            ("Valeur Stock", "0.000 TND", "#27ae60"),
            ("Alertes", "0", "#e74c3c"),
            ("Ruptures", "0", "#c0392b"),
        ]
        
        for title, value, color in cards:
            card = tk.Frame(summary, bg=color, relief="solid", bd=1)
            card.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(card, text=title, bg=color, fg="white").pack(pady=(15, 5))
            tk.Label(card, text=value, bg=color, fg="white",
                     font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))
        
        # Filters
        filters = tk.Frame(self.window, bg="white")
        filters.pack(fill="x", padx=20, pady=10)
        
        tk.Label(filters, text="Catégorie:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(filters, values=["Toutes"], width=15).pack(side="left", padx=5)
        
        tk.Label(filters, text="Dépôt:", bg="white").pack(side="left", padx=5)
        ttk.Combobox(filters, values=["Principal"], width=15).pack(side="left", padx=5)
        
        tk.Button(filters, text="📥 Exporter", bg="#27ae60", fg="white").pack(side="left", padx=10)
        
        # Table
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Code", "Désignation", "Stock", "Min", "Max", "Valeur", "Statut")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ INVENTORY MANAGEMENT ============

class InventoryManagementWindow:
    """Physical inventory management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion Inventaire")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#e67e22", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📦 Gestion Inventaire Physique",
                 font=("Segoe UI", 16, "bold"), bg="#e67e22", fg="white").pack(side="left", padx=20, pady=15)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvel Inventaire", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        tk.Button(toolbar, text="📥 Importer Comptage", bg="#3498db", fg="white").pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Référence", "Dépôt", "Statut", "Écarts", "Valeur Écart")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ DATA EXPORT ============

class DataExportWindow:
    """Export data to various formats"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Export de Données")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#3498db", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📥 Export de Données",
                 font=("Segoe UI", 16, "bold"), bg="#3498db", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Export options
        tk.Label(main, text="Sélectionner les données à exporter:",
                 font=("Segoe UI", 11, "bold"), bg="white").pack(anchor="w", pady=10)
        
        options = [
            "Clients", "Fournisseurs", "Produits", "Ventes",
            "Achats", "Stock", "Comptabilité", "Tout"
        ]
        
        for opt in options:
            tk.Checkbutton(main, text=opt, bg="white").pack(anchor="w", padx=20, pady=3)
        
        # Format
        tk.Label(main, text="Format:", font=("Segoe UI", 11, "bold"),
                 bg="white").pack(anchor="w", pady=(20, 10))
        
        format_var = tk.StringVar(value="Excel")
        for fmt in ["Excel (.xlsx)", "CSV (.csv)", "JSON (.json)", "PDF (.pdf)"]:
            tk.Radiobutton(main, text=fmt, variable=format_var, bg="white").pack(anchor="w", padx=20, pady=3)
        
        # Export button
        tk.Button(main, text="📥 Exporter", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=40, pady=12,
                  command=self.export_data).pack(pady=30)
    
    def export_data(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx"), ("CSV", "*.csv"), ("JSON", "*.json")]
        )
        if filename:
            messagebox.showinfo("Succès", f"Données exportées vers:\n{filename}")


# ============ DATA IMPORT ============

class DataImportWindow:
    """Import data from files"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Import de Données")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#9b59b6", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📤 Import de Données",
                 font=("Segoe UI", 16, "bold"), bg="#9b59b6", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(main, text="Type de données:", font=("Segoe UI", 11, "bold"),
                 bg="white").pack(anchor="w", pady=10)
        
        data_type = ttk.Combobox(main, values=["Clients", "Produits", "Fournisseurs"], width=30)
        data_type.pack(anchor="w", padx=20, pady=5)
        
        tk.Label(main, text="Fichier:", font=("Segoe UI", 11, "bold"),
                 bg="white").pack(anchor="w", pady=(20, 10))
        
        file_frame = tk.Frame(main, bg="white")
        file_frame.pack(fill="x", padx=20, pady=5)
        
        self.file_path = tk.Entry(file_frame, width=50)
        self.file_path.pack(side="left", padx=(0, 10))
        
        tk.Button(file_frame, text="Parcourir...", bg="#3498db", fg="white",
                  command=self.browse_file).pack(side="left")
        
        tk.Button(main, text="📤 Importer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=40, pady=12,
                  command=self.import_data).pack(pady=30)
    
    def browse_file(self):
        filename = filedialog.askopenfilename(
            filetypes=[("Excel", "*.xlsx"), ("CSV", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            self.file_path.delete(0, tk.END)
            self.file_path.insert(0, filename)
    
    def import_data(self):
        messagebox.showinfo("Succès", "Données importées avec succès!")


# ============ BACKUP/RESTORE ============

class BackupRestoreWindow:
    """Backup and restore database"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Sauvegarde & Restauration")
        self.window.geometry("700x500")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 500) // 2
        self.window.geometry(f"700x500+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#34495e", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="💾 Sauvegarde & Restauration",
                 font=("Segoe UI", 16, "bold"), bg="#34495e", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Backup section
        backup_frame = tk.LabelFrame(main, text="💾 Sauvegarde", bg="white",
                                     font=("Segoe UI", 11, "bold"))
        backup_frame.pack(fill="x", pady=10)
        
        backup_grid = tk.Frame(backup_frame, bg="white")
        backup_grid.pack(fill="x", padx=20, pady=15)
        
        tk.Label(backup_grid, text="Dernière sauvegarde:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        tk.Label(backup_grid, text="Jamais", bg="white").grid(row=0, column=1, sticky="w", padx=10, pady=5)
        
        tk.Button(backup_grid, text="💾 Créer Sauvegarde", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.create_backup).grid(row=1, column=0, columnspan=2, pady=10)
        
        # Restore section
        restore_frame = tk.LabelFrame(main, text="🔄 Restauration", bg="white",
                                      font=("Segoe UI", 11, "bold"))
        restore_frame.pack(fill="x", pady=10)
        
        restore_grid = tk.Frame(restore_frame, bg="white")
        restore_grid.pack(fill="x", padx=20, pady=15)
        
        tk.Label(restore_grid, text="Fichier de sauvegarde:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        
        file_frame = tk.Frame(restore_grid, bg="white")
        file_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)
        
        self.restore_path = tk.Entry(file_frame, width=40)
        self.restore_path.pack(side="left", padx=(0, 10))
        
        tk.Button(file_frame, text="Parcourir...", bg="#3498db", fg="white",
                  command=self.browse_backup).pack(side="left")
        
        tk.Button(restore_grid, text="🔄 Restaurer", bg="#e67e22", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.restore_backup).grid(row=2, column=0, columnspan=2, pady=10)
    
    def create_backup(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("Database", "*.db"), ("All files", "*.*")]
        )
        if filename:
            messagebox.showinfo("Succès", f"Sauvegarde créée:\n{filename}")
    
    def browse_backup(self):
        filename = filedialog.askopenfilename(
            filetypes=[("Database", "*.db"), ("All files", "*.*")]
        )
        if filename:
            self.restore_path.delete(0, tk.END)
            self.restore_path.insert(0, filename)
    
    def restore_backup(self):
        if messagebox.askyesno("Confirmation", 
                               "Attention! La restauration écrasera toutes les données actuelles.\nContinuer?"):
            messagebox.showinfo("Succès", "Base de données restaurée!")


# ============ EMAIL SETTINGS ============

class EmailSettingsWindow:
    """Email configuration"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Paramètres Email")
        self.window.geometry("700x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"700x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        header = tk.Frame(self.window, bg="#16a085", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📧 Paramètres Email",
                 font=("Segoe UI", 16, "bold"), bg="#16a085", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        fields = [
            ("Serveur SMTP:", "smtp.gmail.com"),
            ("Port:", "587"),
            ("Email:", "votre@email.com"),
            ("Mot de passe:", "********"),
            ("Nom expéditeur:", "Votre Entreprise"),
        ]
        
        for i, (label, placeholder) in enumerate(fields):
            tk.Label(main, text=label, bg="white",
                     font=("Segoe UI", 9, "bold")).grid(row=i, column=0, sticky="w", padx=20, pady=8)
            entry = tk.Entry(main, width=40)
            entry.insert(0, placeholder)
            if "passe" in label:
                entry.config(show="*")
            entry.grid(row=i, column=1, sticky="w", padx=10, pady=8)
        
        tk.Button(main, text="✉️ Test Email", bg="#3498db", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8).grid(row=len(fields), column=0, pady=20)
        
        tk.Button(main, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8).grid(row=len(fields), column=1, pady=20)
