import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class PendingLoadingsView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        self.create_header()
        self.create_kpi_cards()
        self.create_grid()
        self.load_carriers()
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.load_data()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=60)
        header.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header, text="🚚 Bon de Chargement (Dispatch)", 
                 font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=10)
        
        # Filter Frame
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right", padx=10)
        
        # Carrier Selector
        tk.Label(filter_frame, text="Transporteur:", bg="white").pack(side="left", padx=5)
        self.cb_carrier = ttk.Combobox(filter_frame, state="readonly", width=15)
        self.cb_carrier.pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="|", bg="white", fg="#bdc3c7").pack(side="left", padx=10)
        
        tk.Button(filter_frame, text="🔄 Actualiser", bg="#3498db", fg="white", 
                  relief="flat", command=self.load_data).pack(side="left", padx=10)

    def create_kpi_cards(self):
        kpi_container = tk.Frame(self, bg="#f5f6fa")
        kpi_container.pack(fill="x", padx=10, pady=(0, 10))
        
        self.card_count = self.add_card(kpi_container, "Commandes en Attente", "0", "#e67e22")
        self.card_weight = self.add_card(kpi_container, "Poids Total (kg)", "0.000", "#95a5a6")
        self.card_vol = self.add_card(kpi_container, "Volume Total (m³)", "0.000", "#34495e")

    def add_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=15, pady=10)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        # Border Left
        tk.Frame(card, bg=color, width=4).pack(side="left", fill="y", padx=(0, 10))
        
        content = tk.Frame(card, bg="white")
        content.pack(side="left", fill="both", expand=True)
        
        tk.Label(content, text=title, font=("Segoe UI", 9), fg="#7f8c8d", bg="white").pack(anchor="w")
        val_label = tk.Label(content, text=value, font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white")
        val_label.pack(anchor="w")
        
        return val_label

    def create_grid(self):
        body = tk.Frame(self, bg="#f5f6fa")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Sidebar
        sidebar = tk.Frame(body, bg="#f5f6fa", width=160)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        
        tk.Button(sidebar, text="🚚 Valider Chargement", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"),
                  relief="flat", pady=8, command=self.validate_loading).pack(fill="x", pady=2)
        
        tk.Frame(sidebar, height=10, bg="#f5f6fa").pack(fill="x")
        
        tk.Button(sidebar, text="📋 Liste de Colisage", bg="white", relief="solid", bd=1, pady=5, command=self.print_packing_list).pack(fill="x", pady=2)
        tk.Button(sidebar, text="⚖️ Vérifier Capacité", bg="white", relief="solid", bd=1, pady=5, command=self.check_capacity).pack(fill="x", pady=2)
        
        # Grid
        columns = ("ref", "client", "dest", "items", "weight", "vol", "status")
        self.tree = ttk.Treeview(body, columns=columns, show="headings", height=15, selectmode="extended")
        
        self.tree.heading("ref", text="N° Commande")
        self.tree.heading("client", text="Client")
        self.tree.heading("dest", text="Destination")
        self.tree.heading("items", text="Colis")
        self.tree.heading("weight", text="Poids (kg)")
        self.tree.heading("vol", text="Vol (m³)")
        self.tree.heading("status", text="État")
        
        self.tree.column("ref", width=100)
        self.tree.column("client", width=200)
        self.tree.column("dest", width=150)
        self.tree.column("items", width=60, anchor="center")
        self.tree.column("vol", width=80, anchor="e")
        self.tree.column("status", width=100)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(side="left", fill="both", expand=True)

    def load_carriers(self):
        # Placeholder for carriers, ideally from a table or settings
        self.cb_carrier['values'] = ["Tous", "Interne", "Standard", "Express", "Autre"]
        self.cb_carrier.current(0)

    def load_data(self, event=None):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Select Validated Sales that are NOT YET Shipped (or 'Pending')
        # We also need to calculate Weight/Volume by joining lines -> stock
        
        query = """
            SELECT s.id, s.reference, s.client_name, s.shipping_status,
                   COUNT(l.id) as item_count,
                   SUM(l.quantity * COALESCE(st.weight, 0)) as total_weight,
                   SUM(l.quantity * COALESCE(st.volume, 0)) as total_vol
            FROM sales_documents s
            JOIN sales_lines l ON s.id = l.doc_id
            LEFT JOIN stock st ON l.product_ref = st.barcode
            WHERE s.status = 'Validé' AND (s.shipping_status IS NULL OR s.shipping_status = 'Pending')
            GROUP BY s.id
        """
        
        cursor.execute(query)
        rows = cursor.fetchall()
        
        total_w = 0
        total_v = 0
        count = 0
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in rows:
            doc_id, ref, client, status, items, weight, vol = row
            weight = weight or 0
            vol = vol or 0
            
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", iid=doc_id, values=(
                ref,
                client,
                "N/A", # Destination (Fetched from client address in production)
                items,
                f"{weight:.3f}",
                f"{vol:.3f}",
                status or "Pending"
            ), tags=(zebra_tag,))
            
            total_w += weight
            total_v += vol
            count += 1
            
        self.card_count.config(text=str(count))
        self.card_weight.config(text=f"{total_w:.3f}")
        self.card_vol.config(text=f"{total_v:.3f}")
        
        conn.close()

    def validate_loading(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Sélectionnez des commandes à charger.")
            return
            
        if not messagebox.askyesno("Confirmer", f"Valider le chargement de {len(selected)} commandes ?\nStatut passera à 'Loaded'."):
            return
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        for doc_id in selected:
            cursor.execute("UPDATE sales_documents SET shipping_status='Loaded' WHERE id=?", (doc_id,))
            
        conn.commit()
        conn.close()
        
        messagebox.showinfo("Succès", "Chargement validé. Bon de route généré.")
        self.load_data()

    def print_packing_list(self):
        messagebox.showinfo("Impression", "Génération de la Liste de Colisage...")

    def check_capacity(self):
        # Calculate selected capacity
        selected = self.tree.selection()
        if not selected:
            return
            
        total_w = 0
        for doc_id in selected:
            val = self.tree.item(doc_id)['values'][4] # Weight col
            total_w += float(val)
            
        # Mock capacity
        MAX_CAPACITY = 1500 # kg for a van
        
        if total_w > MAX_CAPACITY:
            messagebox.showwarning("Surcharge", f"Attention ! Poids sélectionné ({total_w:.3f} kg) dépasse la capacité (1500 kg).")
        else:
            messagebox.showinfo("Check", f"Poids OK: {total_w:.3f} kg / {MAX_CAPACITY} kg")
