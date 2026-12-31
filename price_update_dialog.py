"""
Price Update Dialog for DATLY/TicTaac
Pops up when a purchase price change is detected to suggest a new sale price
"""
import tkinter as tk
from tkinter import ttk
from tunisian_business_logic import TunisianTaxCalculator
from pro_dialog import ProDialog

class PriceUpdateDialog:
    def __init__(self, parent, product_data, new_purchase_price, tva_rate_key="19%"):
        """
        Args:
            parent: Parent window
            product_data: dict with {barcode, name, purchase_price, price, margin}
            new_purchase_price: current purchase price being entered
        """
        self.window = tk.Toplevel(parent)
        self.window.title("Mise à jour des prix")
        self.window.configure(bg="#ecf0f1")
        self.window.geometry("600x450")
        self.window.resizable(False, False)
        
        # Center in parent
        self.window.transient(parent)
        self.window.grab_set()
        
        self.product_data = product_data
        self.new_p_achat = new_purchase_price
        self.tva_key = tva_rate_key
        self.result = None # 'update_all', 'update_purchase', 'cancel'
        
        # Header (TicTaac Blue)
        header = tk.Frame(self.window, bg="#1e3799", height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📈 Ajustement de Prix de Vente", font=("Segoe UI", 16, "bold"), 
                 bg="#1e3799", fg="white").pack(pady=20)
        
        # Main Body
        body = tk.Frame(self.window, bg="white", padx=20, pady=20)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Product Info Row
        tk.Label(body, text=f"Produit: {product_data['name']}", font=("Segoe UI", 11, "bold"), 
                 bg="white", fg="#2c3e50").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 15))
        
        # Comparison Table Headers
        tk.Label(body, text="Élément", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=1, column=0, sticky="w")
        tk.Label(body, text="Actuel", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=1, column=1, sticky="w")
        tk.Label(body, text="Nouveau", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=1, column=2, sticky="w")
        
        # Purchase Price Row
        tk.Label(body, text="Prix d'Achat (HT):", bg="white").grid(row=2, column=0, sticky="w", pady=5)
        tk.Label(body, text=f"{product_data['purchase_price']:.3f}", bg="white").grid(row=2, column=1, sticky="w")
        self.new_p_achat_label = tk.Label(body, text=f"{new_purchase_price:.3f}", font=("Segoe UI", 10, "bold"), 
                                         bg="white", fg="#e67e22")
        self.new_p_achat_label.grid(row=2, column=2, sticky="w")
        
        # Sale Price Row
        tk.Label(body, text="Prix de Vente (HT):", bg="white").grid(row=3, column=0, sticky="w", pady=5)
        tk.Label(body, text=f"{product_data['price']:.3f}", bg="white").grid(row=3, column=1, sticky="w")
        
        # Logic to suggest new sale price based on margin
        current_margin = product_data.get('margin', 0)
        if product_data['purchase_price'] > 0:
            current_margin = (product_data['price'] / product_data['purchase_price']) - 1
            
        suggested_p_vente = new_purchase_price * (1 + current_margin)
        
        self.new_p_vente_var = tk.StringVar(value=f"{suggested_p_vente:.3f}")
        self.new_p_vente_entry = tk.Entry(body, textvariable=self.new_p_vente_var, width=15, 
                                          font=("Segoe UI", 10, "bold"), fg="#27ae60", relief="solid", bd=1)
        self.new_p_vente_entry.grid(row=3, column=2, sticky="w")
        
        # TTC Indication
        self.ttc_label = tk.Label(body, text="", font=("Segoe UI", 8), bg="white", fg="#7f8c8d")
        self.ttc_label.grid(row=4, column=2, sticky="w")
        self.update_ttc_label()
        
        self.new_p_vente_var.trace_add("write", lambda *args: self.update_ttc_label())

        # Buttons (TicTaac Style)
        btn_frame = tk.Frame(self.window, bg="#ecf0f1", pady=15)
        btn_frame.pack(fill="x", side="bottom")
        
        tk.Button(btn_frame, text="Valider & Mettre à jour Tout", bg="#27ae60", fg="white", 
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8, relief="flat", cursor="hand2",
                  command=self.confirm_all).pack(side="right", padx=10)
        
        tk.Button(btn_frame, text="Mettre à jour Achat uniquement", bg="#3498db", fg="white", 
                  font=("Segoe UI", 9), padx=10, pady=8, relief="flat", cursor="hand2",
                  command=self.confirm_achat).pack(side="right", padx=5)
        
        tk.Button(btn_frame, text="Ignorer", bg="#95a5a6", fg="white", 
                  font=("Segoe UI", 9), padx=20, pady=8, relief="flat", cursor="hand2",
                  command=self.cancel).pack(side="left", padx=10)

    def update_ttc_label(self):
        try:
            p_ht = float((self.new_p_vente_var.get() or "0").strip().replace(",", "."))
            calc = TunisianTaxCalculator()
            tva = calc.TVA_RATES.get(self.tva_key, 0.19)
            p_ttc = p_ht * (1 + tva)
            self.ttc_label.config(text=f"≈ {p_ttc:.3f} DT TTC")
        except Exception:
            pass

    def confirm_all(self):
        try:
            self.result = {
                'purchase_price': self.new_p_achat,
                'sale_price': float((self.new_p_vente_var.get() or "0").strip().replace(",", "."))
            }
            self.window.destroy()
        except Exception:
            pass

    def confirm_achat(self):
        self.result = {
            'purchase_price': self.new_p_achat,
            'sale_price': self.product_data['price']
        }
        self.window.destroy()

    def cancel(self):
        self.result = None
        self.window.destroy()

    def show(self):
        self.window.wait_window()
        return self.result
