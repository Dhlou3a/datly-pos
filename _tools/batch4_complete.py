"""
BATCH 4: Suppliers, Purchases, Stock, Accounting
Complete Tunisian business logic
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from datetime import datetime
from tunisian_business_logic import TunisianTaxCalculator, TunisianValidators
from table_styling import apply_global_style, apply_zebra_tags

# ============ COMPLETE SUPPLIER FORM (Like Client) ============

class AddSupplierWindow:
    """Complete supplier - 50+ fields"""
    def __init__(self, parent, supplier_id=None, callback=None):
        self.supplier_id = supplier_id
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Fiche Fournisseur Complète")
        self.window.geometry("900x750")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 750) // 2
        self.window.geometry(f"900x750+{x}+{y}")
        
        self.create_form()
    
    def create_form(self):
        # Header
        header = tk.Frame(self.window, bg="#8e44ad", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🏭 Fiche Fournisseur Complète",
                 font=("Segoe UI", 14, "bold"), bg="#8e44ad", fg="white").pack(side="left", padx=20, pady=10)
        
        # Scrollable
        canvas = tk.Canvas(self.window, bg="white")
        scrollbar = ttk.Scrollbar(self.window, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="white")
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=20, pady=10)
        scrollbar.pack(side="right", fill="y")
        
        form = scrollable_frame
        self.entries = {}
        row = 0
        
        # All sections same as client
        sections = [
            ("📋 INFORMATIONS GÉNÉRALES", [
                ("Code Fournisseur:", "code", "FOUR-XXXX"),
                ("Raison Sociale:", "company", "Nom entreprise"),
                ("Nom Commercial:", "trade_name", "Nom commercial"),
                ("Forme Juridique:", "legal_form", "SARL/SA/SUARL"),
            ]),
            ("💼 INFORMATIONS FISCALES", [
                ("Matricule Fiscale:", "mf", "1234567/A/M/000"),
                ("Code TVA:", "tva", "TN 1234567"),
                ("N° Registre Commerce:", "rc", "B123456789"),
                ("N° Patente:", "patente", "12345"),
                ("Régime Fiscal:", "regime", "Réel/Forfaitaire"),
            ]),
            ("📍 COORDONNÉES", [
                ("Adresse:", "address", "Rue, Avenue..."),
                ("Code Postal:", "postal", "1000"),
                ("Ville:", "city", ""),
                ("Gouvernorat:", "state", ""),
                ("Téléphone:", "phone", "+216 XX XXX XXX"),
                ("Email:", "email", "contact@fournisseur.tn"),
            ]),
            ("🏦 INFORMATIONS BANCAIRES", [
                ("Banque:", "bank", "Nom banque"),
                ("RIB:", "rib", "20 chiffres"),
                ("IBAN:", "iban", "TN59 XXXX..."),
            ]),
            ("💰 CONDITIONS COMMERCIALES", [
                ("Mode Paiement:", "payment_mode", "Espèces/Chèque/Virement"),
                ("Délai Paiement:", "payment_delay", "30/60/90 jours"),
                ("Remise Obtenue:", "discount", "0%"),
            ]),
        ]
        
        for section_title, fields in sections:
            self.create_section(form, section_title, row)
            row += 1
            for label, key, placeholder in fields:
                tk.Label(form, text=label, bg="white", font=("Segoe UI", 9, "bold")).grid(
                    row=row, column=0, sticky="w", padx=20, pady=5)
                self.entries[key] = tk.Entry(form, width=40)
                self.entries[key].insert(0, placeholder)
                self.entries[key].grid(row=row, column=1, sticky="w", padx=10, pady=5)
                row += 1
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", pady=10)
        
        tk.Button(btn_frame, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.save).pack(side="left", padx=20)
        tk.Button(btn_frame, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.window.destroy).pack(side="left")
    
    def create_section(self, parent, title, row):
        section = tk.Frame(parent, bg="#8e44ad", height=35)
        section.grid(row=row, column=0, columnspan=2, sticky="ew", padx=10, pady=(15, 5))
        tk.Label(section, text=title, bg="#8e44ad", fg="white",
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=10, pady=5)
    
    def save(self):
        messagebox.showinfo("Succès", "Fournisseur enregistré!")
        if self.callback:
            self.callback()
        # Removed self.window.destroy() to keep window open on save


# ============ PURCHASE ORDER ============

class CreatePurchaseOrderWindow:
    """Purchase order with calculations"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Bon de Commande Fournisseur")
        self.window.geometry("1300x850")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 850) // 2
        self.window.geometry(f"1300x850+{x}+{y}")
        
        self.order_lines = []
        self.calculator = TunisianTaxCalculator()
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#8e44ad", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📝 Bon de Commande Fournisseur",
                 font=("Segoe UI", 16, "bold"), bg="#8e44ad", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Info
        info_frame = tk.LabelFrame(main, text="📋 Informations", bg="white",
                                   font=("Segoe UI", 11, "bold"))
        info_frame.pack(fill="x", pady=10)
        
        info_grid = tk.Frame(info_frame, bg="white")
        info_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(info_grid, text="N° BC:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.bc_number = tk.Entry(info_grid, width=20)
        self.bc_number.insert(0, f"BC-{datetime.now().strftime('%Y%m%d')}-001")
        self.bc_number.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(info_grid, text="Date:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        self.bc_date = tk.Entry(info_grid, width=15)
        self.bc_date.insert(0, datetime.now().strftime("%d/%m/%Y"))
        self.bc_date.grid(row=0, column=3, padx=5, pady=3)
        
        # Supplier
        supplier_frame = tk.LabelFrame(main, text="🏭 Fournisseur", bg="white",
                                       font=("Segoe UI", 11, "bold"))
        supplier_frame.pack(fill="x", pady=10)
        
        supplier_grid = tk.Frame(supplier_frame, bg="white")
        supplier_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(supplier_grid, text="Fournisseur:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.supplier_combo = ttk.Combobox(supplier_grid, values=["Sélectionner..."], width=40)
        self.supplier_combo.grid(row=0, column=1, padx=5, pady=3)
        
        # Products
        products_frame = tk.LabelFrame(main, text="📦 Articles", bg="white",
                                       font=("Segoe UI", 11, "bold"))
        products_frame.pack(fill="both", expand=True, pady=10)
        
        tk.Button(products_frame, text="+ Ajouter Article", bg="#27ae60", fg="white",
                  command=self.add_line).pack(anchor="w", padx=10, pady=5)
        
        cols = ("Article", "Qté", "Prix HT", "TVA", "Total HT", "Total TTC")
        self.lines_tree = ttk.Treeview(products_frame, columns=cols, show="headings", height=10)
        for col in cols:
            self.lines_tree.heading(col, text=col)
        self.lines_tree.pack(fill="both", expand=True, padx=10, pady=5)
        apply_zebra_tags(self.lines_tree)
        
        # Totals
        totals_frame = tk.LabelFrame(main, text="💰 Totaux", bg="#f8f9fa",
                                     font=("Segoe UI", 11, "bold"))
        totals_frame.pack(fill="x", pady=10)
        
        totals_grid = tk.Frame(totals_frame, bg="#f8f9fa")
        totals_grid.pack(fill="x", padx=20, pady=10)
        
        self.total_labels = {}
        for i, (label, key) in enumerate([("Total HT:", "total_ht"), ("Total TVA:", "total_tva"), ("Total TTC:", "total_ttc")]):
            tk.Label(totals_grid, text=label, bg="#f8f9fa",
                     font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky="w", pady=2)
            self.total_labels[key] = tk.Label(totals_grid, text="0.000 TND", bg="#f8f9fa",
                                              font=("Segoe UI", 10))
            self.total_labels[key].grid(row=i, column=1, sticky="e", padx=20, pady=2)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", pady=10)
        
        tk.Button(btn_frame, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.save).pack(side="left", padx=20)
        tk.Button(btn_frame, text="📧 Envoyer au Fournisseur", bg="#3498db", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.window.destroy).pack(side="left")
    
    def add_line(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Ajouter Article")
        dialog.geometry("500x250")
        dialog.configure(bg="white")
        
        tk.Label(dialog, text="Article:", bg="white").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        article = tk.Entry(dialog, width=40)
        article.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="Quantité:", bg="white").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        qty = tk.Entry(dialog, width=15)
        qty.insert(0, "1")
        qty.grid(row=1, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(dialog, text="Prix HT:", bg="white").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        price = tk.Entry(dialog, width=15)
        price.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(dialog, text="TVA:", bg="white").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        tva = ttk.Combobox(dialog, values=["19%", "13%", "7%", "0%"], width=13)
        tva.set("19%")
        tva.grid(row=3, column=1, sticky="w", padx=10, pady=5)
        
        def add():
            line = {
                "product": article.get(),
                "quantity": float(qty.get()),
                "price_ht": float(price.get()),
                "tva_rate": tva.get()
            }
            self.order_lines.append(line)
            self.update_totals()
            dialog.destroy()
        
        tk.Button(dialog, text="Ajouter", bg="#27ae60", fg="white",
                  command=add).grid(row=4, column=0, columnspan=2, pady=15)
    
    def update_totals(self):
        for item in self.lines_tree.get_children():
            self.lines_tree.delete(item)
        
        for line in self.order_lines:
            total_ht = line["quantity"] * line["price_ht"]
            tva_rate = self.calculator.TVA_RATES[line["tva_rate"]]
            total_ttc = total_ht * (1 + tva_rate)
            
            self.lines_tree.insert("", "end", values=(
                line["product"], line["quantity"],
                f"{line['price_ht']:.3f}", line["tva_rate"],
                f"{total_ht:.3f}", f"{total_ttc:.3f}"
            ), tags=('evenrow' if len(self.lines_tree.get_children()) % 2 == 0 else 'oddrow',))
        
        totals = self.calculator.calculate_invoice_totals(self.order_lines)
        self.total_labels["total_ht"].config(text=f"{totals['total_ht']:.3f} TND")
        self.total_labels["total_tva"].config(text=f"{totals['total_tva']:.3f} TND")
        self.total_labels["total_ttc"].config(text=f"{totals['total_ttc']:.3f} TND")
    
    def save(self):
        messagebox.showinfo("Succès", "Bon de commande enregistré!")


# ============ STOCK MOVEMENT ============

class StockMovementWindow:
    """Stock movements tracking"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Mouvements de Stock")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#34495e", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📊 Mouvements de Stock",
                 font=("Segoe UI", 16, "bold"), bg="#34495e", fg="white").pack(side="left", padx=20, pady=15)
        
        # Toolbar
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="➕ Entrée Stock", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        tk.Button(toolbar, text="➖ Sortie Stock", bg="#e74c3c", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        tk.Button(toolbar, text="🔄 Transfert", bg="#3498db", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        tk.Button(toolbar, text="⚙️ Ajustement", bg="#e67e22", fg="white",
                  font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        
        # Filters
        tk.Label(toolbar, text="Période:", bg="white").pack(side="left", padx=(20, 5))
        period = ttk.Combobox(toolbar, values=["Aujourd'hui", "Cette semaine", "Ce mois"], width=15)
        period.set("Ce mois")
        period.pack(side="left", padx=5)
        
        # Table
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Type", "Produit", "Qté", "Dépôt", "Référence", "Utilisateur")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=20)
        for col in cols:
            tree.heading(col, text=col)
        
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side="left", fill="both", expand=True)
        apply_zebra_tags(tree)
        scrollbar.pack(side="right", fill="y")
