import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from datetime import datetime

class DepositContractView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_contracts()

    def setup_ui(self):
        # Master Layout
        main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Active Contracts Header
        header = tk.Frame(main_layout, bg="white", relief="solid", bd=1, padx=20, pady=15)
        header.pack(fill="x", pady=(0, 15))
        
        tk.Label(header, text="📄 GESTION DES CONTRATS DÉPOSITAIRES", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        tk.Button(header, text="➕ Nouveau Contrat", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), command=self.create_new_contract, padx=15).pack(side="right")

        # 2. Split View: Left List, Right Details
        paned = tk.PanedWindow(main_layout, orient="horizontal", bg="#f1f2f6", sashwidth=4)
        paned.pack(fill="both", expand=True)

        # Left: Contract Master List
        list_frame = tk.Frame(paned, bg="white", relief="solid", bd=1)
        paned.add(list_frame, width=350)
        
        tk.Label(list_frame, text="Liste des Partenaires", font=("Segoe UI", 9, "bold"), bg="#f8f9fa", pady=10).pack(fill="x")
        
        cols = ("Ref", "Dépositaire", "Statut")
        self.tree_master = ttk.Treeview(list_frame, columns=cols, show="headings", selectmode="browse")
        for c in cols: self.tree_master.heading(c, text=c); self.tree_master.column(c, width=100)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_master)
        
        self.tree_master.pack(fill="both", expand=True)
        self.tree_master.bind("<<TreeviewSelect>>", self.on_contract_select)

        # Right: Detail Grid & Actions
        detail_frame = tk.Frame(paned, bg="white", relief="solid", bd=1)
        paned.add(detail_frame)
        
        # Detail Header
        self.detail_header = tk.Frame(detail_frame, bg="#34495e", padx=15, pady=10)
        self.detail_header.pack(fill="x")
        self.lbl_active_contract = tk.Label(self.detail_header, text="Sélectionnez un contrat", font=("Segoe UI", 10, "bold"), fg="white", bg="#34495e")
        self.lbl_active_contract.pack(side="left")

        # Items Table
        d_cols = ("Article", "Initial", "Vendu", "Retourné", "Stock Restant", "P.U HT", "Valeur Totale")
        self.tree_items = ttk.Treeview(detail_frame, columns=d_cols, show="headings")
        for c in d_cols: self.tree_items.heading(c, text=c); self.tree_items.column(c, width=100, anchor="center")
        self.tree_items.column("Article", width=200, anchor="w")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_items)
        
        self.tree_items.pack(fill="both", expand=True, padx=10, pady=10)

        # Bottom Actions
        actions = tk.Frame(detail_frame, bg="white", padx=10, pady=10)
        actions.pack(fill="x")
        
        btns = [
            ("➕ Ajouter Stock", "#3498db", self.add_stock_to_contract),
            ("📉 Déclarer Vente", "#f39c12", self.declare_sale),
            ("↩️ Retour Marchandise", "#7f8c8d", self.return_stock),
            ("🧾 Facturer le Vendu", "#2ecc71", self.generate_invoice)
        ]
        
        for txt, col, cmd in btns:
            tk.Button(actions, text=txt, bg=col, fg="white", font=("Segoe UI", 8, "bold"), command=cmd, padx=10).pack(side="left", padx=5)

    def load_contracts(self):
        for i in self.tree_master.get_children(): self.tree_master.delete(i)
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT contract_ref, depository_name, status FROM deposit_contracts ORDER BY created_at DESC")
            for r in cursor.fetchall():
                zebra_tag = "evenrow" if len(self.tree_master.get_children()) % 2 == 0 else "oddrow"
                self.tree_master.insert("", "end", values=r, tags=(zebra_tag,))
            conn.close()
        except: pass

    def on_contract_select(self, event):
        sel = self.tree_master.selection()
        if not sel: return
        ref = self.tree_master.item(sel[0])['values'][0]
        self.lbl_active_contract.config(text=f"Contrat: {ref} - Détaillant")
        self.load_contract_items(ref)

    def load_contract_items(self, ref):
        for i in self.tree_items.get_children(): self.tree_items.delete(i)
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT product_ref, initial_qty, sold_qty, returned_qty, (initial_qty - sold_qty - returned_qty), price_ht 
                FROM deposit_items 
                WHERE contract_id = (SELECT id FROM deposit_contracts WHERE contract_ref=?)
            """, (ref,))
            for r in cursor.fetchall():
                total_val = r[4] * r[5]
                zebra_tag = "evenrow" if len(self.tree_items.get_children()) % 2 == 0 else "oddrow"
                self.tree_items.insert("", "end", values=(r[0], r[1], r[2], r[3], r[4], f"{r[5]:.3f}", f"{total_val:.3f}"), tags=(zebra_tag,))
            conn.close()
        except Exception as e:
            print(f"Error loading items: {e}")

    def create_new_contract(self):
        # Popup for new contract
        top = tk.Toplevel(self.parent)
        top.title("Nouveau Contrat Dépositaire")
        top.geometry("400x300")
        
        tk.Label(top, text="Désignation du Dépositaire:").pack(pady=10)
        ent_name = tk.Entry(top, width=35); ent_name.pack()
        
        tk.Label(top, text="Référence Contrat:").pack(pady=10)
        ent_ref = tk.Entry(top, width=35); ent_ref.pack()
        ent_ref.insert(0, f"DEP-{datetime.now().strftime('%Y%j%H%M')}")

        def save():
            name = ent_name.get()
            ref = ent_ref.get()
            if not name: return
            try:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                cursor.execute("INSERT INTO deposit_contracts (contract_ref, depository_name, start_date) VALUES (?, ?, ?)", (ref, name, datetime.now().strftime("%Y-%m-%d")))
                conn.commit()
                conn.close()
                self.load_contracts()
                top.destroy()
            except: messagebox.showerror("Erreur", "Référence déjà existante.")

        tk.Button(top, text="Créer le Contrat", bg="#27ae60", fg="white", command=save, pady=10).pack(pady=20)

    def add_stock_to_contract(self):
        sel = self.tree_master.selection()
        if not sel: return
        ref = self.tree_master.item(sel[0])['values'][0]
        
        # Simple Input Dialog
        d = tk.Toplevel(self.parent)
        d.title("Ajout Stock Dépositaire")
        
        tk.Label(d, text="Code Produit:").pack()
        e_ref = tk.Entry(d); e_ref.pack()
        
        tk.Label(d, text="Quantité à Transférer:").pack()
        e_qty = tk.Entry(d); e_qty.pack()
        
        def confirm():
            p = e_ref.get()
            q = float(e_qty.get())
            
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # 1. Deduct from Main Stock (Warehouse Principal)
            cursor.execute("UPDATE stock SET quantity = quantity - ? WHERE barcode=?", (q, p))
            
            # 2. Add to Deposit Items
            # Get Contract ID
            cursor.execute("SELECT id FROM deposit_contracts WHERE contract_ref=?", (ref,))
            cid = cursor.fetchone()[0]
            
            # Check if exists
            cursor.execute("SELECT id, initial_qty FROM deposit_items WHERE contract_id=? AND product_ref=?", (cid, p))
            ex = cursor.fetchone()
            if ex:
                cursor.execute("UPDATE deposit_items SET initial_qty = initial_qty + ? WHERE id=?", (q, ex[0]))
            else:
                cursor.execute("INSERT INTO deposit_items (contract_id, product_ref, initial_qty) VALUES (?, ?, ?)", (cid, p, q))
                
            conn.commit()
            conn.close()
            self.load_contract_items(ref)
            d.destroy()
            messagebox.showinfo("Succès", "Stock transféré vers le dépositaire.")
            
        tk.Button(d, text="Valider Transfert", command=confirm).pack()

    def declare_sale(self):
        sel = self.tree_master.selection()
        if not sel: return
        ref = self.tree_master.item(sel[0])['values'][0]

        d = tk.Toplevel(self.parent)
        d.title("Déclaration Vente")
        
        tk.Label(d, text="Code Produit:").pack()
        e_ref = tk.Entry(d); e_ref.pack()
        
        tk.Label(d, text="Quantité Vendue:").pack()
        e_qty = tk.Entry(d); e_qty.pack()
        
        def confirm():
            p = e_ref.get()
            q = float(e_qty.get())
            
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("SELECT id FROM deposit_contracts WHERE contract_ref=?", (ref,))
            cid = cursor.fetchone()[0]
            
            cursor.execute("UPDATE deposit_items SET sold_qty = sold_qty + ? WHERE contract_id=? AND product_ref=?", (q, cid, p))
            
            conn.commit()
            conn.close()
            self.load_contract_items(ref)
            d.destroy()
            
        tk.Button(d, text="Valider Vente", command=confirm).pack()

    def return_stock(self):
        messagebox.showinfo("Logistique", "Récupération des invendus du dépositaire vers le stock central.")

    def generate_invoice(self):
        messagebox.showinfo("Facturation", "Génération automatique d'une facture pour les articles déclarés vendus par le dépositaire.")
