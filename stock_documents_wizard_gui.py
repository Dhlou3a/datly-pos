import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from business_operations import transfer_stock, record_stock_movement

class StockTransferWizard:
    def __init__(self, parent, on_success=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Nouveau Transfert de Stock")
        self.window.geometry("600x550")
        self.window.configure(bg="white")
        self.on_success = on_success
        
        # Center
        self.window.update_idletasks()
        w, h = 600, 550
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        self.create_layout()
        self.load_depots()

    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#27ae60", height=60)
        header.pack(fill="x")
        tk.Label(header, text="🚚 Transfert de Stock Inter-Dépôt", font=("Segoe UI", 14, "bold"), bg="#27ae60", fg="white").pack(pady=15)
        
        form = tk.Frame(self.window, bg="white", padx=40, pady=30)
        form.pack(fill="both", expand=True)
        
        # Product Selection
        tk.Label(form, text="Article à transférer:", bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.prod_cb = ttk.Combobox(form, width=50)
        self.prod_cb.pack(pady=5, fill="x")
        self.load_products()
        
        # Depots
        depot_frame = tk.Frame(form, bg="white")
        depot_frame.pack(fill="x", pady=20)
        
        # From
        f_from = tk.Frame(depot_frame, bg="white")
        f_from.pack(side="left", fill="x", expand=True)
        tk.Label(f_from, text="Dépôt Source:", bg="white", font=("Segoe UI", 9)).pack(anchor="w")
        self.from_cb = ttk.Combobox(f_from, state="readonly")
        self.from_cb.pack(pady=5, fill="x", padx=(0, 10))
        
        # To
        f_to = tk.Frame(depot_frame, bg="white")
        f_to.pack(side="left", fill="x", expand=True)
        tk.Label(f_to, text="Dépôt Destination:", bg="white", font=("Segoe UI", 9)).pack(anchor="w")
        self.to_cb = ttk.Combobox(f_to, state="readonly")
        self.to_cb.pack(pady=5, fill="x")
        
        # Quantity
        tk.Label(form, text="Quantité:", bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.qty_ent = tk.Entry(form, font=("Segoe UI", 12), bd=1, relief="solid")
        self.qty_ent.pack(pady=5, fill="x")
        
        # Notes
        tk.Label(form, text="Notes / Motif:", bg="white", font=("Segoe UI", 10)).pack(anchor="w", pady=(10, 0))
        self.notes_ent = tk.Entry(form, font=("Segoe UI", 10), bd=1, relief="solid")
        self.notes_ent.pack(pady=5, fill="x")
        
        # Actions
        btn_frame = tk.Frame(form, bg="white", pady=20)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="✅ Confirmer le Transfert", command=self.submit, 
                  bg="#27ae60", fg="white", font=("Segoe UI", 11, "bold"), 
                  relief="flat", pady=10).pack(fill="x")
        
        tk.Button(btn_frame, text="Annuler", command=self.window.destroy, 
                  bg="white", font=("Segoe UI", 10), relief="flat").pack(pady=10)

    def load_products(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, product_name, barcode FROM stock WHERE quantity > 0")
            self.products = cursor.fetchall()
            self.prod_cb['values'] = [f"{p[1]} ({p[2]})" for p in self.products]
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] stock_documents_wizard_gui.py:87: {_db_err}")

    def load_depots(self):
        # Hypothetical depots
        depots = ["Dépôt Principal", "Dépôt de Vente", "Magasin", "SAV", "Showroom"]
        self.from_cb['values'] = depots
        self.to_cb['values'] = depots
        self.from_cb.current(0)
        self.to_cb.current(1)

    def submit(self):
        p_idx = self.prod_cb.current()
        if p_idx < 0:
            messagebox.showwarning("Erreur", "Veuillez sélectionner un article.")
            return
            
        try:
            qty = float((self.qty_ent.get() or "0").strip().replace(",", "."))
        except Exception:
            messagebox.showwarning("Erreur", "Quantité invalide.")
            return
            
        p_id = self.products[p_idx][0]
        from_d = self.from_cb.get()
        to_d = self.to_cb.get()
        notes = self.notes_ent.get()
        
        if from_d == to_d:
            messagebox.showwarning("Erreur", "Source et destination identiques.")
            return

        success, msg = transfer_stock(p_id, qty, from_d, to_d, notes=notes)
        
        if success:
            messagebox.showinfo("Succès", "Transfert effectué avec succès.")
            if self.on_success: self.on_success()
            self.window.destroy()
        else:
            messagebox.showerror("Erreur", f"Échec du transfert: {msg}")

class StockAdjustmentWizard:
    def __init__(self, parent, adj_type="ADJUSTMENT", on_success=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Saisie d'Ajustement de Stock")
        self.window.geometry("600x550")
        self.window.configure(bg="white")
        self.adj_type = adj_type # LOSS or ADJUSTMENT
        self.on_success = on_success
        
        color = "#e67e22" if adj_type == "ADJUSTMENT" else "#c0392b"
        title = "Ajustement Manuel" if adj_type == "ADJUSTMENT" else "Déclaration de Perte"
        
        # Center
        self.window.update_idletasks()
        w, h = 600, 550
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        # Header
        header = tk.Frame(self.window, bg=color, height=60)
        header.pack(fill="x")
        tk.Label(header, text=f"⚖️ {title}", font=("Segoe UI", 14, "bold"), bg=color, fg="white").pack(pady=15)
        
        form = tk.Frame(self.window, bg="white", padx=40, pady=30)
        form.pack(fill="both", expand=True)
        
        # Product Selection
        tk.Label(form, text="Article concerné:", bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.prod_cb = ttk.Combobox(form, width=50)
        self.prod_cb.pack(pady=5, fill="x")
        self.load_products()
        
        # Quantity & Type (Plus/Minus)
        row2 = tk.Frame(form, bg="white")
        row2.pack(fill="x", pady=20)
        
        f_qty = tk.Frame(row2, bg="white")
        f_qty.pack(side="left", fill="x", expand=True)
        tk.Label(f_qty, text="Quantité (Valeur Absolue):", bg="white", font=("Segoe UI", 9)).pack(anchor="w")
        self.qty_ent = tk.Entry(f_qty, font=("Segoe UI", 12), bd=1, relief="solid")
        self.qty_ent.pack(pady=5, fill="x", padx=(0, 10))
        
        if adj_type == "ADJUSTMENT":
            f_dir = tk.Frame(row2, bg="white")
            f_dir.pack(side="left", fill="x", expand=True)
            tk.Label(f_dir, text="Direction:", bg="white", font=("Segoe UI", 9)).pack(anchor="w")
            self.dir_cb = ttk.Combobox(f_dir, values=["Entrée (+) ", "Sortie (-) "], state="readonly")
            self.dir_cb.pack(pady=5, fill="x")
            self.dir_cb.current(0)
        
        # Notes
        tk.Label(form, text="Motif / Commentaire:", bg="white", font=("Segoe UI", 10)).pack(anchor="w", pady=(10, 0))
        self.notes_ent = tk.Entry(form, font=("Segoe UI", 10), bd=1, relief="solid")
        self.notes_ent.pack(pady=5, fill="x")
        
        # Actions
        btn_frame = tk.Frame(form, bg="white", pady=20)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="✅ Enregistrer", command=self.submit, 
                  bg=color, fg="white", font=("Segoe UI", 11, "bold"), 
                  relief="flat", pady=10).pack(fill="x")
        
        tk.Button(btn_frame, text="Annuler", command=self.window.destroy, 
                  bg="white", font=("Segoe UI", 10), relief="flat").pack(pady=10)

    def load_products(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, product_name, barcode FROM stock")
            self.products = cursor.fetchall()
            self.prod_cb['values'] = [f"{p[1]} ({p[2]})" for p in self.products]
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] stock_documents_wizard_gui.py:202: {_db_err}")

    def submit(self):
        p_idx = self.prod_cb.current()
        if p_idx < 0:
            messagebox.showwarning("Erreur", "Veuillez sélectionner un article.")
            return
            
        try:
            qty = float((self.qty_ent.get() or "0").strip().replace(",", "."))
            if qty <= 0: raise ValueError
        except Exception:
            messagebox.showwarning("Erreur", "Quantité invalide (doit être positive).")
            return
            
        p_id = self.products[p_idx][0]
        p_name = self.products[p_idx][1]
        notes = self.notes_ent.get()
        
        # Final movement type logic
        mv_type = self.adj_type
        if self.adj_type == "ADJUSTMENT":
            if "Sortie" in self.dir_cb.get():
                real_qty = -qty
                log_type = "ADJUSTMENT_MINUS"
            else:
                real_qty = qty
                log_type = "ADJUSTMENT_PLUS"
        else: # LOSS
            real_qty = -qty
            log_type = "LOSS"
            
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Update stock
            cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) + ? WHERE id = ?", (real_qty, p_id))
            # Record movement
            record_stock_movement(log_type, p_id, p_name, quantity=qty, notes=notes)
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", "Mouvement enregistré.")
            if self.on_success: self.on_success()
            self.window.destroy()
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
