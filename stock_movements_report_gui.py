import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection
from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders

from export_utils import export_treeview_to_csv

class StockMovementWindow:
    def __init__(self, parent, initial_product=None, initial_type=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapport des Mouvements de Stock")
        self.window.title("Rapport des Mouvements de Stock")
        self.window.geometry("1400x850")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa") # Professional background
        self.initial_product = initial_product
        self.initial_type = initial_type
        
        # Center window
        self.window.update_idletasks()
        w, h = 1400, 850
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        self.create_layout()
        self.load_data()
        
    def create_layout(self):
        # 1. Header
        header = tk.Frame(self.window, bg="#1e3799", height=80)
        header.pack(fill="x")
        
        tk.Label(header, text="📊 Historique des Mouvements", font=("Segoe UI", 20, "bold"), 
                 bg="#1e3799", fg="white").pack(side="left", padx=30, pady=20)
                 
        start_date_frame = tk.Frame(header, bg="#1e3799")
        start_date_frame.pack(side="right", padx=30)
        
        # 2. Controls / Filters
        ctrl_frame = tk.Frame(self.window, bg="white", padx=20, pady=20)
        ctrl_frame.pack(fill="x", padx=30, pady=20)
        
        # Article Filter
        tk.Label(ctrl_frame, text="Article:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.search_ent = tk.Entry(ctrl_frame, width=20, font=("Segoe UI", 9), bd=1, relief="solid")
        self.search_ent.pack(side="left", padx=5)
        self.search_ent.bind("<Return>", lambda e: self.load_data())
        
        if self.initial_product:
            self.search_ent.insert(0, self.initial_product)
        
        # Type Filter
        tk.Label(ctrl_frame, text="Type:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(15, 0))
        self.type_cb = ttk.Combobox(ctrl_frame, values=["-- Tous --", "ENTRY", "EXIT", "TRANSFER", "RETURN", "LOSS", "ADJUSTMENT"], state="readonly", width=12)
        self.type_cb.pack(side="left", padx=5)
        
        if self.initial_type:
            self.type_cb.set(self.initial_type)
        else:
            self.type_cb.current(0)
            
        self.type_cb.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
        # Date Filter
        tk.Label(ctrl_frame, text="Date Min:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(15, 0))
        self.date_min = tkcalendar.DateEntry(ctrl_frame, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_min.pack(side="left", padx=5)
        
        tk.Button(ctrl_frame, text="🔍 Filtrer", command=self.load_data, bg="#2980b9", fg="white", relief="flat", padx=10).pack(side="left", padx=15)
        
        tk.Button(ctrl_frame, text="📤 Exporter", bg="#27ae60", fg="white", relief="flat", padx=10, command=self.export_data).pack(side="right")

        # 3. Data Table
        cols = ("ID", "DATE", "HEURE", "ARTICLE", "TYPE", "QTE", "UTILISATEUR", "NOTES", "REFERENCE")
        widths = [50, 100, 80, 250, 100, 80, 120, 250, 150]
        
        self.tree, vsb, hsb, container = create_styled_table(self.window, cols, widths, height=20)
        container.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        
        # Color tags
        self.tree.tag_configure('ENTRY', foreground='#27ae60')
        self.tree.tag_configure('EXIT', foreground='#c0392b')
        self.tree.tag_configure('TRANSFER', foreground='#2980b9')
        self.tree.tag_configure('LOSS', foreground='#e74c3c', font=("Segoe UI", 9, "bold"))
        
    def load_data(self):
        clear_and_fill_placeholders(self.tree, 30)
        
        # Build query
        term = self.search_ent.get().strip()
        m_type = self.type_cb.get()
        d_min = self.date_min.get().strip()
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT m.id, COALESCE(m.date_created, m.created_at, m.date), s.product_name, m.movement_type, m.quantity, m.user_id, m.notes, m.reference
                FROM stock_movements m
                LEFT JOIN stock s ON m.product_id = s.id
                WHERE 1=1
            """
            params = []
            
            if term:
                query += " AND s.product_name LIKE ?"
                params.append(f"%{term}%")
            
            if m_type != "-- Tous --":
                # Handle variants like ADJUSTMENT_PLUS/MINUS
                if m_type == "ADJUSTMENT":
                    query += " AND m.movement_type LIKE 'ADJUSTMENT%'"
                else:
                    query += " AND m.movement_type = ?"
                    params.append(m_type)
                    
            if d_min:
                query += " AND COALESCE(m.date_created, m.created_at, m.date) >= ?"
                params.append(d_min)
                
            query += " ORDER BY COALESCE(m.date_created, m.created_at, m.date) DESC LIMIT 500"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            # Clear placeholders
            for item in self.tree.get_children(): self.tree.delete(item)
            
            if not rows:
                add_placeholder_rows(self.tree, 30)
                return
                
            for idx, r in enumerate(rows):
                # Parse date
                dt = r[1]
                date_part = dt[:10]
                time_part = dt[11:16] if len(dt) > 16 else ""
                
                m_type_raw = r[3]
                
                # Tag logic
                tag = 'oddrow' if idx % 2 != 0 else 'evenrow'
                if 'ENTRY' in m_type_raw or 'RETURN' in m_type_raw: tag = 'ENTRY'
                elif 'EXIT' in m_type_raw: tag = 'EXIT'
                elif 'LOSS' in m_type_raw: tag = 'LOSS'
                elif 'TRANSFER' in m_type_raw: tag = 'TRANSFER'
                
                self.tree.insert("", "end", values=(
                    r[0], date_part, time_part, r[2], m_type_raw, 
                    f"{float(r[4] or 0):.2f}", f"User #{r[5]}", r[6] or "", r[7] or ""
                ), tags=(tag,))
                
            if len(rows) < 30: add_placeholder_rows(self.tree, 30-len(rows))
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading movements: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def export_data(self):
        export_treeview_to_csv(self.tree, "mouvements_stock", self.window)
