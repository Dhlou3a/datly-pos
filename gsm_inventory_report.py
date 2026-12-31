"""
GSM Inventory Report - Specialized Analytics for Phone/GSM Products
Provides detailed analysis of stock by model, capacity, color, and IMEI status
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders
from export_utils import export_treeview_to_csv
try:
    import matplotlib
    matplotlib.use('TkAgg')
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

class GSMInventoryReport:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Rapport Inventaire GSM")
        self.window.geometry("1600x900")
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        w, h = 1600, 900
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        self.create_layout()
        self.load_data()
        
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#6c5ce7", height=80)
        header.pack(fill="x")
        
        tk.Label(header,text="📱 Analyse GSM - Téléphones & Accessoires", 
                 font=("Segoe UI", 20, "bold"), bg="#6c5ce7", fg="white").pack(side="left", padx=30, pady=20)
        
        # Main Container
        main_container = tk.Frame(self.window, bg="#f5f6fa")
        main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Left Panel - Stats Cards
        left_panel = tk.Frame(main_container, bg="#f5f6fa", width=400)
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)
        
        self.create_stats_cards(left_panel)
        
        # Right Panel - Tables & Charts
        right_panel = tk.Frame(main_container, bg="#f5f6fa")
        right_panel.pack(side="right", fill="both", expand=True)
        
        # Notebook for different views
        self.notebook = ttk.Notebook(right_panel)
        self.notebook.pack(fill="both", expand=True)
        
        # Tab 1: Stock by Model
        tab1 = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab1, text="📊 Par Modèle")
        self.create_model_table(tab1)
        
        # Tab 2: Stock by Capacity
        tab2 = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab2, text="💾 Par Capacité")
        self.create_capacity_table(tab2)
        
        # Tab 3: Stock by Color
        tab3 = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab3, text="🎨 Par Couleur")
        self.create_color_table(tab3)
        
        # Tab 4: IMEI Status
        tab4 = tk.Frame(self.notebook, bg="white")
        self.notebook.add(tab4, text="🔢 État IMEI")
        self.create_imei_table(tab4)
        
        # Export Button
        export_btn = tk.Button(right_panel, text="📤 Exporter Tout", bg="#27ae60", fg="white",
                               relief="flat", padx=15, pady=10, font=("Segoe UI", 10, "bold"),
                               command=self.export_all)
        export_btn.pack(pady=10)
        
    def create_stats_cards(self, parent):
        """Create summary statistics cards"""
        cards_data = [
            ("Total Produits GSM", "total_products", "#3498db"),
            ("Total IMEI Trackés", "total_imeis", "#e74c3c"),
            ("Valeur Stock (TTC)", "total_value", "#27ae60"),
            ("Modèles Uniques", "unique_models", "#9b59b6")
        ]
        
        self.stat_labels = {}
        
        for title, key, color in cards_data:
            card = tk.Frame(parent, bg=color, bd=0)
            card.pack(fill="x", pady=10)
            
            tk.Label(card, text=title, bg=color, fg="white",
                    font=("Segoe UI", 10, "bold")).pack(pady=(15, 5))
            
            value_label = tk.Label(card, text="...", bg=color, fg="white",
                                  font=("Segoe UI", 24, "bold"))
            value_label.pack(pady=(0, 15))
            
            self.stat_labels[key] = value_label
            
    def create_model_table(self, parent):
        """Stock grouped by model"""
        cols = ("MODELE", "QTE", "EN STOCK", "VENDU", "PRIX MOY", "VALEUR")
        widths = [250, 80, 100, 100, 100, 120]
        
        self.model_tree, _, _, container = create_styled_table(parent, cols, widths, height=15)
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
    def create_capacity_table(self, parent):
        """Stock grouped by capacity"""
        cols = ("CAPACITE", "QTE", "EN STOCK", "VENDU", "PRIX MOY", "VALEUR")
        widths = [200, 80, 100, 100, 100, 120]
        
        self.capacity_tree, _, _, container = create_styled_table(parent, cols, widths, height=15)
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
    def create_color_table(self, parent):
        """Stock grouped by color"""
        cols = ("COULEUR", "QTE", "EN STOCK", "VENDU", "PRIX MOY", "VALEUR")
        widths = [200, 80, 100, 100, 100, 120]
        
        self.color_tree, _, _, container = create_styled_table(parent, cols, widths, height=15)
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
    def create_imei_table(self, parent):
        """IMEI status tracking"""
        cols = ("PRODUIT", "MODELE", "IMEI TOTAL", "EN STOCK", "VENDU", "RETOURNE")
        widths = [200, 150, 100, 100, 100, 100]
        
        self.imei_tree, _, _, container = create_styled_table(parent, cols, widths, height=15)
        container.pack(fill="both", expand=True, padx=20, pady=20)
        
    def load_data(self):
        """Load all GSM analytics data"""
        from serial_number_manager import SerialNumberManager
        SerialNumberManager.initialize_table()
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Overall Stats (uses live serial_numbers table)
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_products,
                    COALESCE(SUM(quantity), 0) as total_qty,
                    COALESCE(SUM(quantity * price), 0) as total_value,
                    COUNT(DISTINCT model) as unique_models,
                    (SELECT COUNT(*) FROM serial_numbers) as total_imeis
                FROM stock 
                WHERE model IS NOT NULL OR capacity IS NOT NULL OR is_imei_product = 1
                   OR id IN (SELECT DISTINCT product_id FROM serial_numbers WHERE product_id IS NOT NULL)
            """)
            stats = cursor.fetchone()
            
            if stats:
                self.stat_labels['total_products'].config(text=str(int(stats[1] or 0)))
                self.stat_labels['total_imeis'].config(text=str(int(stats[4] or 0)))
                self.stat_labels['total_value'].config(text=f"{stats[2]:,.2f} TND" if stats[2] else "0.00 TND")
                self.stat_labels['unique_models'].config(text=str(int(stats[3] or 0)))
            
            # 2. Stock by Model
            cursor.execute("""
                SELECT 
                    COALESCE(s.model, 'Non spécifié') as model,
                    COUNT(*) as product_count,
                    SUM(s.quantity) as total_qty,
                    (SELECT COUNT(*) FROM serial_numbers sn WHERE sn.product_id = s.id AND LOWER(sn.status) = 'sold') as sold_count,
                    AVG(s.price) as avg_price,
                    SUM(s.quantity * s.price) as total_value
                FROM stock s
                WHERE s.model IS NOT NULL
                GROUP BY s.model
                ORDER BY total_qty DESC
            """)
            
            for item in self.model_tree.get_children():
                self.model_tree.delete(item)
            
            for row in cursor.fetchall():
                self.model_tree.insert("", "end", values=(
                    row[0],
                    row[1],
                    row[2] or 0,
                    row[3] or 0,
                    f"{row[4]:,.2f}" if row[4] else "0.00",
                    f"{row[5]:,.2f}" if row[5] else "0.00"
                ))
            
            # 3. Stock by Capacity
            cursor.execute("""
                SELECT 
                    COALESCE(capacity, 'Non spécifié') as capacity,
                    COUNT(*) as product_count,
                    SUM(quantity) as total_qty,
                    0 as sold_count,
                    AVG(price) as avg_price,
                    SUM(quantity * price) as total_value
                FROM stock
                WHERE capacity IS NOT NULL
                GROUP BY capacity
                ORDER BY 
                    CASE 
                        WHEN capacity LIKE '%32%' THEN 1
                        WHEN capacity LIKE '%64%' THEN 2
                        WHEN capacity LIKE '%128%' THEN 3
                        WHEN capacity LIKE '%256%' THEN 4
                        WHEN capacity LIKE '%512%' THEN 5
                        WHEN capacity LIKE '%1TB%' THEN 6
                        ELSE 7
                    END
            """)
            
            for item in self.capacity_tree.get_children():
                self.capacity_tree.delete(item)
            
            for row in cursor.fetchall():
                self.capacity_tree.insert("", "end", values=(
                    row[0],
                    row[1],
                    row[2] or 0,
                    row[3] or 0,
                    f"{row[4]:,.2f}" if row[4] else "0.00",
                    f"{row[5]:,.2f}" if row[5] else "0.00"
                ))
            
            # 4. Stock by Color
            cursor.execute("""
                SELECT 
                    COALESCE(color, 'Non spécifié') as color,
                    COUNT(*) as product_count,
                    SUM(quantity) as total_qty,
                    0 as sold_count,
                    AVG(price) as avg_price,
                    SUM(quantity * price) as total_value
                FROM stock
                WHERE color IS NOT NULL
                GROUP BY color
                ORDER BY total_qty DESC
            """)
            
            for item in self.color_tree.get_children():
                self.color_tree.delete(item)
            
            for row in cursor.fetchall():
                self.color_tree.insert("", "end", values=(
                    row[0],
                    row[1],
                    row[2] or 0,
                    row[3] or 0,
                    f"{row[4]:,.2f}" if row[4] else "0.00",
                    f"{row[5]:,.2f}" if row[5] else "0.00"
                ))
            
            # 5. IMEI Status (from live serial_numbers table)
            cursor.execute("""
                SELECT 
                    COALESCE(s.product_name, 'Produit #' || sn.product_id) as prod_name,
                    s.model,
                    COUNT(sn.id) as total_imeis,
                    SUM(CASE WHEN LOWER(sn.status) IN ('in_stock', 'in stock', 'disponible') THEN 1 ELSE 0 END) as in_stock,
                    SUM(CASE WHEN LOWER(sn.status) = 'sold' THEN 1 ELSE 0 END) as sold,
                    SUM(CASE WHEN LOWER(sn.status) IN ('returned', 'defective', 'sav') THEN 1 ELSE 0 END) as returned
                FROM serial_numbers sn
                LEFT JOIN stock s ON s.id = sn.product_id
                GROUP BY sn.product_id, s.product_name, s.model
                ORDER BY total_imeis DESC
            """)
            
            for item in self.imei_tree.get_children():
                self.imei_tree.delete(item)
            
            for row in cursor.fetchall():
                self.imei_tree.insert("", "end", values=(
                    row[0],
                    row[1] or "N/A",
                    row[2],
                    row[3],
                    row[4],
                    row[5]
                ))
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du chargement des données: {e}")
            print(f"Error loading GSM data: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def export_all(self):
        """Export all tables to CSV"""
        from tkinter import filedialog
        import csv
        from datetime import datetime
        
        filename = filedialog.asksaveasfilename(
            parent=self.window,
            defaultextension=".csv",
            initialfile=f"gsm_inventory_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                    writer = csv.writer(f)
                    
                    # Export Model data
                    writer.writerow(["=== STOCK PAR MODELE ==="])
                    writer.writerow(["MODELE", "QTE", "EN STOCK", "VENDU", "PRIX MOY", "VALEUR"])
                    for item in self.model_tree.get_children():
                        writer.writerow(self.model_tree.item(item)['values'])
                    writer.writerow([])
                    
                    # Export Capacity data
                    writer.writerow(["=== STOCK PAR CAPACITE ==="])
                    writer.writerow(["CAPACITE", "QTE", "EN STOCK", "VENDU", "PRIX MOY", "VALEUR"])
                    for item in self.capacity_tree.get_children():
                        writer.writerow(self.capacity_tree.item(item)['values'])
                    writer.writerow([])
                    
                    # Export Color data
                    writer.writerow(["=== STOCK PAR COULEUR ==="])
                    writer.writerow(["COULEUR", "QTE", "EN STOCK", "VENDU", "PRIX MOY", "VALEUR"])
                    for item in self.color_tree.get_children():
                        writer.writerow(self.color_tree.item(item)['values'])
                    writer.writerow([])
                    
                    # Export IMEI data
                    writer.writerow(["=== ETAT IMEI ==="])
                    writer.writerow(["PRODUIT", "MODELE", "IMEI TOTAL", "EN STOCK", "VENDU", "RETOURNE"])
                    for item in self.imei_tree.get_children():
                        writer.writerow(self.imei_tree.item(item)['values'])
                
                messagebox.showinfo("Succès", f"Rapport exporté dans:\n{filename}")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'exportation: {e}")

if __name__ == "__main__":
    # Test window
    root = tk.Tk()
    root.withdraw()
    GSMInventoryReport(root)
    root.mainloop()
