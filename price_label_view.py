import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import os
import webbrowser
import tempfile
from database import DB_NAME, get_db_connection

class PriceLabelView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.items_to_print = [] # List of dict: {barcode, name, price, qty, promo}
        
        self.create_header()
        self.create_grid()
        self.load_depots()

    def create_header(self):
        header = tk.Frame(self, bg="white", height=60)
        header.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header, text="🏷️ Jeton de Prix (Étiquettes)", 
                 font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left", padx=10)
        
        # Controls
        controls = tk.Frame(header, bg="white")
        controls.pack(side="right", padx=10)
        
        tk.Label(controls, text="Dépôt Cible:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        self.cb_depot = ttk.Combobox(controls, state="readonly", width=15)
        self.cb_depot.pack(side="left", padx=5)
        
        tk.Label(controls, text="|", bg="white", fg="#bdc3c7").pack(side="left", padx=10)
        
        tk.Label(controls, text="Modèle:", bg="white").pack(side="left", padx=5)
        self.cb_template = ttk.Combobox(controls, state="readonly", width=15, 
                                        values=["A4 - 3x7 (21/page)", "Rouleau Thermique"])
        self.cb_template.current(0)
        self.cb_template.pack(side="left", padx=5)
        
        tk.Button(controls, text="➕ Ajouter Tout le Stock", bg="#f1c40f", fg="black", relief="flat",
                  command=self.add_full_stock).pack(side="left", padx=10)

    def create_grid(self):
        body = tk.Frame(self, bg="#f5f6fa")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Sidebar
        sidebar = tk.Frame(body, bg="#f5f6fa", width=150)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        
        tk.Button(sidebar, text="🔍 Ajouter Article", bg="white", relief="solid", bd=1, pady=5, command=self.add_item_dialog).pack(fill="x", pady=2)
        tk.Button(sidebar, text="❌ Vider la Liste", bg="white", relief="solid", bd=1, pady=5, command=self.clear_list).pack(fill="x", pady=2)
        
        tk.Frame(sidebar, height=20, bg="#f5f6fa").pack(fill="x")
        
        tk.Button(sidebar, text="🖨️ Lancer Impression", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", pady=10, command=self.print_labels).pack(fill="x", pady=5)
        
        # Grid
        columns = ("barcode", "name", "price", "qty", "promo")
        self.tree = ttk.Treeview(body, columns=columns, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("barcode", text="Référence / Code")
        self.tree.heading("name", text="Désignation")
        self.tree.heading("price", text="Prix (DT)")
        self.tree.heading("qty", text="Nb Jetons")
        self.tree.heading("promo", text="Promo ?")
        
        self.tree.column("barcode", width=100)
        self.tree.column("name", width=250)
        self.tree.column("price", width=80, anchor="e")
        self.tree.column("qty", width=80, anchor="center")
        self.tree.column("promo", width=80, anchor="center")
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Double click to edit qty
        self.tree.bind("<Double-1>", self.on_double_click)

    def load_depots(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM depots")
        depots = [row[0] for row in cursor.fetchall()]
        self.cb_depot['values'] = depots
        if depots: self.cb_depot.current(0)
        conn.close()

    def add_item_dialog(self):
        # Placeholder: In a real app, this opens the Article Picker modal.
        # For prototype, I'll add a dummy dialog or simulation.
        # BETTER: Use a simple input for barcode
        
        dialog = tk.Toplevel(self)
        dialog.title("Ajouter Article")
        
        tk.Label(dialog, text="Code Barre ou Nom:").pack(padx=10, pady=5)
        ent_search = tk.Entry(dialog)
        ent_search.pack(padx=10, pady=5)
        ent_search.focus()
        
        def confirm(event=None):
            search = ent_search.get()
            if search:
                self.search_and_add(search)
            dialog.destroy()
            
        ent_search.bind("<Return>", confirm)
        tk.Button(dialog, text="Ajouter", command=confirm).pack(pady=5)

    def search_and_add(self, query):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Find item
        cursor.execute("SELECT barcode, product_name, price FROM stock WHERE barcode LIKE ? OR product_name LIKE ?", 
                       (f"%{query}%", f"%{query}%"))
        res = cursor.fetchone()
        
        if not res:
            messagebox.showwarning("Introuvable", "Article non trouvé.")
            conn.close()
            return
            
        barcode, name, base_price = res
        
        # Check Depot Price
        depot_name = self.cb_depot.get()
        cursor.execute("SELECT id FROM depots WHERE name=?", (depot_name,))
        drow = cursor.fetchone()
        if not drow:
            conn.close()
            return
        depot_id = drow[0]
        
        cursor.execute("SELECT price FROM depot_prices WHERE depot_id=? AND product_barcode=?", (depot_id, barcode))
        res_price = cursor.fetchone()
        
        final_price = res_price[0] if res_price else base_price
        
        # Add to list
        self.items_to_print.append({
            "barcode": barcode,
            "name": name,
            "price": final_price,
            "qty": 1,
            "promo": False
        })
        self.refresh_grid()
        conn.close()

    def add_full_stock(self):
        if not messagebox.askyesno("Confirm", "Ajouter TOUS les articles en stock positif ?"):
            return
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        depot_name = self.cb_depot.get()
        cursor.execute("SELECT id FROM depots WHERE name=?", (depot_name,))
        drow = cursor.fetchone()
        if not drow:
            conn.close()
            return
        depot_id = drow[0]
        
        # Get Stock for this Depot (Global or Specific? Let's use Global Stock table for simplicity as requested, but logic implies Depot specific stock)
        # Using stock table (Global)
        cursor.execute("SELECT barcode, product_name, price FROM stock WHERE quantity > 0 LIMIT 50") # Limit for safety
        items = cursor.fetchall()
        
        for barcode, name, base_price in items:
            # Check price override
            cursor.execute("SELECT price FROM depot_prices WHERE depot_id=? AND product_barcode=?", (depot_id, barcode))
            res_price = cursor.fetchone()
            final_price = res_price[0] if res_price else base_price
            
            self.items_to_print.append({
                "barcode": barcode,
                "name": name,
                "price": final_price,
                "qty": 1,
                "promo": False
            })
            
        self.refresh_grid()
        conn.close()

    def refresh_grid(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for idx, item in enumerate(self.items_to_print):
            promo_txt = "OUI" if item['promo'] else "Non"
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", iid=idx, values=(
                item['barcode'],
                item['name'],
                f"{item['price']:.3f}",
                item['qty'],
                promo_txt
            ), tags=(zebra_tag,))

    def on_double_click(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        item_id = sel[0]
        idx = int(item_id)
        current = self.items_to_print[idx]
        
        # Simple toggle promo
        current['promo'] = not current['promo']
        
        # Or ask qty
        # current['qty'] += 1
        
        self.refresh_grid()

    def clear_list(self):
        self.items_to_print.clear()
        self.refresh_grid()

    def print_labels(self):
        if not self.items_to_print:
            messagebox.showwarning("Vide", "La liste d'impression est vide.")
            return

        # Generate HTML
        html_content = self.generate_html()
        
        # Save to Temp
        fd, path = tempfile.mkstemp(suffix=".html")
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(html_content)
            
        # Open Browser
        webbrowser.open(f"file://{path}")

    def generate_html(self):
        # CSS for A4 Stickers (3x7 grid is common for 21 labels)
        # Dimensions: A4 is 210mm x 297mm.
        # Label size approx: 70mm x 42.4mm
        
        rows = ""
        for item in self.items_to_print:
            for _ in range(item['qty']):
                rows += f"""
                <div class="label">
                    <div class="header">{item['name'][:25]}</div>
                    <div class="price">{item['price']:.3f} <span class="currency">DT</span></div>
                    <svg class="barcode"
                        jsbarcode-format="CODE128"
                        jsbarcode-value="{item['barcode']}"
                        jsbarcode-textmargin="0"
                        jsbarcode-fontoptions="bold"
                        jsbarcode-height="30"
                        jsbarcode-width="2"
                        jsbarcode-displayValue="true">
                    </svg>
                </div>
                """

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                @page {{ size: A4; margin: 0; }}
                body {{ margin: 0; padding: 0.5cm; font-family: 'Segoe UI', sans-serif; }}
                .page-grid {{
                    display: grid;
                    grid-template-columns: repeat(3, 1fr);
                    gap: 5mm;
                }}
                .label {{
                    border: 1px dashed #ccc; /* Remove for actual print */
                    height: 40mm;
                    padding: 2mm;
                    text-align: center;
                    overflow: hidden;
                    break-inside: avoid;
                }}
                .header {{ font-size: 10pt; font-weight: bold; margin-bottom: 2mm; height: 1.2em; overflow: hidden; }}
                .price {{ font-size: 18pt; font-weight: 900; color: #2c3e50; }}
                .currency {{ font-size: 10pt; vertical-align: super; }}
                svg.barcode {{ width: 90%; height: 10mm; margin-top: 2mm; }}
            </style>
            <script src="https://cdn.jsdelivr.net/npm/jsbarcode@3.11.0/dist/JsBarcode.all.min.js"></script>
        </head>
        <body>
            <div class="page-grid">
                {rows}
            </div>
            <script>
                JsBarcode(".barcode").init();
                window.onload = function() {{ window.print(); }}
            </script>
        </body>
        </html>
        """
