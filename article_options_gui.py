import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection

class ProductOptionsWindow:
    def __init__(self, parent, selected_items=None, callback=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Options par Sélection")
        self.window.geometry("600x500")
        self.window.configure(bg="#f5f6fa")
        
        # selected_items should be a list of identifiers (e.g., barcodes or IDs)
        self.selected_items = selected_items or []
        self.callback = callback
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        # Center window
        self.window.update_idletasks()
        w, h = 600, 500
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        self.create_layout()
        
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#2c3e50", height=60)
        header.pack(fill="x")
        
        tk.Label(header, text="⚙️ Options Avancées", font=("Segoe UI", 14, "bold"), 
                 bg="#2c3e50", fg="white").pack(side="left", padx=20, pady=15)
                 
        count_text = f"{len(self.selected_items)} articles sélectionnés" if self.selected_items else "Aucune sélection"
        tk.Label(header, text=count_text, 
                 font=("Segoe UI", 10, "italic"), bg="#2c3e50", fg="#bdc3c7").pack(side="right", padx=20)

        # Content
        content = tk.Frame(self.window, bg="#f5f6fa", padx=20, pady=20)
        content.pack(fill="both", expand=True)
        
        # 1. Price Updates
        lf_prices = tk.LabelFrame(content, text="💰 Mise à jour des Prix", font=("Segoe UI", 10, "bold"), 
                                 bg="#f5f6fa", fg="#2980b9", padx=10, pady=10)
        lf_prices.pack(fill="x", pady=5)
        
        tk.Label(lf_prices, text="Action:", bg="#f5f6fa", font=("Segoe UI", 9)).grid(row=0, column=0, padx=5, sticky="w")
        self.price_action = ttk.Combobox(lf_prices, values=["Augmenter %", "Diminuer %", "Augmenter Montant", "Diminuer Montant"], state="readonly", width=18)
        self.price_action.grid(row=0, column=1, padx=5)
        self.price_action.current(0)
        
        tk.Label(lf_prices, text="Valeur:", bg="#f5f6fa", font=("Segoe UI", 9)).grid(row=0, column=2, padx=5, sticky="w")
        self.price_val = tk.Entry(lf_prices, width=10)
        self.price_val.grid(row=0, column=3, padx=5)
        
        tk.Button(lf_prices, text="Appliquer", bg="#2980b9", fg="white", relief="flat", font=("Segoe UI", 9, "bold"),
                 command=self.apply_price_change).grid(row=0, column=4, padx=15)
                 
        # 2. Categorization
        lf_cat = tk.LabelFrame(content, text="📂 Re-Catégorisation", font=("Segoe UI", 10, "bold"), 
                              bg="#f5f6fa", fg="#d35400", padx=10, pady=10)
        lf_cat.pack(fill="x", pady=10)
        
        tk.Label(lf_cat, text="Nouvelle Catégorie:", bg="#f5f6fa", font=("Segoe UI", 9)).pack(side="left", padx=5)
        self.cat_cb = ttk.Combobox(lf_cat, width=25)
        self.cat_cb.pack(side="left", padx=5)
        self.load_categories()
        
        tk.Button(lf_cat, text="Déplacer", bg="#d35400", fg="white", relief="flat", font=("Segoe UI", 9, "bold"),
                 command=self.apply_cat_change).pack(side="left", padx=15)

        # 3. Status / Archiving
        lf_status = tk.LabelFrame(content, text="📦 Archivage / Statut", font=("Segoe UI", 10, "bold"), 
                                 bg="#f5f6fa", fg="#7f8c8d", padx=10, pady=10)
        lf_status.pack(fill="x", pady=5)
        
        tk.Button(lf_status, text="Désactiver / Archiver", bg="#95a5a6", fg="white", relief="flat", font=("Segoe UI", 9),
                 command=lambda: self.toggle_status("inactive")).pack(side="left", padx=5)
                 
        tk.Button(lf_status, text="Activer", bg="#27ae60", fg="white", relief="flat", font=("Segoe UI", 9),
                 command=lambda: self.toggle_status("active")).pack(side="left", padx=5)
                 
        # 4. Printing
        lf_print = tk.LabelFrame(content, text="🖨️ Impression Étiquettes", font=("Segoe UI", 10, "bold"), 
                                bg="#f5f6fa", fg="#2c3e50", padx=10, pady=10)
        lf_print.pack(fill="x", pady=5)
        
        tk.Label(lf_print, text="Imprimer pour tous les articles sélectionnés:", bg="#f5f6fa", font=("Segoe UI", 9)).pack(side="left", padx=5)
        tk.Button(lf_print, text="Lancer l'impression", bg="#2c3e50", fg="white", relief="flat", font=("Segoe UI", 9, "bold"),
                 command=self.print_batch_labels).pack(side="right", padx=15)
                 
        # Info Label
        tk.Label(content, text="ℹ️ Les changements s'appliquent immédiatement à tous les articles sélectionnés.", 
                 bg="#f5f6fa", fg="#7f8c8d", font=("Segoe UI", 8, "italic")).pack(side="bottom", pady=10)

    def load_categories(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT category FROM stock WHERE category IS NOT NULL AND category != ''")
            cats = [r[0] for r in cursor.fetchall()]
            conn.close()
            self.cat_cb['values'] = cats
        except Exception as _db_err:
            print(f"[DB WARN] article_options_gui.py:108: {_db_err}")

    def apply_price_change(self):
        if not self.selected_items:
            messagebox.showwarning("Erreur", "Aucun article sélectionné", parent=self.window)
            return
            
        action = self.price_action.get()
        try:
            val = float(self.price_val.get().strip())
        except ValueError:
            messagebox.showerror("Erreur", "Valeur numérique invalide", parent=self.window)
            return

        # Simulation for now
        msg = f"Confirmation: Vous allez {action} de {val} sur {len(self.selected_items)} articles.\n\nContinuer?"
        if messagebox.askyesno("Confirmation", msg, parent=self.window):
             messagebox.showinfo("Succès", "Mise à jour des prix effectuée (Simulation).", parent=self.window)
             if self.callback: self.callback()

    def apply_cat_change(self):
        if not self.selected_items:
            messagebox.showwarning("Erreur", "Aucun article sélectionné", parent=self.window)
            return
        cat = self.cat_cb.get().strip()
        if not cat:
            messagebox.showwarning("Erreur", "Veuillez choisir une catégorie", parent=self.window)
            return
            
        if messagebox.askyesno("Confirmation", f"Déplacer {len(self.selected_items)} articles vers '{cat}'?", parent=self.window):
             messagebox.showsuccess("Succès", "Catégorisation mise à jour (Simulation).", parent=self.window)
             if self.callback: self.callback()

    def toggle_status(self, status):
        if not self.selected_items:
            messagebox.showwarning("Erreur", "Aucun article sélectionné", parent=self.window)
            return
        
        msg_type = "Activer" if status == "active" else "Archiver/Désactiver"
        if messagebox.askyesno("Confirmation", f"{msg_type} {len(self.selected_items)} articles?", parent=self.window):
             messagebox.showsuccess("Succès", f"Statut mis à jour: {status} (Simulation).", parent=self.window)
             if self.callback: self.callback()
    def print_batch_labels(self):
        if not self.selected_items:
            messagebox.showwarning("Attention", "Aucun article sélectionné", parent=self.window)
            return
            
        # For now, simulate sending to labels generator or direct print
        from labels_generator import LabelsGeneratorWindow
        # This is a simplification, we could pass selected_items to LabelsGeneratorWindow
        msg = f"Voulez-vous générer des étiquettes pour les {len(self.selected_items)} articles sélectionnés?"
        if messagebox.askyesno("Impression", msg, parent=self.window):
             # We could implement a direct print here, but let's just show success for now
             messagebox.showsuccess("Imprimer", f"Impression lancée pour {len(self.selected_items)} articles (Simulation).", parent=self.window)
             if self.callback: self.callback()
