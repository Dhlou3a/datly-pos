"""
Serial Number (IMEI) Tracking UI
Professional window for managing IMEI/Serial numbers in phone shops
"""
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
from datetime import datetime
from serial_number_manager import SerialNumberManager
import sqlite3
from database import DB_NAME
from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders

class SerialNumberTrackingWindow:
    """Main IMEI/Serial Number tracking window"""
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Numéros de Série (IMEI)")
        self.window.geometry("1400x800")
        self.window.state("zoomed")
        self.window.configure(bg="white")
        
        x = (self.window.winfo_screenwidth() - 1400) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1400x800+{x}+{y}")
        
        self.create_ui()
        self.load_data()
    
    def create_ui(self):
        # Filter / Action Bar
        filter_frame = tk.Frame(self.window, bg="white", pady=10)
        filter_frame.pack(fill="x", padx=20)
        
        tk.Label(filter_frame, text="🔍 Rechercher:", bg="white", 
                font=("Segoe UI", 10, "bold")).pack(side="left", padx=5)
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(filter_frame, textvariable=self.search_var, width=25, font=("Segoe UI", 10), relief="solid", bd=1)
        search_entry.pack(side="left", padx=5)
        search_entry.bind("<Return>", lambda e: self.load_data())
        
        tk.Button(filter_frame, text="✅ Rechercher", bg="#3498db", fg="white", font=("Segoe UI", 9, "bold"),
                 relief="flat", command=self.load_data, padx=15, pady=5).pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="Status:", bg="white").pack(side="left", padx=(20, 5))
        self.status_filter = ttk.Combobox(filter_frame, width=12, state="readonly",
                                         values=["Tous", "En Stock", "Vendu", "Réservé", "Défectueux"])
        self.status_filter.pack(side="left", padx=5)
        self.status_filter.current(0)
        self.status_filter.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        
        # Right Actions
        tk.Button(filter_frame, text="➕ Ajouter IMEI", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold"), relief="flat", command=self.add_imei_dialog,
                 padx=15, pady=6).pack(side="right", padx=5)

        tk.Button(filter_frame, text="📊 Exporter", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10, "bold"), relief="flat", command=self.export_excel,
                 padx=15, pady=6).pack(side="right", padx=5)

        tk.Button(filter_frame, text="🔄", bg="#f1f2f6", fg="#2d3436",
                 relief="flat", command=self.load_data, padx=10, pady=6).pack(side="right", padx=5)

        # Table Section
        table_container = tk.Frame(self.window, bg="white")
        table_container.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("ID", "IMEI", "PRODUIT", "COULEUR", "STATUS", "CLIENT", "VENTE", "GARANTIE")
        widths = [50, 150, 250, 100, 100, 180, 100, 100]
        
        self.tree, vsb, hsb, table_scroll_container = create_styled_table(table_container, cols, widths)
        table_scroll_container.pack(fill="both", expand=True)
        
        # Status-specific colors
        self.tree.tag_configure('in_stock', background='#d5f4e6')
        self.tree.tag_configure('sold', background='#ecf0f1')
        self.tree.tag_configure('reserved', background='#fff3cd')
        self.tree.tag_configure('defective', background='#f8d7da')
        
        self.tree.bind("<Double-1>", self.show_details)
        self.tree.bind("<Button-3>", self.show_menu)
    
    def load_data(self):
        clear_and_fill_placeholders(self.tree)
        
        try:
            search = self.search_var.get().strip()
            status = self.status_filter.get()
            
            filters = {}
            if search: filters['search'] = search
            if status != "Tous":
                status_map = {
                    "En Stock": "in_stock",
                    "Vendu": "sold",
                    "Réservé": "reserved",
                    "Défectueux": "defective"
                }
                filters['status'] = status_map.get(status)
            
            from serial_number_manager import SerialNumberManager
            rows = SerialNumberManager.get_all_serials(filters)
            
            # Update Statistics (Ignored as UI labels removed)
            # stats = SerialNumberManager.get_statistics()

            # Clear Tree
            for item in self.tree.get_children():
                self.tree.delete(item)
                
            if not rows:
                add_placeholder_rows(self.tree)
            else:
                for idx, row in enumerate(rows):
                    # row is a dict from SerialNumberManager.get_all_serials
                    sid = row.get('id')
                    imei = row.get('imei') or row.get('serial_number') or "N/A"
                    name = row.get('product_name') or "Article Inconnu"
                    color = row.get('color') or "-"
                    raw_status = row.get('status', 'in_stock')
                    
                    status_display = {
                        'in_stock': "EN STOCK",
                        'sold': "VENDU",
                        'reserved': "RÉSERVÉ",
                        'defective': "DÉFECTUEUX"
                    }.get(raw_status, raw_status.upper())
                    
                    client = row.get('customer_name') or "-"
                    sale_date = row.get('sale_date') or "-"
                    warranty = f"{row.get('warranty_months', 0)} mois"
                    
                    tag = raw_status
                    
                    self.tree.insert("", "end", values=(
                        sid, imei, name, color, status_display, 
                        client, sale_date, warranty
                    ), tags=(tag,))
            
        except Exception as e:
            print(f"Error loading serials: {e}")
            messagebox.showerror("Erreur", f"Erreur lors du chargement: {e}", parent=self.window)

    def export_excel(self):
        from export_utils import export_treeview_to_csv
        export_treeview_to_csv(self.tree, "stock_imei_serials", self.window)
    
    def add_imei_dialog(self):
        AddIMEIDialog(self.window, callback=self.load_data)
    
    def show_details(self, event):
        selection = self.tree.selection()
        if selection:
            messagebox.showinfo("Détails", "Vue détaillée (en développement)", parent=self.window)
    
    def show_menu(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        menu = tk.Menu(self.window, tearoff=0)
        menu.add_command(label="💰 Vendre", command=self.quick_sale)
        menu.add_command(label="🖨️ Garantie", command=lambda: messagebox.showinfo("Info", "Impression garantie", parent=self.window))
        menu.post(event.x_root, event.y_root)
    
    def quick_sale(self):
        selection = self.tree.selection()
        if selection:
            QuickSaleDialog(self.window, self.tree.item(selection[0])['values'][0], self.load_data)


class AddIMEIDialog:
    def __init__(self, parent, callback=None):
        self.callback = callback
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Ajouter / Modifier IMEI")
        self.dialog.geometry("600x650")
        self.dialog.configure(bg="#f5f6fa")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # UI Elements
        self.create_ui()
        self.load_products()

    def create_ui(self):
        # Header
        header = tk.Frame(self.dialog, bg="#27ae60", height=80)
        header.pack(fill="x")
        tk.Label(header, text="📱 Enregistrement IMEI", font=("Segoe UI", 16, "bold"),
                 bg="#27ae60", fg="white").pack(pady=20)
        
        # Main Container
        container = tk.Frame(self.dialog, bg="#f5f6fa", padx=30, pady=20)
        container.pack(fill="both", expand=True)
        
        # Form Card
        card = tk.Frame(container, bg="white", bd=1, relief="solid", highlightthickness=0)
        card.pack(fill="both", expand=True)
        
        inner = tk.Frame(card, bg="white", padx=25, pady=25)
        inner.pack(fill="both", expand=True)
        
        # 1. Product Selection
        tk.Label(inner, text="Produit (Existant dans le Stock):", font=("Segoe UI", 10, "bold"), 
                 bg="white", fg="#2c3e50").pack(anchor="w")
        self.product_cb = ttk.Combobox(inner, font=("Segoe UI", 11), state="readonly")
        self.product_cb.pack(fill="x", pady=(5, 15))
        
        def add_input(label):
            tk.Label(inner, text=label, font=("Segoe UI", 10, "bold"), 
                     bg="white", fg="#2c3e50").pack(anchor="w")
            entry = tk.Entry(inner, font=("Segoe UI", 11), bd=1, relief="solid", highlightthickness=0)
            # Create a custom border effect
            entry.config(highlightbackground="#dcdde1", highlightcolor="#3498db")
            entry.pack(fill="x", pady=(5, 15), ipady=5)
            return entry

        self.imei_entry = add_input("IMEI Principal:")
        self.color_entry = add_input("Couleur:")
        self.warranty_entry = add_input("Garantie (mois):")
        self.warranty_entry.insert(0, "12")
        
        # Buttons
        btn_frame = tk.Frame(inner, bg="white", pady=10)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="✅ Enregistrer l'IMEI", font=("Segoe UI", 11, "bold"),
                  bg="#27ae60", fg="white", relief="flat", cursor="hand2",
                  command=self.save, padx=20, pady=10).pack(fill="x")
        
        tk.Button(btn_frame, text="Annuler", font=("Segoe UI", 10),
                  bg="#ecf0f1", fg="#7f8c8d", relief="flat", cursor="hand2",
                  command=self.dialog.destroy, pady=8).pack(fill="x", pady=(10, 0))

    def load_products(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            # Fetch products that don't have an IMEI yet or can have multiple
            cursor.execute("SELECT id, product_name, barcode FROM stock WHERE quantity > 0 ORDER BY product_name")
            self.products = cursor.fetchall()
            conn.close()
            
            values = [f"{p[1]} ({p[2]})" for p in self.products]
            self.product_cb['values'] = values
            if values:
                self.product_cb.current(0)
        except Exception as e:
            print(f"Error loading products: {e}")

    def save(self):
        idx = self.product_cb.current()
        if idx < 0:
            messagebox.showwarning("Attention", "Veuillez sélectionner un produit.", parent=self.dialog)
            return
            
        imei = self.imei_entry.get().strip()
        color = self.color_entry.get().strip()
        warranty = self.warranty_entry.get().strip()
        
        if not imei:
            messagebox.showwarning("Attention", "L'IMEI est obligatoire.", parent=self.dialog)
            return
            
        product_id = self.products[idx][0]
        
        try:
            from serial_number_manager import SerialNumberManager
            data = {
                'product_id': product_id,
                'serial_number': imei,
                'imei': imei,
                'color': color,
                'warranty_months': int(warranty) if warranty.isdigit() else 12,
                'status': 'in_stock'
            }
            
            result = SerialNumberManager.add_serial(data)
            
            if result.get('success'):
                messagebox.showinfo("Succès", "IMEI enregistré avec succès.", parent=self.dialog)
                self.dialog.destroy()
                if self.callback:
                    self.callback()
            else:
                messagebox.showerror("Erreur", result.get('error', "Erreur inconnue"), parent=self.dialog)
                
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {e}", parent=self.dialog)


class QuickSaleDialog:
    def __init__(self, parent, serial_id, callback=None):
        self.serial_id = serial_id
        self.callback = callback
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("💰 Vente Rapide (IMEI)")
        self.dialog.geometry("450x500")
        self.dialog.configure(bg="#f5f6fa")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Header
        header = tk.Frame(self.dialog, bg="#e67e22", height=60)
        header.pack(fill="x")
        tk.Label(header, text="💰 Vente Appareil", font=("Segoe UI", 14, "bold"),
                bg="#e67e22", fg="white").pack(pady=15)
        
        container = tk.Frame(self.dialog, bg="#f5f6fa", padx=20, pady=20)
        container.pack(fill="both", expand=True)
        
        inner = tk.Frame(container, bg="white", bd=1, relief="solid", highlightthickness=0)
        inner.pack(fill="both", expand=True, padx=10, pady=10)
        
        form = tk.Frame(inner, bg="white", padx=20, pady=20)
        form.pack(fill="both", expand=True)
        
        def add_field(label, row):
            tk.Label(form, text=label, bg="white", font=("Segoe UI", 9, "bold")).grid(row=row, column=0, sticky="w", pady=8)
            entry = tk.Entry(form, width=25, font=("Segoe UI", 10), bd=1, relief="solid")
            entry.grid(row=row, column=1, pady=8, padx=10, ipady=3)
            return entry
        
        self.customer = add_field("Nom Client:", 0)
        self.phone = add_field("Téléphone:", 1)
        self.price = add_field("Prix de Vente:", 2)
        self.invoice = add_field("N° Facture:", 3)
        self.warranty = add_field("Garantie (mois):", 4)
        self.warranty.insert(0, "12")
        
        tk.Button(self.dialog, text="✅ Confirmer la Vente", bg="#27ae60", fg="white",
                 font=("Segoe UI", 11, "bold"), command=self.confirm,
                 relief="flat", cursor="hand2", padx=30, pady=12).pack(pady=20)
    
    def confirm(self):
        customer = self.customer.get().strip()
        price = self.price.get().strip()
        
        if not customer or not price:
            messagebox.showwarning("Attention", "Nom Client et Prix sont obligatoires.", parent=self.dialog)
            return
            
        try:
            from serial_number_manager import SerialNumberManager
            sale_data = {
                'customer_name': customer,
                'customer_phone': self.phone.get().strip(),
                'sale_price': float(price),
                'invoice_number': self.invoice.get().strip(),
                'warranty_months': int(self.warranty.get().strip()) if self.warranty.get().strip().isdigit() else 12,
                'sale_date': datetime.now().strftime('%Y-%m-%d')
            }
            
            result = SerialNumberManager.mark_as_sold(self.serial_id, sale_data)
            
            if result.get('success'):
                messagebox.showinfo("Succès", "Vente enregistrée avec succès.", parent=self.dialog)
                self.dialog.destroy()
                if self.callback:
                    self.callback()
            else:
                messagebox.showerror("Erreur", "Erreur lors de la vente.", parent=self.dialog)
                
        except ValueError:
            messagebox.showerror("Erreur", "Le prix doit être un nombre valide.", parent=self.dialog)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self.dialog)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    SerialNumberTrackingWindow(root)
    root.mainloop()
