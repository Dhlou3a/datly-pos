import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from datetime import datetime, timedelta
from database import DB_NAME, get_db_connection
try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    plt = None
    FigureCanvasTkAgg = None
    Figure = None
    HAS_MATPLOTLIB = False

class DashboardTab:
    def __init__(self, master):
        self.master = master
        self.frame = tk.Frame(master, bg="#f5f5f5")
        
        # Create a canvas and scrollbar for the dashboard
        self.canvas = tk.Canvas(self.frame, bg="#f5f5f5")
        self.scrollbar = ttk.Scrollbar(self.frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#f5f5f5")
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        # Header
        header_frame = tk.Frame(self.scrollable_frame, bg="#2c3e50", height=80)
        header_frame.pack(side="top", fill="x", pady=(0, 20))
        header_frame.pack_propagate(False)
        
        tk.Label(header_frame, text="Tableau de bord - Vue Globale", 
                 font=("Segoe UI", 22, "bold"), bg="#2c3e50", fg="white").pack(expand=True)
        
        # Date selection frame
        date_frame = tk.Frame(self.scrollable_frame, bg="#f5f5f5")
        date_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        tk.Label(date_frame, text="Période:", font=("Segoe UI", 12, "bold"), 
                 bg="#f5f5f5").pack(side="left", padx=(0, 10))
        
        self.period_var = tk.StringVar(value="today")
        periods = [("Aujourd'hui", "today"), ("Cette semaine", "week"), ("Ce mois", "month")]
        for text, value in periods:
            tk.Radiobutton(date_frame, text=text, variable=self.period_var, 
                          value=value, bg="#f5f5f5", font=("Segoe UI", 10),
                          command=self.update_dashboard).pack(side="left", padx=10)
        
        # NEW: Product search frame for sales prediction
        search_frame = tk.Frame(self.scrollable_frame, bg="#f5f5f5")
        search_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        tk.Label(search_frame, text="Prédiction de vente:", font=("Segoe UI", 12, "bold"), 
                 bg="#f5f5f5").pack(side="left", padx=(0, 10))
        
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30, 
                                 font=("Segoe UI", 10))
        search_entry.pack(side="left", padx=(0, 10))
        search_entry.bind("<Return>", lambda e: self.show_sales_prediction())
        
        tk.Button(search_frame, text="Rechercher", command=self.show_sales_prediction, 
                  bg="#3498db", fg="white", font=("Segoe UI", 10)).pack(side="left")
        
        # Prediction result frame
        self.prediction_frame = tk.Frame(self.scrollable_frame, bg="#ecf0f1", bd=2, relief="groove")
        self.prediction_frame.pack(fill="x", padx=20, pady=(0, 20))
        self.prediction_frame.pack_forget()  # Hide initially
        
        # Summary cards - arranged in two rows of two cards each (removed COGS and Margin)
        self.summary_frame = tk.Frame(self.scrollable_frame, bg="#f5f5f5")
        self.summary_frame.pack(fill="x", padx=20, pady=10)
        
        # Create cards for different metrics - UPDATED: removed COGS and Margin cards
        self.cards = {}
        card_info = [
            ("Ventes Brutes", "#27ae60", "income", 0, 0),
            ("Dépenses", "#e74c3c", "expense", 0, 1),
            ("Bénéfice Net", "#3498db", "profit", 1, 0),
            ("Transactions", "#2c3e50", "transactions", 1, 1)
        ]
        
        for title, color, key, row, col in card_info:
            card = tk.Frame(self.summary_frame, bg="white", width=200, height=120, 
                            relief="raised", bd=2, highlightbackground=color, 
                            highlightthickness=2)
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            card.grid_propagate(False)
            
            # Title
            tk.Label(card, text=title, font=("Segoe UI", 12, "bold"), 
                     bg="white", fg=color).pack(pady=(15, 5))
            
            # Value
            value_label = tk.Label(card, text="0", font=("Segoe UI", 16, "bold"), 
                                     bg="white", fg="#2c3e50")
            value_label.pack(pady=5)
            
            # Store reference to update later
            self.cards[key] = value_label
        
        # Configure grid weights for responsive layout
        for i in range(2):
            self.summary_frame.columnconfigure(i, weight=1)
        for i in range(2):
            self.summary_frame.rowconfigure(i, weight=1)
        
        # Charts section - THREE CHARTS
        charts_header = tk.Frame(self.scrollable_frame, bg="#2c3e50", height=40)
        charts_header.pack(fill="x", padx=20, pady=(20, 10))
        charts_header.pack_propagate(False)
        
        tk.Label(charts_header, text="GRAPHIQUES", font=("Segoe UI", 14, "bold"), 
                 bg="#2c3e50", fg="white").pack(expand=True)
        
        # Charts container for THREE charts
        charts_container = tk.Frame(self.scrollable_frame, bg="#f5f5f5")
        charts_container.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        
        # Categories pie chart
        categories_frame = tk.Frame(charts_container, bg="white", bd=2, relief="groove")
        categories_frame.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)
        
        tk.Label(categories_frame, text="Ventes par Catégorie", font=("Segoe UI", 12, "bold"), 
                 bg="white").pack(pady=10)
        
        if HAS_MATPLOTLIB:
            self.categories_fig = Figure(figsize=(5, 4), dpi=80)
            self.categories_ax = self.categories_fig.add_subplot(111)
            self.categories_canvas = FigureCanvasTkAgg(self.categories_fig, categories_frame)
            self.categories_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))
        else:
            self.categories_fig = self.categories_ax = self.categories_canvas = None
            tk.Label(categories_frame, text="Graphique indisponible (matplotlib non installé)", bg="white", fg="#7f8c8d").pack(expand=True, pady=20)
        
        # Top Products chart
        top_products_frame = tk.Frame(charts_container, bg="white", bd=2, relief="groove")
        top_products_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        
        tk.Label(top_products_frame, text="Top 5 Produits Vendus", font=("Segoe UI", 12, "bold"), 
                 bg="white").pack(pady=10)
        
        if HAS_MATPLOTLIB:
            self.top_products_fig = Figure(figsize=(5, 4), dpi=80)
            self.top_products_ax = self.top_products_fig.add_subplot(111)
            self.top_products_canvas = FigureCanvasTkAgg(self.top_products_fig, top_products_frame)
            self.top_products_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))
        else:
            self.top_products_fig = self.top_products_ax = self.top_products_canvas = None
            tk.Label(top_products_frame, text="Graphique indisponible (matplotlib non installé)", bg="white", fg="#7f8c8d").pack(expand=True, pady=20)
        
        # Most profitable products chart
        profit_products_frame = tk.Frame(charts_container, bg="white", bd=2, relief="groove")
        profit_products_frame.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        
        tk.Label(profit_products_frame, text="Top 5 Produits Rentables", font=("Segoe UI", 12, "bold"), 
                 bg="white").pack(pady=10)
        
        if HAS_MATPLOTLIB:
            self.profit_products_fig = Figure(figsize=(5, 4), dpi=80)
            self.profit_products_ax = self.profit_products_fig.add_subplot(111)
            self.profit_products_canvas = FigureCanvasTkAgg(self.profit_products_fig, profit_products_frame)
            self.profit_products_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))
        else:
            self.profit_products_fig = self.profit_products_ax = self.profit_products_canvas = None
            tk.Label(profit_products_frame, text="Graphique indisponible (matplotlib non installé)", bg="white", fg="#7f8c8d").pack(expand=True, pady=20)
        
        # LINE CHART SECTION - ADDED BELOW THE THREE CHARTS
        line_chart_header = tk.Frame(self.scrollable_frame, bg="#2c3e50", height=40)
        line_chart_header.pack(fill="x", padx=20, pady=(20, 10))
        line_chart_header.pack_propagate(False)
        
        tk.Label(line_chart_header, text="TENDANCE DES VENTES ET DÉPENSES", font=("Segoe UI", 14, "bold"), 
                 bg="#2c3e50", fg="white").pack(expand=True)
        
        # Line chart container
        line_chart_container = tk.Frame(self.scrollable_frame, bg="#f5f5f5")
        line_chart_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Daily sales and expenses trend chart
        daily_trend_frame = tk.Frame(line_chart_container, bg="white", bd=2, relief="groove")
        daily_trend_frame.pack(fill="both", expand=True)
        
        tk.Label(daily_trend_frame, text="Évolution des Ventes et Dépenses (7 derniers jours)", font=("Segoe UI", 12, "bold"), 
                 bg="white").pack(pady=10)
        
        if HAS_MATPLOTLIB:
            self.daily_trend_fig = Figure(figsize=(10, 4), dpi=80)
            self.daily_trend_ax = self.daily_trend_fig.add_subplot(111)
            self.daily_trend_canvas = FigureCanvasTkAgg(self.daily_trend_fig, daily_trend_frame)
            self.daily_trend_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))
        else:
            self.daily_trend_fig = self.daily_trend_ax = self.daily_trend_canvas = None
            tk.Label(daily_trend_frame, text="Graphique indisponible (matplotlib non installé)", bg="white", fg="#7f8c8d").pack(expand=True, pady=20)
        
        # Initial data load
        self.update_dashboard()

    def connect_db(self):
        return get_db_connection()

    def get_date_range(self):
        """Get date range based on selected period"""
        today = datetime.now().date()
        
        if self.period_var.get() == "today":
            start_date = today
            end_date = today
        elif self.period_var.get() == "week":
            start_date = today - timedelta(days=today.weekday())
            end_date = start_date + timedelta(days=6)
        else:  # month
            start_date = today.replace(day=1)
            if today.month == 12:
                end_date = today.replace(day=31)
            else:
                end_date = today.replace(month=today.month+1, day=1) - timedelta(days=1)
        
        return start_date, end_date

    def update_dashboard(self):
        """Update all dashboard elements with current data (using cash flow profit)."""
        start_date, end_date = self.get_date_range()
        
        # Determine date strings for SQL query
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        start_str = start_datetime.strftime("%Y-%m-%d %H:%M:%S")
        end_str = end_datetime.strftime("%Y-%m-%d %H:%M:%S")
        
        conn = self.connect_db()
        cursor = conn.cursor()
        
        # Get sales (income)
        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0) 
            FROM caisse 
            WHERE type IN ('income', 'IN', 'in', 'entrée', 'recette') AND datetime(date) BETWEEN datetime(?) AND datetime(?)
        """, (start_str, end_str))
        sales = cursor.fetchone()[0] or 0
        
        # Get expenses (sum absolute values so positive/negative conventions both work)
        cursor.execute("""
            SELECT COALESCE(SUM(ABS(amount)), 0) 
            FROM caisse 
            WHERE type IN ('expense', 'OUT', 'out') AND datetime(date) BETWEEN datetime(?) AND datetime(?)
        """, (start_str, end_str))
        expenses_abs = cursor.fetchone()[0] or 0
        
        # Get number of transactions (total entries in caisse)
        cursor.execute("""
            SELECT COUNT(*) 
            FROM caisse 
            WHERE datetime(date) BETWEEN datetime(?) AND datetime(?)
        """, (start_str, end_str))
        transactions_count = cursor.fetchone()[0] or 0
        
        # Profit is Ventes (Income) - Dépenses (Absolute value of Expenses)
        profit = sales - expenses_abs
        
        # Update cards
        self.cards['income'].config(text=f"{sales:.2f} TND")
        self.cards['expense'].config(text=f"{expenses_abs:.2f} TND")
        
        profit_color = "#27ae60" if profit >= 0 else "#e74c3c"
        self.cards['profit'].config(text=f"{profit:.2f} TND", fg=profit_color)
        
        self.cards['transactions'].config(text=str(transactions_count))
        
        conn.close()
        
        # Update charts
        self.update_categories_chart(start_date, end_date)
        self.update_top_products_chart(start_date, end_date)
        self.update_profit_products_chart(start_date, end_date)
        self.update_daily_trend_chart()
    def update_categories_chart(self, start_date, end_date):
        if not HAS_MATPLOTLIB or self.categories_ax is None:
            return
        """Update the categories pie chart"""
        conn = self.connect_db()
        try:
            cursor = conn.cursor()
            
            start_datetime = datetime.combine(start_date, datetime.min.time())
            end_datetime = datetime.combine(end_date, datetime.max.time())
            
            start_str = start_datetime.strftime("%Y-%m-%d %H:%M:%S")
            end_str = end_datetime.strftime("%Y-%m-%d %H:%M:%S")
            
            # Get sales by category
            cursor.execute("""
                SELECT s.category, SUM(sl.quantity * s.price) as total_sales
                FROM sales sl
                JOIN stock s ON sl.product_barcode = s.barcode
                WHERE datetime(sl.sale_date) BETWEEN datetime(?) AND datetime(?)
                GROUP BY s.category
            """, (start_str, end_str))
            
            data = cursor.fetchall()
            
            # Clear previous chart
            self.categories_ax.clear()
            
            valid_rows = [(row[0] or 'Non catégorisé', max(0.0, float(row[1] or 0))) for row in data if (row[1] or 0) > 0]
            if valid_rows:
                categories = [r[0] for r in valid_rows]
                sales = [r[1] for r in valid_rows]
                
                # Create pie chart
                self.categories_ax.pie(sales, labels=categories, autopct='%1.1f%%', startangle=90)
                self.categories_ax.set_title('Ventes par Catégorie')
            else:
                self.categories_ax.text(0.5, 0.5, 'Aucune donnée de vente\npour cette période', 
                                     horizontalalignment='center', verticalalignment='center',
                                     transform=self.categories_ax.transAxes)
            
            self.categories_fig.tight_layout()
            self.categories_canvas.draw()
        finally:
            conn.close()

    def update_top_products_chart(self, start_date, end_date):
        if not HAS_MATPLOTLIB or self.top_products_ax is None:
            return
        """Update the top 5 products sold chart"""
        conn = self.connect_db()
        cursor = conn.cursor()
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        start_str = start_datetime.strftime("%Y-%m-%d %H:%M:%S")
        end_str = end_datetime.strftime("%Y-%m-%d %H:%M:%S")
        
        # Get top 5 products by quantity sold
        cursor.execute("""
            SELECT s.product_name, SUM(sl.quantity) as total_quantity
            FROM sales sl
            JOIN stock s ON sl.product_barcode = s.barcode
            WHERE datetime(sl.sale_date) BETWEEN datetime(?) AND datetime(?)
            GROUP BY s.product_name
            ORDER by total_quantity DESC
            LIMIT 5
        """, (start_str, end_str))
        
        data = cursor.fetchall()
        
        # Clear previous chart
        self.top_products_ax.clear()
        
        if data:
            products = [row[0] for row in data]
            quantities = [row[1] for row in data]
            
            # Create horizontal bar chart
            bars = self.top_products_ax.barh(products, quantities, color='#3498db')
            
            # Add value labels on bars
            for bar, value in zip(bars, quantities):
                self.top_products_ax.text(bar.get_width() + max(quantities)*0.01, 
                                         bar.get_y() + bar.get_height()/2,
                                         f'{value}', ha='left', va='center')
            
            self.top_products_ax.set_xlabel('Quantité Vendue')
            self.top_products_ax.set_title('Top 5 Produits Vendus')
        else:
            self.top_products_ax.text(0.5, 0.5, 'Aucune donnée de vente\npour cette période', 
                                 horizontalalignment='center', verticalalignment='center',
                                 transform=self.top_products_ax.transAxes)
        
        self.top_products_fig.tight_layout()
        self.top_products_canvas.draw()
        
        conn.close()

    def update_profit_products_chart(self, start_date, end_date):
        if not HAS_MATPLOTLIB or self.profit_products_ax is None:
            return
        """Update the top 5 most profitable products chart (always uses COGS based profit)."""
        conn = self.connect_db()
        cursor = conn.cursor()
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        start_str = start_datetime.strftime("%Y-%m-%d %H:%M:%S")
        end_str = end_datetime.strftime("%Y-%m-%d %H:%M:%S")
        
        # Get top 5 products by profit (using historical data from sales_lines)
        cursor.execute("""
            SELECT sl.designation, 
                    SUM(sl.quantity * (sl.price_unit - IFNULL(sl.purchase_unit, 0))) as total_profit
            FROM sales_lines sl
            JOIN sales_documents sd ON sl.doc_id = sd.id
            WHERE datetime(sd.date) BETWEEN datetime(?) AND datetime(?)
            GROUP BY sl.designation
            HAVING total_profit > 0
            ORDER BY total_profit DESC
            LIMIT 5
        """, (start_str, end_str))
        
        data = cursor.fetchall()
        
        # Clear previous chart
        self.profit_products_ax.clear()
        
        if data:
            products = [row[0] for row in data]
            profits = [row[1] for row in data]
            
            # Create horizontal bar chart
            bars = self.profit_products_ax.barh(products, profits, color='#27ae60')
            
            # Add value labels on bars
            for bar, value in zip(bars, profits):
                self.profit_products_ax.text(bar.get_width() + max(profits)*0.01, 
                                         bar.get_y() + bar.get_height()/2,
                                         f'{value:.2f} TND', ha='left', va='center')
            
            self.profit_products_ax.set_xlabel('Profit (TND)')
            self.profit_products_ax.set_title('Top 5 Produits Rentables')
        else:
            self.profit_products_ax.text(0.5, 0.5, 'Aucune donnée de profit\npour cette période', 
                                 horizontalalignment='center', verticalalignment='center',
                                 transform=self.profit_products_ax.transAxes)
        
        self.profit_products_fig.tight_layout()
        self.profit_products_canvas.draw()
        
        conn.close()

    def update_daily_trend_chart(self):
        if not HAS_MATPLOTLIB or self.daily_trend_ax is None:
            return
        """Update the daily sales and expenses trend chart for last 7 days (using COGS based profit)."""
        conn = self.connect_db()
        cursor = conn.cursor()
        
        # Get data for last 7 days
        dates = []
        daily_sales = []
        daily_expenses = []
        daily_profits_cogs = []
        
        for i in range(6, -1, -1):  # Last 7 days including today
            date = (datetime.now() - timedelta(days=i)).date()
            start_datetime = datetime.combine(date, datetime.min.time())
            end_datetime = datetime.combine(date, datetime.max.time())
            
            start_str = start_datetime.strftime("%Y-%m-%d %H:%M:%S")
            end_str = end_datetime.strftime("%Y-%m-%d %H:%M:%S")
            
            # Get sales for the day
            cursor.execute("""
                SELECT COALESCE(SUM(amount), 0)
                FROM caisse 
                WHERE type IN ('income', 'IN', 'in', 'entrée', 'recette') AND datetime(date) BETWEEN datetime(?) AND datetime(?)
            """, (start_str, end_str))
            sales = cursor.fetchone()[0] or 0
            
            # Get expenses for the day (always use ABS to avoid sign inversion)
            cursor.execute("""
                SELECT COALESCE(SUM(ABS(amount)), 0)
                FROM caisse 
                WHERE type IN ('expense', 'OUT', 'out') AND datetime(date) BETWEEN datetime(?) AND datetime(?)
            """, (start_str, end_str))
            expenses_abs = cursor.fetchone()[0] or 0
            
            # Get COGS for the day
            cursor.execute("""
                SELECT COALESCE(SUM(sl.quantity * COALESCE(s.purchase_price, 0)), 0)
                FROM sales sl
                JOIN stock s ON sl.product_barcode = s.barcode
                WHERE datetime(sl.sale_date) BETWEEN datetime(?) AND datetime(?)
            """, (start_str, end_str))
            cogs = cursor.fetchone()[0] or 0
            
            dates.append(date.strftime("%d/%m"))
            daily_sales.append(sales)
            daily_expenses.append(expenses_abs)
            
            # Use COGS-based profit for the detailed trend chart
            daily_profits_cogs.append(sales - cogs - expenses_abs) 
            
        # Clear previous chart
        self.daily_trend_ax.clear()
        
        # Create line chart with two lines
        self.daily_trend_ax.plot(dates, daily_sales, marker='o', linestyle='-', color='#27ae60', linewidth=2, label='Ventes')
        self.daily_trend_ax.plot(dates, daily_expenses, marker='s', linestyle='-', color='#e74c3c', linewidth=2, label='Dépenses')
        
        # Add profit as bars
        profit_colors = ['#27ae60' if p >= 0 else '#e74c3c' for p in daily_profits_cogs]
        bars = self.daily_trend_ax.bar(dates, daily_profits_cogs, alpha=0.3, color=profit_colors, label='Bénéfice/Perte (COGS)')
        
        # Add value labels on profit bars
        for bar, profit_value in zip(bars, daily_profits_cogs):
            height = bar.get_height()
            if abs(height) > 0.01:  # Only add label if profit is not near zero
                vertical_position = height + (max(daily_sales)*0.02) if height >= 0 else height - (max(daily_sales)*0.05)
                self.daily_trend_ax.text(bar.get_x() + bar.get_width()/2., vertical_position,
                                         f'{profit_value:.2f}', ha='center', va='bottom' if height >= 0 else 'top',
                                         fontsize=8)
        
        # Add zero line
        self.daily_trend_ax.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        
        self.daily_trend_ax.set_ylabel('Montant (TND)')
        self.daily_trend_ax.set_title('Évolution des Ventes et Dépenses (7 derniers jours)')
        self.daily_trend_ax.grid(True, alpha=0.3)
        self.daily_trend_ax.legend(loc='upper left')
        
        self.daily_trend_fig.tight_layout()
        self.daily_trend_canvas.draw()
        
        conn.close()

    def show_sales_prediction(self):
        """Show sales prediction for a searched product."""
        search_term = self.search_var.get().strip()
        if not search_term:
            messagebox.showwarning("Recherche", "Veuillez entrer un nom de produit à rechercher.", parent=self.frame)
            return
        
        conn = self.connect_db()
        cursor = conn.cursor()
        
        # Search for products matching the search term
        cursor.execute("""
            SELECT product_name, barcode, quantity, price, purchase_price 
            FROM stock 
            WHERE product_name LIKE ? OR barcode LIKE ?
        """, (f"%{search_term}%", f"%{search_term}%"))
        
        products = cursor.fetchall()
        conn.close()
        
        if not products:
            messagebox.showinfo("Aucun résultat", f"Aucun produit trouvé pour '{search_term}'.", parent=self.frame)
            self.prediction_frame.pack_forget()
            return
        
        # Clear previous prediction
        for widget in self.prediction_frame.winfo_children():
            widget.destroy()
        
        # Show prediction frame
        self.prediction_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        tk.Label(self.prediction_frame, text="PRÉDICTION DE VENTE", font=("Segoe UI", 14, "bold"), 
                 bg="#ecf0f1", fg="#2c3e50").pack(pady=(10, 15))
        
        # Create a grid for product information
        grid_frame = tk.Frame(self.prediction_frame, bg="#ecf0f1")
        grid_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        # Headers
        headers = ["Produit", "Code Barre", "Stock Actuel", "Prix de Vente", "Prix d'Achat", 
                     "Valeur Stock", "Profit Potentiel"]
        
        for i, header in enumerate(headers):
            tk.Label(grid_frame, text=header, font=("Segoe UI", 10, "bold"), 
                     bg="#ecf0f1", fg="#2c3e50").grid(row=0, column=i, padx=5, pady=5, sticky="w")
        
        total_stock_value = 0
        total_profit_potential = 0
        
        # Add product rows
        for row_idx, product in enumerate(products, 1):
            name, barcode, quantity, price, purchase_price = product
            qty = float(quantity or 0)
            pr = float(price or 0)
            p_pr = float(purchase_price or 0)
            
            # Calculate values
            stock_value = qty * pr
            profit_potential = qty * (pr - p_pr)
            
            total_stock_value += stock_value
            total_profit_potential += profit_potential
            
            # Product name
            tk.Label(grid_frame, text=name, font=("Segoe UI", 9), 
                     bg="#ecf0f1").grid(row=row_idx, column=0, padx=5, pady=2, sticky="w")
            
            # Barcode
            tk.Label(grid_frame, text=barcode, font=("Segoe UI", 9), 
                     bg="#ecf0f1").grid(row=row_idx, column=1, padx=5, pady=2, sticky="w")
            
            # Quantity
            tk.Label(grid_frame, text=str(quantity), font=("Segoe UI", 9), 
                     bg="#ecf0f1").grid(row=row_idx, column=2, padx=5, pady=2, sticky="w")
            
            # Price
            tk.Label(grid_frame, text=f"{price:.2f} TND", font=("Segoe UI", 9), 
                     bg="#ecf0f1").grid(row=row_idx, column=3, padx=5, pady=2, sticky="w")
            
            # Purchase price
            tk.Label(grid_frame, text=f"{purchase_price:.2f} TND", font=("Segoe UI", 9), 
                     bg="#ecf0f1").grid(row=row_idx, column=4, padx=5, pady=2, sticky="w")
            
            # Stock value
            tk.Label(grid_frame, text=f"{stock_value:.2f} TND", font=("Segoe UI", 9), 
                     bg="#ecf0f1").grid(row=row_idx, column=5, padx=5, pady=2, sticky="w")
            
            # Profit potential
            profit_color = "#27ae60" if profit_potential >= 0 else "#e74c3c"
            tk.Label(grid_frame, text=f"{profit_potential:.2f} TND", font=("Segoe UI", 9), 
                     bg="#ecf0f1", fg=profit_color).grid(row=row_idx, column=6, padx=5, pady=2, sticky="w")
        
        # Add totals row
        total_row = row_idx + 1
        tk.Label(grid_frame, text="TOTAL", font=("Segoe UI", 10, "bold"), 
                 bg="#ecf0f1", fg="#2c3e50").grid(row=total_row, column=4, padx=5, pady=5, sticky="e")
        
        tk.Label(grid_frame, text=f"{total_stock_value:.2f} TND", font=("Segoe UI", 10, "bold"), 
                 bg="#ecf0f1", fg="#2c3e50").grid(row=total_row, column=5, padx=5, pady=5, sticky="w")
        
        total_profit_color = "#27ae60" if total_profit_potential >= 0 else "#e74c3c"
        tk.Label(grid_frame, text=f"{total_profit_potential:.2f} TND", font=("Segoe UI", 10, "bold"), 
                 bg="#ecf0f1", fg=total_profit_color).grid(row=total_row, column=6, padx=5, pady=5, sticky="w")
        
        # Add summary
        summary_frame = tk.Frame(self.prediction_frame, bg="#ecf0f1")
        summary_frame.pack(fill="x", padx=20, pady=(10, 15))
        
        tk.Label(summary_frame, 
                 text=f"Si vous vendez tout votre stock de produits contenant '{search_term}', vous générerez:",
                 font=("Segoe UI", 10), bg="#ecf0f1", wraplength=600).pack(anchor="w")
        
        tk.Label(summary_frame, text=f"Revenu total: {total_stock_value:.2f} TND", 
                 font=("Segoe UI", 10, "bold"), bg="#ecf0f1").pack(anchor="w", pady=(5, 0))
        
        tk.Label(summary_frame, text=f"Profit total: {total_profit_potential:.2f} TND", 
                 font=("Segoe UI", 10, "bold"), bg="#ecf0f1", fg=total_profit_color).pack(anchor="w")

    def show(self):
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.frame.pack(fill="both", expand=True)
        self.update_dashboard()  # Refresh data when showing the tab

    def hide(self):
        self.frame.pack_forget()