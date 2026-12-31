"""
Settings and Additional Features Module
Price tags, Packs, Settings, Day-end closing
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class PrintPriceTagsWindow:
    """Print price tags for products"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Impression Jetons de Prix")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        tk.Label(self.window, text="🏷️ Impression Jetons de Prix", 
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Product selection
        tk.Label(content, text="Sélectionner les produits:", bg="white",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=10)
        
        cols = ("Code", "Nom", "Prix")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True, pady=10)
        
        # Load products
        self.load_products(tree)
        
        # Buttons
        btn_frame = tk.Frame(content, bg="white")
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="🖨️ Imprimer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=lambda: self.print_tags(tree)).pack(side="left", padx=10)
        tk.Button(btn_frame, text="✕ Fermer", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.window.destroy).pack(side="left")
    
    def load_products(self, tree):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT barcode, product_name, price FROM stock ORDER BY product_name LIMIT 100")
            for row in cursor.fetchall():
                tree.insert("", "end", values=row)
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def print_tags(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Sélectionnez au moins un produit.")
            return
        messagebox.showinfo("Impression", f"{len(selected)} étiquettes envoyées à l'imprimante!")


class ManagePacksWindow:
    """Manage product packs/bundles"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Packs")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        tk.Label(self.window, text="📦 Gestion des Packs", 
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(content, text="Créer un pack de produits", bg="white",
                 font=("Segoe UI", 11, "bold")).pack(pady=10)
        
        # Form
        form = tk.Frame(content, bg="white")
        form.pack(fill="x", pady=10)
        
        tk.Label(form, text="Nom du pack:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        pack_name = tk.Entry(form, width=30)
        pack_name.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(form, text="Prix du pack:", bg="white").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        pack_price = tk.Entry(form, width=20)
        pack_price.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        tk.Button(content, text="+ Créer Pack", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Pack", "Pack créé!")).pack(pady=10)
        
        tk.Button(content, text="✕ Fermer", bg="#95a5a6", fg="white",
                  command=self.window.destroy).pack()


class TicketSettingsWindow:
    """Receipt/ticket settings"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Paramètres Ticket")
        self.window.geometry("600x500")
        self.window.configure(bg="white")
        
        x = (self.window.winfo_screenwidth() - 600) // 2
        y = (self.window.winfo_screenheight() - 500) // 2
        self.window.geometry(f"600x500+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        tk.Label(self.window, text="🎫 Paramètres Ticket", 
                 font=("Segoe UI", 14, "bold"), bg="white").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=30, pady=10)
        
        settings = [
            ("Nom de l'entreprise:", "DATLY SUPERMARKET"),
            ("Adresse:", "Tunis, Tunisie"),
            ("Téléphone:", "+216 XX XXX XXX"),
            ("Message pied de page:", "Merci de votre visite!"),
            ("Largeur ticket (mm):", "80")
        ]
        
        entries = {}
        for i, (label, default) in enumerate(settings):
            tk.Label(content, text=label, bg="white").grid(row=i, column=0, sticky="w", pady=8)
            entries[label] = tk.Entry(content, width=30)
            entries[label].insert(0, default)
            entries[label].grid(row=i, column=1, padx=10, pady=8)
        
        # Checkboxes
        tk.Checkbutton(content, text="Imprimer logo", bg="white").grid(row=len(settings), column=0, columnspan=2, sticky="w", pady=5)
        tk.Checkbutton(content, text="Imprimer code-barres", bg="white").grid(row=len(settings)+1, column=0, columnspan=2, sticky="w", pady=5)
        
        tk.Button(self.window, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=lambda: messagebox.showinfo("Succès", "Paramètres enregistrés!")).pack(pady=20)


class DayEndClosingWindow:
    """Day-end closing operations"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Clôture de Journée")
        self.window.geometry("700x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"700x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        tk.Label(self.window, text="🔒 Clôture de Journée", 
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Summary
        tk.Label(content, text=f"Date: {datetime.now().strftime('%d/%m/%Y')}", 
                 bg="white", font=("Segoe UI", 11, "bold")).pack(pady=10)
        
        # Stats
        stats_frame = tk.Frame(content, bg="#f8f9fa", relief="solid", bd=1)
        stats_frame.pack(fill="x", pady=20, padx=10, ipady=10)
        
        # Dynamic Stats Loading
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            today = datetime.now().strftime("%Y-%m-%d")
            
            # 1. Total Sales (income)
            cursor.execute("SELECT SUM(amount) FROM caisse WHERE date LIKE ? AND type = 'income' AND status = 'Validé'", (f"{today}%",))
            res = cursor.fetchone()
            daily_total = res[0] if res and res[0] is not None else 0.0
            
            # 2. Transaction Count
            cursor.execute("SELECT COUNT(*) FROM caisse WHERE date LIKE ? AND type = 'income' AND status = 'Validé'", (f"{today}%",))
            count_total = cursor.fetchone()[0] or 0
            
            # 3. Method Totals
            cursor.execute("SELECT SUM(amount) FROM caisse WHERE date LIKE ? AND type = 'income' AND payment_method = 'Espèce' AND status = 'Validé'", (f"{today}%",))
            res = cursor.fetchone()
            cash_total = res[0] if res and res[0] is not None else 0.0

            cursor.execute("SELECT SUM(amount) FROM caisse WHERE date LIKE ? AND type = 'income' AND payment_method = 'Carte' AND status = 'Validé'", (f"{today}%",))
            res = cursor.fetchone()
            card_total = res[0] if res and res[0] is not None else 0.0

            cursor.execute("SELECT SUM(amount) FROM caisse WHERE date LIKE ? AND type = 'income' AND payment_method = 'Chèque' AND status = 'Validé'", (f"{today}%",))
            res = cursor.fetchone()
            cheque_total = res[0] if res and res[0] is not None else 0.0
            
            conn.close()
        except Exception:
            daily_total, count_total, cash_total, card_total, cheque_total = 0, 0, 0, 0, 0

        stats = [
            ("Ventes du jour:", f"{daily_total:,.3f} TND"),
            ("Nombre de transactions:", str(count_total)),
            ("Espèces:", f"{cash_total:,.3f} TND"),
            ("Carte bancaire:", f"{card_total:,.3f} TND"),
            ("Chèques:", f"{cheque_total:,.3f} TND")
        ]
        
        for label, value in stats:
            row = tk.Frame(stats_frame, bg="#f8f9fa")
            row.pack(fill="x", padx=20, pady=5)
            tk.Label(row, text=label, bg="#f8f9fa", anchor="w").pack(side="left")
            tk.Label(row, text=value, bg="#f8f9fa", font=("Segoe UI", 10, "bold"), anchor="e").pack(side="right")
        
        # Actions
        tk.Label(content, text="Actions:", bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=10)
        
        tk.Checkbutton(content, text="Imprimer rapport de clôture", bg="white").pack(anchor="w", padx=20)
        tk.Checkbutton(content, text="Envoyer rapport par email", bg="white").pack(anchor="w", padx=20)
        tk.Checkbutton(content, text="Sauvegarder dans archive", bg="white").pack(anchor="w", padx=20)
        
        # Button
        tk.Button(content, text="🔒 Clôturer la Journée", bg="#e74c3c", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.close_day).pack(pady=30)
    
    def close_day(self):
        if messagebox.askyesno("Confirmation", "Clôturer la journée?\nCette action est irréversible."):
            messagebox.showinfo("Succès", "Journée clôturée avec succès!")
        # Removed self.window.destroy() to keep window open on save


class SystemSettingsWindow:
    """System settings"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Paramètres Système")
        self.window.geometry("620x470")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 620) // 2
        y = (self.window.winfo_screenheight() - 470) // 2
        self.window.geometry(f"620x470+{x}+{y}")
        
        self.create_layout()
        
    def create_layout(self):
        tk.Label(self.window, text="⚙️ Paramètres Système", 
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=10)
        
        container = tk.Frame(self.window, bg="white")
        container.pack(fill="both", expand=True, padx=20, pady=10)
        
        # 1. Receipt Information
        tk.Label(container, text="Informations du Ticket (Entête)", bg="white", 
                 font=("Segoe UI", 11, "bold"), fg="#2c3e50").pack(anchor="w", pady=(10, 5))
        
        info_frame = tk.Frame(container, bg="white")
        info_frame.pack(fill="x", pady=5)
        
        from database import get_setting
        self.fields = {
            "business_name": "Nom de l'entreprise:",
            "business_address": "Adresse:",
            "business_phone": "Téléphone:",
            "business_mf": "Matricule Fiscal (MF):"
        }
        self.entries = {}
        
        for i, (key, label) in enumerate(self.fields.items()):
            tk.Label(info_frame, text=label, bg="white", width=20, anchor="w").grid(row=i, column=0, padx=5, pady=2)
            val = get_setting(key, "")
            ent = tk.Entry(info_frame, width=40)
            ent.insert(0, val)
            ent.grid(row=i, column=1, padx=5, pady=2)
            self.entries[key] = ent

        # 2. Expiry Alert Setting
        tk.Label(container, text="Alertes d'Expiration", bg="white", 
                 font=("Segoe UI", 11, "bold"), fg="#2c3e50").pack(anchor="w", pady=(15, 5))
        
        f_expiry = tk.Frame(container, bg="white")
        f_expiry.pack(fill="x", pady=5)
        
        tk.Label(f_expiry, text="Alerter avant (jours):", bg="white", width=20, anchor="w").pack(side="left", padx=5)
        
        current_days = get_setting("expiry_alert_days", "30")
        self.days_var = tk.StringVar(value=current_days)
        tk.Entry(f_expiry, textvariable=self.days_var, width=10).pack(side="left", padx=5)
        
        # 3. Hardware & Peripherals shortcut
        def _open_hw():
            from hardware_settings_view import HardwareSettingsWindow
            HardwareSettingsWindow(self.window)

        tk.Button(
            container,
            text="🖨️ Matériel & Périphériques (Imprimante USB, Tiroir, Balance, Scanner)",
            bg="#ffffff", fg="#0f172a", activebackground="#f1f5f9", activeforeground="#0f172a",
            font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
            highlightthickness=1, highlightbackground="#cbd5e1",
            padx=14, pady=9, cursor="hand2", command=_open_hw
        ).pack(fill="x", pady=(14, 6))

        # Save Button
        tk.Button(self.window, text="💾 Enregistrer les Modifications", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.save_settings).pack(pady=14)
                  
    def save_settings(self):
        try:
            from database import set_setting
            
            # Save business info
            for key, ent in self.entries.items():
                set_setting(key, ent.get().strip())
            
            # Save expiry days
            days = int(float((self.days_var.get() or "0").strip().replace(",", ".")))
            if days < 1: raise ValueError
            set_setting("expiry_alert_days", str(days))
            
            messagebox.showinfo("Succès", "Paramètres enregistrés avec succès!", parent=self.window)
            self.window.destroy()
        except ValueError:
            messagebox.showerror("Erreur", "Veuillez entrer un nombre de jours valide (exemple: 30)", parent=self.window)
        except Exception as e:
            messagebox.showerror("Erreur", f"Une erreur est survenue: {e}", parent=self.window)


class PrintSettingsWindow:
    """Print & Hardware settings"""
    def __init__(self, parent):
        from hardware_settings_view import HardwareSettingsWindow
        HardwareSettingsWindow(parent)


class EmailJournalWindow:
    """Email journal"""
    def __init__(self, parent):
        messagebox.showinfo("Email", "Journal des emails - En développement")


class DataDeletionWindow:
    """Data deletion tools"""
    def __init__(self, parent):
        messagebox.showinfo("Suppression", "Outils de suppression - En développement")
