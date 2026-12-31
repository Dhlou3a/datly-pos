import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection

class DepotPricingView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        self.entries = {} # {item_id: entry_widget}
        self.local_prices = {} # {barcode: new_price}
        
        self.create_header()
        self.create_grid()
        self.load_depots()

    def create_header(self):
        header = tk.Frame(self, bg="#2c3e50", height=60)
        header.pack(fill="x")
        
        tk.Label(header, text="🏷️ Règles de Tarifs par Dépôt", 
                 font=("Segoe UI", 16, "bold"), fg="white", bg="#2c3e50").pack(side="left", padx=20, pady=10)
        
        # Actions
        actions = tk.Frame(header, bg="#2c3e50")
        actions.pack(side="right", padx=20)
        
        tk.Button(actions, text="💾 Enregistrer les Tarifs", bg="#27ae60", fg="white", 
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=10,
                  command=self.save_prices).pack(side="left", padx=5)

    def create_grid(self):
        # Filter Bar
        filter_frame = tk.Frame(self, bg="white", pady=10)
        filter_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(filter_frame, text="Dépôt Cible:", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left", padx=10)
        self.cb_depot = ttk.Combobox(filter_frame, state="readonly", width=25)
        self.cb_depot.pack(side="left", padx=5)
        self.cb_depot.bind("<<ComboboxSelected>>", self.load_data)
        
        # Tools
        tk.Label(filter_frame, text="|", bg="white", fg="#bdc3c7").pack(side="left", padx=10)
        
        tk.Label(filter_frame, text="Ajustement Global:", bg="white").pack(side="left", padx=5)
        self.ent_adjust = tk.Entry(filter_frame, width=8)
        self.ent_adjust.pack(side="left", padx=2)
        tk.Label(filter_frame, text="%", bg="white").pack(side="left")
        
        tk.Button(filter_frame, text="⚡ Appliquer", bg="#f39c12", fg="white", 
                  command=self.apply_adjustment).pack(side="left", padx=10)
        
        tk.Button(filter_frame, text="🔄 Synchroniser Global", 
                  command=self.sync_global).pack(side="left", padx=10)

        # Treeview Container (Canvas for scrolling entries?)
        # For editable grid, Canvas + Frame is better, but complex.
        # Let's use Treeview for display and a Popup for detail or In-place editing?
        # User asked for "Editable field". Treeview doesn't support native entries easily.
        # Alternative: Clicking a row opens a "Quick Edit" bottom panel or inline simulation.
        # DESIGN CHOICE: I will stick to Treeview and add an entry below or use a "Double Click to Edit" popup
        # OR: I can overlay Entry widgets on selected cells.
        # BETTER: A "Detailed List" where you select items and edit properties on the right sidebar?
        # NO, user asked for GRID. 
        # I'll implement a helper to spawn an Entry on double click.
        
        self.tree_frame = tk.Frame(self)
        self.tree_frame.pack(fill="both", expand=True, padx=10, pady=(0,10))
        
        columns = ("barcode", "name", "cost", "global", "local", "margin")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("barcode", text="Référence")
        self.tree.heading("name", text="Désignation")
        self.tree.heading("cost", text="P.U.M.P (Achat)")
        self.tree.heading("global", text="Prix Standard")
        self.tree.heading("local", text="Prix Dépôt ✎")
        self.tree.heading("margin", text="Marge (%)")
        
        self.tree.column("barcode", width=100)
        self.tree.column("name", width=250)
        self.tree.column("cost", width=80, anchor="e")
        self.tree.column("global", width=100, anchor="e")
        self.tree.column("local", width=100, anchor="e")
        self.tree.column("margin", width=80, anchor="e")
        
        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<Double-1>", self.on_double_click)

    def load_depots(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM depots")
        self.depots = cursor.fetchall() # List of (id, name)
        names = [d[1] for d in self.depots]
        self.cb_depot['values'] = names
        if names: 
            self.cb_depot.current(0)
            self.load_data()
        conn.close()

    def load_data(self, event=None):
        depot_name = self.cb_depot.get()
        if not depot_name: return
        
        depot_id = next((d[0] for d in self.depots if d[1] == depot_name), None)
        if not depot_id: return
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Fetch products + local prices
        cursor.execute("""
            SELECT s.barcode, s.product_name, COALESCE(s.purchase_price, 0), s.price, 
                   COALESCE(dp.price, s.price) as local_price,
                   CASE WHEN dp.price IS NOT NULL THEN 1 ELSE 0 END as is_overridden
            FROM stock s
            LEFT JOIN depot_prices dp ON s.barcode = dp.product_barcode AND dp.depot_id = ?
        """, (depot_id,))
        
        rows = cursor.fetchall()
        self.local_prices.clear()
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in rows:
            barcode = row[0]
            cost = row[2] or 0
            g_price = row[3] or 0
            l_price = row[4] or 0
            
            # Margin Calc
            margin = 0
            if l_price > 0:
                margin = ((l_price - cost) / l_price) * 100
                
            tag = "override" if row[5] else "normal"
            
            item_id = self.tree.insert("", "end", values=(
                barcode, row[1], 
                f"{cost:.3f}", 
                f"{g_price:.3f}", 
                f"{l_price:.3f}", 
                f"{margin:.1f}%"
            ), tags=(tag, barcode))
            
            # Cache original fetch to track changes
            self.local_prices[barcode] = l_price

        self.tree.tag_configure("override", foreground="#2980b9", font=("Segoe UI", 9, "bold"))
        conn.close()

    def on_double_click(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        item_id = sel[0]
        col = self.tree.identify_column(event.x)
        
        # Only edit 'local' price (column #5 -> #5 in 1-based index? No, columns are #1, #2...)
        # Display columns: #1=barcode, #2=name, #3=cost, #4=global, #5=local, #6=margin
        if col == '#5':
            self.edit_cell(item_id, 5)

    def edit_cell(self, item_id, col_idx):
        # bbox returns (x, y, w, h)
        x, y, w, h = self.tree.bbox(item_id, f"#{col_idx}")
        
        # Create entry
        entry = tk.Entry(self.tree, width=10)
        entry.place(x=x, y=y, width=w, height=h)
        
        # Set current value
        current_val = self.tree.item(item_id)['values'][col_idx-1]
        entry.insert(0, str(current_val).replace(" DT", ""))
        entry.select_range(0, 'end')
        entry.focus()
        
        def save_edit(e):
            new_val = entry.get()
            try:
                val_float = float(new_val)
                # Update Tree
                values = list(self.tree.item(item_id)['values'])
                cost = float(str(values[2] or 0).replace(",", ".").replace("DT", "").strip() or 0)
                
                # Recalc Margin
                margin = 0
                if val_float > 0:
                    margin = ((val_float - cost) / val_float) * 100
                
                values[4] = f"{val_float:.3f}"
                values[5] = f"{margin:.1f}%"
                
                self.tree.item(item_id, values=values, tags=("override", values[0]))
                
                # Update Cache
                self.local_prices[values[0]] = val_float
                
            except ValueError:
                pass # Ignore invalid
            entry.destroy()
            
        entry.bind("<Return>", save_edit)
        entry.bind("<FocusOut>", lambda e: entry.destroy())

    def apply_adjustment(self):
        try:
            pct = float((self.ent_adjust.get() or "0").strip().replace(",", "."))
        except Exception:
            messagebox.showwarning("Erreur", "Pourcentage invalide")
            return
            
        if not messagebox.askyesno("Confirm", f"Appliquer +{pct}% sur TOUS les articles de ce dépôt ?"):
            return
            
        for item_id in self.tree.get_children():
            values = list(self.tree.item(item_id)['values'])
            cost = float(str(values[2] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            
            # New Price = Cost * (1 + pct/100) OR Global * ...?
            # User said "Global Margin Tool" -> usually based on Cost or current Price.
            # Let's assume on Cost for ensured margin.
            new_price = cost * (1 + pct/100)
            
            margin = 0
            if new_price > 0:
                margin = ((new_price - cost) / new_price) * 100
                
            values[4] = f"{new_price:.3f}"
            values[5] = f"{margin:.1f}%"
            self.tree.item(item_id, values=values, tags=("override", values[0]))
            self.local_prices[values[0]] = new_price

    def sync_global(self):
        if not messagebox.askyesno("Confirm", "Réinitialiser tous les prix locaux sur le standard global ?"):
            return
            
        for item_id in self.tree.get_children():
            values = list(self.tree.item(item_id)['values'])
            global_price = float(str(values[3] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            
            values[4] = f"{global_price:.3f}"
            self.tree.item(item_id, values=values, tags=("normal", values[0]))
            self.local_prices[values[0]] = global_price

    def save_prices(self):
        depot_name = self.cb_depot.get()
        depot_id = next((d[0] for d in self.depots if d[1] == depot_name), None)
        if not depot_id: return

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Upsert
            for barcode, price in self.local_prices.items():
                cursor.execute("""
                    INSERT INTO depot_prices (depot_id, product_barcode, price, updated_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(depot_id, product_barcode) DO UPDATE SET
                    price=excluded.price, updated_at=CURRENT_TIMESTAMP
                """, (depot_id, barcode, price))
                
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", "Tarifs mis à jour avec succès.")
            self.load_data() # Refresh
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
