import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
import tkcalendar
from export_utils import export_treeview_to_csv

class TransferReportView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.create_header()
        self.create_grid()
        self.load_depots()

    def create_header(self):
        header_top = tk.Frame(self, bg="#8e44ad", height=50) # Purple for Stats
        header_top.pack(fill="x")
        tk.Label(header_top, text="📊 Rapport de Transferts & Écarts", font=("Segoe UI", 14, "bold"), fg="white", bg="#8e44ad").pack(side="left", padx=15, pady=10)
        
        # Filter Bar
        filter_frame = tk.Frame(self, bg="white", pady=10)
        filter_frame.pack(fill="x", padx=10, pady=10)
        
        # Source
        tk.Label(filter_frame, text="Source:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        self.cb_source = ttk.Combobox(filter_frame, state="readonly", width=15)
        self.cb_source.pack(side="left", padx=5)
        self.cb_source.bind("<<ComboboxSelected>>", self.load_data)

        # Dest
        tk.Label(filter_frame, text="Destination:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        self.cb_dest = ttk.Combobox(filter_frame, state="readonly", width=15)
        self.cb_dest.pack(side="left", padx=5)
        self.cb_dest.bind("<<ComboboxSelected>>", self.load_data)
        
        # Date
        tk.Button(filter_frame, text="Ce Mois", command=lambda: self.set_date_range(30)).pack(side="left", padx=10)
        
        self.date_from = tkcalendar.DateEntry(filter_frame, width=10)
        self.date_from.pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="au", bg="white").pack(side="left")
        
        self.date_to = tkcalendar.DateEntry(filter_frame, width=10)
        self.date_to.pack(side="left", padx=5)
        
        tk.Button(filter_frame, text="🔍 Filtrer", bg="#3498db", fg="white", command=self.load_data).pack(side="left", padx=15)
        
        # Gap Toggle
        self.var_gap_only = tk.BooleanVar(value=False)
        tk.Checkbutton(filter_frame, text="Voir Écarts Seulement", variable=self.var_gap_only, bg="white", command=self.load_data).pack(side="left", padx=15)

    def create_grid(self):
        body = tk.Frame(self, bg="#f5f6fa")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Sidebar
        sidebar = tk.Frame(body, bg="#f5f6fa", width=150)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        
        tk.Button(sidebar, text="📊 Exporter Excel", bg="white", relief="solid", bd=1, pady=5, command=self.export).pack(fill="x", pady=2)
        tk.Button(sidebar, text="🖨️ Imprimer État", bg="white", relief="solid", bd=1, pady=5, command=self.print_report).pack(fill="x", pady=2)
        
        # Tree
        columns = ("date", "ref", "source", "dest", "article", "sent", "rec", "value", "gap")
        self.tree = ttk.Treeview(body, columns=columns, show="headings")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("date", text="Date Validation")
        self.tree.heading("ref", text="N° Bon")
        self.tree.heading("source", text="Source")
        self.tree.heading("dest", text="Destination")
        self.tree.heading("article", text="Article / Ref")
        self.tree.heading("sent", text="Qté Envoyée")
        self.tree.heading("rec", text="Qté Reçue")
        self.tree.heading("value", text="Valeur (DT)")
        self.tree.heading("gap", text="Écart")
        
        self.tree.column("date", width=100)
        self.tree.column("ref", width=80)
        self.tree.column("source", width=100)
        self.tree.column("dest", width=100)
        self.tree.column("article", width=200)
        self.tree.column("sent", width=80, anchor="e")
        self.tree.column("rec", width=80, anchor="e")
        self.tree.column("value", width=100, anchor="e")
        self.tree.column("gap", width=80, anchor="e")
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Tags
        self.tree.tag_configure("gap", foreground="red")
        
        # Footer Totals
        self.footer = tk.Frame(self, bg="#ecf0f1", height=30)
        self.footer.pack(fill="x")
        self.lbl_total = tk.Label(self.footer, text="Total Valeur Transferée: 0.000 DT", bg="#ecf0f1", font=("Segoe UI", 10, "bold"))
        self.lbl_total.pack(side="right", padx=20)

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
        
    def set_date_range(self, days):
        self.date_to.set_date(datetime.now())
        self.date_from.set_date(datetime.now() - timedelta(days=days))
        self.load_data()

    def load_data(self, event=None):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        start = self.date_from.get_date()
        end = self.date_to.get_date() + timedelta(days=1)
        
        query = """
            SELECT m.date_created, m.reference, d1.name, d2.name, 
                   l.product_name, l.quantity, m.status, l.total_line
            FROM stock_movement_lines l
            JOIN stock_movements m ON l.movement_id = m.id
            LEFT JOIN depots d1 ON m.source_depot_id = d1.id
            LEFT JOIN depots d2 ON m.dest_depot_id = d2.id
            WHERE m.type = 'TRANSFERT' AND m.date_created >= ? AND m.date_created < ?
        """
        params = [start, end]
        
        if self.cb_source.get() != "Tous":
            query += " AND d1.name=?"
            params.append(self.cb_source.get())
            
        if self.cb_dest.get() != "Tous":
            query += " AND d2.name=?"
            params.append(self.cb_dest.get())
            
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        total_val = 0
            
        for row in rows:
            date_str = row[0]
            ref = row[1]
            src = row[2]
            dest = row[3] or "N/A"
            art = row[4]
            qty_sent = row[5]
            status = row[6]
            val = row[7]
            
            # Logic: If Validé, Received = Sent. If En transit, Received = 0.
            qty_rec = qty_sent if status == "Validé" else 0
            gap = qty_sent - qty_rec
            
            if self.var_gap_only.get() and gap == 0:
                continue
                
            tag = "gap" if gap > 0 else ""
            
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(
                date_str, ref, src, dest, art,
                f"{qty_sent:.3f}", f"{qty_rec:.3f}", 
                f"{val:.3f}", f"{gap:.3f}"
            ), tags=(tag, zebra_tag))
            
            total_val += val
            
        self.lbl_total.config(text=f"Total Valeur Transferée: {total_val:.3f} DT")
        conn.close()

    def export(self):
        export_treeview_to_csv(self.tree, "transfer_report_export", self)
        
    def print_report(self):
        messagebox.showinfo("Print", "Impression non implémentée.")
