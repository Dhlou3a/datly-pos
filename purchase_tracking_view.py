import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta

class PurchaseTrackingView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.create_header()
        self.create_kpi_cards()
        self.create_grid()
        self.load_suppliers()
        self.load_data()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=60)
        header.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header, text="📉 Suivi Commandes Fournisseurs", 
                 font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=10)
        
        # Filter Frame
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right", padx=10)
        
        # Supplier Selector
        tk.Label(filter_frame, text="Fournisseur:", bg="white").pack(side="left", padx=5)
        self.cb_supplier = ttk.Combobox(filter_frame, state="readonly", width=20)
        self.cb_supplier.pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="|", bg="white", fg="#bdc3c7").pack(side="left", padx=10)
        
        # Status Toggles (Using simple Checkbuttons for filter)
        self.var_pending = tk.BooleanVar(value=True)
        self.var_partial = tk.BooleanVar(value=True)
        self.var_completed = tk.BooleanVar(value=False)
        
        tk.Checkbutton(filter_frame, text="En Attente", variable=self.var_pending, bg="white", command=self.load_data).pack(side="left", padx=5)
        tk.Checkbutton(filter_frame, text="Partiel", variable=self.var_partial, bg="white", command=self.load_data).pack(side="left", padx=5)
        tk.Checkbutton(filter_frame, text="Soldé", variable=self.var_completed, bg="white", command=self.load_data).pack(side="left", padx=5)
        
        tk.Button(filter_frame, text="🔄 Actualiser", bg="#3498db", fg="white", 
                  relief="flat", command=self.load_data).pack(side="left", padx=10)

    def create_kpi_cards(self):
        kpi_container = tk.Frame(self, bg="#f5f6fa")
        kpi_container.pack(fill="x", padx=10, pady=(0, 10))
        
        self.card_pending_val = self.add_card(kpi_container, "Valeur en Attente", "0.000 DT", "#e67e22")
        self.card_late = self.add_card(kpi_container, "Commandes en Retard", "0", "#c0392b")
        self.card_count = self.add_card(kpi_container, "Total Commandes", "0", "#2980b9")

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
        
        tk.Button(sidebar, text="📥 Transformer en BR", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"),
                  relief="flat", pady=8, command=self.convert_to_br).pack(fill="x", pady=2)
        
        tk.Frame(sidebar, height=10, bg="#f5f6fa").pack(fill="x")
        
        tk.Button(sidebar, text="📞 Relancer Fournisseur", bg="white", relief="solid", bd=1, pady=5, command=self.contact_supplier).pack(fill="x", pady=2)
        tk.Button(sidebar, text="🖨️ Imprimer BC", bg="white", relief="solid", bd=1, pady=5, command=self.print_bc).pack(fill="x", pady=2)
        
        # Grid
        columns = ("id", "supplier", "date", "deadline", "amount", "progress", "status")
        self.tree = ttk.Treeview(body, columns=columns, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("id", text="N° BC")
        self.tree.heading("supplier", text="Fournisseur")
        self.tree.heading("date", text="Date Commande")
        self.tree.heading("deadline", text="Date Prévue")
        self.tree.heading("amount", text="Montant TTC")
        self.tree.heading("progress", text="Réception %")
        self.tree.heading("status", text="Statut")
        
        self.tree.column("id", width=80)
        self.tree.column("supplier", width=200)
        self.tree.column("date", width=100)
        self.tree.column("deadline", width=100)
        self.tree.column("amount", width=100, anchor="e")
        self.tree.column("progress", width=150) # Will try to visualize a bar
        self.tree.column("status", width=100)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Tags for Late
        self.tree.tag_configure("late", foreground="#c0392b", background="#fadbd8")
        self.tree.tag_configure("completed", foreground="#27ae60")

    def load_suppliers(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT raison_sociale FROM fournisseurs")
        sups = ["Tous"] + [row[0] for row in cursor.fetchall()]
        self.cb_supplier['values'] = sups
        self.cb_supplier.current(0)
        conn.close()

    def load_data(self, event=None):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Query Logic: 
        # Get POs.
        # Calc received quantities from `purchase_order_lines`.
        
        query = """
            SELECT po.id, po.supplier_name, po.created_at, po.expected_delivery_date, 
                   po.total_ttc, po.status,
                   SUM(l.quantity) as total_qty,
                   SUM(l.received_quantity) as total_rec_qty
            FROM purchase_orders po
            LEFT JOIN purchase_order_lines l ON po.id = l.order_id
            WHERE 1=1
        """
        
        # Note: status implementation might vary. Usually 'Validé', 'Pending', 'Received'.
        # Assuming simple text status column.
        
        params = []
        if self.cb_supplier.get() != "Tous":
            query += " AND po.supplier_name = ?"
            params.append(self.cb_supplier.get())
            
        status_filter = []
        if self.var_pending.get(): status_filter.append("'Validé'") # 'Validé' usually implies sent but not received
        if self.var_partial.get(): status_filter.append("'Partiel'")
        if self.var_completed.get(): status_filter.append("'Soldé'") # or 'Received'
        
        if status_filter:
            query += f" AND po.status IN ({','.join(status_filter)})"
        else:
            query += " AND 1=0" # Show nothing if no filter
            
        query += " GROUP BY po.id"
            
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        pending_val = 0
        late_count = 0
        total_count = 0
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        now = datetime.now().date()
        
        for row in rows:
            po_id, sup, date_str, deadline_str, val, status, qty, rec_qty = row
            val = val or 0
            qty = qty or 1 # Avoid div/0
            rec_qty = rec_qty or 0
            
            percent = (rec_qty / qty) * 100
            progress_str = f"{percent:.1f}% ({rec_qty}/{qty})"
            
            date_fmt = date_str[:10] if date_str else ""
            deadline_fmt = deadline_str or ""
            
            tag = ""
            if status == "Soldé" or percent >= 100:
                tag = "completed"
            elif deadline_fmt:
                try:
                    deadline_date = datetime.strptime(str(deadline_fmt)[:10], "%Y-%m-%d").date()
                    if now > deadline_date and percent < 100:
                        tag = "late"
                        late_count += 1
                except Exception: pass
                
            if percent < 100:
                pending_val += (val * (1 - (percent/100))) # Approx pending value
            
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", iid=po_id, values=(
                f"PO-{po_id}",
                sup,
                date_fmt,
                deadline_fmt,
                f"{val:.3f}",
                progress_str,
                status
            ), tags=(tag, zebra_tag))
            
            total_count += 1
            
        self.card_pending_val.config(text=f"{pending_val:.3f} DT")
        self.card_late.config(text=str(late_count))
        self.card_count.config(text=str(total_count))
        
        conn.close()

    def convert_to_br(self):
        sel = self.tree.selection()
        if not sel: return
        po_id = sel[0]
        messagebox.showinfo("Action", f"Conversion PO {po_id} vers Bon de Réception à venir.")
        
    def contact_supplier(self):
        messagebox.showinfo("Contact", "Fiche Fournisseur à venir.")

    def print_bc(self):
        messagebox.showinfo("Print", "Génération PDF non implémentée.")
