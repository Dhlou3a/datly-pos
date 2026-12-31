import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
import tkcalendar

class ReconciliationReportView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.create_header()
        self.create_kpi_cards()
        self.create_grid()
        self.load_depots()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=60)
        header.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header, text="📋 Rapprochement Dépôts (BS / BR)", 
                 font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=10)
        
        # Filter Frame
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right", padx=10)
        
        # Route Filter
        tk.Label(filter_frame, text="De:", bg="white").pack(side="left", padx=5)
        self.cb_source = ttk.Combobox(filter_frame, state="readonly", width=12)
        self.cb_source.pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="Vers:", bg="white").pack(side="left", padx=5)
        self.cb_dest = ttk.Combobox(filter_frame, state="readonly", width=12)
        self.cb_dest.pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="|", bg="white", fg="#bdc3c7").pack(side="left", padx=10)
        
        # Date
        self.date_from = tkcalendar.DateEntry(filter_frame, width=10)
        self.date_from.pack(side="left", padx=5)
        self.date_from.set_date(datetime.now() - timedelta(days=30))
        
        tk.Label(filter_frame, text="au", bg="white").pack(side="left")
        self.date_to = tkcalendar.DateEntry(filter_frame, width=10)
        self.date_to.pack(side="left", padx=5)
        
        tk.Button(filter_frame, text="🔍 Auditer", bg="#3498db", fg="white", 
                  relief="flat", command=self.load_data).pack(side="left", padx=10)

    def create_kpi_cards(self):
        kpi_container = tk.Frame(self, bg="#f5f6fa")
        kpi_container.pack(fill="x", padx=10, pady=(0, 10))
        
        self.card_transit = self.add_card(kpi_container, "Valeur En Transit", "0.000 DT", "#f39c12")
        self.card_missing = self.add_card(kpi_container, "Alertes Stock Manquant", "0 Docs", "#c0392b")
        self.card_match = self.add_card(kpi_container, "Transferts Conformes", "0 Docs", "#27ae60")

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
        sidebar = tk.Frame(body, bg="#f5f6fa", width=150)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        
        tk.Button(sidebar, text="🔍 Examiner Écart", bg="white", relief="solid", bd=1, pady=5, command=self.examine).pack(fill="x", pady=2)
        tk.Button(sidebar, text="📊 Exporter Audit", bg="white", relief="solid", bd=1, pady=5, command=self.export).pack(fill="x", pady=2)
        tk.Button(sidebar, text="✅ Valider Perte", bg="white", relief="solid", bd=1, pady=5, command=self.validate_loss).pack(fill="x", pady=2)
        
        # Grid
        columns = ("ref_bs", "ref_br", "article", "sent", "rec", "gap", "status")
        self.tree = ttk.Treeview(body, columns=columns, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("ref_bs", text="N° BS (Sortie)")
        self.tree.heading("ref_br", text="N° BR (Source)")
        self.tree.heading("article", text="Article / Ref")
        self.tree.heading("sent", text="Qté Sortie")
        self.tree.heading("rec", text="Qté Reçue")
        self.tree.heading("gap", text="Écart")
        self.tree.heading("status", text="Statut")
        
        self.tree.column("ref_bs", width=100)
        self.tree.column("ref_br", width=100)
        self.tree.column("article", width=250)
        self.tree.column("sent", width=80, anchor="e")
        self.tree.column("rec", width=80, anchor="e")
        self.tree.column("gap", width=80, anchor="e")
        self.tree.column("status", width=120)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Tags
        self.tree.tag_configure("alert", foreground="#c0392b", font=("Segoe UI", 9, "bold"))
        self.tree.tag_configure("transit", foreground="#f39c12")
        self.tree.tag_configure("ok", foreground="#27ae60")

    def load_depots(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM depots")
        depots = ["Tous"] + [row[0] for row in cursor.fetchall()]
        self.cb_source['values'] = depots
        self.cb_source.current(0)
        self.cb_dest['values'] = depots
        self.cb_dest.current(0)
        conn.close()

    def load_data(self, event=None):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        start = self.date_from.get_date()
        end = self.date_to.get_date() + timedelta(days=1)
        
        # Complex Query:
        # Join Movements -> Lines
        # Calculate Received: If status=Validé, use received_quantity. If NULL, assume Sent (Legacy).
        # Only TRANSFERT type.
        
        query = """
            SELECT m.reference, m.status, l.product_name, l.quantity, l.received_quantity, 
                   d1.name, d2.name, l.total_line
            FROM stock_movement_lines l
            JOIN stock_movements m ON l.movement_id = m.id
            LEFT JOIN depots d1 ON m.source_depot_id = d1.id
            LEFT JOIN depots d2 ON m.dest_depot_id = d2.id
            WHERE m.type = 'TRANSFERT' AND m.date_created >= ? AND m.date_created < ?
        """
        params = [start, end]
        
        if self.cb_source.get() != "Tous":
            query += " AND d1.name = ?"
            params.append(self.cb_source.get())
            
        if self.cb_dest.get() != "Tous":
            query += " AND d2.name = ?"
            params.append(self.cb_dest.get())
            
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        transit_val = 0
        missing_count = 0
        match_count = 0
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in rows:
            ref = row[0]
            status = row[1]
            art = row[2]
            qty_sent = row[3]
            qty_rec_db = row[4]
            total_line = row[7] or 0
            
            # Logic
            qty_rec = 0
            gap = 0
            display_status = status
            tag = ""
            
            if status == "En transit":
                qty_rec = 0 # Not arrived yet
                gap = qty_sent
                display_status = "En Cours..."
                tag = "transit"
                transit_val += total_line
            elif status == "Validé":
                # If DB has specific received qty, use it. Else assume full match.
                if qty_rec_db is not None:
                    qty_rec = qty_rec_db
                else:
                    qty_rec = qty_sent # Legacy assumption
                
                gap = qty_sent - qty_rec
                
                if gap > 0.001: # Float margin
                    display_status = "Manquant (Perte)"
                    tag = "alert"
                    missing_count += 1
                elif gap < -0.001:
                    display_status = "Excédent"
                    tag = "alert"
                else:
                    display_status = "Conforme"
                    tag = "ok"
                    match_count += 1
            
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(
                ref,
                "Auto", # BR Ref usually linked or same?
                art,
                f"{qty_sent:.3f}",
                f"{qty_rec:.3f}",
                f"{gap:.3f}",
                display_status
            ), tags=(tag, zebra_tag))
            
        # Update KPIs
        self.card_transit.config(text=f"{transit_val:.3f} DT")
        self.card_missing.config(text=f"{missing_count} Lignes")
        self.card_match.config(text=f"{match_count} Lignes")
        
        conn.close()

    def examine(self):
        messagebox.showinfo("Information", "Cette fonctionnalité d'examen détaillé est en cours d'implémentation.")

    def export(self):
        messagebox.showinfo("Export", "L'exportation Excel sera disponible dans une prochaine mise à jour.")

    def validate_loss(self):
        # Admin function to officially accept the loss (e.g., generate a 'Pertes et Profits' expense).
        # This prevents the gap from appearing as 'Pending' if logic changes.
        messagebox.showinfo("Sécurité", "Validation de perte : accès restreint à l'administrateur système.")
