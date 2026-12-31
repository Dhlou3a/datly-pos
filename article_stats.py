import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection

class ArticleStatsWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Analyses & Statistiques")
        self.window.geometry("1000x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1000x700+{x}+{y}")
        
        self.create_layout()
        self.load_stats()

    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="white", height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Frame(self.window, bg="#bdc3c7", height=1).pack(fill="x")
        
        # Title with Icon
        tk.Label(header, text="📊 Tableau de Bord Articles", font=("Segoe UI", 18, "bold"), 
                 bg="white", fg="#2c3e50").pack(side="left", padx=25, pady=10)
                 
        # Date Filter (Mock)
        f_filter = tk.Frame(header, bg="white")
        f_filter.pack(side="right", padx=20)
        tk.Label(f_filter, text="Période:", bg="white", fg="#7f8c8d").pack(side="left", padx=5)
        ttk.Combobox(f_filter, values=["Ce Mois", "Cette Année", "Tout"], state="readonly", width=10).pack(side="left")

        # Main Scrollable Content
        canvas = tk.Canvas(self.window, bg="#f5f6fa", highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.window, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#f5f6fa")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # KPIS Row
        self.kpi_frame = tk.Frame(scrollable_frame, bg="#f5f6fa")
        self.kpi_frame.pack(fill="x", padx=20, pady=20)
        
        # Charts Row
        self.charts_frame = tk.Frame(scrollable_frame, bg="#f5f6fa")
        self.charts_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
    def create_kpi_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", padx=20, pady=15)
        card.pack(side="left", fill="both", expand=True, padx=10)
        
        # Left Border
        tk.Frame(card, bg=color, width=5).pack(side="left", fill="y")
        
        content = tk.Frame(card, bg="white", padx=10)
        content.pack(side="left", fill="both", expand=True)
        
        tk.Label(content, text=title, font=("Segoe UI", 10, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
        tk.Label(content, text=value, font=("Segoe UI", 20, "bold"), fg="#2c3e50", bg="white").pack(anchor="w")

    def load_stats(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Total Items (Calculating value using purchase_price)
            cursor.execute("SELECT COUNT(*), SUM(quantity * purchase_price) FROM stock")
            row = cursor.fetchone()
            total_items = row[0] if row else 0
            total_value = row[1] if row and row[1] else 0.0
            
            # 2. Low Stock
            cursor.execute("SELECT COUNT(*) FROM stock WHERE quantity <= seuil")
            low_stock = cursor.fetchone()[0]
            
            conn.close()
            
            # Render KPIs
            self.create_kpi_card(self.kpi_frame, "Total Articles", str(total_items), "#3498db")
            self.create_kpi_card(self.kpi_frame, "Valeur Stock", f"{total_value:,.2f} TND", "#2ecc71")
            self.create_kpi_card(self.kpi_frame, "Stock Faible", str(low_stock), "#e74c3c")
            
            # Render Charts
            self.draw_top_products_chart()
            self.draw_category_chart()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur calcul stats: {e}", parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def draw_top_products_chart(self):
        # Frame
        frame = tk.Frame(self.charts_frame, bg="white", padx=15, pady=15)
        frame.pack(side="left", fill="both", expand=True, padx=10)
        
        tk.Label(frame, text="🏆 Top 5 Ventes (Volume)", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", pady=(0, 15))
        
        canvas = tk.Canvas(frame, bg="white", height=300, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        
        # Mock Data (Real would join sales table)
        data = [
            ("Lait Délice", 150),
            ("Pain", 120),
            ("Eau Safia", 90),
            ("Fromage", 85),
            ("Yaourt", 60)
        ]
        
        max_val = 160
        bar_width = 40
        gap = 30
        x_start = 50
        y_base = 250
        
        # Axis lines
        canvas.create_line(40, 20, 40, y_base, fill="#bdc3c7", width=2) # Y
        canvas.create_line(40, y_base, 400, y_base, fill="#bdc3c7", width=2) # X
        
        colors = ["#3498db", "#e74c3c", "#f1c40f", "#2ecc71", "#9b59b6"]
        
        for i, (name, val) in enumerate(data):
            h = (val / max_val) * 200 if max_val else 0
            x = x_start + (i * (bar_width + gap))
            y = y_base - h
            
            # Bar
            canvas.create_rectangle(x, y, x + bar_width, y_base, fill=colors[i], outline="")
            
            # Label
            canvas.create_text(x + bar_width/2, y_base + 15, text=name[:6], font=("Arial", 8), fill="#7f8c8d")
            # Value
            canvas.create_text(x + bar_width/2, y - 10, text=str(val), font=("Arial", 9, "bold"), fill="#2c3e50")

    def draw_category_chart(self):
        # Frame
        frame = tk.Frame(self.charts_frame, bg="white", padx=15, pady=15)
        frame.pack(side="left", fill="both", expand=True, padx=10)
        
        tk.Label(frame, text="📦 Répartition par Catégorie", font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", pady=(0, 15))
        
        canvas = tk.Canvas(frame, bg="white", height=300, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        
        # Retrieve real category data counts
        cats = {}
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT category, COUNT(*) FROM stock GROUP BY category")
            for r in cursor.fetchall():
                cat = r[0] if r[0] else "Autre"
                cats[cat] = r[1]
            conn.close()
        except Exception:
            cats = {"A": 10, "B": 20}
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
            
        # Draw Pie Chart (Simple approximation)
        total = sum(cats.values())
        if total == 0: return

        cx, cy, r = 200, 150, 100
        start_angle = 0
        colors = ["#1abc9c", "#2c3e50", "#d35400", "#c0392b", "#7f8c8d", "#8e44ad"]
        
        i = 0
        legend_y = 50
        for cat, count in list(cats.items())[:5]: # Screen top 5 only
            extent = (count / total) * 360
            color = colors[i % len(colors)]
            
            canvas.create_arc(cx-r, cy-r, cx+r, cy+r, start=start_angle, extent=extent, fill=color, outline="white")
            start_angle += extent
            
            # Legend
            canvas.create_rectangle(350, legend_y, 365, legend_y+15, fill=color, outline="")
            canvas.create_text(375, legend_y+7, text=f"{cat} ({count})", anchor="w", font=("Arial", 9))
            legend_y += 25
            i += 1
