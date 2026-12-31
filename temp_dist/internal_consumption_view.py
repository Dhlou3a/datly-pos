import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
from database import DB_NAME

from database import (
    DB_NAME, 
    get_next_consumption_ref, 
    save_consumption_draft, 
    validate_consumption
)

class InternalConsumptionView:
    def __init__(self, parent_frame):
        self.parent = parent_frame
        self.items = [] # Current draft items
        self.setup_styles()
        self.create_layout()
        self.reset_form()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.parent)

    def create_layout(self):
        # --- HEADER Section ---
        header = tk.Frame(self.parent, bg="white", padx=20, pady=15)
        header.pack(fill="x")
        tk.Label(header, text="💎 Consommation Interne & Fournitures", 
                 font=("Segoe UI", 16, "bold"), bg="white", fg="#5f27cd").pack(side="left")

        # --- MAIN Layout ---
        main_body = tk.Frame(self.parent, bg="white")
        main_body.pack(fill="both", expand=True, padx=20)

        # Left Side: Item Grid
        grid_container = tk.Frame(main_body, bg="white")
        grid_container.pack(side="left", fill="both", expand=True)

        # Form Area (Above Grid)
        form_frame = tk.Frame(grid_container, bg="#f8f9fa", pady=10, padx=15)
        form_frame.pack(fill="x", pady=10)

        tk.Label(form_frame, text="Barcode / Produit:", bg="#f8f9fa", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.barcode_entry = tk.Entry(form_frame, width=20)
        self.barcode_entry.pack(side="left", padx=10)
        self.barcode_entry.bind("<Return>", self.on_barcode_scan)

        tk.Label(form_frame, text="Qté:", bg="#f8f9fa", font=("Segoe UI", 9, "bold")).pack(side="left", padx=10)
        self.qty_entry = tk.Entry(form_frame, width=8, justify="center")
        self.qty_entry.pack(side="left", padx=10)
        self.qty_entry.insert(0, "1")

        tk.Button(form_frame, text="➕ Ajouter", bg="#5f27cd", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", padx=15, command=self.add_item).pack(side="left", padx=10)

        # Grid Table
        cols = ("Ref", "Désignation", "Qte", "PUMP (TND)", "Valeur Totale")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120, anchor="center")
        self.tree.pack(fill="both", expand=True)

        # Sidebar: Actions
        sidebar = tk.Frame(main_body, bg="#f8f9fa", width=220, padx=10, pady=10)
        sidebar.pack(side="right", fill="y", padx=15)
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="DOCUMENT", font=("Segoe UI", 8, "bold"), bg="#f8f9fa", fg="#95a5a6").pack(anchor="w")
        
        self.ref_var = tk.StringVar()
        tk.Entry(sidebar, textvariable=self.ref_var, state="readonly", font=("Segoe UI", 10, "bold")).pack(fill="x", pady=5)
        
        tk.Label(sidebar, text="Bénéficiaire:", bg="#f8f9fa").pack(anchor="w", pady=10)
        self.beneficiary_combo = ttk.Combobox(sidebar, values=["Administration", "Entrepôt", "Cuisine", "Maintenance"])
        self.beneficiary_combo.pack(fill="x", pady=5); self.beneficiary_combo.set("Administration")

        tk.Label(sidebar, text="Motif:", bg="#f8f9fa").pack(anchor="w", pady=10)
        self.motif_combo = ttk.Combobox(sidebar, values=["Usage Interne", "Échantillon", "Fournitures"])
        self.motif_combo.pack(fill="x", pady=5); self.motif_combo.set("Usage Interne")

        tk.Frame(sidebar, height=1, bg="#dee2e6").pack(fill="x", pady=20)

        tk.Button(sidebar, text="✅ Valider le Bon", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", pady=10, command=self.submit_consumption).pack(fill="x", pady=5)
        
        tk.Button(sidebar, text="🔄 Nouvelle Saisie", bg="#95a5a6", fg="white", font=("Segoe UI", 9), 
                  relief="flat", pady=8, command=self.reset_form).pack(fill="x", pady=5)

    def on_barcode_scan(self, event):
        barcode = self.barcode_entry.get().strip()
        if not barcode: return
        try:
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            c.execute("SELECT id, product_name, barcode, quantity, purchase_price FROM stock WHERE barcode=?", (barcode,))
            res = c.fetchone(); conn.close()
            if res:
                self.selected_product = {'id': res[0], 'name': res[1], 'barcode': res[2], 'stock': res[3], 'pump': res[4]}
                self.add_item()
            else: messagebox.showerror("Erreur", "Article non trouvé.")
        except: pass

    def add_item(self):
        if not hasattr(self, 'selected_product'): return
        prod = self.selected_product
        try:
            qty = float(self.qty_entry.get())
            if qty <= 0: raise ValueError
            item_total = qty * prod['pump']
            self.items.append({'id': prod['id'], 'name': prod['name'], 'barcode': prod['barcode'], 'qty': qty, 'pump': prod['pump']})
            
            row_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(prod['barcode'], prod['name'], qty, f"{prod['pump']:.3f}", f"{item_total:.3f}"), tags=(row_tag,))
            self.barcode_entry.delete(0, tk.END); self.qty_entry.delete(0, tk.END); self.qty_entry.insert(0, "1")
            del self.selected_product
        except: messagebox.showerror("Erreur", "Quantité invalide.")

    def reset_form(self):
        self.items = []
        for i in self.tree.get_children(): self.tree.delete(i)
        self.ref_var.set(get_next_consumption_ref())

    def submit_consumption(self):
        if not self.items: return
        if messagebox.askyesno("Validation", "Valider ce bon de consommation?"):
            doc_id = save_consumption_draft(self.beneficiary_combo.get(), self.motif_combo.get(), self.items)
            if validate_consumption(doc_id):
                messagebox.showinfo("Succès", "Document validé et stock mis à jour.")
                self.reset_form()
