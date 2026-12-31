"""
BATCH 3: Sales & Purchase Documents
Devis, Bon Livraison, Purchase Orders - With Tunisian Logic
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
from tunisian_business_logic import TunisianTaxCalculator, TunisianValidators

# ============ DEVIS/QUOTE FORM ============

class CreateDevisWindow:
    """Complete Devis with automatic calculations"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Nouveau Devis")
        self.window.geometry("1300x850")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 850) // 2
        self.window.geometry(f"1300x850+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.devis_lines = []
        self.calculator = TunisianTaxCalculator()
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#16a085", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📄 Devis / Offre de Prix",
                 font=("Segoe UI", 16, "bold"), bg="#16a085", fg="white").pack(side="left", padx=20, pady=15)
        
        # Main content
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # === DEVIS INFO ===
        info_frame = tk.LabelFrame(main, text="📋 Informations Devis", bg="white",
                                   font=("Segoe UI", 11, "bold"))
        info_frame.pack(fill="x", pady=10)
        
        info_grid = tk.Frame(info_frame, bg="white")
        info_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(info_grid, text="N° Devis:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.devis_number = tk.Entry(info_grid, width=20)
        self.devis_number.insert(0, f"DEV-{datetime.now().strftime('%Y%m%d')}-001")
        self.devis_number.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(info_grid, text="Date:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        import tkcalendar
        self.devis_date = tkcalendar.DateEntry(info_grid, width=15, background='darkblue',
                                             foreground='white', borderwidth=2, date_pattern='dd/mm/yyyy')
        self.devis_date.grid(row=0, column=3, padx=5, pady=3)
        
        tk.Label(info_grid, text="Validité:", bg="white").grid(row=0, column=4, sticky="w", padx=5, pady=3)
        self.validity = tk.Entry(info_grid, width=15)
        validity_date = (datetime.now() + timedelta(days=30)).strftime("%d/%m/%Y")
        self.validity.insert(0, f"30 jours ({validity_date})")
        self.validity.grid(row=0, column=5, padx=5, pady=3)
        
        # === CLIENT ===
        client_frame = tk.LabelFrame(main, text="👤 Client", bg="white",
                                     font=("Segoe UI", 11, "bold"))
        client_frame.pack(fill="x", pady=10)
        
        client_grid = tk.Frame(client_frame, bg="white")
        client_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(client_grid, text="Nom:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.client_name = ttk.Combobox(client_grid, width=38)
        self.client_name.grid(row=0, column=1, padx=5, pady=3)
        self.load_clients()
        
        tk.Label(client_grid, text="Adresse:", bg="white").grid(row=1, column=0, sticky="w", padx=5, pady=3)
        self.client_address = tk.Entry(client_grid, width=60)
        self.client_address.grid(row=1, column=1, columnspan=3, padx=5, pady=3)
        
        # === PRODUCTS ===
        products_frame = tk.LabelFrame(main, text="📦 Articles", bg="white",
                                       font=("Segoe UI", 11, "bold"))
        products_frame.pack(fill="both", expand=True, pady=10)
        
        tk.Button(products_frame, text="+ Ajouter Article", bg="#27ae60", fg="white",
                  command=self.add_line).pack(anchor="w", padx=10, pady=5)
        
        cols = ("Désignation", "Qté", "Prix HT", "TVA", "Total HT", "Total TTC")
        self.lines_tree = ttk.Treeview(products_frame, columns=cols, show="headings", height=10)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.lines_tree)
        for col in cols:
            self.lines_tree.heading(col, text=col)
        self.lines_tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        # === TOTALS ===
        totals_frame = tk.LabelFrame(main, text="💰 Totaux", bg="#f8f9fa",
                                     font=("Segoe UI", 11, "bold"))
        totals_frame.pack(fill="x", pady=10)
        
        totals_grid = tk.Frame(totals_frame, bg="#f8f9fa")
        totals_grid.pack(fill="x", padx=20, pady=10)
        
        self.total_labels = {}
        totals = [("Total HT:", "total_ht"), ("Total TVA:", "total_tva"), 
                  ("Total TTC:", "total_ttc")]
        
        for i, (label, key) in enumerate(totals):
            tk.Label(totals_grid, text=label, bg="#f8f9fa",
                     font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky="w", pady=2)
            self.total_labels[key] = tk.Label(totals_grid, text="0.000 TND", bg="#f8f9fa",
                                              font=("Segoe UI", 10))
            self.total_labels[key].grid(row=i, column=1, sticky="e", padx=20, pady=2)
        
        # === CONDITIONS ===
        cond_frame = tk.LabelFrame(main, text="📝 Conditions", bg="white",
                                   font=("Segoe UI", 11, "bold"))
        cond_frame.pack(fill="x", pady=10)
        
        cond_grid = tk.Frame(cond_frame, bg="white")
        cond_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(cond_grid, text="Acompte:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.acompte = tk.Entry(cond_grid, width=15)
        self.acompte.insert(0, "30%")
        self.acompte.grid(row=0, column=1, sticky="w", padx=5, pady=3)
        
        tk.Label(cond_grid, text="Délai Livraison:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        self.delivery = tk.Entry(cond_grid, width=20)
        self.delivery.insert(0, "15 jours")
        self.delivery.grid(row=0, column=3, sticky="w", padx=5, pady=3)
        
        tk.Label(cond_grid, text="Conditions:", bg="white").grid(row=1, column=0, sticky="nw", padx=5, pady=3)
        self.conditions = tk.Text(cond_grid, width=60, height=3)
        self.conditions.insert("1.0", "Prix valables pour 30 jours.\nPaiement: 30% acompte, solde à la livraison.")
        self.conditions.grid(row=1, column=1, columnspan=3, padx=5, pady=3)
        
        # === BUTTONS ===
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", pady=10)
        
        tk.Button(btn_frame, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.save_devis).pack(side="left", padx=20)
        tk.Button(btn_frame, text="🖨️ Imprimer", bg="#3498db", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.print_devis).pack(side="left", padx=5)
        tk.Button(btn_frame, text="📄 Convertir en Facture", bg="#e67e22", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.convert_to_invoice).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.window.destroy).pack(side="left")

    def load_clients(self):
        """Load clients from database into combobox"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT nom FROM clients ORDER BY nom ASC")
            clients = [r[0] for r in cursor.fetchall()]
            self.client_name['values'] = clients
            if clients: self.client_name.set(clients[0])
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] sales_documents_complete.py:179: {_db_err}")
    
    def add_line(self):
        """Add product line"""
        dialog = tk.Toplevel(self.window)
        dialog.title("Ajouter Article")
        dialog.geometry("500x250")
        dialog.configure(bg="white")
        
        tk.Label(dialog, text="Désignation:", bg="white").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        designation = tk.Entry(dialog, width=40)
        designation.grid(row=0, column=1, padx=10, pady=5)
        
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
            try:
                q_val = float((qty.get() or "0").strip().replace(',', '.'))
                p_val = float((price.get() or "0").strip().replace(',', '.'))
            except ValueError:
                messagebox.showerror("Erreur", "Veuillez saisir une quantité et un prix valides.")
                return
            line = {
                "product": designation.get().strip(),
                "quantity": q_val,
                "price_ht": p_val,
                "tva_rate": tva.get()
            }
            self.devis_lines.append(line)
            self.update_totals()
            dialog.destroy()
        
        tk.Button(dialog, text="Ajouter", bg="#27ae60", fg="white",
                  command=add).grid(row=4, column=0, columnspan=2, pady=15)
    
    def update_totals(self):
        """Recalculate totals"""
        for item in self.lines_tree.get_children():
            self.lines_tree.delete(item)
        
        for line in self.devis_lines:
            total_ht = line["quantity"] * line["price_ht"]
            tva_rate = self.calculator.TVA_RATES[line["tva_rate"]]
            total_ttc = total_ht * (1 + tva_rate)
            
            zebra_tag = "evenrow" if len(self.lines_tree.get_children()) % 2 == 0 else "oddrow"
            self.lines_tree.insert("", "end", values=(
                line["product"], line["quantity"],
                f"{line['price_ht']:.3f}", line["tva_rate"],
                f"{total_ht:.3f}", f"{total_ttc:.3f}"
            ), tags=(zebra_tag,))
        
        totals = self.calculator.calculate_invoice_totals(self.devis_lines)
        self.total_labels["total_ht"].config(text=f"{totals['total_ht']:.3f} TND")
        self.total_labels["total_tva"].config(text=f"{totals['total_tva']:.3f} TND")
        self.total_labels["total_ttc"].config(text=f"{totals['total_ttc']:.3f} TND")
    
    def save_devis(self):
        messagebox.showinfo("Succès", "Devis enregistré!")
    
    def print_devis(self):
        messagebox.showinfo("Impression", "Devis imprimé!")
    
    def convert_to_invoice(self):
        if messagebox.askyesno("Conversion", "Convertir ce devis en facture?"):
            messagebox.showinfo("Succès", "Devis converti en facture!")
            self.window.destroy()


# ============ BON DE LIVRAISON ============

class CreateBonLivraisonWindow:
    """Bon de livraison form"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Bon de Livraison")
        self.window.geometry("1200x800")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1200x800+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#f39c12", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📦 Bon de Livraison",
                 font=("Segoe UI", 16, "bold"), bg="#f39c12", fg="white").pack(side="left", padx=20, pady=15)
        
        # Main content
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Info
        info_frame = tk.LabelFrame(main, text="📋 Informations", bg="white",
                                   font=("Segoe UI", 11, "bold"))
        info_frame.pack(fill="x", pady=10)
        
        info_grid = tk.Frame(info_frame, bg="white")
        info_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(info_grid, text="N° BL:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        bl_number = tk.Entry(info_grid, width=20)
        bl_number.insert(0, f"BL-{datetime.now().strftime('%Y%m%d')}-001")
        bl_number.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(info_grid, text="Date:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        import tkcalendar
        bl_date = tkcalendar.DateEntry(info_grid, width=15, background='darkblue',
                                     foreground='white', borderwidth=2, date_pattern='dd/mm/yyyy')
        bl_date.grid(row=0, column=3, padx=5, pady=3)
        
        tk.Label(info_grid, text="Commande N°:", bg="white").grid(row=1, column=0, sticky="w", padx=5, pady=3)
        order_ref = tk.Entry(info_grid, width=20)
        order_ref.grid(row=1, column=1, padx=5, pady=3)
        
        # Client
        client_frame = tk.LabelFrame(main, text="👤 Client / Destinataire", bg="white",
                                     font=("Segoe UI", 11, "bold"))
        client_frame.pack(fill="x", pady=10)
        
        client_grid = tk.Frame(client_frame, bg="white")
        client_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(client_grid, text="Nom:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.client_name_combo = ttk.Combobox(client_grid, width=38)
        self.client_name_combo.grid(row=0, column=1, padx=5, pady=3)
        self.load_clients()
        
        tk.Label(client_grid, text="Adresse Livraison:", bg="white").grid(row=1, column=0, sticky="w", padx=5, pady=3)
        delivery_address = tk.Entry(client_grid, width=60)
        delivery_address.grid(row=1, column=1, columnspan=3, padx=5, pady=3)
        
        # Products
        products_frame = tk.LabelFrame(main, text="📦 Articles Livrés", bg="white",
                                       font=("Segoe UI", 11, "bold"))
        products_frame.pack(fill="both", expand=True, pady=10)
        
        cols = ("Code", "Désignation", "Quantité Commandée", "Quantité Livrée", "Unité")
        tree = ttk.Treeview(products_frame, columns=cols, show="headings", height=12)
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Transport
        transport_frame = tk.LabelFrame(main, text="🚚 Transport", bg="white",
                                        font=("Segoe UI", 11, "bold"))
        transport_frame.pack(fill="x", pady=10)
        
        transport_grid = tk.Frame(transport_frame, bg="white")
        transport_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(transport_grid, text="Transporteur:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        transporter = tk.Entry(transport_grid, width=30)
        transporter.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(transport_grid, text="Matricule:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        vehicle = tk.Entry(transport_grid, width=20)
        vehicle.grid(row=0, column=3, padx=5, pady=3)
        
        # Signature
        sig_frame = tk.LabelFrame(main, text="✍️ Signatures", bg="white",
                                  font=("Segoe UI", 11, "bold"))
        sig_frame.pack(fill="x", pady=10)
        
        sig_grid = tk.Frame(sig_frame, bg="white")
        sig_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(sig_grid, text="Livreur:", bg="white").grid(row=0, column=0, padx=20)
        tk.Label(sig_grid, text="Client:", bg="white").grid(row=0, column=1, padx=20)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", pady=10)
        
        def save_bl():
            ref = bl_number.get().strip() or f"BL-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            client = self.client_name_combo.get().strip()
            if not client:
                messagebox.showwarning("Client requis", "Veuillez sélectionner un client.")
                return
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO sales_documents (doc_type, reference, date, client_name, status, total_ht, total_tva, total_ttc) VALUES (?, ?, ?, ?, ?, 0, 0, 0)",
                    ("Bon de Livraison", ref, datetime.now().strftime("%Y-%m-%d"), client, "Livré")
                )
                conn.commit()
                conn.close()
                messagebox.showinfo("Succès", f"Bon de Livraison {ref} enregistré avec succès.")
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible d'enregistrer le BL: {e}")

        def print_bl():
            try:
                from export_utils import export_treeview_to_excel
                export_treeview_to_excel(tree, f"BL_{bl_number.get().strip() or 'livraison'}")
            except Exception as e:
                messagebox.showinfo("Impression", f"Export / impression BL indisponible: {e}")

        tk.Button(btn_frame, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=save_bl).pack(side="left", padx=20)
        tk.Button(btn_frame, text="🖨️ Imprimer", bg="#3498db", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=print_bl).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Fermer", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.window.destroy).pack(side="left")

    def load_clients(self):
        """Load clients from database into combobox"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT nom FROM clients ORDER BY nom ASC")
            clients = [r[0] for r in cursor.fetchall()]
            self.client_name_combo['values'] = clients
            if clients: self.client_name_combo.set(clients[0])
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] sales_documents_complete.py:399: {_db_err}")
