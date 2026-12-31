import tkinter as tk
from tkinter import ttk, filedialog
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_all_transactions, get_db_connection
from datetime import datetime
import tkcalendar
import os
from PIL import Image, ImageTk

class DisbursementWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Dépenses")
        self.window.geometry("1300x800")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        # Center the window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f'1300x800+{x}+{y}')
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        
    def create_layout(self):
        # === LEFT SIDEBAR ===
        sidebar = tk.Frame(self.window, bg="white", width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        
        # Header
        tk.Label(sidebar, text="💸 Gestion Dépenses", font=("Segoe UI", 12, "bold"), 
                 bg="#c0392b", fg="white", pady=10).pack(fill="x")
        
        # Sidebar Menu Items
        menu_items = [
            ("📊", "Tableau de Bord", self.show_dashboard),
            ("💸", "Nouvelle Dépense", self.show_new_expense),
            ("📖", "Registre Dépenses", self.show_expense_ledger),
            ("📁", "Catégories", self.show_categories),
            ("🧾", "Documents & Reçus", self.show_documents),
        ]
        
        for icon, text, cmd in menu_items:
            btn = tk.Frame(sidebar, bg="white", cursor="hand2", highlightthickness=0)
            btn.pack(fill="x", pady=1)
            lbl = tk.Label(btn, text=f"  {icon} {text}", font=("Segoe UI", 9), 
                     bg="white", fg="#2c3e50", anchor="w", padx=15, pady=8, highlightthickness=0)
            lbl.pack(fill="x")

            def on_enter(e, b=btn, l=lbl):
                b.config(bg="#f1f2f6")
                l.config(bg="#f1f2f6")
            
            def on_leave(e, b=btn, l=lbl):
                b.config(bg="white")
                l.config(bg="white")

            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
            lbl.bind("<Enter>", on_enter)
            lbl.bind("<Leave>", on_leave)
            if cmd:
                btn.bind("<Button-1>", lambda e, c=cmd: c())
                lbl.bind("<Button-1>", lambda e, c=cmd: c())

        # === MAIN CONTENT CONTAINER ===
        self.main_content = tk.Frame(self.window, bg="white")
        self.main_content.pack(side="left", fill="both", expand=True)
        
        # Show Dashboard by default
        self.show_dashboard()
    
    def clear_main_content(self):
        for widget in self.main_content.winfo_children():
            widget.destroy()
    
    
    # ========== DASHBOARD ==========
    def show_dashboard(self):
        self.clear_main_content()
        
        # === HEADER BAR ===
        header = tk.Frame(self.main_content, bg="#2c3e50", height=65)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📊 Tableau de Bord", font=("Segoe UI", 16, "bold"), 
                 bg="#2c3e50", fg="white").pack(side="left", padx=30)
        
        # Filters in Header
        filters_f = tk.Frame(header, bg="#2c3e50")
        filters_f.pack(side="right", padx=30)
        
        # Period
        self.period_var = tk.StringVar(value="Ce Mois")
        period_combo = ttk.Combobox(filters_f, textvariable=self.period_var, 
                                     values=["Aujourd'hui", "Ce Mois", "Année", "Custom"], 
                                     width=15, state="readonly")
        period_combo.pack(side="right", padx=5)
        period_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_dashboard())
        tk.Label(filters_f, text="📅 Période:", bg="#2c3e50", fg="white", font=("Segoe UI", 9)).pack(side="right", padx=5)

        
        # === MAIN CONTENT ===
        main_scroll = tk.Frame(self.main_content, bg="#f8f9fa")
        main_scroll.pack(fill="both", expand=True)
        
        # Upper Container (KPIs)
        kpi_container = tk.Frame(main_scroll, bg="#f8f9fa", padx=30, pady=25)
        kpi_container.pack(fill="x")
        
        self.load_kpi_data(kpi_container)
        
        # Middle Container (Charts)
        charts_container = tk.Frame(main_scroll, bg="#f8f9fa", padx=30, pady=10)
        charts_container.pack(fill="both", expand=True)
        
        # Modern Card Style for charts
        def create_chart_card(parent, title):
            card = tk.Frame(parent, bg="white", highlightthickness=1, highlightbackground="#dee2e6")
            card.pack(side="left", fill="both", expand=True, padx=8)
            tk.Label(card, text=title, font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50", pady=15).pack(anchor="w", padx=20)
            inner = tk.Frame(card, bg="white")
            inner.pack(fill="both", expand=True, padx=20, pady=(0, 20))
            return inner

        pie_inner = create_chart_card(charts_container, "📊 Répartition par Catégorie")
        self.create_pie_chart(pie_inner)
        
        bar_inner = create_chart_card(charts_container, "📈 Flux de Trésorerie (30j)")
        self.create_bar_chart(bar_inner)
        
        # Bottom/Right Extension (Recent Info)
        info_panel = tk.Frame(main_scroll, bg="#f8f9fa", padx=30, pady=20)
        info_panel.pack(fill="x")
        
        # Recent Info section removed as requested
        pass
    
    def refresh_dashboard(self):
        """Refresh dashboard with new filters"""
        self.show_dashboard()
    
    def get_exchange_rate(self):
        """Get TND to MYR exchange rate (1 TND ≈ 1.47 MYR as of 2024)"""
        return 1.47
    
    def format_currency(self, amount):
        """Format amount based on selected currency"""
        # Always TND
        return f"{amount:,.3f} TND"
    
    def get_date_filter(self):
        """Get SQL date filter based on selected period"""
        period = self.period_var.get()
        if period == "Aujourd'hui":
            return "date >= date('now')"
        elif period == "Ce Mois":
            return "strftime('%Y-%m', date) = strftime('%Y-%m', 'now')"
        elif period == "Année":
            return "strftime('%Y', date) = strftime('%Y', 'now')"
        return "1=1"  # Custom/All
    
    def load_kpi_data(self, parent):
        """Load and display premium KPI cards"""
        kpi_frame = tk.Frame(parent, bg="#f8f9fa")
        kpi_frame.pack(fill="x")
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            date_filter = self.get_date_filter()
            
            # Total Dépenses
            cursor.execute(f"SELECT SUM(amount) FROM caisse WHERE type='expense' AND {date_filter}")
            total_expenses = cursor.fetchone()[0] or 0
            
            # Top Catégorie
            cursor.execute(f"""
                SELECT category, SUM(amount) as total 
                FROM caisse 
                WHERE type='expense' AND {date_filter}
                GROUP BY category 
                ORDER BY total DESC LIMIT 1
            """)
            top_cat_row = cursor.fetchone()
            top_category = top_cat_row[0] if top_cat_row else "Aucune"
            top_val = top_cat_row[1] if top_cat_row else 0
            
            # Ratio Revenu
            cursor.execute(f"SELECT SUM(amount) FROM caisse WHERE type IN ('income', 'IN', 'in') AND {date_filter}")
            total_rev = cursor.fetchone()[0] or 0
            expense_ratio = (total_expenses / total_rev * 100) if total_rev > 0 else 0
            
            conn.close()
        except Exception:
            total_expenses = expense_ratio = 0; top_category = "N/A"; top_val = 0
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        cards = [
            ("💰", "DÉPENSES TOTALES", f"{total_expenses:,.3f} TND", "#e74c3c", "Flux sortant"),
            ("🏷️", "TOP CATÉGORIE", top_category, "#3498db", f"{top_val:,.3f} TND"),
            ("📈", "RATIO / REVENUS", f"{expense_ratio:.1f}%", "#27ae60", "Indice de santé")
        ]

        for i, (icon, title, val, color, sub) in enumerate(cards):
            card = tk.Frame(kpi_frame, bg="white", highlightthickness=1, highlightbackground="#dee2e6")
            card.pack(side="left", fill="both", expand=True, padx=8)
            
            # Left strip for color
            strip = tk.Frame(card, bg=color, width=4)
            strip.pack(side="left", fill="both")
            
            inner = tk.Frame(card, bg="white", padx=15, pady=15)
            inner.pack(side="left", fill="both", expand=True)
            
            # Header
            head_f = tk.Frame(inner, bg="white")
            head_f.pack(fill="x")
            
            tk.Label(head_f, text=icon, font=("Segoe UI", 14), bg="white").pack(side="left")
            tk.Label(head_f, text=title, font=("Segoe UI", 8, "bold"), bg="white", fg="#6c757d").pack(side="left", padx=10)
            
            # Value
            tk.Label(inner, text=val, font=("Segoe UI", 18, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", pady=(5, 0))
            
            # Subtext badge
            b_f = tk.Frame(inner, bg="#f8f9fa", padx=8, pady=2)
            b_f.pack(anchor="w", pady=(5, 0))
            tk.Label(b_f, text=sub, font=("Segoe UI", 7, "bold"), bg="#f8f9fa", fg=color).pack()
    
    def create_pie_chart(self, parent):
        """Create pie chart for expense distribution by category"""
        canvas_frame = tk.Frame(parent, bg="white", height=300)
        canvas_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            date_filter = self.get_date_filter()
            cursor.execute(f"""
                SELECT category, SUM(amount) as total
                FROM caisse
                WHERE type='expense' AND {date_filter}
                GROUP BY category
                ORDER BY total DESC
                LIMIT 8
            """)
            
            data = cursor.fetchall()
            conn.close()
            
            if not data:
                tk.Label(canvas_frame, text="Aucune donnée disponible", 
                        font=("Segoe UI", 10, "italic"), bg="white", fg="#95a5a6").pack(expand=True)
                return
            
            # Create canvas for pie chart
            canvas = tk.Canvas(canvas_frame, bg="white", width=400, height=250, highlightthickness=0)
            canvas.pack(expand=True)
            
            # Calculate totals
            total = sum(row[1] for row in data)
            
            # Colors for pie slices
            colors = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6", "#1abc9c", "#e67e22", "#95a5a6"]
            
            # Draw pie chart
            center_x, center_y = 150, 125
            radius = 80
            start_angle = 0
            
            legend_x = 320
            legend_y = 30
            
            for i, (category, amount) in enumerate(data):
                amount = float(amount or 0)
                cat_label = str(category or "Autre")[:12]
                percentage = (amount / total) * 100
                extent = (amount / total) * 360
                
                color = colors[i % len(colors)]
                
                # Draw slice
                canvas.create_arc(
                    center_x - radius, center_y - radius,
                    center_x + radius, center_y + radius,
                    start=start_angle, extent=extent,
                    fill=color, outline="white", width=2
                )
                
                # Draw legend
                canvas.create_rectangle(legend_x, legend_y + (i * 25), 
                                       legend_x + 15, legend_y + (i * 25) + 15,
                                       fill=color, outline="")
                canvas.create_text(legend_x + 20, legend_y + (i * 25) + 7,
                                  text=f"{cat_label} ({percentage:.1f}%)",
                                  anchor="w", font=("Segoe UI", 8), fill="#2c3e50")
                
                start_angle += extent
                
        except Exception as e:
            print(f"Error creating pie chart: {e}")
            tk.Label(canvas_frame, text="Erreur de chargement", 
                    font=("Segoe UI", 10), bg="white", fg="#e74c3c").pack(expand=True)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def create_bar_chart(self, parent):
        """Create bar chart for cash flow (Revenue vs Expenses)"""
        canvas_frame = tk.Frame(parent, bg="white", height=300)
        canvas_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get weekly data for last 30 days
            cursor.execute("""
                SELECT 
                    strftime('%W', date) as week,
                    SUM(CASE WHEN type='IN' THEN amount ELSE 0 END) as revenue,
                    SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expenses
                FROM caisse
                WHERE date >= date('now', '-30 days')
                GROUP BY week
                ORDER BY week
            """)
            
            data = cursor.fetchall()
            conn.close()
            
            if not data:
                tk.Label(canvas_frame, text="Aucune donnée disponible",
                        font=("Segoe UI", 10, "italic"), bg="white", fg="#95a5a6").pack(expand=True)
                return
            
            # Create canvas
            canvas = tk.Canvas(canvas_frame, bg="white", width=400, height=250, highlightthickness=0)
            canvas.pack(expand=True)
            
            # Chart dimensions
            chart_x = 50
            chart_y = 30
            chart_width = 350
            chart_height = 180
            
            # Find max value for scaling
            max_val = max(max(row[1], row[2]) for row in data)
            if max_val == 0: max_val = 1
            
            # Draw axes
            canvas.create_line(chart_x, chart_y + chart_height, 
                             chart_x + chart_width, chart_y + chart_height,
                             fill="#2c3e50", width=2)
            canvas.create_line(chart_x, chart_y, chart_x, chart_y + chart_height,
                             fill="#2c3e50", width=2)
            
            # Draw bars
            bar_width = (chart_width / len(data)) / 3
            spacing = bar_width / 2
            
            for i, (week, revenue, expenses) in enumerate(data):
                x_pos = chart_x + (i * (bar_width * 3 + spacing))
                
                # Revenue bar (green)
                rev_height = (revenue / max_val) * chart_height
                canvas.create_rectangle(
                    x_pos, chart_y + chart_height - rev_height,
                    x_pos + bar_width, chart_y + chart_height,
                    fill="#27ae60", outline=""
                )
                
                # Expense bar (red)
                exp_height = (expenses / max_val) * chart_height
                canvas.create_rectangle(
                    x_pos + bar_width + 5, chart_y + chart_height - exp_height,
                    x_pos + (bar_width * 2) + 5, chart_y + chart_height,
                    fill="#e74c3c", outline=""
                )
                
                # Week label
                canvas.create_text(x_pos + bar_width, chart_y + chart_height + 15,
                                  text=f"S{int(week)}", font=("Segoe UI", 7), fill="#7f8c8d")
            
            # Legend
            canvas.create_rectangle(chart_x + chart_width - 120, 10, 
                                   chart_x + chart_width - 105, 20, fill="#27ae60")
            canvas.create_text(chart_x + chart_width - 100, 15, text="Entrées",
                              anchor="w", font=("Segoe UI", 8), fill="#2c3e50")
            
            canvas.create_rectangle(chart_x + chart_width - 120, 25,
                                   chart_x + chart_width - 105, 35, fill="#e74c3c")
            canvas.create_text(chart_x + chart_width - 100, 30, text="Sorties",
                              anchor="w", font=("Segoe UI", 8), fill="#2c3e50")
            
        except Exception as e:
            print(f"Error creating bar chart: {e}")
            tk.Label(canvas_frame, text="Erreur de chargement",
                    font=("Segoe UI", 10), bg="white", fg="#e74c3c").pack(expand=True)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    

    
    def load_recent_activity(self, parent):
        """Load recent expense transactions with a premium list view"""
        activity_frame = tk.Frame(parent, bg="white")
        activity_frame.pack(fill="both", expand=True, pady=(15, 0))
        
        # Header for the list
        h_row = tk.Frame(activity_frame, bg="#f8f9fa", pady=8, padx=15)
        h_row.pack(fill="x")
        
        tk.Label(h_row, text="Bénéficiaire / Description", font=("Segoe UI", 8, "bold"), bg="#f8f9fa", fg="#6c757d").pack(side="left")
        tk.Label(h_row, text="Catégorie", font=("Segoe UI", 8, "bold"), bg="#f8f9fa", fg="#6c757d").pack(side="left", padx=150)
        tk.Label(h_row, text="Montant", font=("Segoe UI", 8, "bold"), bg="#f8f9fa", fg="#6c757d").pack(side="right")

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT date, description, amount, category, payment_method
                FROM caisse
                WHERE type='expense'
                ORDER BY date DESC
                LIMIT 6
            """)
            
            transactions = cursor.fetchall()
            conn.close()
            
            if not transactions:
                tk.Label(activity_frame, text="Aucune dépense récente", font=("Segoe UI", 9, "italic"), bg="white", fg="#adb5bd").pack(pady=20)
                return

            for i, (date, desc, amount, category, method) in enumerate(transactions):
                item_f = tk.Frame(activity_frame, bg="white", pady=10, padx=15)
                item_f.pack(fill="x")
                
                # Bottom border for items
                if i < len(transactions) - 1:
                    tk.Frame(activity_frame, bg="#f8f9fa", height=1).pack(fill="x", padx=15)
                
                # Info Group
                info_v = tk.Frame(item_f, bg="white")
                info_v.pack(side="left")
                
                tk.Label(info_v, text=desc[:45], font=("Segoe UI", 9, "bold"), bg="white", fg="#2c3e50").pack(anchor="w")
                tk.Label(info_v, text=f"📅 {date[:10]} • {method}", font=("Segoe UI", 8), bg="white", fg="#95a5a6").pack(anchor="w")
                
                # Category Badge
                cat_f = tk.Frame(item_f, bg="#e9ecef", padx=10, pady=3)
                cat_f.place(relx=0.55, rely=0.5, anchor="center")
                tk.Label(cat_f, text=category, font=("Segoe UI", 7, "bold"), bg="#e9ecef", fg="#495057").pack()
                
                # Amount
                tk.Label(item_f, text=f"- {amount:,.3f} TND", font=("Segoe UI", 10, "bold"), bg="white", fg="#e74c3c").pack(side="right")
                
        except Exception as e:
            print(f"Error loading recent activity: {e}")
            tk.Label(activity_frame, text="Erreur lors du chargement", font=("Segoe UI", 9), bg="white", fg="#e74c3c").pack(pady=10)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    
    
    # ========== NEW EXPENSE ==========
    def show_new_expense(self):
        self.clear_main_content()
        
        # === HEADER ===
        header = tk.Frame(self.main_content, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="💸 Nouvelle Dépense", font=("Segoe UI", 16, "bold"), 
                 bg="#2c3e50", fg="white").pack(side="left", padx=30, pady=15)
        
        # === MAIN CONTAINER ===
        main_container = tk.Frame(self.main_content, bg="#f8f9fa")
        main_container.pack(fill="both", expand=True)
        
        centering_frame = tk.Frame(main_container, bg="#f8f9fa")
        centering_frame.pack(fill="both", expand=True, padx=40, pady=20)
        
        centering_frame.grid_columnconfigure(0, weight=2) 
        centering_frame.grid_columnconfigure(1, weight=1) 
        
        # === LEFT COLUMN: THE CARD (Main Form) ===
        form_card = tk.Frame(centering_frame, bg="white", relief="flat", bd=0)
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        
        inner_form = tk.Frame(form_card, bg="white", padx=30, pady=25, 
                             highlightthickness=1, highlightbackground="#dee2e6")
        inner_form.pack(fill="both", expand=True)
        
        # Simulated Shadow
        tk.Frame(form_card, bg="#e9ecef", height=1).pack(fill="x")
        
        # --- Section 1: Information Générale ---
        tk.Label(inner_form, text="📝 Détails de la Transaction", font=("Segoe UI", 13, "bold"),
                 bg="white", fg="#2c3e50").pack(anchor="w", pady=(0, 20))
        
        details_grid = tk.Frame(inner_form, bg="white")
        details_grid.pack(fill="x", pady=10)
        details_grid.columnconfigure(0, weight=1)
        details_grid.columnconfigure(1, weight=1)

        # 1. Date
        f1 = tk.Frame(details_grid, bg="white")
        f1.grid(row=0, column=0, sticky="nw", padx=(0, 15), pady=10)
        tk.Label(f1, text="Date de la dépense *", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.date_entry = tkcalendar.DateEntry(f1, width=22, background='#2c3e50', foreground='white', 
                                              borderwidth=2, date_pattern='yyyy-mm-dd', font=("Segoe UI", 10))
        self.date_entry.pack(anchor="w", pady=5)

        # 2. Reference
        f2 = tk.Frame(details_grid, bg="white")
        f2.grid(row=0, column=1, sticky="nw", pady=10)
        tk.Label(f2, text="N° Facture / Reçu", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.ref_entry = tk.Entry(f2, font=("Segoe UI", 11), relief="solid", bd=1)
        self.ref_entry.pack(fill="x", pady=5, ipady=3)

        # 3. Libellé (Full Width)
        f3 = tk.Frame(inner_form, bg="white")
        f3.pack(fill="x", pady=10)
        tk.Label(f3, text="Libellé / Désignation *", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.desc_entry = tk.Entry(f3, font=("Segoe UI", 11), relief="solid", bd=1)
        self.desc_entry.pack(fill="x", pady=5, ipady=5)

        # 4. Montant
        f4 = tk.Frame(inner_form, bg="white")
        f4.pack(fill="x", pady=10)
        
        val_frame = tk.Frame(f4, bg="white")
        val_frame.pack(fill="x", pady=5)
        
        self.amount_entry = tk.Entry(val_frame, font=("Segoe UI", 18, "bold"), relief="solid", bd=1, justify="right")
        self.amount_entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.amount_entry.bind("<KeyRelease>", lambda e: self.validate_amount())
        self.amount_entry.bind("<FocusOut>", lambda e: self.format_amount_display())
        
        tk.Label(val_frame, text="TND", bg="#e9ecef", fg="#495057",
                 font=("Segoe UI", 12, "bold"), width=8, relief="solid", bd=1).pack(side="left", fill="y", padx=(1, 0))

        # --- Section 2: Mode de Règlement ---
        tk.Label(inner_form, text="💳 Mode de Règlement", font=("Segoe UI", 11, "bold"),
                 bg="white", fg="#2c3e50").pack(anchor="w", pady=(25, 10))
        
        payment_frame = tk.Frame(inner_form, bg="white")
        payment_frame.pack(fill="x", pady=5)
        
        self.payment_mode_var = tk.StringVar(value="Espèce")
        payment_modes = [
            ("💵 Espèce", "Espèce"),
            ("🏦 Chèque", "Chèque"),
            ("💳 Carte", "Carte Bancaire"),
            ("🔄 Virement", "Virement")
        ]
        
        for label, value in payment_modes:
            btn = tk.Radiobutton(payment_frame, text=label, variable=self.payment_mode_var,
                                value=value, bg="white", font=("Segoe UI", 10),
                                selectcolor="#f1f3f5", indicatoron=False, 
                                relief="flat", bd=1, highlightthickness=1,
                                highlightbackground="#dee2e6",
                                activebackground="#e9ecef",
                                pady=15, width=15)
            btn.pack(side="left", padx=(0, 10), expand=True, fill="x")
            btn.bind("<Button-1>", lambda e: self.check_caisse_balance())

        # --- Section 3: Classification ---
        tk.Label(inner_form, text="📂 Classification & Bénéficiaire", font=("Segoe UI", 11, "bold"),
                 bg="white", fg="#2c3e50").pack(anchor="w", pady=(25, 10))
        
        class_grid = tk.Frame(inner_form, bg="white")
        class_grid.pack(fill="x", pady=5)
        # Category (Full Width since Supplier is removed)
        fb2 = tk.Frame(inner_form, bg="white")
        fb2.pack(fill="x", pady=10)
        tk.Label(fb2, text="Catégorie *", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM expense_categories ORDER BY name")
            categories = [row[0] for row in cursor.fetchall()]
            conn.close()
        except Exception: categories = ["Autre"]
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        self.cat_combo = ttk.Combobox(fb2, values=categories, font=("Segoe UI", 10))
        if categories: self.cat_combo.set(categories[0])
        self.cat_combo.pack(fill="x", pady=5, ipady=3)



        # === RIGHT COLUMN ===
        right_column = tk.Frame(centering_frame, bg="#f8f9fa")
        right_column.grid(row=0, column=1, sticky="nsew")

        # Attachment Card
        attach_card = tk.Frame(right_column, bg="white", highlightthickness=1, highlightbackground="#dee2e6", padx=20, pady=20)
        attach_card.pack(fill="x", pady=(0, 20))
        
        tk.Label(attach_card, text="📎 Justificatif", font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack(anchor="w")
        
        self.drop_zone = tk.Frame(attach_card, bg="#f8f9fa", height=100)
        self.drop_zone.pack(fill="x", pady=15)
        self.drop_zone.pack_propagate(False)
        
        drop_content = tk.Frame(self.drop_zone, bg="#f8f9fa")
        drop_content.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(drop_content, text="📸", font=("Segoe UI", 20), bg="#f8f9fa").pack()
        tk.Label(drop_content, text="Photo / PDF", font=("Segoe UI", 8), bg="#f8f9fa", fg="#6c757d").pack()
        
        tk.Button(attach_card, text="Choisir un fichier", bg="white", fg="#007bff",
                 font=("Segoe UI", 9, "bold"), relief="solid", bd=1, padx=20, pady=8,
                 activebackground="#f8f9fa", command=self.browse_file).pack(fill="x")
        
        self.file_label = tk.Label(attach_card, text="Aucun fichier", font=("Segoe UI", 8, "italic"), bg="white", fg="#adb5bd")
        self.file_label.pack(pady=5)
        self.attached_file = None

        # Observations
        obs_card = tk.Frame(right_column, bg="white", highlightthickness=1, highlightbackground="#dee2e6", padx=20, pady=20)
        obs_card.pack(fill="both", expand=True)
        tk.Label(obs_card, text="📝 Observations", font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack(anchor="w")
        self.notes_text = tk.Text(obs_card, font=("Segoe UI", 10), bg="#f8f9fa", relief="flat", height=8)
        self.notes_text.pack(fill="both", expand=True, pady=(15, 0))

        # Warning
        self.warning_frame = tk.Frame(right_column, bg="#fff3cd", relief="flat", padx=15, pady=15, highlightthickness=1, highlightbackground="#ffeeba")
        self.warning_label = tk.Label(self.warning_frame, text="", bg="#fff3cd", fg="#856404", font=("Segoe UI", 9), wraplength=250, justify="left")
        self.warning_label.pack()

        # === BUTTONS BAR ===
        button_container = tk.Frame(self.main_content, bg="white", height=80, highlightthickness=1, highlightbackground="#dee2e6")
        button_container.pack(fill="x", side="bottom")
        button_container.pack_propagate(False)
        
        btn_center = tk.Frame(button_container, bg="white")
        btn_center.pack(expand=True)
        
        tk.Button(btn_center, text="✅ Enregistrer", bg="#28a745", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=12, relief="flat", cursor="hand2", command=self.save_expense).pack(side="left", padx=10)
        
        tk.Button(btn_center, text="📋 Voir Registre", bg="#34495e", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=12, relief="flat", cursor="hand2", command=self.show_expense_ledger).pack(side="left", padx=10)
        
        tk.Button(btn_center, text="🔙 Annuler", bg="#6c757d", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=12, relief="flat", cursor="hand2", command=self.show_dashboard).pack(side="left", padx=10)
    
    def validate_amount(self, event=None):
        """Perform real-time checks without disruptive formatting"""
        self.check_caisse_balance()
    
    def format_amount_display(self, event=None):
        """Format the amount with 3-decimal precision when focus is lost"""
        try:
            amount_str = self.amount_entry.get().replace(",", ".").replace(" ", "")
            if not amount_str:
                return
            
            amount = float(amount_str)
            formatted = f"{amount:,.3f}"
            
            # Update entry with formatted value
            self.amount_entry.delete(0, tk.END)
            self.amount_entry.insert(0, formatted)
            
        except ValueError:
            pass
    
    def check_caisse_balance(self):
        """Check if Caisse balance is sufficient for cash payments"""
        conn = None
        try:
            if self.payment_mode_var.get() != "Espèce":
                self.warning_frame.pack_forget()
                return
            
            amount_str = self.amount_entry.get().replace(",", ".").replace(" ", "")
            if not amount_str:
                return
            
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showwarning("Validation", "Le montant doit être strictement positif.", parent=self.window)
                return
            currency = "TND"
            
            # Get current Caisse balance
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT SUM(CASE WHEN type='income' THEN amount ELSE -amount END) FROM caisse")
            balance = cursor.fetchone()[0] or 0
            conn.close()
            
            if balance < amount:
                self.warning_frame.pack(fill="x", pady=(0, 10))
                self.warning_label.config(
                    text=f"⚠️ ATTENTION: Solde Caisse insuffisant!\n"
                         f"Solde actuel: {balance:,.3f} TND\n"
                         f"Montant dépense: {amount:,.3f} TND\n"
                         f"Déficit: {(amount - balance):,.3f} TND"
                )
            else:
                self.warning_frame.pack_forget()
                
        except Exception as e:
            print(f"Error checking balance: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def browse_file(self):
        """Browse for receipt/invoice file"""
        filename = filedialog.askopenfilename(
            parent=self.window,
            title="Sélectionner un justificatif",
            filetypes=[
                ("Images", "*.jpg *.jpeg *.png *.gif"),
                ("PDF", "*.pdf"),
                ("Tous les fichiers", "*.*")
            ]
        )
        if filename:
            self.attached_file = filename
            import os
            basename = os.path.basename(filename)
            self.file_label.config(text=f"✓ {basename}", fg="#27ae60", font=("Segoe UI", 8, "bold"))
    
    def save_expense(self):
        """Save expense to database"""
        conn = None
        try:
            # Validation
            if not self.desc_entry.get().strip():
                messagebox.showwarning("Validation", "La description est requise", parent=self.window)
                return
            
            amount_str = self.amount_entry.get().replace(",", ".").replace(" ", "")
            if not amount_str:
                messagebox.showwarning("Validation", "Le montant est requis", parent=self.window)
                return
            
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showwarning("Validation", "Le montant doit être strictement positif.", parent=self.window)
                return
            currency = "TND"
            
            # Prepare data
            date = self.date_entry.get()
            raw_desc = self.desc_entry.get().strip()
            category = self.cat_combo.get()
            payment_method = self.payment_mode_var.get()
            reference = self.ref_entry.get().strip()
            # supplier removed
            depot = "Principal"
            notes = self.notes_text.get("1.0", tk.END).strip()
            
            # Append Depot and Notes to description/reference for visibility since caisse lacks depot_id
            description = raw_desc
            if depot:
                description += f" [Dépôt: {depot}]"
            
            # Insert into database
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Insert into caisse table
            cursor.execute("""
                INSERT INTO caisse (date, description, amount, type, category, payment_method, status)
                VALUES (?, ?, ?, 'expense', ?, ?, 'Validé')
            """, (date, description, amount, category, payment_method))
            
            expense_id = cursor.lastrowid
            
            # If file attached, save document reference
            if self.attached_file:
                import os
                import shutil
                from database import get_db_path
                
                # Create uploads directory in AppData
                db_path = get_db_path()
                uploads_dir = os.path.join(os.path.dirname(db_path), 'uploads')
                os.makedirs(uploads_dir, exist_ok=True)
                
                # Copy file
                filename = os.path.basename(self.attached_file)
                # Add timestamp to filename to avoid collisions
                name, ext = os.path.splitext(filename)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                new_filename = f"{name}_{timestamp}{ext}"
                dest_path = os.path.join(uploads_dir, new_filename)
                
                try:
                    shutil.copy2(self.attached_file, dest_path)
                    
                    cursor.execute("""
                        INSERT INTO expense_documents (expense_id, filename, file_path, uploaded_at)
                        VALUES (?, ?, ?, ?)
                    """, (expense_id, filename, dest_path, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                except Exception as e:
                    messagebox.showwarning("Attention", f"Erreur lors de la copie du fichier: {e}", parent=self.window)
            
            # Update vendor total_paid logic removed
            
            conn.commit()
            conn.close()
            
            # Log activity
            from database import log_audit
            log_audit("ENTRÉE DÉPENSE", "caisse", expense_id, "admin", f"Nouvelle dépense: {description} - {amount:,.3f} TND")
            
            messagebox.showinfo("Succès", 
                              f"Dépense enregistrée avec succès!\n\n"
                              f"Montant: {amount:,.3f} TND\n"
                              f"Catégorie: {category}\n"
                              f"Mode: {payment_method}", parent=self.window)
            
            # Reset form instead of redirecting
            self.clear_new_expense_form()
            
        except ValueError:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", "Montant invalide", parent=self.window)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement:\n{str(e)}", parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass


    

    def clear_new_expense_form(self):
        """Reset the new expense form for subsequent entries"""
        try:
            self.desc_entry.delete(0, tk.END)
            self.amount_entry.delete(0, tk.END)
            self.ref_entry.delete(0, tk.END)
            self.notes_text.delete("1.0", tk.END)
            self.file_label.config(text="Aucun fichier", fg="#adb5bd", font=("Segoe UI", 8, "italic"))
            self.attached_file = None
            self.warning_frame.pack_forget()
            # Reset date to today
            from datetime import datetime
            self.date_entry.set_date(datetime.now())
        except Exception as e:
            print(f"Error resetting form: {e}")

    # ========== EXPENSE LEDGER ==========
    def show_expense_ledger(self):
        self.clear_main_content()
        
        # === HEADER ===
        header = tk.Frame(self.main_content, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📖 Registre des Dépenses", font=("Segoe UI", 16, "bold"),
                 bg="#2c3e50", fg="white").pack(side="left", padx=30, pady=15)
        
        # Action Button removed per user request
        
        # === MAIN CONTAINER ===
        main_container = tk.Frame(self.main_content, bg="#f8f9fa")
        main_container.pack(fill="both", expand=True)
        
        # === FILTER SECTION (Modern Card Style) ===
        filter_card = tk.Frame(main_container, bg="white", padx=20, pady=15,
                              highlightthickness=1, highlightbackground="#dee2e6")
        filter_card.pack(fill="x", padx=20, pady=(20, 10))
        
        # Row 1: Search & Period
        row1 = tk.Frame(filter_card, bg="white")
        row1.pack(fill="x", pady=5)
        
        # Universal Search
        search_f = tk.Frame(row1, bg="white")
        search_f.pack(side="left", fill="x", expand=True, padx=(0, 15))
        tk.Label(search_f, text="🔍 Recherche", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.ledger_search_var = tk.StringVar()
        self.ledger_search_var.trace_add("write", lambda *args: self.refresh_ledger())
        search_entry = tk.Entry(search_f, textvariable=self.ledger_search_var, font=("Segoe UI", 10), relief="solid", bd=1)
        search_entry.pack(fill="x", pady=5, ipady=3)
        
        # Period
        period_f = tk.Frame(row1, bg="white")
        period_f.pack(side="left", padx=(0, 15))
        tk.Label(period_f, text="Période", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.ledger_period_var = tk.StringVar(value="Ce Mois")
        period_combo = ttk.Combobox(period_f, textvariable=self.ledger_period_var,
                                     values=["Aujourd'hui", "Cette Semaine", "Ce Mois", "Cette Année", "Tout"],
                                     width=15, state="readonly", font=("Segoe UI", 10))
        period_combo.pack(pady=5)
        period_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_ledger())

        # Row 2: Category & Payment & Actions
        row2 = tk.Frame(filter_card, bg="white")
        row2.pack(fill="x", pady=10)

        # Category
        cat_f = tk.Frame(row2, bg="white")
        cat_f.pack(side="left", padx=(0, 15))
        tk.Label(cat_f, text="Catégorie", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT name FROM expense_categories ORDER BY name")
            categories = ["Toutes"] + [row[0] for row in cursor.fetchall()]
            conn.close()
        except Exception: categories = ["Toutes"]
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        self.ledger_cat_var = tk.StringVar(value="Toutes")
        cat_combo = ttk.Combobox(cat_f, textvariable=self.ledger_cat_var, values=categories, width=20, state="readonly", font=("Segoe UI", 10))
        cat_combo.pack(pady=5)
        cat_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_ledger())

        # Payment
        pay_f = tk.Frame(row2, bg="white")
        pay_f.pack(side="left", padx=(0, 15))
        tk.Label(pay_f, text="Paiement", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.ledger_payment_var = tk.StringVar(value="Tous")
        payment_combo = ttk.Combobox(pay_f, textvariable=self.ledger_payment_var,
                                      values=["Tous", "Espèce", "Chèque", "Carte Bancaire", "Virement"],
                                      width=15, state="readonly", font=("Segoe UI", 10))
        payment_combo.pack(pady=5)
        payment_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_ledger())

        # Actions
        tk.Button(row2, text="Réinitialiser", bg="#f1f5f9", fg="#1e293b",
                 font=("Segoe UI", 10, "bold"), relief="flat", bd=0, padx=16, pady=9, cursor="hand2",
                 command=self.reset_ledger_filters).pack(side="right", pady=5)
        
        # === TOTALS BAR (Modern) ===
        self.totals_bar = tk.Frame(main_container, bg="#e9ecef", height=50)
        self.totals_bar.pack(fill="x", padx=20, pady=(0, 10))
        self.totals_bar.pack_propagate(False)
        
        totals_content = tk.Frame(self.totals_bar, bg="#e9ecef")
        totals_content.pack(expand=True)
        
        self.total_ht_label = tk.Label(totals_content, text="Total HT: 0,000 TND", bg="#fff3cd",
                                       font=("Segoe UI", 10, "bold"), fg="#856404")
        self.total_ht_label.pack(side="left", padx=20)
        
        self.total_tva_label = tk.Label(totals_content, text="Total TVA: 0,000 TND", bg="#fff3cd",
                                        font=("Segoe UI", 10, "bold"), fg="#856404")
        self.total_tva_label.pack(side="left", padx=20)
        
        self.total_ttc_label = tk.Label(totals_content, text="Total TTC: 0,000 TND", bg="#fff3cd",
                                        font=("Segoe UI", 10, "bold"), fg="#856404")
        self.total_ttc_label.pack(side="left", padx=20)
        
        self.row_count_label = tk.Label(totals_content, text="0 entrées", bg="#fff3cd",
                                        font=("Segoe UI", 9), fg="#856404")
        self.row_count_label.pack(side="right", padx=20)
        
        # === DATA GRID ===
        grid_frame = tk.Frame(main_container, bg="white")
        grid_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Columns
        columns = ("ID", "Date", "N° Doc", "Libellé", "Catégorie", "Montant TTC", "Mode", "Statut")
        
        self.ledger_tree = ttk.Treeview(grid_frame, columns=columns, show="headings", height=20)
        
        # Column configuration
        col_widths = {
            "ID": 50,
            "Date": 100,
            "N° Doc": 100,
            "Libellé": 350,
            "Catégorie": 120,
            "Montant TTC": 120,
            "Mode": 120,
            "Statut": 100
        }
        
        for col in columns:
            self.ledger_tree.heading(col, text=col, command=lambda c=col: self.sort_ledger(c))
            self.ledger_tree.column(col, width=col_widths.get(col, 100), anchor="center" if col not in ["Libellé", "Fournisseur"] else "w")
        
        # Scrollbars
        vsb = ttk.Scrollbar(grid_frame, orient="vertical", command=self.ledger_tree.yview)
        hsb = ttk.Scrollbar(grid_frame, orient="horizontal", command=self.ledger_tree.xview)
        self.ledger_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.ledger_tree.pack(side="left", fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.ledger_tree)
        
        # Row styling
        self.ledger_tree.tag_configure("validated", background="#d4edda")
        self.ledger_tree.tag_configure("pending", background="#fff3cd")
        self.ledger_tree.tag_configure("cancelled", background="#f8d7da")
        
        # === RIGHT PANEL (Action Sidebar) ===
        right_panel = tk.Frame(main_container, bg="#f8f9fa", width=200)
        right_panel.pack(side="right", fill="y", padx=(0, 10), pady=10)
        right_panel.pack_propagate(False)
        
        tk.Label(right_panel, text="⚡ Actions", font=("Segoe UI", 12, "bold"),
                bg="#f8f9fa", fg="#2c3e50").pack(pady=15)
        
        actions = [
            ("🔍 Voir Détails", self.view_expense_details, "#3498db"),
            ("🗑️ Supprimer", self.delete_expense, "#e74c3c"),
            ("📊 Exporter Excel", self.export_ledger_excel, "#27ae60"),
        ]
        
        for label, command, color in actions:
            btn = tk.Button(right_panel, text=label, bg=color, fg="white",
                           font=("Segoe UI", 10, "bold"), relief="flat",
                           padx=15, pady=12, width=18, anchor="w", command=command)
            btn.pack(pady=5, padx=10)
        
        # Load data
        self.refresh_ledger()
    
    def get_ledger_date_filter(self):
        """Get SQL date filter for ledger"""
        period = self.ledger_period_var.get()
        
        if period == "Aujourd'hui":
            return "date >= date('now')"
        elif period == "Cette Semaine":
            return "date >= date('now', '-7 days')"
        elif period == "Ce Mois":
            return "strftime('%Y-%m', date) = strftime('%Y-%m', 'now')"
        elif period == "Cette Année":
            return "strftime('%Y', date) = strftime('%Y', 'now')"
        else:  # Tout
            return "1=1"
    
    def refresh_ledger(self):
        """Refresh ledger with current filters"""
        # Clear tree
        for item in self.ledger_tree.get_children():
            self.ledger_tree.delete(item)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Build parameterized query (prevents SQL injection and apostrophe crashes)
            date_filter = self.get_ledger_date_filter()
            params = []
            category_filter = ""
            if self.ledger_cat_var.get() != "Toutes":
                category_filter = "AND c.category = ?"
                params.append(self.ledger_cat_var.get())
            payment_filter = ""
            if self.ledger_payment_var.get() != "Tous":
                payment_filter = "AND c.payment_method = ?"
                params.append(self.ledger_payment_var.get())
            search_term = self.ledger_search_var.get().lower()
            
            # Optimized SQL with indexed columns
            query = f"""
                SELECT 
                    c.id,
                    c.date,
                    COALESCE(ed.filename, c.id) as doc_num,
                    c.description,
                    c.category,
                    c.amount,
                    c.payment_method,
                    c.status
                FROM caisse c
                LEFT JOIN expense_documents ed ON ed.expense_id = c.id
                WHERE c.type = 'expense'
                AND {date_filter}
                {category_filter}
                {payment_filter}
                ORDER BY c.date DESC, c.id DESC
            """
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # Calculate totals
            total_ht = 0
            total_tva = 0
            total_ttc = 0
            row_count = 0
            
            for row in rows:
                # Apply search filter
                if search_term:
                    row_text = " ".join(str(x).lower() for x in row)
                    if search_term not in row_text:
                        continue
                
                row_id, date, doc_num, description, category, amount, payment, status = row
                
                # Calculate HT and TVA (assuming 19% TVA)
                ttc = amount
                ht = ttc / 1.19
                tva = ttc - ht
                
                total_ht += ht
                total_tva += tva
                total_ttc += ttc
                row_count += 1
                
                # Format values (NULL-safe)
                values = (
                    row_id,
                    str(date or "")[:10],
                    doc_num or "",
                    str(description or "Dépense")[:40],
                    category or "Non catégorisé",
                    f"{float(ttc or 0):,.3f}",
                    payment or "",
                    status or ""
                )
                
                # Insert with tags: combine priority status color with zebra for grid alignment
                status_tag = "validated" if status == "Validé" else "pending" if status == "En attente" else "cancelled"
                zebra_tag = 'evenrow' if row_count % 2 == 0 else 'oddrow'
                self.ledger_tree.insert("", "end", values=values, tags=(status_tag, zebra_tag))
            
            if row_count == 0:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.ledger_tree, 20)
            
            conn.close()
            
            # Update totals bar
            self.total_ht_label.config(text=f"Total HT: {total_ht:,.3f} TND")
            self.total_tva_label.config(text=f"Total TVA: {total_tva:,.3f} TND")
            self.total_ttc_label.config(text=f"Total TTC: {total_ttc:,.3f} TND")
            self.row_count_label.config(text=f"{row_count} entrée{'s' if row_count > 1 else ''}")
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading ledger: {e}")
            messagebox.showerror("Erreur", f"Erreur lors du chargement:\n{str(e)}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def reset_ledger_filters(self):
        """Reset all filters to default"""
        self.ledger_search_var.set("")
        self.ledger_period_var.set("Tout")
        self.ledger_cat_var.set("Toutes")
        self.ledger_payment_var.set("Tous")
        self.refresh_ledger()
    
    def sort_ledger(self, col):
        """Sort ledger by column"""
        # Get all items
        items = [(self.ledger_tree.set(item, col), item) for item in self.ledger_tree.get_children("")]
        
        # Sort
        items.sort(reverse=False)
        
        # Rearrange
        for index, (val, item) in enumerate(items):
            self.ledger_tree.move(item, "", index)
    
    def view_expense_details(self):
        """View detailed expense information"""
        selected = self.ledger_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner une dépense", parent=self.window)
            return
        
        item_values = self.ledger_tree.item(selected[0])['values']
        expense_id = item_values[0]
        
        # Create detail popup
        popup = tk.Toplevel(self.window)
        popup.title("Détails de la Dépense")
        popup.geometry("600x500")
        popup.configure(bg="white")
        
        tk.Label(popup, text="🔍 Détails de la Dépense", font=("Segoe UI", 14, "bold"),
                bg="#3498db", fg="white", pady=15).pack(fill="x")
        
        detail_frame = tk.Frame(popup, bg="white", padx=30, pady=20)
        detail_frame.pack(fill="both", expand=True)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.id, c.date, c.description, c.amount, c.category, c.payment_method, ed.filename
                FROM caisse c
                LEFT JOIN expense_documents ed ON ed.expense_id = c.id
                WHERE c.id = ?
            """, (expense_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                fields = [
                    ("ID:", row[0]),
                    ("Date:", row[1]),
                    ("Description:", row[2]),
                    ("Montant:", f"{row[3]:,.3f} TND"),
                    ("Catégorie:", row[4]),
                    ("Mode de Paiement:", row[5]),
                    ("Document:", row[6] if row[6] else "Aucun")
                ]
                
                for i, (label, value) in enumerate(fields):
                    tk.Label(detail_frame, text=label, font=("Segoe UI", 10, "bold"),
                            bg="white", anchor="w").grid(row=i, column=0, sticky="w", pady=8, padx=(0, 15))
                    tk.Label(detail_frame, text=str(value), font=("Segoe UI", 10),
                            bg="white", anchor="w").grid(row=i, column=1, sticky="w", pady=8)
        
        except Exception as e:
            tk.Label(detail_frame, text=f"Erreur: {str(e)}", bg="white", fg="red").pack()
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        tk.Button(popup, text="Fermer", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10,
                 command=popup.destroy).pack(pady=20)
    
        # Fetch full data from DB
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT date, description, amount, category, payment_method FROM caisse WHERE id=?", (expense_id,))
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                conn.close()
                messagebox.showerror("Erreur", "Dépense introuvable.")
                return
                
            curr_date, curr_desc, curr_amount, curr_cat, curr_payment = row
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")
            return
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        # Create edit popup
        popup = tk.Toplevel(self.window)
        popup.title(f"Modifier Dépense #{expense_id}")
        popup.geometry("500x550")
        popup.configure(bg="white")
        popup.transient(self.window)
        popup.grab_set()
        
        tk.Label(popup, text=f"✏️ Modifier Dépense #{expense_id}", font=("Segoe UI", 14, "bold"),
                bg="#f39c12", fg="white", pady=15).pack(fill="x")
        
        form_frame = tk.Frame(popup, bg="white", padx=30, pady=20)
        form_frame.pack(fill="both", expand=True)
        
        # 1. Date
        tk.Label(form_frame, text="Date *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        date_ent = tkcalendar.DateEntry(form_frame, width=20, background='#2c3e50', foreground='white', 
                                         borderwidth=2, date_pattern='yyyy-mm-dd')
        date_ent.set_date(curr_date)
        date_ent.pack(fill="x", pady=2)
        
        # 2. Description
        tk.Label(form_frame, text="Libellé *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        desc_ent = tk.Entry(form_frame, font=("Segoe UI", 11), relief="solid", bd=1)
        desc_ent.insert(0, curr_desc)
        desc_ent.pack(fill="x", pady=2, ipady=3)
        
        # 3. Amount
        tk.Label(form_frame, text="Montant (TND) *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        amt_ent = tk.Entry(form_frame, font=("Segoe UI", 11), relief="solid", bd=1)
        amt_ent.insert(0, str(curr_amount))
        amt_ent.pack(fill="x", pady=2, ipady=3)
        
        # 4. Category
        tk.Label(form_frame, text="Catégorie *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM expense_categories ORDER BY name")
            cats = [r[0] for r in cursor.fetchall()]
            conn.close()
        except Exception: cats = ["Autre"]
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        cat_c = ttk.Combobox(form_frame, values=cats, font=("Segoe UI", 10))
        cat_c.set(curr_cat)
        cat_c.pack(fill="x", pady=2, ipady=3)
        
        # 5. Payment
        tk.Label(form_frame, text="Mode de Paiement *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        pay_c = ttk.Combobox(form_frame, values=["Espèce", "Chèque", "Carte Bancaire", "Virement"], font=("Segoe UI", 10))
        pay_c.set(curr_payment)
        pay_c.pack(fill="x", pady=2, ipady=3)

        def save_edit():
            conn = None
            try:
                # Validation
                new_date = date_ent.get()
                new_desc = desc_ent.get().strip()
                new_amt_str = amt_ent.get().replace(",", "").replace(" ", "")
                new_cat = cat_c.get()
                new_pay = pay_c.get()
                
                if not new_desc or not new_amt_str:
                    messagebox.showwarning("Validation", "Description et montant requis", parent=popup)
                    return
                
                new_amt = float(new_amt_str)
                
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE caisse 
                    SET date=?, description=?, amount=?, category=?, payment_method=?
                    WHERE id=?
                """, (new_date, new_desc, new_amt, new_cat, new_pay, expense_id))
                
                conn.commit()
                conn.close()
                
                # Audit Log
                from database import log_audit
                log_audit("MODIFICATION", "caisse", expense_id, "admin", 
                          f"Modif dépense: {curr_desc}({curr_amount}) -> {new_desc}({new_amt})")
                
                messagebox.showinfo("Succès", "Dépense mise à jour avec succès.", parent=popup)
                popup.destroy()
                self.refresh_ledger()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la mise à jour:\n{e}", parent=popup)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

        # Buttons
        btn_f = tk.Frame(form_frame, bg="white")
        btn_f.pack(pady=20)
        
        tk.Button(btn_f, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=25, pady=8, command=save_edit).pack(side="left", padx=5)
        tk.Button(btn_f, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=25, pady=8, command=popup.destroy).pack(side="left", padx=5)
    
    def delete_expense(self):
        """Delete selected expense with audit trail"""
        selected = self.ledger_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner une dépense", parent=self.window)
            return
        
        item_values = self.ledger_tree.item(selected[0])['values']
        expense_id = item_values[0]
        description = item_values[3]
        
        result = messagebox.askyesno("Confirmation",
            f"Voulez-vous vraiment supprimer cette dépense?\n\n"
            f"ID: {expense_id}\n"
            f"Description: {description}\n\n"
            f"Cette action sera enregistrée dans le journal d'opérations.", parent=self.window)
        
        if result:
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Log to audit trail
                from database import log_audit
                log_audit("SUPPRESSION DÉPENSE", "caisse", expense_id, "admin", f"Suppression dépense ID {expense_id}: {description}")
                
                # Delete
                cursor.execute("DELETE FROM caisse WHERE id = ?", (expense_id,))
                cursor.execute("DELETE FROM expense_documents WHERE expense_id = ?", (expense_id,))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", "Dépense supprimée avec succès", parent=self.window)
                self.refresh_ledger()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la suppression:\n{str(e)}", parent=self.window)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
    
    def print_ledger(self):
        """Print selected ledger entries"""
        messagebox.showinfo("Impression", "Génération du PDF en cours...", parent=self.window)
    
    def export_ledger_excel(self):
        """Export ledger to CSV for Excel compatibility"""
        try:
            import csv
            from tkinter import filedialog
            
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV Files", "*.csv")],
                title="Exporter le registre"
            )
            
            if not filename:
                return
                
            cols = ["ID", "Date", "Catégorie", "Désignation", "Mode", "Réf", "Montant", "Dépôt"]
            
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow(cols)
                
                for item in self.ledger_tree.get_children():
                    writer.writerow(self.ledger_tree.item(item)['values'])
                    
            messagebox.showinfo("Export", f"Registre exporté avec succès vers:\n{filename}")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'export:\n{str(e)}")

    
    # ========== RECURRING EXPENSES ==========
    def show_recurring_expenses(self):
        self.clear_main_content()
        
        # === HEADER ===
        header = tk.Frame(self.main_content, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🔄 Dépenses Récurrentes - Automatisation", font=("Segoe UI", 16, "bold"),
                 bg="#2c3e50", fg="white").pack(side="left", padx=30, pady=15)
        
        # === MAIN CONTAINER ===
        main_container = tk.Frame(self.main_content, bg="white")
        main_container.pack(fill="both", expand=True)
        
        # === LEFT PANEL (Automation Queue Grid) ===
        left_panel = tk.Frame(main_container, bg="white")
        left_panel.pack(side="left", fill="both", expand=True)
        
        # Info Banner
        info_banner = tk.Frame(left_panel, bg="#d1ecf1", relief="solid", bd=1)
        info_banner.pack(fill="x", padx=10, pady=10)
        
        tk.Label(info_banner, text="ℹ️ Les dépenses récurrentes sont générées automatiquement selon leur échéance",
                bg="#d1ecf1", fg="#0c5460", font=("Segoe UI", 9)).pack(pady=8)
        
        # === AUTOMATION QUEUE GRID ===
        grid_frame = tk.Frame(left_panel, bg="white")
        grid_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        columns = ("ID", "Libellé", "Catégorie", "Montant", "Fréquence", "Prochaine Échéance", "Dernière Génération", "Statut")
        
        self.recurring_tree = ttk.Treeview(grid_frame, columns=columns, show="headings", height=15)
        
        # Column configuration
        col_widths = {
            "ID": 50,
            "Libellé": 250,
            "Catégorie": 150,
            "Montant": 120,
            "Fréquence": 120,
            "Prochaine Échéance": 130,
            "Dernière Génération": 130,
            "Statut": 100
        }
        
        for col in columns:
            self.recurring_tree.heading(col, text=col)
            self.recurring_tree.column(col, width=col_widths.get(col, 100), 
                                      anchor="center" if col != "Libellé" else "w")
        
        # Scrollbars
        vsb = ttk.Scrollbar(grid_frame, orient="vertical", command=self.recurring_tree.yview)
        hsb = ttk.Scrollbar(grid_frame, orient="horizontal", command=self.recurring_tree.xview)
        self.recurring_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.recurring_tree.pack(side="left", fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.recurring_tree)
        
        # Row styling
        self.recurring_tree.tag_configure("active", background="#d4edda")
        self.recurring_tree.tag_configure("inactive", background="#f8d7da")
        self.recurring_tree.tag_configure("pending", background="#fff3cd")
        
        # === RIGHT PANEL (Action Sidebar) ===
        right_panel = tk.Frame(main_container, bg="#f8f9fa", width=220)
        right_panel.pack(side="right", fill="y", padx=(0, 10), pady=10)
        right_panel.pack_propagate(False)
        
        tk.Label(right_panel, text="⚡ Actions", font=("Segoe UI", 12, "bold"),
                bg="#f8f9fa", fg="#2c3e50").pack(pady=15)
        
        actions = [
            ("➕ Créer un Automatisme", self.create_recurring_template, "#27ae60"),
            ("🔄 Générer Maintenant", self.generate_now, "#3498db"),
            ("📊 Prévisionnel 12 Mois", self.forecast_12_months, "#9b59b6"),
            ("🔍 Historique Générations", self.view_generation_history, "#e67e22"),
            ("✏️ Modifier", self.edit_recurring, "#f39c12"),
            ("🗑️ Supprimer", self.delete_recurring, "#e74c3c"),
        ]
        
        for label, command, color in actions:
            btn = tk.Button(right_panel, text=label, bg=color, fg="white",
                           font=("Segoe UI", 10, "bold"), relief="flat",
                           padx=15, pady=12, width=20, anchor="w", command=command)
            btn.pack(pady=5, padx=10)
        
        # === BOTTOM STATUS BAR ===
        status_bar = tk.Frame(left_panel, bg="#ecf0f1", relief="solid", bd=1, height=35)
        status_bar.pack(fill="x", padx=10, pady=(0, 10), side="bottom")
        status_bar.pack_propagate(False)
        
        self.recurring_status_label = tk.Label(status_bar, text="Chargement...", bg="#ecf0f1",
                                               font=("Segoe UI", 9), fg="#2c3e50")
        self.recurring_status_label.pack(side="left", padx=15, pady=8)
        
        # Load data and check for pending generations
        self.refresh_recurring_expenses()
        self.check_pending_generations()
    
    def refresh_recurring_expenses(self):
        """Refresh recurring expenses grid"""
        # Clear tree
        for item in self.recurring_tree.get_children():
            self.recurring_tree.delete(item)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get recurring expenses
            cursor.execute("""
                SELECT 
                    id, description, category, amount, frequency, 
                    next_execution, last_generated, is_active
                FROM recurring_expenses
                ORDER BY is_active DESC, next_execution ASC
            """)
            
            rows = cursor.fetchall()
            conn.close()
            
            active_count = 0
            pending_count = 0
            
            for i, row in enumerate(rows):
                rec_id, description, category, amount, frequency, next_exec, last_gen, is_active = row
                
                # Determine status
                status = "✓ Actif" if is_active else "✗ Inactif"
                tag = "active" if is_active else "inactive"
                
                # Check if pending
                if next_exec and is_active:
                    from datetime import datetime
                    try:
                        next_date = datetime.strptime(str(next_exec)[:10], "%Y-%m-%d")
                        if next_date <= datetime.now():
                            tag = "pending"
                            pending_count += 1
                    except Exception as _err:
                        print(f"[WARN] disbursement_view.py:1559: {_err}")
                
                if is_active:
                    active_count += 1
                
                # Format frequency
                freq_display = {
                    "daily": "Quotidien",
                    "weekly": "Hebdomadaire",
                    "monthly": "Mensuel",
                    "quarterly": "Trimestriel",
                    "yearly": "Annuel"
                }.get(frequency, frequency)
                
                values = (
                    rec_id,
                    description,
                    category or "-",
                    f"{amount:,.3f}",
                    freq_display,
                    next_exec or "-",
                    last_gen or "Jamais",
                    status
                )
                
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.recurring_tree.insert("", "end", values=values, tags=(tag,))
            
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.recurring_tree, 15)
            
            # Update status
            self.recurring_status_label.config(
                text=f"{len(rows)} automatisme(s) | {active_count} actif(s) | {pending_count} en attente de génération"
            )
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading recurring expenses: {e}")
            self.recurring_status_label.config(text=f"Erreur: {str(e)}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def create_recurring_template(self):
        """Create new recurring expense template"""
        popup = tk.Toplevel(self.window)
        popup.title("Créer un Automatisme")
        popup.geometry("600x650")
        popup.configure(bg="white")
        popup.transient(self.window)
        popup.grab_set()
        
        tk.Label(popup, text="➕ Nouveau Automatisme de Dépense", font=("Segoe UI", 14, "bold"),
                bg="#27ae60", fg="white", pady=15).pack(fill="x")
        
        form = tk.Frame(popup, bg="white", padx=30, pady=20)
        form.pack(fill="both", expand=True)
        
        # === SECTION A: SCHEDULE DEFINITION ===
        tk.Label(form, text="📅 Définition de l'Échéancier", font=("Segoe UI", 11, "bold"),
                bg="white", fg="#2c3e50").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        
        tk.Label(form, text="Fréquence *", bg="white", font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=5)
        freq_combo = ttk.Combobox(form, values=["daily", "weekly", "monthly", "quarterly", "yearly"],
                                  width=28, font=("Segoe UI", 10))
        freq_combo.set("monthly")
        freq_combo.grid(row=1, column=1, pady=5, sticky="w")
        
        tk.Label(form, text="Jour d'Exécution *", bg="white", font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=5)
        day_entry = tk.Entry(form, width=30, font=("Segoe UI", 10))
        day_entry.insert(0, "1")
        day_entry.grid(row=2, column=1, pady=5, sticky="w")
        tk.Label(form, text="(1-31 pour mensuel, 1-7 pour hebdomadaire)", bg="white",
                font=("Segoe UI", 7, "italic"), fg="#7f8c8d").grid(row=3, column=1, sticky="w")
        
        # === SECTION B: FINANCIAL TEMPLATE ===
        tk.Label(form, text="💰 Modèle Financier", font=("Segoe UI", 11, "bold"),
                bg="white", fg="#2c3e50").grid(row=4, column=0, columnspan=2, sticky="w", pady=(15, 10))
        
        tk.Label(form, text="Libellé *", bg="white", font=("Segoe UI", 9)).grid(row=5, column=0, sticky="w", pady=5)
        desc_entry = tk.Entry(form, width=30, font=("Segoe UI", 10))
        desc_entry.grid(row=5, column=1, pady=5, sticky="w")
        
        tk.Label(form, text="Catégorie *", bg="white", font=("Segoe UI", 9)).grid(row=6, column=0, sticky="w", pady=5)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM expense_categories ORDER BY name")
            categories = [row[0] for row in cursor.fetchall()]
            conn.close()
        except Exception:
            categories = ["Autre"]
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        cat_combo = ttk.Combobox(form, values=categories, width=28, font=("Segoe UI", 10))
        if categories:
            cat_combo.set(categories[0])
        cat_combo.grid(row=6, column=1, pady=5, sticky="w")
        
        tk.Label(form, text="Montant (TND) *", bg="white", font=("Segoe UI", 9)).grid(row=7, column=0, sticky="w", pady=5)
        amount_entry = tk.Entry(form, width=30, font=("Segoe UI", 10))
        amount_entry.grid(row=7, column=1, pady=5, sticky="w")
        
        tk.Label(form, text="Mode de Paiement", bg="white", font=("Segoe UI", 9)).grid(row=9, column=0, sticky="w", pady=5)
        payment_combo = ttk.Combobox(form, values=["Espèce", "Chèque", "Carte Bancaire", "Virement"],
                                      width=28, font=("Segoe UI", 10))
        payment_combo.set("Virement")
        payment_combo.grid(row=9, column=1, pady=5, sticky="w")
        
        # === SECTION C: ACTIVE/INACTIVE TOGGLE ===
        tk.Label(form, text="⚙️ Paramètres", font=("Segoe UI", 11, "bold"),
                bg="white", fg="#2c3e50").grid(row=10, column=0, columnspan=2, sticky="w", pady=(15, 10))
        
        active_var = tk.IntVar(value=1)
        tk.Checkbutton(form, text="Activer cet automatisme immédiatement", variable=active_var,
                      bg="white", font=("Segoe UI", 9)).grid(row=11, column=1, sticky="w", pady=5)
        
        def save_template():
            conn = None
            try:
                # Validation
                if not desc_entry.get().strip():
                    messagebox.showwarning("Validation", "Le libellé est requis", parent=popup)
                    return
                
                amount_str = amount_entry.get().replace(",", "").replace(" ", "")
                if not amount_str:
                    messagebox.showwarning("Validation", "Le montant est requis", parent=popup)
                    return
                
                amount = float(amount_str)
                
                # Calculate next execution date
                from datetime import datetime, timedelta
                frequency = freq_combo.get()
                day_of_execution = int(float((day_entry.get() or "1").strip().replace(",", ".")))
                
                now = datetime.now()
                if frequency == "monthly":
                    next_exec = datetime(now.year, now.month, min(day_of_execution, 28))
                    if next_exec < now:
                        # Move to next month
                        if now.month == 12:
                            next_exec = datetime(now.year + 1, 1, min(day_of_execution, 28))
                        else:
                            next_exec = datetime(now.year, now.month + 1, min(day_of_execution, 28))
                elif frequency == "weekly":
                    days_ahead = day_of_execution - now.weekday()
                    if days_ahead <= 0:
                        days_ahead += 7
                    next_exec = now + timedelta(days=days_ahead)
                elif frequency == "quarterly":
                    next_exec = now + timedelta(days=90)
                elif frequency == "yearly":
                    next_exec = datetime(now.year + 1, now.month, min(day_of_execution, 28))
                else:  # daily
                    next_exec = now + timedelta(days=1)
                
                # Insert into database
                conn = get_db_connection()
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO recurring_expenses 
                    (description, category, amount, frequency, day_of_month, 
                     payment_method, next_execution, is_active, start_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    desc_entry.get().strip(),
                    cat_combo.get(),
                    amount,
                    frequency,
                    day_of_execution,
                    payment_combo.get(),
                    next_exec.strftime("%Y-%m-%d"),
                    active_var.get(),
                    datetime.now().strftime("%Y-%m-%d")
                ))
                
                conn.commit()
                conn.close()
                
                from activity_logger import log_activity
                log_activity("Automatisme Créé", f"Nouveau automatisme: {desc_entry.get()} - {amount:,.3f} TND ({frequency})")
                
                messagebox.showinfo("Succès", 
                                  f"Automatisme créé avec succès!\n\n"
                                  f"Prochaine génération: {next_exec.strftime('%Y-%m-%d')}")
                popup.destroy()
                self.refresh_recurring_expenses()
                
            except ValueError as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Valeur invalide: {str(e)}", parent=popup)
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la création:\n{str(e)}", parent=popup)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        # Buttons
        btn_frame = tk.Frame(form, bg="white")
        btn_frame.grid(row=12, column=1, pady=20, sticky="w")
        
        tk.Button(btn_frame, text="Enregistrer", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10,
                 command=save_template).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Annuler", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10), padx=20, pady=10,
                 command=popup.destroy).pack(side="left", padx=5)
    
    def check_pending_generations(self):
        """Check for and generate pending recurring expenses (Cron-Job Simulation)"""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            from datetime import datetime
            today = datetime.now().strftime("%Y-%m-%d")
            
            # Find all active recurring expenses with next_execution <= today
            cursor.execute("""
                SELECT id, description, category, amount, payment_method, frequency, day_of_month
                FROM recurring_expenses
                WHERE is_active = 1
                AND next_execution <= ?
            """, (today,))
            
            pending = cursor.fetchall()
            
            generated_count = 0
            
            for rec_id, description, category, amount, payment_method, frequency, day_of_month in pending:
                # Check for duplication prevention
                cursor.execute("""
                    SELECT COUNT(*) FROM caisse
                    WHERE description = ?
                    AND category = ?
                    AND date >= date('now', 'start of month')
                    AND type = 'expense'
                """, (description, category))
                
                already_exists = cursor.fetchone()[0] > 0
                
                if not already_exists:
                    # Generate expense
                    cursor.execute("""
                        INSERT INTO caisse (date, description, amount, type, category, payment_method)
                        VALUES (?, ?, ?, 'expense', ?, ?)
                    """, (today, description, amount, category, payment_method))
                    
                    # Update last_generated and calculate next_execution
                    from datetime import timedelta
                    now = datetime.now()
                    
                    if frequency == "monthly":
                        if now.month == 12:
                            next_exec = datetime(now.year + 1, 1, min(day_of_month, 28))
                        else:
                            next_exec = datetime(now.year, now.month + 1, min(day_of_month, 28))
                    elif frequency == "weekly":
                        next_exec = now + timedelta(days=7)
                    elif frequency == "quarterly":
                        next_exec = now + timedelta(days=90)
                    elif frequency == "yearly":
                        next_exec = datetime(now.year + 1, now.month, min(day_of_month, 28))
                    else:  # daily
                        next_exec = now + timedelta(days=1)
                    
                    cursor.execute("""
                        UPDATE recurring_expenses
                        SET last_generated = ?,
                            next_execution = ?
                        WHERE id = ?
                    """, (today, next_exec.strftime("%Y-%m-%d"), rec_id))
                    
                    generated_count += 1
            
            conn.commit()
            conn.close()
            
            if generated_count > 0:
                try:
                    from database import log_audit
                    log_audit("AUTO GÉNÉRATION", "caisse", generated_count, "system", f"Génération automatique de {generated_count} dépense(s) récurrente(s)")
                except Exception as _err:
                    print(f"[WARN] disbursement_view.py:1838: {_err}")
                messagebox.showinfo("Génération Automatique",
                                  f"{generated_count} dépense(s) récurrente(s) générée(s) automatiquement!")
                self.refresh_recurring_expenses()
                
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error checking pending generations: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def generate_now(self):
        """Force generation of selected recurring expense"""
        selected = self.recurring_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un automatisme")
            return
        
        item_values = self.recurring_tree.item(selected[0])['values']
        rec_id = item_values[0]
        description = item_values[1]
        
        result = messagebox.askyesno("Confirmation",
            f"Générer maintenant cette dépense récurrente?\n\n"
            f"Libellé: {description}\n\n"
            f"Cela créera une entrée immédiate dans le registre.")
        
        if result:
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Get full details
                cursor.execute("""
                    SELECT description, category, amount, payment_method
                    FROM recurring_expenses WHERE id = ?
                """, (rec_id,))
                
                row = cursor.fetchone()
                if row:
                    desc, category, amount, payment_method = row
                    
                    from datetime import datetime
                    today = datetime.now().strftime("%Y-%m-%d")
                    
                    # Insert expense
                    cursor.execute("""
                        INSERT INTO caisse (date, description, amount, type, category, payment_method)
                        VALUES (?, ?, ?, 'expense', ?, ?)
                    """, (today, desc, amount, category, payment_method))
                    
                    exp_id = cursor.lastrowid
                    
                    # Update last_generated
                    cursor.execute("""
                        UPDATE recurring_expenses
                        SET last_generated = ?
                        WHERE id = ?
                    """, (today, rec_id))
                    
                    conn.commit()
                    conn.close()
                    
                    from database import log_audit
                    log_audit("GÉNÉRATION MANUELLE", "caisse", exp_id, "admin", f"Dépense générée manuellement: {desc} - {amount:,.3f} TND")
                    
                    messagebox.showinfo("Succès", "Dépense générée avec succès!")
                    self.refresh_recurring_expenses()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la génération:\n{str(e)}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
    
    def forecast_12_months(self):
        """Generate 12-month forecast report"""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT description, amount, frequency
                FROM recurring_expenses
                WHERE is_active = 1
            """)
            
            rows = cursor.fetchall()
            conn.close()
            
            # Calculate annual commitment
            total_annual = 0
            breakdown = []
            
            for description, amount, frequency in rows:
                if frequency == "monthly":
                    annual = amount * 12
                elif frequency == "weekly":
                    annual = amount * 52
                elif frequency == "quarterly":
                    annual = amount * 4
                elif frequency == "yearly":
                    annual = amount
                else:  # daily
                    annual = amount * 365
                
                total_annual += annual
                breakdown.append((description, annual, frequency))
            
            # Create report popup
            popup = tk.Toplevel(self.window)
            popup.title("Prévisionnel 12 Mois")
            popup.geometry("700x600")
            popup.configure(bg="white")
            
            tk.Label(popup, text="📊 Prévisionnel des Coûts Fixes - 12 Mois", font=("Segoe UI", 14, "bold"),
                    bg="#9b59b6", fg="white", pady=15).pack(fill="x")
            
            # Summary
            summary_frame = tk.Frame(popup, bg="#f8f9fa", relief="solid", bd=1)
            summary_frame.pack(fill="x", padx=20, pady=20)
            
            tk.Label(summary_frame, text=f"Total Engagé sur 12 Mois:", font=("Segoe UI", 12, "bold"),
                    bg="#f8f9fa").pack(pady=10)
            tk.Label(summary_frame, text=f"{total_annual:,.3f} TND", font=("Segoe UI", 20, "bold"),
                    bg="#f8f9fa", fg="#9b59b6").pack(pady=5)
            tk.Label(summary_frame, text=f"Moyenne Mensuelle: {total_annual/12:,.3f} TND",
                    font=("Segoe UI", 10), bg="#f8f9fa", fg="#7f8c8d").pack(pady=5)
            
            # Breakdown
            tk.Label(popup, text="Détail par Automatisme:", font=("Segoe UI", 11, "bold"),
                    bg="white").pack(anchor="w", padx=20, pady=(10, 5))
            
            tree_frame = tk.Frame(popup, bg="white")
            tree_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
            
            cols = ("Description", "Fréquence", "Coût Annuel")
            tree = ttk.Treeview(tree_frame, columns=cols, show="headings")
            
            for col in cols:
                tree.heading(col, text=col)
                tree.column(col, width=200)
            
            for desc, annual, freq in breakdown:
                tree.insert("", "end", values=(desc, freq, f"{annual:,.3f} TND"))
            
            tree.pack(fill="both", expand=True)
            
            tk.Button(popup, text="Fermer", bg="#95a5a6", fg="white",
                     font=("Segoe UI", 10, "bold"), padx=20, pady=10,
                     command=popup.destroy).pack(pady=10)
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Erreur lors du calcul:\n{str(e)}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def view_generation_history(self):
        """View history of generated expenses from recurring templates"""
        selected = self.recurring_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un automatisme")
            return
        
        item_values = self.recurring_tree.item(selected[0])['values']
        description = item_values[1]
        
        # Create history popup
        popup = tk.Toplevel(self.window)
        popup.title("Historique des Générations")
        popup.geometry("800x500")
        popup.configure(bg="white")
        
        tk.Label(popup, text=f"🔍 Historique: {description}", font=("Segoe UI", 12, "bold"),
                bg="#e67e22", fg="white", pady=12).pack(fill="x")
        
        tree_frame = tk.Frame(popup, bg="white")
        tree_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        cols = ("Date", "Montant", "Catégorie", "Mode")
        tree = ttk.Treeview(tree_frame, columns=cols, show="headings")
        
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=150)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT date, amount, category, payment_method
                FROM caisse
                WHERE description = ?
                AND type = 'expense'
                ORDER BY date DESC
            """, (description,))
            
            for row in cursor.fetchall():
                tree.insert("", "end", values=(row[0], f"{row[1]:,.3f}", row[2], row[3]))
            
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            tk.Label(tree_frame, text=f"Erreur: {str(e)}", bg="white", fg="red").pack()
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        tk.Button(popup, text="Fermer", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10,
                 command=popup.destroy).pack(pady=10)
    
        # Fetch current data
        item_values = self.recurring_tree.item(selected[0])['values']
        rec_id = item_values[0]
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT description, category, amount, frequency, day_of_month, payment_method, is_active FROM recurring_expenses WHERE id=?", (rec_id,))
            row = cursor.fetchone()
            conn.close()
            if not row: return
            curr_desc, curr_cat, curr_amt, curr_freq, curr_day, curr_pay, curr_active = row
        except Exception: return
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        # Create Edit Popup
        popup = tk.Toplevel(self.window)
        popup.title(f"Modifier Automatisme #{rec_id}")
        popup.geometry("550x750")
        popup.configure(bg="white")
        popup.transient(self.window)
        popup.grab_set()
        
        tk.Label(popup, text=f"🔄 Modifier l'Automatisme #{rec_id}", font=("Segoe UI", 14, "bold"),
                bg="#f39c12", fg="white", pady=15).pack(fill="x")
        
        form_scroll = tk.Canvas(popup, bg="white", highlightthickness=0)
        form_scroll.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(popup, orient="vertical", command=form_scroll.yview)
        scrollbar.pack(side="right", fill="y")
        
        form = tk.Frame(form_scroll, bg="white", padx=40, pady=20)
        form_scroll.create_window((0, 0), window=form, anchor="nw")
        form_scroll.configure(yscrollcommand=scrollbar.set)
        
        # Fields
        tk.Label(form, text="Désignation *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        desc_ent = tk.Entry(form, font=("Segoe UI", 10), relief="solid", bd=1, width=50)
        desc_ent.insert(0, curr_desc)
        desc_ent.pack(fill="x", pady=2, ipady=3)

        tk.Label(form, text="Montant Mensuel *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        amt_ent = tk.Entry(form, font=("Segoe UI", 10), relief="solid", bd=1, width=50)
        amt_ent.insert(0, str(curr_amt))
        amt_ent.pack(fill="x", pady=2, ipady=3)

        tk.Label(form, text="Catégorie *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM expense_categories ORDER BY name")
            cats = [r[0] for r in cursor.fetchall()]
            conn.close()
        except Exception: cats = ["Autre"]
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        cat_c = ttk.Combobox(form, values=cats)
        cat_c.set(curr_cat)
        cat_c.pack(fill="x", pady=2, ipady=3)

        tk.Label(form, text="Fréquence *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        freq_c = ttk.Combobox(form, values=["daily", "weekly", "monthly", "quarterly", "yearly"])
        freq_c.set(curr_freq)
        freq_c.pack(fill="x", pady=2, ipady=3)

        tk.Label(form, text="Jour d'exécution (1-28) *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        day_ent = tk.Entry(form, font=("Segoe UI", 10), relief="solid", bd=1, width=50)
        day_ent.insert(0, str(curr_day))
        day_ent.pack(fill="x", pady=2, ipady=3)

        tk.Label(form, text="Mode de Paiement *", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        pay_c = ttk.Combobox(form, values=["Espèce", "Chèque", "Carte Bancaire", "Virement"])
        pay_c.set(curr_pay)
        pay_c.pack(fill="x", pady=2, ipady=3)

        def save_rec_edit():
            conn = None
            try:
                new_desc = desc_ent.get().strip()
                new_amt = float((amt_ent.get() or "0").strip().replace(",", "."))
                new_freq = freq_c.get()
                new_cat = cat_c.get()
                new_day = int(float((day_ent.get() or "1").strip().replace(",", ".")))
                new_pay = pay_c.get()
                
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE recurring_expenses 
                    SET description=?, amount=?, frequency=?, category=?, day_of_month=?, payment_method=?
                    WHERE id=?
                """, (new_desc, new_amt, new_freq, new_cat, new_day, new_pay, rec_id))
                conn.commit()
                conn.close()
                
                from database import log_audit
                log_audit("MODIF RECURRENT", "recurring_expenses", rec_id, "admin", f"Modif auto: {curr_desc} -> {new_desc}")
                
                messagebox.showinfo("Succès", "Automatisme mis à jour")
                popup.destroy()
                self.refresh_recurring_expenses()
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", str(e), parent=popup)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

        btn_f = tk.Frame(form, bg="white")
        btn_f.pack(pady=30)
        tk.Button(btn_f, text="💾 Enregistrer", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), 
                  padx=25, pady=10, command=save_edit).pack(side="left", padx=5)
        tk.Button(btn_f, text="Annuler", bg="#95a5a6", fg="white", font=("Segoe UI", 10), 
                  padx=25, pady=10, command=popup.destroy).pack(side="left", padx=5)

        form.update_idletasks()
        form_scroll.config(scrollregion=form_scroll.bbox("all"))
    
    def edit_recurring(self):
        """Edit selected recurring expense template"""
        if not hasattr(self, "recurring_tree") or not self.recurring_tree.winfo_exists():
            return
        sel = self.recurring_tree.selection()
        if not sel:
            messagebox.showwarning("Sélection", "Veuillez sélectionner une dépense récurrente à modifier.", parent=self.window)
            return
        vals = self.recurring_tree.item(sel[0], "values")
        if not vals:
            return
        rec_id = vals[0]
        cur_name = str(vals[1] or "")
        cur_amt = str(vals[3] or "0").replace(" TND", "").replace(" DT", "").replace(" ", "").strip()
        cur_freq = str(vals[4] or "Mensuel")
        cur_next = str(vals[5] or "")

        dlg = tk.Toplevel(self.window)
        dlg.title("Modifier Dépense Récurrente")
        dlg.geometry("420x320")
        dlg.configure(bg="white")
        dlg.transient(self.window)
        dlg.grab_set()

        frm = tk.Frame(dlg, bg="white", padx=20, pady=15)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text="Libellé :", bg="white", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", pady=6)
        e_name = tk.Entry(frm, width=28, font=("Segoe UI", 10)); e_name.insert(0, cur_name); e_name.grid(row=0, column=1, pady=6)

        tk.Label(frm, text="Montant (TND) :", bg="white", font=("Segoe UI", 10, "bold")).grid(row=1, column=0, sticky="w", pady=6)
        e_amt = tk.Entry(frm, width=28, font=("Segoe UI", 10)); e_amt.insert(0, cur_amt); e_amt.grid(row=1, column=1, pady=6)

        tk.Label(frm, text="Fréquence :", bg="white", font=("Segoe UI", 10, "bold")).grid(row=2, column=0, sticky="w", pady=6)
        cb_freq = ttk.Combobox(frm, values=["Quotidien", "Hebdomadaire", "Mensuel", "Trimestriel", "Annuel"], state="readonly", width=25)
        cb_freq.set(cur_freq); cb_freq.grid(row=2, column=1, pady=6)

        tk.Label(frm, text="Prochaine Échéance :", bg="white", font=("Segoe UI", 10, "bold")).grid(row=3, column=0, sticky="w", pady=6)
        e_next = tk.Entry(frm, width=28, font=("Segoe UI", 10)); e_next.insert(0, cur_next); e_next.grid(row=3, column=1, pady=6)

        def save_rec():
            conn = None
            try:
                amt = float((e_amt.get() or "0").strip().replace(",", "."))
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE recurring_expenses SET template_name=?, amount=?, frequency=?, next_due_date=? WHERE id=?",
                    (e_name.get().strip() or cur_name, amt, cb_freq.get(), e_next.get().strip(), rec_id),
                )
                conn.commit()
                dlg.destroy()
                self.refresh_recurring_expenses()
                messagebox.showinfo("Succès", "Dépense récurrente mise à jour.", parent=self.window)
            except ValueError:
                messagebox.showerror("Erreur", "Montant invalide.", parent=dlg)
            except Exception as ex:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur: {ex}", parent=dlg)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

        bf = tk.Frame(dlg, bg="white")
        bf.pack(pady=10)
        tk.Button(bf, text="💾 Enregistrer", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), padx=18, pady=6, command=save_rec).pack(side="left", padx=6)
        tk.Button(bf, text="Annuler", bg="#95a5a6", fg="white", font=("Segoe UI", 10), padx=14, pady=6, command=dlg.destroy).pack(side="left", padx=6)

    def delete_recurring(self):
        """Delete selected recurring expense"""
        selected = self.recurring_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un automatisme")
            return
        
        item_values = self.recurring_tree.item(selected[0])['values']
        rec_id = item_values[0]
        description = item_values[1]
        
        result = messagebox.askyesno("Confirmation",
            f"Voulez-vous vraiment supprimer cet automatisme?\n\n"
            f"Libellé: {description}\n\n"
            f"Les dépenses déjà générées ne seront pas supprimées.")
        
        if result:
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM recurring_expenses WHERE id = ?", (rec_id,))
                conn.commit()
                conn.close()
                
                from database import log_audit
                log_audit("SUPPRESSION RECURRENT", "recurring_expenses", rec_id, "admin", f"Suppression automatisme: {description}")
                
                messagebox.showinfo("Succès", "Automatisme supprimé avec succès")
                self.refresh_recurring_expenses()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la suppression:\n{str(e)}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

    # ========== CATEGORIES ==========
    def show_categories(self):
        self.clear_main_content()
        
        # === HEADER ===
        header = tk.Frame(self.main_content, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📁 Catégories de Dépenses", font=("Segoe UI", 16, "bold"),
                 bg="#2c3e50", fg="white").pack(side="left", padx=30, pady=15)
        
        # === MAIN CONTAINER ===
        main_container = tk.Frame(self.main_content, bg="#f8f9fa")
        main_container.pack(fill="both", expand=True)
        
        # === TOP SECTION: FILTER BAR (Modern Style) ===
        filter_card = tk.Frame(main_container, bg="white", padx=20, pady=12,
                              highlightthickness=1, highlightbackground="#dee2e6")
        filter_card.pack(fill="x", padx=20, pady=(20, 10))
        
        tk.Label(filter_card, text="🔍 Recherche Rapide:", bg="white",
                font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(side="left", padx=(0, 10))
        
        self.cat_search_var = tk.StringVar()
        self.cat_search_var.trace_add("write", lambda *args: self.refresh_categories())
        
        search_entry = tk.Entry(filter_card, textvariable=self.cat_search_var,
                               width=40, font=("Segoe UI", 10), relief="solid", bd=1)
        search_entry.pack(side="left", padx=5, ipady=3)
        
        # === GRID AREA ===
        grid_container = tk.Frame(main_container, bg="white", highlightthickness=1, highlightbackground="#dee2e6")
        grid_container.pack(fill="both", expand=True, padx=20, pady=(10, 20))
        
        # Grid Header/Toolbar
        toolbar = tk.Frame(grid_container, bg="#f8f9fa", height=45)
        toolbar.pack(fill="x")
        toolbar.pack_propagate(False)

        tk.Label(toolbar, text="📋 Liste des Catégories", font=("Segoe UI", 10, "bold"),
                 bg="#f8f9fa", fg="#2c3e50").pack(side="left", padx=15)

        # Actions Buttons in Toolbar
        btn_frame = tk.Frame(toolbar, bg="#f8f9fa")
        btn_frame.pack(side="right", padx=10)

        actions = [
            ("➕ Ajouter", self.add_category, "#28a745"),
            ("✏️ Modifier", self.edit_category, "#f39c12"),
            ("📊 Analyse", self.analyze_category, "#007bff"),
            ("🗑️ Supprimer", self.delete_category, "#dc3545"),
        ]

        for label, command, color in actions:
            btn = tk.Button(btn_frame, text=label, bg=color, fg="white",
                           font=("Segoe UI", 8, "bold"), relief="flat",
                           padx=15, pady=5, cursor="hand2", command=command)
            btn.pack(side="left", padx=3)
        
        # Actual Grid
        inner_grid = tk.Frame(grid_container, bg="white")
        inner_grid.pack(fill="both", expand=True, padx=1, pady=1)

        columns = ("ID", "Couleur", "Nom", "Description", "Budget Mensuel", "Dépensé", "Déductible", "Nb Dépenses")
        
        self.cat_tree = ttk.Treeview(inner_grid, columns=columns, show="headings", height=15)
        
        col_widths = {
            "ID": 50,
            "Couleur": 80,
            "Nom": 150,
            "Description": 250,
            "Budget Mensuel": 130,
            "Dépensé": 130,
            "Déductible": 100,
            "Nb Dépenses": 100
        }
        
        for col in columns:
            self.cat_tree.heading(col, text=col)
            self.cat_tree.column(col, width=col_widths.get(col, 100),
                                anchor="center" if col not in ["Nom", "Description"] else "w")
        
        vsb = ttk.Scrollbar(inner_grid, orient="vertical", command=self.cat_tree.yview)
        hsb = ttk.Scrollbar(inner_grid, orient="horizontal", command=self.cat_tree.xview)
        self.cat_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.cat_tree.pack(side="left", fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.cat_tree)
        
        # Load data
        self.refresh_categories()
    
    def refresh_categories(self):
        """Refresh categories grid"""
        # Clear tree
        for item in self.cat_tree.get_children():
            self.cat_tree.delete(item)
            
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get categories with spending data
            cursor.execute("""
                SELECT 
                    ec.id,
                    ec.name,
                    ec.description,
                    ec.color,
                    ec.budget_monthly,
                    ec.is_tax_deductible,
                    COALESCE(SUM(CASE WHEN c.type='expense' 
                        AND strftime('%Y-%m', c.date) = strftime('%Y-%m', 'now') 
                        THEN c.amount ELSE 0 END), 0) as spent_this_month,
                    COUNT(CASE WHEN c.type='expense' THEN 1 END) as expense_count
                FROM expense_categories ec
                LEFT JOIN caisse c ON c.category = ec.name
                GROUP BY ec.id, ec.name, ec.description, ec.color, ec.budget_monthly, ec.is_tax_deductible
                ORDER BY ec.name
            """)
            
            rows = cursor.fetchall()
            conn.close()
            
            search_term = self.cat_search_var.get().lower()
            
            for i, row in enumerate(rows):
                cat_id, name, description, color, budget, deductible, spent, count = row
                
                # Apply search filter
                if search_term:
                    if search_term not in name.lower() and search_term not in (description or "").lower():
                        continue
                
                # Color indicator
                color_display = f"● {color}" if color else "○ N/A"
                
                # Deductible
                deductible_display = "✓ Oui" if deductible else "✗ Non"
                
                values = (
                    cat_id,
                    color_display,
                    name,
                    description or "-",
                    f"{budget:,.3f}" if budget else "Non défini",
                    f"{spent:,.3f}",
                    deductible_display,
                    count
                )
                
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.cat_tree.insert("", "end", values=values, tags=(tag,))
            
            # If empty, add professional grid placeholders
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.cat_tree, 15)
                
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading categories: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def add_category(self):
        """Add new expense category"""
        popup = tk.Toplevel(self.window)
        popup.title("Nouvelle Catégorie")
        popup.geometry("550x500")
        popup.configure(bg="white")
        popup.transient(self.window)
        popup.grab_set()
        
        tk.Label(popup, text="➕ Nouvelle Catégorie de Dépense", font=("Segoe UI", 14, "bold"),
                bg="#27ae60", fg="white", pady=15).pack(fill="x")
        
        form = tk.Frame(popup, bg="white", padx=30, pady=20)
        form.pack(fill="both", expand=True)
        
        # Name
        tk.Label(form, text="Nom *", bg="white", font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=5)
        name_entry = tk.Entry(form, width=35, font=("Segoe UI", 10))
        name_entry.grid(row=0, column=1, pady=5, sticky="w")
        name_entry.focus()
        
        # Description
        tk.Label(form, text="Description", bg="white", font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=5)
        desc_entry = tk.Entry(form, width=35, font=("Segoe UI", 10))
        desc_entry.grid(row=1, column=1, pady=5, sticky="w")
        
        # Color
        tk.Label(form, text="Couleur", bg="white", font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=5)
        
        color_frame = tk.Frame(form, bg="white")
        color_frame.grid(row=2, column=1, sticky="w", pady=5)
        
        color_var = tk.StringVar(value="#3498db")
        colors = ["#e74c3c", "#3498db", "#27ae60", "#f39c12", "#9b59b6", "#1abc9c", "#e67e22", "#95a5a6"]
        
        for i, color in enumerate(colors):
            btn = tk.Radiobutton(color_frame, bg=color, width=3, height=1,
                                variable=color_var, value=color, indicatoron=False)
            btn.pack(side="left", padx=2)
        
        # Budget
        tk.Label(form, text="Budget Mensuel (TND)", bg="white", font=("Segoe UI", 9)).grid(row=3, column=0, sticky="w", pady=5)
        budget_entry = tk.Entry(form, width=35, font=("Segoe UI", 10))
        budget_entry.grid(row=3, column=1, pady=5, sticky="w")
        
        # Tax deductible
        deductible_var = tk.IntVar(value=1)
        tk.Checkbutton(form, text="Déductible fiscalement", variable=deductible_var,
                      bg="white", font=("Segoe UI", 9)).grid(row=4, column=1, sticky="w", pady=10)
        
        def save():
            conn = None
            try:
                name = name_entry.get().strip()
                if not name:
                    messagebox.showwarning("Validation", "Le nom est requis", parent=popup)
                    return
                
                budget = None
                if budget_entry.get().strip():
                    budget = float(budget_entry.get().replace(",", ""))
                
                conn = get_db_connection()
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO expense_categories 
                    (name, description, color, budget_monthly, is_tax_deductible)
                    VALUES (?, ?, ?, ?, ?)
                """, (name, desc_entry.get(), color_var.get(), budget, deductible_var.get()))
                
                conn.commit()
                conn.close()
                
                from activity_logger import log_activity
                log_activity("Catégorie Créée", f"Nouvelle catégorie: {name}")
                
                messagebox.showinfo("Succès", "Catégorie créée avec succès!", parent=popup)
                popup.destroy()
                self.refresh_categories()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la création:\n{str(e)}", parent=popup)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        btn_frame = tk.Frame(form, bg="white")
        btn_frame.grid(row=5, column=1, pady=20, sticky="w")
        
        tk.Button(btn_frame, text="Enregistrer", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10,
                 command=save).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Annuler", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10), padx=20, pady=10,
                 command=popup.destroy).pack(side="left", padx=5)
    
    def edit_category(self):
        """Edit selected category"""
        selected = self.cat_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner une catégorie", parent=self.window)
            return
        
        item_values = self.cat_tree.item(selected[0])['values']
        cat_id = item_values[0]
        # visible values: ID, Color(symbol+hex), Name, Desc, Budget, Spent, Deductible, Count
        # We need raw values.
        
        # Fetch from DB to be sure
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name, description, color, budget_monthly, is_tax_deductible FROM expense_categories WHERE id=?", (cat_id,))
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                conn.close()
                messagebox.showerror("Erreur", "Catégorie introuvable")
                return
                
            current_name, current_desc, current_color, current_budget, current_deductible = row
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")
            return
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        popup = tk.Toplevel(self.window)
        popup.title("Modifier Catégorie")
        popup.geometry("550x500")
        popup.configure(bg="white")
        popup.transient(self.window)
        popup.grab_set()
        
        tk.Label(popup, text="✏️ Modifier Catégorie", font=("Segoe UI", 14, "bold"),
                bg="#f39c12", fg="white", pady=15).pack(fill="x")
        
        form = tk.Frame(popup, bg="white", padx=30, pady=20)
        form.pack(fill="both", expand=True)
        
        # Name
        tk.Label(form, text="Nom *", bg="white", font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=5)
        name_entry = tk.Entry(form, width=35, font=("Segoe UI", 10))
        name_entry.insert(0, current_name)
        name_entry.grid(row=0, column=1, pady=5, sticky="w")
        
        # Description
        tk.Label(form, text="Description", bg="white", font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=5)
        desc_entry = tk.Entry(form, width=35, font=("Segoe UI", 10))
        if current_desc: desc_entry.insert(0, current_desc)
        desc_entry.grid(row=1, column=1, pady=5, sticky="w")
        
        # Color
        tk.Label(form, text="Couleur", bg="white", font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=5)
        
        color_frame = tk.Frame(form, bg="white")
        color_frame.grid(row=2, column=1, sticky="w", pady=5)
        
        color_var = tk.StringVar(value=current_color or "#3498db")
        colors = ["#e74c3c", "#3498db", "#27ae60", "#f39c12", "#9b59b6", "#1abc9c", "#e67e22", "#95a5a6"]
        
        for i, color in enumerate(colors):
            btn = tk.Radiobutton(color_frame, bg=color, width=3, height=1,
                                variable=color_var, value=color, indicatoron=False)
            btn.pack(side="left", padx=2)
        
        # Budget
        tk.Label(form, text="Budget Mensuel (TND)", bg="white", font=("Segoe UI", 9)).grid(row=3, column=0, sticky="w", pady=5)
        budget_entry = tk.Entry(form, width=35, font=("Segoe UI", 10))
        if current_budget: budget_entry.insert(0, str(current_budget))
        budget_entry.grid(row=3, column=1, pady=5, sticky="w")
        
        # Tax deductible
        deductible_var = tk.IntVar(value=1 if current_deductible else 0)
        tk.Checkbutton(form, text="Déductible fiscalement", variable=deductible_var,
                      bg="white", font=("Segoe UI", 9)).grid(row=4, column=1, sticky="w", pady=10)
        
        def save():
            conn = None
            try:
                name = name_entry.get().strip()
                if not name:
                    messagebox.showwarning("Validation", "Le nom est requis", parent=popup)
                    return
                
                budget = None
                if budget_entry.get().strip():
                    budget = float(budget_entry.get().replace(",", ""))
                
                conn = get_db_connection()
                cursor = conn.cursor()
                
                cursor.execute("""
                    UPDATE expense_categories 
                    SET name=?, description=?, color=?, budget_monthly=?, is_tax_deductible=?
                    WHERE id=?
                """, (name, desc_entry.get(), color_var.get(), budget, deductible_var.get(), cat_id))
                
                # Also update linked expenses if name changed?
                # Ideally we use ID foreign key but schema uses Name in 'caisse' table?
                # 'caisse' table has 'category' column which stores NAME.
                # So if we change name, we MUST update 'caisse' table too to maintain link.
                
                if name != current_name:
                    cursor.execute("UPDATE caisse SET category=? WHERE category=? AND type='expense'", (name, current_name))
                    cursor.execute("UPDATE recurring_expenses SET category=? WHERE category=?", (name, current_name))
                
                conn.commit()
                conn.close()
                
                from activity_logger import log_activity
                log_activity("Catégorie Modifiée", f"Modification catégorie: {name}")
                
                messagebox.showinfo("Succès", "Catégorie modifiée avec succès!")
                popup.destroy()
                self.refresh_categories()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la modification:\n{str(e)}", parent=popup)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        btn_frame = tk.Frame(form, bg="white")
        btn_frame.grid(row=5, column=1, pady=20, sticky="w")
        
        tk.Button(btn_frame, text="Enregistrer", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10,
                 command=save).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Annuler", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10), padx=20, pady=10,
                 command=popup.destroy).pack(side="left", padx=5)
    
    def analyze_category(self):
        """Analyze expenses for selected category"""
        selected = self.cat_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner une catégorie", parent=self.window)
            return
        
        item_values = self.cat_tree.item(selected[0])['values']
        category_name = item_values[2]
        
        # Create analysis popup
        popup = tk.Toplevel(self.window)
        popup.title(f"Analyse: {category_name}")
        popup.geometry("700x500")
        popup.configure(bg="white")
        
        tk.Label(popup, text=f"📊 Analyse des Dépenses: {category_name}", font=("Segoe UI", 12, "bold"),
                bg="#3498db", fg="white", pady=12).pack(fill="x")
        
        # Summary
        summary_frame = tk.Frame(popup, bg="#f8f9fa", relief="solid", bd=1)
        summary_frame.pack(fill="x", padx=20, pady=20)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get stats
            cursor.execute("""
                SELECT 
                    COUNT(*) as count,
                    SUM(amount) as total,
                    AVG(amount) as avg,
                    MIN(amount) as min,
                    MAX(amount) as max
                FROM caisse
                WHERE category = ? AND type = 'expense'
            """, (category_name,))
            
            stats = cursor.fetchone()
            conn.close()
            
            if stats and stats[0] > 0:
                count, total, avg, min_amt, max_amt = stats
                
                tk.Label(summary_frame, text=f"Total Dépensé: {total:,.3f} TND", font=("Segoe UI", 11, "bold"),
                        bg="#f8f9fa").pack(pady=5)
                tk.Label(summary_frame, text=f"Nombre de transactions: {count}", font=("Segoe UI", 9),
                        bg="#f8f9fa", fg="#7f8c8d").pack(pady=2)
                tk.Label(summary_frame, text=f"Moyenne: {avg:,.3f} TND | Min: {min_amt:,.3f} | Max: {max_amt:,.3f}",
                        font=("Segoe UI", 9), bg="#f8f9fa", fg="#7f8c8d").pack(pady=2)
            else:
                tk.Label(summary_frame, text="Aucune dépense enregistrée", font=("Segoe UI", 10),
                        bg="#f8f9fa", fg="#95a5a6").pack(pady=10)
        
        except Exception as e:
            tk.Label(summary_frame, text=f"Erreur: {str(e)}", bg="#f8f9fa", fg="red").pack(pady=10)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        tk.Button(popup, text="Fermer", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10,
                 command=popup.destroy).pack(pady=10)
    
    def delete_category(self):
        """Delete selected category with SQL integrity check"""
        selected = self.cat_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner une catégorie", parent=self.window)
            return
        
        item_values = self.cat_tree.item(selected[0])['values']
        cat_id = item_values[0]
        cat_name = item_values[2]
        expense_count = item_values[7]
        
        if expense_count > 0:
            messagebox.showerror("Intégrité SQL",
                f"Impossible de supprimer cette catégorie!\n\n"
                f"Elle contient {expense_count} dépense(s) dans le registre.\n\n"
                f"Vous devez d'abord réaffecter ou supprimer ces dépenses.", parent=self.window)
            return
        
        result = messagebox.askyesno("Confirmation",
            f"Voulez-vous vraiment supprimer cette catégorie?\n\n"
            f"Nom: {cat_name}", parent=self.window)
        
        if result:
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM expense_categories WHERE id = ?", (cat_id,))
                conn.commit()
                conn.close()
                
                from database import log_audit
                log_audit("SUPPRESSION CATÉGORIE", "expense_categories", cat_id, "admin", f"Suppression catégorie: {cat_name}")
                
                messagebox.showinfo("Succès", "Catégorie supprimée avec succès", parent=self.window)
                self.refresh_categories()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la suppression:\n{str(e)}", parent=self.window)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

    
    # ========== DOCUMENTS ==========
    def show_documents(self):
        self.clear_main_content()
        
        # === HEADER ===
        header = tk.Frame(self.main_content, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🧾 Documents & Justificatifs", font=("Segoe UI", 16, "bold"),
                 bg="#2c3e50", fg="white").pack(side="left", padx=30, pady=15)
        
        # View toggle
        view_toggle_f = tk.Frame(header, bg="#2c3e50")
        view_toggle_f.pack(side="right", padx=30)
        self.doc_view_mode = tk.StringVar(value="list")
        self.gallery_images = [] # Store thumbnail references
        tk.Radiobutton(view_toggle_f, text="📋 Liste", variable=self.doc_view_mode, value="list",
                      bg="#2c3e50", fg="white", selectcolor="#34495e", font=("Segoe UI", 9),
                      indicatoron=False, width=10, command=self.refresh_documents).pack(side="left", padx=2)
        tk.Radiobutton(view_toggle_f, text="🖼️ Galerie", variable=self.doc_view_mode, value="gallery",
                      bg="#2c3e50", fg="white", selectcolor="#34495e", font=("Segoe UI", 9),
                      indicatoron=False, width=10, command=self.refresh_documents).pack(side="left", padx=2)
        
        # === MAIN CONTAINER ===
        main_container = tk.Frame(self.main_content, bg="#f8f9fa")
        main_container.pack(fill="both", expand=True)
        
        # === FILTERS CARD ===
        filter_card = tk.Frame(main_container, bg="white", padx=20, pady=15,
                              highlightthickness=1, highlightbackground="#dee2e6")
        filter_card.pack(fill="x", padx=20, pady=20)
        
        # Filters Row
        frow = tk.Frame(filter_card, bg="white")
        frow.pack(fill="x")
        
        # Search
        sf = tk.Frame(frow, bg="white")
        sf.pack(side="left", fill="x", expand=True, padx=(0, 15))
        tk.Label(sf, text="🔍 Recherche", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.doc_search_var = tk.StringVar()
        self.doc_search_var.trace_add("write", lambda *args: self.refresh_documents())
        tk.Entry(sf, textvariable=self.doc_search_var, font=("Segoe UI", 12), relief="solid", bd=1).pack(fill="x", pady=8, ipady=8)
        
        # Filters (Cat)
        f = tk.Frame(frow, bg="white")
        f.pack(side="left", padx=(0, 15))
        tk.Label(f, text="Catégorie", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.doc_category_var = tk.StringVar(value="Toutes")
        cb = ttk.Combobox(f, textvariable=self.doc_category_var, width=15, state="readonly", font=("Segoe UI", 12))
        cb.pack(pady=8)
        cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_documents())

        # Status Filter
        sf_status = tk.Frame(frow, bg="white")
        sf_status.pack(side="left", padx=(0, 15))
        tk.Label(sf_status, text="Statut", bg="white", font=("Segoe UI", 9, "bold"), fg="#6c757d").pack(anchor="w")
        self.doc_status_var = tk.StringVar(value="Tous")
        cb_status = ttk.Combobox(sf_status, textvariable=self.doc_status_var, values=["Tous", "Vérifiés", "En attente"], width=15, state="readonly", font=("Segoe UI", 12))
        cb_status.pack(pady=8)
        cb_status.bind("<<ComboboxSelected>>", lambda e: self.refresh_documents())

        # Orphelins Check
        self.doc_orphaned_var = tk.IntVar()
        tk.Checkbutton(filter_card, text="📎 Documents sans transaction associée", variable=self.doc_orphaned_var,
                      bg="white", font=("Segoe UI", 9), command=self.refresh_documents).pack(anchor="w", pady=(10, 0))
        
        # === DISPLAY AREA ===
        display_container = tk.Frame(main_container, bg="#f8f9fa")
        display_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Left: Grid/Gallery Card
        list_card = tk.Frame(display_container, bg="white", highlightthickness=1, highlightbackground="#dee2e6")
        list_card.pack(side="left", fill="both", expand=True, padx=(0, 10))
        self.doc_display_frame = tk.Frame(list_card, bg="white")
        self.doc_display_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Right: Preview/Actions Card
        preview_card = tk.Frame(display_container, bg="white", width=350, highlightthickness=1, highlightbackground="#dee2e6")
        preview_card.pack(side="right", fill="y")
        preview_card.pack_propagate(False)
        
        tk.Label(preview_card, text="👁️ Aperçu du Document", font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack(pady=15)
        self.preview_frame = tk.Frame(preview_card, bg="#f8f9fa", height=250)
        self.preview_frame.pack(fill="x", padx=20)
        self.preview_frame.pack_propagate(False)
        self.preview_label = tk.Label(self.preview_frame, text="Sélectionnez un fichier", bg="#f8f9fa", fg="#adb5bd", font=("Segoe UI", 9, "italic"))
        self.preview_label.pack(expand=True)

        # Actions in Preview Card
        tk.Label(preview_card, text="⚡ Actions", font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50").pack(pady=(20, 10))
        action_btns = [
            ("📤 Upload", self.mass_upload_documents, "#28a745"),
            ("🗑️ Supprimer", self.delete_document, "#dc3545"),
        ]
        for l, c, col in action_btns:
            tk.Button(preview_card, text=l, bg=col, fg="white", font=("Segoe UI", 11, "bold"), 
                      relief="flat", padx=15, pady=15, width=25, command=c).pack(pady=5)
        
        # Load categories for filters
        self.load_document_filters(cb)
        
        # Load documents
        self.refresh_documents()
    
    def load_document_filters(self, category_combo):
        """Load filter options"""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Load categories
            cursor.execute("SELECT DISTINCT name FROM expense_categories ORDER BY name")
            categories = ["Toutes"] + [row[0] for row in cursor.fetchall()]
            category_combo['values'] = categories
            
            conn.close()
        except Exception as e:
            print(f"Error loading filters: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def refresh_documents(self):
        """Refresh document display based on view mode"""
        # Clear current display
        for widget in self.doc_display_frame.winfo_children():
            widget.destroy()
        
        if self.doc_view_mode.get() == "list":
            self.show_list_view()
        else:
            self.show_gallery_view()
    
    def show_list_view(self):
        """Show documents in list/table view"""
        if not hasattr(self, "doc_display_frame") or not self.doc_display_frame.winfo_exists():
            return
        # Create treeview
        columns = ("ID", "Date Upload", "Nom Fichier", "Type", "Dépense Associée", 
                   "Montant", "Statut")
        
        self.doc_tree = ttk.Treeview(self.doc_display_frame, columns=columns, 
                                     show="headings", height=20)
        
        col_widths = {
            "ID": 50,
            "Date Upload": 120,
            "Nom Fichier": 200,
            "Type": 60,
            "Dépense Associée": 180,
            "Montant": 100,
            "Statut": 100
        }
        
        for col in columns:
            self.doc_tree.heading(col, text=col)
            self.doc_tree.column(col, width=col_widths.get(col, 100),
                                anchor="center" if col not in ["Nom Fichier", "Dépense Associée"] else "w")
        
        vsb = ttk.Scrollbar(self.doc_display_frame, orient="vertical", command=self.doc_tree.yview)
        hsb = ttk.Scrollbar(self.doc_display_frame, orient="horizontal", command=self.doc_tree.xview)
        self.doc_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.doc_tree.pack(side="left", fill="both", expand=True)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.doc_tree)
        
        # Bind selection event
        self.doc_tree.bind("<<TreeviewSelect>>", self.on_document_select)
        
        # Load data
        self.load_documents_list()
    
    def show_gallery_view(self):
        """Show documents in gallery/thumbnail view"""
        if not hasattr(self, "doc_display_frame") or not self.doc_display_frame.winfo_exists():
            return
        # Create scrollable canvas
        canvas = tk.Canvas(self.doc_display_frame, bg="white")
        scrollbar = ttk.Scrollbar(self.doc_display_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="white")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        
        # Load documents as thumbnails
        self.load_documents_gallery(scrollable_frame)
    
    def load_documents_list(self):
        """Load documents into list view"""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Build query based on filters
            query = """
                SELECT 
                    ed.id,
                    ed.uploaded_at,
                    ed.filename,
                    ed.file_type,
                    c.description,
                    c.amount,
                    COALESCE(c.status, 'En attente') as status,
                    ed.file_path,
                    ed.expense_id
                FROM expense_documents ed
                LEFT JOIN caisse c ON ed.expense_id = c.id
                WHERE 1=1
            """
            
            params = []
            
            # Apply filters
            search_term = self.doc_search_var.get()
            if search_term:
                query += " AND (ed.filename LIKE ? OR c.description LIKE ?)"
                params.extend([f"%{search_term}%", f"%{search_term}%"])
            
            if self.doc_category_var.get() != "Toutes":
                query += " AND c.category = ?"
                params.append(self.doc_category_var.get())
            
            if self.doc_status_var.get() != "Tous":
                status_v = self.doc_status_var.get()
                if status_v == "Vérifiés":
                    query += " AND c.status = 'Validé'"
                elif status_v == "En attente":
                    query += " AND (c.status = 'En attente' OR c.status IS NULL)"
            
            if self.doc_orphaned_var.get():
                query += " AND ed.expense_id IS NULL"
            
            query += " ORDER BY ed.uploaded_at DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            # Clear tree
            for item in self.doc_tree.get_children():
                self.doc_tree.delete(item)
            
            # Insert data
            for i, row in enumerate(rows):
                doc_id, upload_date, filename, file_type, expense_desc, amount, status, file_path, expense_id = row
                
                status_display = "✓ " + status if status == "Validé" else "⏳ " + status
                
                values = (
                    doc_id,
                    upload_date or "-",
                    filename,
                    file_type or "N/A",
                    expense_desc or "Non lié",
                    f"{amount:,.3f}" if amount else "-",
                    status_display
                )
                
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.doc_tree.insert("", "end", values=values, tags=(tag, file_path))
            
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.doc_tree, 20)
                
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading documents: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def load_documents_gallery(self, parent):
        """Load documents as gallery thumbnails with real image previews"""
        conn = None
        try:
            # Clear old references
            self.gallery_images = []
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, filename, file_type, uploaded_at, file_path
                FROM expense_documents
                ORDER BY uploaded_at DESC
                LIMIT 60
            """)
            
            rows = cursor.fetchall()
            conn.close()
            
            # Create grid of thumbnails
            row_num = 0
            col_num = 0
            max_cols = 4 # Increased columns for better layout
            
            for doc_id, filename, file_type, upload_date, file_path in rows:
                # Create thumbnail card
                card = tk.Frame(parent, bg="white", relief="solid", bd=1, width=180, height=220)
                card.grid(row=row_num, column=col_num, padx=15, pady=15)
                card.grid_propagate(False)
                
                # Image/Icon Container
                img_container = tk.Frame(card, bg="#f8f9fa", height=140)
                img_container.pack(fill="x", padx=1, pady=1)
                img_container.pack_propagate(False)

                # Try to load thumbnail if it's an image
                has_thumb = False
                ext = (file_type or "").lower()
                if ext in ["jpg", "jpeg", "png", "gif", "webp"] and file_path and os.path.exists(file_path):
                    try:
                        img = Image.open(file_path)
                        # Thumbnail size 160x130
                        img.thumbnail((160, 130), Image.Resampling.LANCZOS)
                        thumb = ImageTk.PhotoImage(img)
                        self.gallery_images.append(thumb) # Keep reference
                        
                        tk.Label(img_container, image=thumb, bg="#f8f9fa").pack(expand=True)
                        has_thumb = True
                    except Exception as _err:
                        print(f"[WARN] disbursement_view.py:3010: {_err}")
                
                if not has_thumb:
                    # Icon based on file type if no thumbnail
                    icon = "📄"
                    if ext in ["jpg", "jpeg", "png", "gif"]: icon = "🖼️"
                    elif ext == "pdf": icon = "📕"
                    tk.Label(img_container, text=icon, font=("Segoe UI", 40), bg="#f8f9fa", fg="#adb5bd").pack(expand=True)
                
                # Info
                tk.Label(card, text=filename[:25] + "..." if len(filename) > 25 else filename,
                        font=("Segoe UI", 9, "bold"), bg="white", wraplength=160, fg="#2c3e50").pack(pady=(5, 0))
                
                tk.Label(card, text=upload_date[:10] if upload_date else "N/A", font=("Segoe UI", 8),
                        bg="white", fg="#7f8c8d").pack()
                
                # Add click to select functionality (for preview)
                def on_click(e, fn=filename, fp=file_path):
                    # Mock a selection for the preview logic
                    # This is simple since we just want to update the right sidebar
                    self.update_sidebar_preview(fn, fp)
                
                card.bind("<Button-1>", on_click)
                for child in card.winfo_children():
                    child.bind("<Button-1>", on_click)
                
                col_num += 1
                if col_num >= max_cols:
                    col_num = 0
                    row_num += 1
                    
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            tk.Label(parent, text=f"Erreur: {str(e)}", bg="white", fg="red").pack(pady=20)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def update_sidebar_preview(self, filename, file_path):
        """Update right sidebar preview from gallery selection"""
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
            
        if not file_path or not os.path.exists(file_path):
            self.preview_label = tk.Label(self.preview_frame, text=f"⚠️ Fichier introuvable\n{filename}", 
                                         bg="#f8f9fa", fg="#e74c3c", font=("Segoe UI", 9, "italic"))
            self.preview_label.pack(expand=True)
            return

        ext = os.path.splitext(file_path)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
            try:
                img = Image.open(file_path)
                max_w, max_h = 310, 250
                ratio = min(max_w/img.width, max_h/img.height)
                new_size = (int(img.width * ratio), int(img.height * ratio))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
                self.doc_preview_img = ImageTk.PhotoImage(img) # Keep reference
                tk.Label(self.preview_frame, image=self.doc_preview_img, bg="#f8f9fa").pack(expand=True)
            except Exception as _err:
                print(f"[WARN] disbursement_view.py:3066: {_err}")
        else:
            self.preview_label = tk.Label(self.preview_frame, text=f"📄 {filename}\n\nAperçu non disponible", 
                                         bg="#f8f9fa", fg="#adb5bd", font=("Segoe UI", 9, "italic"))
            self.preview_label.pack(expand=True)
    
    def on_document_select(self, event):
        """Handle document selection and show real image preview"""
        selected = self.doc_tree.selection()
        if not selected:
            return
        
        # Get item values and tags
        item = self.doc_tree.item(selected[0])
        item_values = item['values']
        tags = item['tags']
        
        filename = item_values[2]
        
        # The file_path is stored as the second tag (after zebra tag)
        file_path = None
        if len(tags) >= 2:
            file_path = tags[1]
        
        # Clear preview frame
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
            
        if not file_path or not os.path.exists(file_path):
            self.preview_label = tk.Label(self.preview_frame, text=f"⚠️ Fichier introuvable\n{filename}", 
                                         bg="#f8f9fa", fg="#e74c3c", font=("Segoe UI", 9, "italic"))
            self.preview_label.pack(expand=True)
            return

        # Check if it's an image
        ext = os.path.splitext(file_path)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
            try:
                # Load and resize image
                img = Image.open(file_path)
                
                # Calculate new size while keeping aspect ratio
                # Preview frame is approx 310 x 250
                max_w, max_h = 310, 250
                ratio = min(max_w/img.width, max_h/img.height)
                new_size = (int(img.width * ratio), int(img.height * ratio))
                
                img = img.resize(new_size, Image.Resampling.LANCZOS)
                self.doc_preview_img = ImageTk.PhotoImage(img) # Keep reference
                
                self.preview_label = tk.Label(self.preview_frame, image=self.doc_preview_img, bg="#f8f9fa")
                self.preview_label.pack(expand=True)
                
            except Exception as e:
                self.preview_label = tk.Label(self.preview_frame, text=f"❌ Erreur Aperçu\n{str(e)}", 
                                             bg="#f8f9fa", fg="#e74c3c", font=("Segoe UI", 8))
                self.preview_label.pack(expand=True)
        else:
            # For non-image files
            icon = "📕" if ext == ".pdf" else "📄"
            self.preview_label = tk.Label(self.preview_frame, text=f"{icon} {filename}\n\nAperçu non disponible\npour ce type de fichier", 
                                         bg="#f8f9fa", fg="#adb5bd", font=("Segoe UI", 9, "italic"))
            self.preview_label.pack(expand=True)
    
    def mass_upload_documents(self):
        """Mass upload documents"""
        from tkinter import filedialog
        
        files = filedialog.askopenfilenames(
            parent=self.window,
            title="Sélectionner des documents",
            filetypes=[
                ("Images", "*.jpg *.jpeg *.png *.gif"),
                ("PDF", "*.pdf"),
                ("Tous les fichiers", "*.*")
            ]
        )
        
        if not files:
            return
        
        conn = None
        try:
            import os
            import shutil
            from datetime import datetime
            
            # Create storage directory structure
            year = datetime.now().year
            month = datetime.now().month
            storage_dir = os.path.join("documents", "expenses", str(year), f"{month:02d}")
            os.makedirs(storage_dir, exist_ok=True)
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            uploaded_count = 0
            
            for file_path in files:
                filename = os.path.basename(file_path)
                file_ext = os.path.splitext(filename)[1][1:].lower()
                
                # Copy file to storage
                dest_path = os.path.join(storage_dir, filename)
                shutil.copy2(file_path, dest_path)
                
                # Insert into database
                cursor.execute("""
                    INSERT INTO expense_documents 
                    (filename, file_path, file_type, uploaded_at)
                    VALUES (?, ?, ?, ?)
                """, (filename, dest_path, file_ext, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                
                uploaded_count += 1
            
            conn.commit()
            conn.close()
            
            from activity_logger import log_activity
            log_activity("Documents Uploadés", f"{uploaded_count} document(s) uploadé(s)")
            
            messagebox.showinfo("Succès", f"{uploaded_count} document(s) uploadé(s) avec succès!")
            self.refresh_documents()
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Erreur lors de l'upload:\n{str(e)}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def link_document_to_expense(self):
        """Link selected document to an expense"""
        if self.doc_view_mode.get() != "list":
            messagebox.showwarning("Mode", "Veuillez passer en mode Liste pour cette action", parent=self.window)
            return
        
        selected = self.doc_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un document", parent=self.window)
            return
        
        item_values = self.doc_tree.item(selected[0])['values']
        doc_id = item_values[0]
        
        # Create popup to select expense
        popup = tk.Toplevel(self.window)
        popup.title("Lier à une Dépense")
        popup.geometry("600x500")
        popup.configure(bg="white")
        popup.transient(self.window)
        popup.grab_set()
        
        tk.Label(popup, text="🔗 Lier le Document à une Dépense", font=("Segoe UI", 14, "bold"),
                bg="#3498db", fg="white", pady=15).pack(fill="x")
        
        tk.Label(popup, text="Sélectionnez une dépense:", font=("Segoe UI", 10),
                bg="white").pack(pady=10)
        
        # List recent expenses
        tree_frame = tk.Frame(popup, bg="white")
        tree_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("ID", "Date", "Description", "Montant")
        tree = ttk.Treeview(tree_frame, columns=cols, show="headings")
        
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=120)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, date, description, amount
                FROM caisse
                WHERE type = 'expense'
                ORDER BY date DESC
                LIMIT 50
            """)
            
            for row in cursor.fetchall():
                tree.insert("", "end", values=(row[0], row[1], row[2], f"{row[3]:,.3f}"))
            
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            tk.Label(tree_frame, text=f"Erreur: {str(e)}", bg="white", fg="red").pack()
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        def link():
            selected_expense = tree.selection()
            if not selected_expense:
                messagebox.showwarning("Sélection", "Veuillez sélectionner une dépense", parent=popup)
                return
            
            expense_id = tree.item(selected_expense[0])['values'][0]
            
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("UPDATE expense_documents SET expense_id = ? WHERE id = ?",
                              (expense_id, doc_id))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", "Document lié avec succès!", parent=popup)
                popup.destroy()
                self.refresh_documents()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur:\n{str(e)}", parent=popup)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        tk.Button(popup, text="Lier", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10,
                 command=link).pack(pady=10)
    
    
    def print_document_folder(self):
        """Print selected documents as folder"""
        messagebox.showinfo("Impression",
            "Fonctionnalité d'impression en développement...\n\n"
            "Cette fonction générera un PDF unique contenant\n"
            "tous les documents sélectionnés pour audit fiscal.", parent=self.window)
    
    def download_documents_zip(self):
        """Download selected documents as ZIP"""
        messagebox.showinfo("Téléchargement",
            "Fonctionnalité de téléchargement ZIP en développement...\n\n"
            "Cette fonction créera une archive ZIP des documents\n"
            "filtrés pour envoi à votre comptable.", parent=self.window)
    
    def delete_document(self):
        """Delete selected document with SQL integrity"""
        if self.doc_view_mode.get() != "list":
            messagebox.showwarning("Mode", "Veuillez passer en mode Liste pour cette action", parent=self.window)
            return
        
        selected = self.doc_tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un document", parent=self.window)
            return
        
        item_values = self.doc_tree.item(selected[0])['values']
        doc_id = item_values[0]
        filename = item_values[2]
        
        result = messagebox.askyesno("Confirmation",
            f"Voulez-vous vraiment supprimer ce document?\n\n"
            f"Fichier: {filename}\n\n"
            f"Le lien avec la dépense sera également supprimé.", parent=self.window)
        
        if result:
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM expense_documents WHERE id = ?", (doc_id,))
                conn.commit()
                conn.close()
                
                from activity_logger import log_activity
                log_activity("Document Supprimé", f"Suppression document: {filename}")
                
                messagebox.showinfo("Succès", "Document supprimé avec succès", parent=self.window)
                self.refresh_documents()
                
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"Erreur lors de la suppression:\n{str(e)}", parent=self.window)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

    



