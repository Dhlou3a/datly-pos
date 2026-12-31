import tkinter as tk
from tkinter import ttk
from datetime import datetime

class NotificationWindow:
    def __init__(self, master, low_stock_items, payment_history, expiring_items=None):
        self.master = master
        self.low_stock_items = low_stock_items or []
        self.payment_history = payment_history or []
        self.expiring_items = expiring_items or []
        
        self.window = tk.Toplevel(master)
        self.window.title("Notifications Système")
        self.window.geometry("640x560")
        self.window.configure(bg="#f5f5f5")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_widgets()

    def create_widgets(self):
        tk.Label(self.window, text="🔔 Centre de Notifications", font=("Segoe UI", 16, "bold"),
                 bg="#f5f5f5", fg="#2c3e50").pack(pady=(12, 6))

        # Scrollable container so 20+ alerts are never cut off
        container = tk.Frame(self.window, bg="#f5f5f5")
        container.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        canvas = tk.Canvas(container, bg="#f5f5f5", highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        main_frame = tk.Frame(canvas, bg="#f5f5f5", padx=6, pady=6)

        win_id = canvas.create_window((0, 0), window=main_frame, anchor="nw")
        main_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- Low Stock Section ---
        stock_frame = tk.Frame(main_frame, bg="white", bd=1, relief="solid")
        stock_frame.pack(fill="x", pady=8)
        
        tk.Label(stock_frame, text=f"⚠️ Alerte Stock Bas ({len(self.low_stock_items)})",
                 font=("Segoe UI", 11, "bold"), bg="#e74c3c", fg="white", padx=10, pady=6, anchor="w").pack(fill="x")
        
        self.display_low_stock(stock_frame)

        # --- Expiry Alerts Section ---
        if self.expiring_items:
            exp_frame = tk.Frame(main_frame, bg="white", bd=1, relief="solid")
            exp_frame.pack(fill="x", pady=8)
            tk.Label(exp_frame, text=f"⏳ Produits Proches de Péremption ({len(self.expiring_items)})",
                     font=("Segoe UI", 11, "bold"), bg="#f39c12", fg="white", padx=10, pady=6, anchor="w").pack(fill="x")
            self.display_expiring(exp_frame)
        
        # --- Payments Section ---
        payment_frame = tk.Frame(main_frame, bg="white", bd=1, relief="solid")
        payment_frame.pack(fill="x", pady=8)
        
        tk.Label(payment_frame, text=f"💸 Dépenses & Paiements Récents ({len(self.payment_history)})",
                 font=("Segoe UI", 11, "bold"), bg="#3498db", fg="white", padx=10, pady=6, anchor="w").pack(fill="x")
        
        self.display_payments(payment_frame)
        
    def display_low_stock(self, parent_frame):
        if not self.low_stock_items:
            tk.Label(parent_frame, text="✅ Aucun article en stock bas !", bg="white", fg="#27ae60",
                     font=("Segoe UI", 10)).pack(padx=10, pady=10, anchor="w")
            return
            
        for name, qty, seuil in self.low_stock_items:
            safe_name = name or "Article"
            safe_qty = int(float(qty or 0))
            safe_seuil = int(float(seuil or 0))
            text = f"🚨 {safe_name}: Stock actuel ({safe_qty}) ≤ seuil ({safe_seuil})"
            tk.Label(parent_frame, text=text, bg="#ffebee", fg="#c0392b", 
                     font=("Segoe UI", 10), wraplength=560, justify="left", anchor="w").pack(fill="x", padx=10, pady=2)

    def display_expiring(self, parent_frame):
        today = datetime.now().date()
        for name, date_str in self.expiring_items:
            safe_name = name or "Article"
            raw_date = str(date_str or "")[:10]
            try:
                exp_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
                days_left = (exp_date - today).days
                if days_left < 0:
                    msg = f"Expiré depuis {abs(days_left)} jour(s) ({raw_date})"
                    bg, fg = "#ffebee", "#c0392b"
                elif days_left == 0:
                    msg = f"Expire aujourd'hui ({raw_date})"
                    bg, fg = "#ffebee", "#e74c3c"
                else:
                    msg = f"Expire dans {days_left} jour(s) ({raw_date})"
                    bg, fg = "#fff8e1", "#b7791f"
            except ValueError:
                msg = f"Date : {raw_date}"
                bg, fg = "#fff8e1", "#b7791f"
            tk.Label(parent_frame, text=f"⏳ {safe_name} — {msg}", bg=bg, fg=fg,
                     font=("Segoe UI", 10), wraplength=560, justify="left", anchor="w").pack(fill="x", padx=10, pady=2)

    def display_payments(self, parent_frame):
        if not self.payment_history:
            tk.Label(parent_frame, text="ℹ️ Aucun paiement récent (dépense) à afficher.", bg="white", fg="#7f8c8d",
                     font=("Segoe UI", 10)).pack(padx=10, pady=10, anchor="w")
            return
            
        for date_str, desc, amount in self.payment_history:
            raw_date = str(date_str or "")
            try:
                date_time = datetime.strptime(raw_date[:19], "%Y-%m-%d %H:%M:%S")
                date_formatted = date_time.strftime("%H:%M %d/%m")
            except (ValueError, TypeError):
                date_formatted = raw_date[:16] or "—"
            safe_desc = str(desc or "Dépense").split(" - ")[0]
            safe_amt = abs(float(amount or 0))
            text = f"💰 {date_formatted} - {safe_desc}: {safe_amt:.3f} TND"
            tk.Label(parent_frame, text=text, bg="#ecf0f1", fg="#2c3e50", 
                     font=("Segoe UI", 10), wraplength=560, justify="left", anchor="w").pack(fill="x", padx=10, pady=2)