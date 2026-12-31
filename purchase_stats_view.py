import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import tkcalendar
import calendar
import math
from database import DB_NAME, get_db_connection

class PurchaseStatsView:
    def __init__(self, parent):
        self.parent = parent
        self.conn = None
        self.setup_ui()
        
        from table_styling import apply_global_style, add_placeholder_rows
        apply_global_style(self.parent)
        add_placeholder_rows(self.tree) # Show grid initially
        
        self.load_data()

    def setup_ui(self):
        # === TOP CONTROLS: PERIOD & FILTERS ===
        control_panel = tk.Frame(self.parent, bg="white", padx=10, pady=10, relief="solid", bd=1)
        control_panel.pack(fill="x", padx=10, pady=(10, 5))

        # Title
        tk.Label(control_panel, text="📈 Statistiques Règlements", font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=(0, 20))

        # Date Range with Quick Selects
        tk.Label(control_panel, text="Du:", bg="white").pack(side="left")
        self.date_from = tkcalendar.DateEntry(control_panel, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_from.pack(side="left", padx=5)
        self.date_from.set_date(datetime(datetime.now().year, datetime.now().month, 1))

        tk.Label(control_panel, text="Au:", bg="white").pack(side="left")
        self.date_to = tkcalendar.DateEntry(control_panel, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_to.pack(side="left", padx=5)

        # Quick Buttons
        qa_frame = tk.Frame(control_panel, bg="white")
        qa_frame.pack(side="left", padx=10)
        tk.Button(qa_frame, text="Ce Mois", font=("Segoe UI", 8), bg="#ecf0f1", relief="flat", command=lambda: self.set_date_range("month")).pack(side="left", padx=1)
        tk.Button(qa_frame, text="Trimestre", font=("Segoe UI", 8), bg="#ecf0f1", relief="flat", command=lambda: self.set_date_range("quarter")).pack(side="left", padx=1)
        tk.Button(qa_frame, text="Année", font=("Segoe UI", 8), bg="#ecf0f1", relief="flat", command=lambda: self.set_date_range("year")).pack(side="left", padx=1)

        # Filters
        ttk.Separator(control_panel, orient="vertical").pack(side="left", fill="y", padx=10)
        
        self.cb_provider = ttk.Combobox(control_panel, values=["Tout Fournisseur"], state="readonly", width=15)
        self.cb_provider.set("Tout Fournisseur")
        self.cb_provider.pack(side="left", padx=5)
        
        self.cb_status = ttk.Combobox(control_panel, values=["Tout Statut", "Validé", "En attente"], state="readonly", width=12)
        self.cb_status.set("Tout Statut")
        self.cb_status.pack(side="left", padx=5)

        # Refresh
        tk.Button(control_panel, text="↻ Actualiser", bg="#0984e3", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=self.load_data).pack(side="right", padx=10)

        # === KPI CARDS ===
        cards_frame = tk.Frame(self.parent, bg="#f1f2f6", pady=10, padx=10)
        cards_frame.pack(fill="x")
        
        self.card_total = self.create_kpi_card(cards_frame, "Total Payé", "0.000 DT", "#27ae60", "💰")
        self.card_pending = self.create_kpi_card(cards_frame, "Total en Attente", "0.000 DT", "#f39c12", "⏳")
        self.card_top_supplier = self.create_kpi_card(cards_frame, "Top Fournisseur", "-", "#8e44ad", "🏆")
        self.card_savings = self.create_kpi_card(cards_frame, "Economie (Remises)", "0.000 DT", "#2980b9", "🏷️")

        # === SPLIT VIEW: CHARTS & GRID ===
        split_content = tk.Frame(self.parent, bg="white")
        split_content.pack(fill="both", expand=True, padx=10, pady=10)

        # Left: Charts (Canvas implementation for zero-dependency)
        charts_frame = tk.Frame(split_content, bg="white", width=400, relief="solid", bd=1)
        charts_frame.pack(side="left", fill="y", padx=(0, 10))
        charts_frame.pack_propagate(False)

        tk.Label(charts_frame, text="📊 Analyse Visuelle", font=("Segoe UI", 10, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w", padx=10, pady=10)
        
        self.chart_canvas = tk.Canvas(charts_frame, bg="white", highlightthickness=0)
        self.chart_canvas.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Right: Grid & Actions
        right_pane = tk.Frame(split_content, bg="white")
        right_pane.pack(side="left", fill="both", expand=True)

        # Actions Toolbar for Grid
        action_bar = tk.Frame(right_pane, bg="white", pady=5)
        action_bar.pack(fill="x")
        
        def _export_stats():
            try:
                from export_utils import export_treeview_to_excel
                export_treeview_to_excel(self.tree, "Statistiques_Achats")
            except Exception as _e:
                messagebox.showerror("Export", f"Export indisponible: {_e}")
        def _show_comp():
            cnt = len(self.tree.get_children())
            messagebox.showinfo("Analyse Comparative", f"{cnt} lignes analysées sur la période sélectionnée.\nUtilisez les filtres de période ci-dessus pour comparer deux plages.")
        tk.Button(action_bar, text="📑 Exporter Excel", bg="#27ae60", fg="white", relief="flat", font=("Segoe UI", 8), command=_export_stats).pack(side="right", padx=5)
        tk.Button(action_bar, text="📊 Analyse Comp.", bg="#34495e", fg="white", relief="flat", font=("Segoe UI", 8), command=_show_comp).pack(side="right", padx=5)
        
        # The Grid
        cols = ("Date", "Référence", "Tiers / Détails", "Mode", "Montant H.T", "TVA", "TTC", "Statut")
        col_widths = [90, 100, 250, 80, 100, 80, 100, 100]
        
        from table_styling import create_styled_table
        self.tree, vsb, hsb, container = create_styled_table(right_pane, cols, col_widths, height=15)
        container.pack(fill="both", expand=True)
        
        # Custom anchors
        for c in ["Montant H.T", "TVA", "TTC"]:
            self.tree.column(c, anchor="e")
        self.tree.column("Statut", anchor="center")
        
        # Tags for status (using foreground to keep zebra stripes)
        self.tree.tag_configure("Validé", foreground="#27ae60")
        self.tree.tag_configure("En attente", foreground="#f39c12")


    def create_kpi_card(self, parent, title, value, color, icon):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, padx=15, pady=10)
        card.pack(side="left", padx=5, fill="y", expand=True)
        
        # Icon
        tk.Label(card, text=icon, font=("Segoe UI", 24), bg="white", fg=color).pack(side="left", padx=(0, 10))
        
        # Text
        txt_frame = tk.Frame(card, bg="white")
        txt_frame.pack(side="left")
        tk.Label(txt_frame, text=title, font=("Segoe UI", 8, "bold"), bg="white", fg="#95a5a6").pack(anchor="w")
        lbl_val = tk.Label(txt_frame, text=value, font=("Segoe UI", 12, "bold"), bg="white", fg="#2c3e50")
        lbl_val.pack(anchor="w")
        return lbl_val

    def set_date_range(self, period):
        today = datetime.now()
        if period == "month":
            self.date_from.set_date(datetime(today.year, today.month, 1))
            self.date_to.set_date(today)
        elif period == "quarter":
            q = (today.month - 1) // 3 + 1
            start_month = (q - 1) * 3 + 1
            self.date_from.set_date(datetime(today.year, start_month, 1))
            self.date_to.set_date(today)
        elif period == "year":
            self.date_from.set_date(datetime(today.year, 1, 1))
            self.date_to.set_date(today)
        self.load_data()

    def load_data(self):
        # Clear Tree
        for i in self.tree.get_children():
            self.tree.delete(i)
            
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Fetch Spending Data (Caisse - Expenses)
            # Need to join with purchase_documents if possible for more details, but caisse is the source of truth for payments
            
            query = """
                SELECT date, reference, partner, description, payment_method, amount, status, category
                FROM caisse 
                WHERE type = 'expense' 
            """
            params = []
            
            # Apply Date Filter
            d_from = self.date_from.get()
            d_to = self.date_to.get()
            if d_from and d_to:
                query += " AND date BETWEEN ? AND ?"
                params.extend([d_from + " 00:00:00", d_to + " 23:59:59"])
                
            # Filters
            provider = self.cb_provider.get()
            if provider != "Tout Fournisseur":
                query += " AND partner = ?"
                params.append(provider)
                
            status = self.cb_status.get()
            if status != "Tout Statut":
                query += " AND status = ?"
                params.append(status)
                
            query += " ORDER BY date DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            total_paye = 0
            total_attente = 0
            suppliers = {}
            payment_modes = {}
            dates_trend = {}
            categories = {}
            
            for row in rows:
                r_date, r_ref, r_partner, r_desc, r_mode, r_amt, r_status, r_cat = row
                
                # Check for table schema match, some might be None if columns newly added
                r_amt = r_amt or 0
                r_partner = r_partner or "Divers"
                r_mode = r_mode or "Espèce"
                r_status = r_status or "Validé"
                r_cat = r_cat or "Autre"
                
                # KPIs
                if r_status == 'Validé':
                    total_paye += r_amt
                elif r_status == 'En attente':
                    total_attente += r_amt
                
                # Top Supplier
                if r_partner:
                    suppliers[r_partner] = suppliers.get(r_partner, 0) + r_amt
                    
                # Payment Mix
                payment_modes[r_mode] = payment_modes.get(r_mode, 0) + 1
                
                # Categories for Pie Chart
                categories[r_cat] = categories.get(r_cat, 0) + r_amt
                
                # Trend (Month)
                try:
                    dt = r_date[:7] # YYYY-MM
                    dates_trend[dt] = dates_trend.get(dt, 0) + r_amt
                except Exception as _err:
                    print(f"[WARN] purchase_stats_view.py:231: {_err}")

                # Grid
                values = (
                    r_date[:10],
                    r_ref or "-",
                    f"{r_partner} ({r_desc})",
                    r_mode,
                    "-", # HT Unknown in simple caisse view
                    "-", # TVA Unknown
                    f"{r_amt:.3f}",
                    r_status
                )
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=values, tags=(r_status, zebra_tag))
                
            # 2. Fetch Savings (Avoir and Avoir Financier)
            cursor.execute("""
                SELECT SUM(total_ttc) FROM purchase_documents 
                WHERE (doc_type = 'avoir' OR doc_type = 'avoir_financier')
                AND date BETWEEN ? AND ?
            """, (self.date_from.get(), self.date_to.get()))
            total_savings = cursor.fetchone()[0] or 0

            # Update Cards
            self.card_total.config(text=f"{total_paye:,.3f} DT")
            self.card_pending.config(text=f"{total_attente:,.3f} DT")
            self.card_savings.config(text=f"{abs(total_savings):,.3f} DT")

            
            if suppliers:
                top_sup = max(suppliers, key=suppliers.get)
                self.card_top_supplier.config(text=f"{top_sup}\n({suppliers[top_sup]:,.0f})")
            else:
                self.card_top_supplier.config(text="-")
                
            # Visual Analytics (Draw on Canvas)
            self.draw_charts(payment_modes, dates_trend, categories)
            
            # Reset Provider Filter options
            unique_providers = sorted(list(suppliers.keys()))
            self.cb_provider['values'] = ["Tout Fournisseur"] + unique_providers
            
            # Fallback for empty data to show design
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree)

            conn.close()
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading stats: {e}")
            messagebox.showerror("Error", f"Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def draw_charts(self, modes, trend, categories):
        self.chart_canvas.delete("all")
        
        # Determine sizes
        # Force a minimum width if not yet rendered
        w_total = self.chart_canvas.winfo_width()
        if w_total < 100: w_total = 400
        
        # 1. Payment Mix (Simple Donut) - Top Left
        cx, cy = 90, 80
        radius = 45
        total_count = sum(modes.values())
        start_angle = 0
        
        colors = ["#3498db", "#e74c3c", "#f1c40f", "#2ecc71", "#9b59b6"]
        
        tk.Label(self.chart_canvas, text="Mix de Paiement", bg="white", font=("Segoe UI", 9, "bold")).place(x=10, y=5)
        
        if total_count > 0:
            for i, (mode, count) in enumerate(modes.items()):
                extent = (count / total_count) * 360
                col = colors[i % len(colors)]
                self.chart_canvas.create_arc(cx-radius, cy-radius, cx+radius, cy+radius, start=start_angle, extent=extent, fill=col, outline="white")
                start_angle += extent
            self.chart_canvas.create_oval(cx-20, cy-20, cx+20, cy+20, fill="white", outline="")
            
            # Simple Legend
            ly = 50
            for i, (mode, count) in enumerate(modes.items()):
                 col = colors[i % len(colors)]
                 self.chart_canvas.create_rectangle(180, ly, 190, ly+10, fill=col, outline="")
                 self.chart_canvas.create_text(195, ly+5, text=f"{mode} ({count})", anchor="w", font=("Segoe UI", 7))
                 ly += 15
        
        # 2. Category Breakdown (Pie) - Middle
        cy_cat = 200
        tk.Label(self.chart_canvas, text="Par Catégorie", bg="white", font=("Segoe UI", 9, "bold")).place(x=10, y=145)
        
        total_cat = sum(categories.values())
        start_angle = 0
        if total_cat > 0:
            i = 0
            for cat, amount in categories.items():
                extent = (amount / total_cat) * 360
                col = colors[(i+2) % len(colors)]
                self.chart_canvas.create_arc(cx-radius, cy_cat-radius, cx+radius, cy_cat+radius, start=start_angle, extent=extent, fill=col, outline="white")
                start_angle += extent
                i += 1
            
            # Legend
            ly = 170
            i = 0
            for cat, amount in categories.items():
                 col = colors[(i+2) % len(colors)]
                 self.chart_canvas.create_rectangle(180, ly, 190, ly+10, fill=col, outline="")
                 self.chart_canvas.create_text(195, ly+5, text=f"{cat or 'Autre'}", anchor="w", font=("Segoe UI", 7))
                 ly += 15
                 i += 1

        # 3. Spending Trend (Line Chart) - Bottom
        chart_y_base = 380
        chart_h = 70
        chart_w = 300
        chart_x_start = 40
        
        tk.Label(self.chart_canvas, text="Évolution (6 mois)", bg="white", font=("Segoe UI", 9, "bold")).place(x=10, y=280)
        
        # Draw axes
        self.chart_canvas.create_line(chart_x_start, chart_y_base + chart_h, chart_x_start + chart_w, chart_y_base + chart_h, fill="#7f8c8d") # X
        self.chart_canvas.create_line(chart_x_start, chart_y_base, chart_x_start, chart_y_base + chart_h, fill="#7f8c8d") # Y
        
        if trend:
            sorted_months = sorted(trend.keys())[-6:] # Last 6 months
            max_val = max(trend.values()) if trend else 1
            
            prev_x, prev_y = None, None
            step_x = chart_w / max(len(sorted_months), 1)
            
            for i, month in enumerate(sorted_months):
                val = trend[month]
                x = chart_x_start + (i * step_x) + (step_x/2)
                y = (chart_y_base + chart_h) - ((val / max_val) * chart_h if max_val else 0)
                
                # Line
                if prev_x is not None:
                    self.chart_canvas.create_line(prev_x, prev_y, x, y, fill="#e74c3c", width=2)
                
                # Point
                self.chart_canvas.create_oval(x-3, y-3, x+3, y+3, fill="#e74c3c", outline="white", width=2)
                    
                # Label
                self.chart_canvas.create_text(x, chart_y_base + chart_h + 10, text=month[5:], font=("Segoe UI", 7))
                
                prev_x, prev_y = x, y
