import tkinter as tk
from tkinter import ttk
import sqlite3
from database import DB_NAME, get_db_connection

class MovementDetailModal:
    def __init__(self, parent, movement_id):
        self.parent = parent
        self.movement_id = movement_id
        self.create_window()
        self.load_data()

    def create_window(self):
        self.top = tk.Toplevel(self.parent)
        self.top.title("Détail du Mouvement")
        self.top.geometry("800x600")
        self.top.configure(bg="white")
        
        from table_styling import apply_global_style
        apply_global_style(self.top)
        
        self.header_lbl = tk.Label(self.top, text="Détail Document", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50")
        self.header_lbl.pack(pady=10)
        
        self.info_frame = tk.Frame(self.top, bg="#f8f9fa", pady=10, relief="solid", bd=1)
        self.info_frame.pack(fill="x", padx=20, pady=10)
        
        self.lbl_ref = tk.Label(self.info_frame, text="", font=("Segoe UI", 12, "bold"), bg="#f8f9fa")
        self.lbl_ref.grid(row=0, column=0, sticky="w", padx=20)
        
        self.lbl_info = tk.Label(self.info_frame, text="", bg="#f8f9fa", justify="left")
        self.lbl_info.grid(row=1, column=0, sticky="w", padx=20, pady=5)
        
        # Grid
        self.tree = ttk.Treeview(self.top, columns=("code", "name", "qty", "price", "total"), show="headings")
        self.tree.heading("code", text="Référence")
        self.tree.heading("name", text="Désignation")
        self.tree.heading("qty", text="Quantité")
        self.tree.heading("price", text="P.U (DT)")
        self.tree.heading("total", text="Total (DT)")
        
        self.tree.column("qty", anchor="e")
        self.tree.column("price", anchor="e")
        self.tree.column("total", anchor="e")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(fill="both", expand=True, padx=20, pady=10)
        
        tk.Button(self.top, text="Fermer", command=self.top.destroy).pack(pady=10)

    def load_data(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Header
        cursor.execute("""
            SELECT m.reference, m.type, m.date_created, d1.name, COALESCE(d2.name, m.motif), m.status
            FROM stock_movements m
            LEFT JOIN depots d1 ON m.source_depot_id = d1.id
            LEFT JOIN depots d2 ON m.dest_depot_id = d2.id
            WHERE m.id=?
        """, (self.movement_id,))
        row = cursor.fetchone()
        
        if row:
            self.lbl_ref.config(text=f"{row[0]} - {row[1]}")
            info = f"Date: {row[2]}\nSource: {row[3]}\nDest/Motif: {row[4]}\nStatut: {row[5]}"
            self.lbl_info.config(text=info)
            
        # Lines
        cursor.execute("SELECT product_barcode, product_name, quantity, unit_price, total_line FROM stock_movement_lines WHERE movement_id=?", (self.movement_id,))
        for line in cursor.fetchall():
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(
                line[0], line[1], f"{line[2]:.3f}", f"{line[3]:.3f}", f"{line[4]:.3f}"
            ), tags=(zebra_tag,))
            
        conn.close()
