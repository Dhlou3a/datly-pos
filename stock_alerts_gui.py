import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders
from stock_labels_gui import StockLabelsWindow

class StockAlertsWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Alertes de Rupture de Stock")
        self.window.geometry("1100x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        w, h = 1100, 700
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        self.create_layout()
        self.load_alerts()

    def create_layout(self):
        # 1. Header
        header = tk.Frame(self.window, bg="#c0392b", height=70) # Alert Red
        header.pack(fill="x")
        
        tk.Label(header, text="🔔 Alertes Niveau de Stock", font=("Segoe UI", 18, "bold"), 
                 bg="#c0392b", fg="white").pack(side="left", padx=30, pady=15)
        
        # 2. KPI Section
        kpi_frame = tk.Frame(self.window, bg="#f5f6fa", pady=20)
        kpi_frame.pack(fill="x", padx=30)
        
        def mk_alert_card(parent, title, value, color):
            card = tk.Frame(parent, bg="white", bd=1, relief="solid")
            card.pack(side="left", fill="x", expand=True, padx=10)
            tk.Frame(card, bg=color, height=4).pack(fill="x")
            c = tk.Frame(card, bg="white", padx=15, pady=15)
            c.pack(fill="both")
            tk.Label(c, text=title, font=("Segoe UI", 9, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
            val_lbl = tk.Label(c, text=value, font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white")
            val_lbl.pack(anchor="w")
            return val_lbl

        self.lbl_alert_count = mk_alert_card(kpi_frame, "Articles en Alerte", "0", "#e74c3c")
        self.lbl_stock_value = mk_alert_card(kpi_frame, "Déficit Estimé (QTÉ)", "0", "#f39c12")
        self.lbl_urgent = mk_alert_card(kpi_frame, "Ruptures Totales (0 Stock)", "0", "#2c3e50")

        # 3. Table
        cols = ("CODE", "DESIGNATION", "CATEGORIE", "STOCK ACTUEL", "STOCK MINI", "DEFICIT", "STATUS")
        widths = [120, 350, 150, 100, 100, 100, 120]
        
        self.tree, vsb, hsb, container = create_styled_table(self.window, cols, widths, height=15)
        container.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        
        # Action Bar
        action_bar = tk.Frame(self.window, bg="#f5f6fa", pady=10)
        action_bar.pack(fill="x", padx=30)
        
        tk.Button(action_bar, text="🛒 Générer Bon de Commande", command=self.generate_order,
                  bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20).pack(side="right")

        tk.Button(action_bar, text="🖨️ Étiquettes pour la liste", command=self.send_to_labels,
                  bg="#3498db", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20).pack(side="right", padx=10)
        
        tk.Button(action_bar, text="🔄 Actualiser", command=self.load_alerts,
                  bg="white", relief="solid", bd=1).pack(side="left")

        tk.Button(action_bar, text="📤 Exporter", command=self.export_excel,
                  bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20).pack(side="left", padx=10)

    def load_alerts(self):
        clear_and_fill_placeholders(self.tree, 20)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Fetch products where quantity <= seuil
            query = """
                SELECT barcode, product_name, COALESCE(category, famille, 'Non classé'), quantity, seuil, purchase_price 
                FROM stock 
                WHERE quantity <= seuil
                ORDER BY quantity ASC
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            conn.close()
            
            # Clear tree
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            alert_count = 0
            total_defect_qty = 0
            rupture_count = 0
            
            if not rows:
                add_placeholder_rows(self.tree, 20)
            else:
                for idx, r in enumerate(rows):
                    code, name, cat, qty, mini, pmp = r
                    
                    qty = float(qty or 0)
                    mini = float(mini or 0)
                    pmp = float(pmp or 0)
                    
                    defect = mini - qty
                    
                    alert_count += 1
                    total_defect_qty += defect
                    if qty <= 0: rupture_count += 1
                    
                    status = "🔴 RUPTURE" if qty <= 0 else "🟠 FAIBLE"
                    tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                    
                    self.tree.insert("", "end", values=(
                        code, name, cat,
                        f"{qty:g}",
                        f"{mini:g}",
                        f"{defect:g}",
                        status
                    ), tags=(tag,))
            
            self.lbl_alert_count.config(text=str(alert_count))
            self.lbl_stock_value.config(text=f"{total_defect_qty:g}")
            self.lbl_urgent.config(text=str(rupture_count))
            
            if len(rows) < 20:
                add_placeholder_rows(self.tree, 20 - len(rows))
                
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading alerts: {e}")
            messagebox.showerror("Erreur", f"Impossible de charger les alertes: {e}", parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def generate_order(self):
        messagebox.showinfo("Commande", "La génération automatique de commande fournisseur est en cours d'intégration.", parent=self.window)

    def send_to_labels(self):
        """Send filtered items to label printer"""
        items_to_print = []
        for item_id in self.tree.get_children():
            vals = self.tree.item(item_id, "values")
            if not vals or vals[0] == "": continue
            items_to_print.append(vals[0]) # Barcode
            
        if not items_to_print:
            messagebox.showwarning("Vide", "Aucun article dans la liste.", parent=self.window)
            return

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            final_list = []
            for barcode in items_to_print:
                cursor.execute("SELECT id, product_name, barcode, price FROM stock WHERE barcode = ?", (barcode,))
                row = cursor.fetchone()
                if row:
                    final_list.append({
                        'id': row[0],
                        'name': row[1],
                        'barcode': row[2],
                        'price': row[3],
                        'qty': 1
                    })
            conn.close()
            
            if final_list:
                StockLabelsWindow(self.window, initial_items=final_list)
            else:
                messagebox.showerror("Erreur", "Impossible de récupérer les détails des articles.", parent=self.window)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def export_excel(self):
        from export_utils import export_treeview_to_csv
        export_treeview_to_csv(self.tree, "alertes_stock", self.window)
