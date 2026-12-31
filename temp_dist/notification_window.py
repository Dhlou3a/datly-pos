import tkinter as tk
from tkinter import ttk
from datetime import datetime

class NotificationWindow:
    def __init__(self, master, low_stock_items, payment_history):
        self.master = master
        self.low_stock_items = low_stock_items
        self.payment_history = payment_history
        
        self.window = tk.Toplevel(master)
        self.window.title("Notifications Système")
        self.window.geometry("600x500")
        self.window.configure(bg="#f5f5f5")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_widgets()

    def create_widgets(self):
        main_frame = tk.Frame(self.window, bg="#f5f5f5", padx=10, pady=10)
        main_frame.pack(fill="both", expand=True)
        
        tk.Label(main_frame, text="Centre de Notifications", font=("Segoe UI", 18, "bold"), 
                 bg="#f5f5f5", fg="#2c3e50").pack(pady=(0, 15))

        # --- Low Stock Section ---
        stock_frame = tk.Frame(main_frame, bg="white", bd=2, relief="groove")
        stock_frame.pack(fill="x", pady=10)
        
        tk.Label(stock_frame, text="Alerte Stock Bas (Seuil Atteint)", font=("Segoe UI", 12, "bold"), 
                 bg="#e74c3c", fg="white", padx=10, pady=5).pack(fill="x")
        
        self.display_low_stock(stock_frame)
        
        # --- Payments Section ---
        payment_frame = tk.Frame(main_frame, bg="white", bd=2, relief="groove")
        payment_frame.pack(fill="x", pady=10)
        
        tk.Label(payment_frame, text="Historique des Paiements Récents (Dépenses)", font=("Segoe UI", 12, "bold"), 
                 bg="#3498db", fg="white", padx=10, pady=5).pack(fill="x")
        
        self.display_payments(payment_frame)
        
    def display_low_stock(self, parent_frame):
        if not self.low_stock_items:
            tk.Label(parent_frame, text="✅ Aucun article en stock bas !", bg="white", 
                     font=("Segoe UI", 10)).pack(padx=10, pady=10, anchor="w")
            return
            
        for name, qty, seuil in self.low_stock_items:
            text = f"🚨 {name}: Stock actuel ({int(qty)}) est inférieur au seuil ({int(seuil)})"
            tk.Label(parent_frame, text=text, bg="#ffebee", fg="#c0392b", 
                     font=("Segoe UI", 10), wraplength=550, justify="left").pack(fill="x", padx=10, pady=2, anchor="w")

    def display_payments(self, parent_frame):
        if not self.payment_history:
            tk.Label(parent_frame, text="ℹ️ Aucun paiement récent (dépense) à afficher.", bg="white", 
                     font=("Segoe UI", 10)).pack(padx=10, pady=10, anchor="w")
            return
            
        for date_str, desc, amount in self.payment_history:
            try:
                date_time = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
                date_formatted = date_time.strftime("%H:%M %d/%m")
            except ValueError:
                date_formatted = date_str[:16] # Fallback if format is wrong
                
            # amount is negative in DB, convert to positive for display
            text = f"💰 {date_formatted} - {desc.split(' - ')[0]}: {-amount:.2f} TND"
            tk.Label(parent_frame, text=text, bg="#ecf0f1", fg="#2c3e50", 
                     font=("Segoe UI", 10), wraplength=550, justify="left").pack(fill="x", padx=10, pady=2, anchor="w")