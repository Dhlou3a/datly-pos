import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags

class LabelsGeneratorWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Générateur d'Étiquettes")
        self.window.geometry("900x600")
        self.window.configure(bg="#f5f6fa") # Modern light gray
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        apply_global_style(self.window)
        
        self.selected_product = None
        
        self.create_layout()
        self.load_products()

    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="white", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Frame(self.window, bg="#bdc3c7", height=1).pack(fill="x") # Shadow line
        
        tk.Label(header, text="🏷️ Générateur d'Étiquettes", font=("Segoe UI", 16, "bold"), 
                 bg="white", fg="#2c3e50").pack(side="left", padx=20, pady=10)

        # Main Container (Split Panes)
        main_content = tk.Frame(self.window, bg="#f5f6fa")
        main_content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Left: Search & List
        left_panel = tk.Frame(main_content, bg="white", width=500)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        lp_header = tk.Frame(left_panel, bg="#2c3e50", height=40)
        lp_header.pack(fill="x")
        lp_header.pack_propagate(False)
        
        tk.Label(lp_header, text="1. Sélectionner un article", font=("Segoe UI", 10, "bold"), 
                 bg="#2c3e50", fg="white").pack(side="left", padx=10)
        
        # Search Bar
        search_frame = tk.Frame(left_panel, bg="white")
        search_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        tk.Label(search_frame, text="Recherche:", bg="white").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.load_products())
        tk.Entry(search_frame, textvariable=self.search_var, relief="solid", bd=1, width=30).pack(side="left", padx=5)
        
        # Treeview
        cols = ("Code", "Désignation", "Prix")
        self.tree = ttk.Treeview(left_panel, columns=cols, show="headings")
        apply_zebra_tags(self.tree)
        
        self.tree.heading("Code", text="Code")
        self.tree.heading("Désignation", text="Désignation")
        self.tree.heading("Prix", text="Prix")
        
        self.tree.column("Code", width=100)
        self.tree.column("Désignation", width=250)
        self.tree.column("Prix", width=80)
        
        scrollbar = ttk.Scrollbar(left_panel, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True, padx=10, pady=(0, 10))
        scrollbar.pack(side="right", fill="y", pady=(0, 10))
        
        self.tree.bind("<<TreeviewSelect>>", self.on_select_product)
        
        # Right: Preview & Settings
        right_panel = tk.Frame(main_content, bg="white", width=350)
        right_panel.pack(side="right", fill="both", padx=(10, 0))
        right_panel.pack_propagate(False)
        
        rp_header = tk.Frame(right_panel, bg="#2980b9", height=40)
        rp_header.pack(fill="x")
        rp_header.pack_propagate(False)
        
        tk.Label(rp_header, text="2. Aperçu & Impression", font=("Segoe UI", 10, "bold"), 
                 bg="#2980b9", fg="white").pack(side="left", padx=10)
        
        # Canvas Preview
        self.preview_canvas = tk.Canvas(right_panel, bg="#ecf0f1", width=300, height=200, highlightthickness=1, highlightbackground="#bdc3c7")
        self.preview_canvas.pack(pady=20)
        
        # Settings
        tk.Label(right_panel, text="Format:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=25)
        self.format_cb = ttk.Combobox(right_panel, values=["Standard (50x30mm)", "Petit (40x20mm)", "A4 Planche"], state="readonly", width=25)
        self.format_cb.pack(pady=5)
        self.format_cb.current(0)
        
        tk.Label(right_panel, text="Quantité:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=25, pady=(10,0))
        self.qty_spin = tk.Spinbox(right_panel, from_=1, to=100, width=10)
        self.qty_spin.pack(pady=5)
        
        # Action Buttons
        btn_frame = tk.Frame(right_panel, bg="white")
        btn_frame.pack(side="bottom", fill="x", pady=20, padx=20)
        
        tk.Button(btn_frame, text="🖨️ Imprimer", bg="#2c3e50", fg="white", font=("Segoe UI", 11, "bold"), 
                 relief="flat", pady=8, command=self.print_label).pack(fill="x")

    def load_products(self):
        query = self.search_var.get().strip().lower()
        for i in self.tree.get_children():
            self.tree.delete(i)
            
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            sql = "SELECT barcode, product_name, price FROM stock"
            params = []
            if query:
                sql += " WHERE product_name LIKE ? OR barcode LIKE ?"
                params = [f"%{query}%", f"%{query}%"]
                
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            conn.close()
            
            for row in rows:
                tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(tag,))
        except Exception as e:
            print(f"Error loading products: {e}")

    def on_select_product(self, event):
        sel = self.tree.selection()
        if not sel: return
        item = self.tree.item(sel[0])
        self.selected_product = {
            "code": item['values'][0],
            "name": item['values'][1],
            "price": item['values'][2]
        }
        self.draw_preview()

    def draw_preview(self):
        self.preview_canvas.delete("all")
        if not self.selected_product:
            self.preview_canvas.create_text(150, 100, text="Sélectionnez un article", fill="#95a5a6")
            return
            
        # Draw Label Background
        self.preview_canvas.create_rectangle(20, 40, 280, 160, fill="white", outline="black", width=2)
        
        # Product Name
        name = self.selected_product["name"]
        if len(name) > 25: name = name[:22] + "..."
        self.preview_canvas.create_text(150, 60, text=name, font=("Arial", 12, "bold"))
        
        # Price
        price = f"{float(self.selected_product['price']):.3f} TND"
        self.preview_canvas.create_text(150, 140, text=price, font=("Arial", 16, "bold"))
        
        # Fake Barcode Bars
        x_start = 60
        for i in range(30):
            import random
            w = random.choice([2, 4])
            h = 40
            self.preview_canvas.create_rectangle(x_start, 80, x_start+w, 80+h, fill="black", outline="")
            x_start += w + 2
            
        # Code Text
        self.preview_canvas.create_text(150, 125, text=self.selected_product["code"], font=("Arial", 8))

    def print_label(self):
        if not self.selected_product:
            messagebox.showwarning("Attention", "Veuillez sélectionner un article.", parent=self.window)
            return
            
        qty = self.qty_spin.get()
        msg = f"Impression lancée pour {qty} étiquettes de:\n\n{self.selected_product['name']}\n{self.selected_product['code']}"
        messagebox.showsuccess("Succès", msg + "\n\n(Simulation d'envoi vers l'imprimante)", parent=self.window)
