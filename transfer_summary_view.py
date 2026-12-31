import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
import tkcalendar
from export_utils import export_treeview_to_csv

class TransferSummaryView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.create_header()
        self.create_kpi_cards()
        self.create_grid()
        self.load_data()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=60)
        header.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header, text="📈 Récapitulatif Sorties (BS) & Transferts (BT)", 
                 font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=10)
        
        # Filter Frame
        filter_frame = tk.Frame(header, bg="white")
        filter_frame.pack(side="right", padx=10)
        
        tk.Label(filter_frame, text="Période:", bg="white").pack(side="left", padx=5)
        self.date_from = tkcalendar.DateEntry(filter_frame, width=10)
        self.date_from.pack(side="left", padx=5)
        # Default start of month
        self.date_from.set_date(datetime.now().replace(day=1))
        
        tk.Label(filter_frame, text="au", bg="white").pack(side="left")
        self.date_to = tkcalendar.DateEntry(filter_frame, width=10)
        self.date_to.pack(side="left", padx=5)
        
        tk.Button(filter_frame, text="🔄 Actualiser", bg="#3498db", fg="white", 
                  relief="flat", command=self.load_data).pack(side="left", padx=10)

    def create_kpi_cards(self):
        kpi_container = tk.Frame(self, bg="#f5f6fa")
        kpi_container.pack(fill="x", padx=10, pady=(0, 10))
        
        self.card_sorties = self.add_card(kpi_container, "Total Sorties (BS)", "0.000 DT", "#e74c3c")
        self.card_transfers = self.add_card(kpi_container, "Total Transferts (BT)", "0.000 DT", "#f39c12")
        self.card_volume = self.add_card(kpi_container, "Volume Articles", "0", "#3498db")
        self.card_activity = self.add_card(kpi_container, "Taux d'Activité", "0 Docs", "#9b59b6")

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
        
        tk.Button(sidebar, text="📊 Exporter Excel", bg="white", relief="solid", bd=1, pady=5, command=self.export).pack(fill="x", pady=2)
        tk.Button(sidebar, text="🖨️ Imprimer Journal", bg="white", relief="solid", bd=1, pady=5, command=self.print_journal).pack(fill="x", pady=2)
        tk.Button(sidebar, text="📈 Vue Comparative", bg="white", relief="solid", bd=1, pady=5, command=self.compare).pack(fill="x", pady=2)
        
        # Grid
        columns = ("date", "type", "count", "qty", "val", "top_depot")
        self.tree = ttk.Treeview(body, columns=columns, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("date", text="Période (Jour)")
        self.tree.heading("type", text="Type")
        self.tree.heading("count", text="Nb Docs")
        self.tree.heading("qty", text="Quantité Totale")
        self.tree.heading("val", text="Valeur H.T (DT)")
        self.tree.heading("top_depot", text="Dépôt le plus actif")
        
        self.tree.column("date", width=100)
        self.tree.column("type", width=80)
        self.tree.column("count", width=60, anchor="center")
        self.tree.column("qty", width=100, anchor="e")
        self.tree.column("val", width=120, anchor="e")
        self.tree.column("top_depot", width=150)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Tags for Types
        self.tree.tag_configure("SORTIE", foreground="#e74c3c")
        self.tree.tag_configure("TRANSFERT", foreground="#f39c12")

    def load_data(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        start = self.date_from.get_date()
        end = self.date_to.get_date() + timedelta(days=1)
        
        # 1. KPIs
        cursor.execute("""
            SELECT type, SUM(total_value), COUNT(id)
            FROM stock_movements
            WHERE date_created >= ? AND date_created < ?
            GROUP BY type
        """, (start, end))
        stats = cursor.fetchall()
        
        val_bs = 0; val_bt = 0
        cnt_bs = 0; cnt_bt = 0
        
        for row in stats:
            if row[0] == 'SORTIE':
                val_bs = row[1] or 0
                cnt_bs = row[2] or 0
            elif row[0] == 'TRANSFERT':
                val_bt = row[1] or 0
                cnt_bt = row[2] or 0
                
        # Get total item quantity (tricky without join, lets assume sum of lines linked to movements in range)
        # Simplified: Just updating value/doc cards first
        self.card_sorties.config(text=f"{val_bs:.3f} DT")
        self.card_transfers.config(text=f"{val_bt:.3f} DT")
        self.card_activity.config(text=f"{cnt_bs + cnt_bt} Docs")
        
        # Volume query
        cursor.execute("""
            SELECT SUM(l.quantity)
            FROM stock_movement_lines l
            JOIN stock_movements m ON l.movement_id = m.id
            WHERE m.date_created >= ? AND m.date_created < ?
        """, (start, end))
        vol = cursor.fetchone()[0] or 0
        self.card_volume.config(text=f"{vol:.0f} Unités")

        # 2. Grid Data (Group by Day & Type)
        # Top Depot logic is complex: subquery or post-process?
        # Let's do a simpler grouping first.
        
        query = """
            SELECT date(m.date_created) as day, m.type, 
                   COUNT(m.id), SUM(m.total_value),
                   (SELECT d.name FROM stock_movements m2 
                    JOIN depots d ON m2.source_depot_id = d.id 
                    WHERE m2.date_created >= substr(m.date_created, 1, 10)
                      AND m2.date_created < substr(m.date_created, 1, 10) || ' 99:99:99' 
                    GROUP BY m2.source_depot_id 
                    ORDER BY COUNT(*) DESC LIMIT 1) as top_depot
            FROM stock_movements m
            WHERE m.date_created >= ? AND m.date_created < ?
            GROUP BY date(m.date_created), m.type
            ORDER BY day DESC
        """
        
        cursor.execute(query, (start, end))
        rows = cursor.fetchall()
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in rows:
            day = row[0]
            m_type = row[1]
            count = row[2]
            val = row[3] or 0
            # Qty for this group? Can be heavy. Let's make it 0 for now or add a subquery if needed. 
            # Trying to keep it fast.
            # Ideally: SUM(lines.quantity) but GROUP BY m.id matches lines... GROUP BY Date needs deep join.
            # Placeholder for Qty in grid to avoid slow query here.
            qty = 0 
            top_depot = row[4] or "-"
            
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(
                day, m_type, count, f"-", f"{val:.3f}", top_depot
            ), tags=(m_type, zebra_tag))
            
        conn.close()

    def export(self):
        export_treeview_to_csv(self.tree, "transfer_summary_export", self)
        
    def print_journal(self):
        messagebox.showinfo("Print", "Impression non implémentée.")
        
    def compare(self):
        messagebox.showinfo("Stats", "Comparaison Sorties vs Ventes à venir.")
