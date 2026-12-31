import tkinter as tk
from tkinter import ttk, simpledialog, Canvas
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME
from table_styling import create_styled_table, add_placeholder_rows, clear_and_fill_placeholders

class StockLabelsWindow:
    def __init__(self, parent, initial_items=None, label_type="rayon"):
        self.window = tk.Toplevel(parent)
        # Title changes by type
        if label_type == "prix":
            self.window.title("Étiquettes de Prix 💲")
        else:
            self.window.title("Étiquettes de Rayon 🏷️")
        self.window.geometry("1200x800")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        w, h = 1200, 800
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        self.queue = []
        
        # Default settings differ by type
        if label_type == "prix":
            self.format_var    = tk.StringVar(value="Roll 50x30mm")
            self.show_price_var   = tk.BooleanVar(value=True)
            self.show_barcode_var = tk.BooleanVar(value=False)
            self.show_name_var    = tk.BooleanVar(value=True)
        else:  # rayon
            self.format_var    = tk.StringVar(value="Shelf Edge 70x35mm")
            self.show_price_var   = tk.BooleanVar(value=True)
            self.show_barcode_var = tk.BooleanVar(value=True)
            self.show_name_var    = tk.BooleanVar(value=True)
        
        self.create_layout()
        
        # Load initial items if any (from Alerts or other modules)
        if initial_items:
            for item in initial_items:
                self.add_single_item(item['id'], item['name'], item['barcode'], item['price'], item.get('qty', 1))

    def create_layout(self):
        # 1. Header with Professional Gradient-like look
        header = tk.Frame(self.window, bg="#1e3799", height=80)
        header.pack(fill="x")
        
        title_frame = tk.Frame(header, bg="#1e3799")
        title_frame.pack(side="left", padx=30, pady=15)
        
        tk.Label(title_frame, text="🏷️", font=("Segoe UI", 28), bg="#1e3799", fg="white").pack(side="left", padx=(0,15))
        
        tf_text = tk.Frame(title_frame, bg="#1e3799")
        tf_text.pack(side="left")
        tk.Label(tf_text, text="Centre d'Impression", font=("Segoe UI", 16, "bold"), bg="#1e3799", fg="white", anchor="w").pack(fill="x")
        tk.Label(tf_text, text="Étiquettes Codes-barres & Prix", font=("Segoe UI", 10), bg="#1e3799", fg="#aec6cf", anchor="w").pack(fill="x")

        # 2. Main Content - Split 3 Panes: Search | Queue | Settings & Preview
        main_pane = tk.PanedWindow(self.window, orient="horizontal", bg="#f5f6fa", bd=0, sashwidth=4)
        main_pane.pack(fill="both", expand=True, padx=20, pady=20)
        
        # === PANE 1: SEARCH (Left) ===
        left_frame = tk.Frame(main_pane, bg="white", bd=1, relief="solid")
        main_pane.add(left_frame, width=350)
        
        self.create_search_pane(left_frame)
        
        # === PANE 2: QUEUE (Middle) ===
        middle_frame = tk.Frame(main_pane, bg="white", bd=1, relief="solid")
        main_pane.add(middle_frame, width=450)
        
        self.create_queue_pane(middle_frame)
        
        # === PANE 3: SETTINGS & PREVIEW (Right) ===
        right_frame = tk.Frame(main_pane, bg="#f5f6fa") # Transparent to show gaps
        main_pane.add(right_frame, width=350)
        
        self.create_settings_pane(right_frame)

    def create_search_pane(self, parent):
        tk.Label(parent, text="1. Rechercher", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", fg="#2c3e50", anchor="w", padx=10, pady=8).pack(fill="x")
        
        # Search Bar
        s_box = tk.Frame(parent, bg="white", padx=10, pady=10)
        s_box.pack(fill="x")
        self.search_ent = tk.Entry(s_box, font=("Segoe UI", 11), bd=1, relief="solid")
        self.search_ent.pack(side="left", fill="x", expand=True)
        self.search_ent.bind("<Return>", lambda e: self.search_products())
        tk.Button(s_box, text="🔍", command=self.search_products, bg="#3498db", fg="white", relief="flat", padx=8).pack(side="left", padx=(5,0))
        
        # "Ajouter" button pinned at BOTTOM — packed before table so it stays visible
        tk.Button(parent, text="➕ Ajouter à la file d'impression", command=self.add_selected,
                  bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", pady=10, cursor="hand2").pack(side="bottom", fill="x", padx=10, pady=8)

        # Table fills remaining space
        cols = ("ID", "ARTICLE", "PRIX")
        widths = [0, 200, 60]
        self.search_tree, _, _, c = create_styled_table(parent, cols, widths, height=20)
        self.search_tree.column("#1", width=0, stretch=False)
        c.pack(fill="both", expand=True, padx=5, pady=5)
        add_placeholder_rows(self.search_tree, 20)
        
        # Double-click shortcut
        self.search_tree.bind("<Double-1>", lambda e: self.add_selected())

    def create_queue_pane(self, parent):
        tk.Label(parent, text="2. File d'attente", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", fg="#2c3e50", anchor="w", padx=10, pady=8).pack(fill="x")
        
        # Table
        cols = ("ARTICLE", "QTE", "FORMAT") # Added format column just for visual confirmation
        widths = [200, 50, 80]
        self.queue_tree, _, _, c = create_styled_table(parent, cols, widths, height=20)
        c.pack(fill="both", expand=True, padx=5, pady=5)
        add_placeholder_rows(self.queue_tree, 20)
        
        # Footer
        f = tk.Frame(parent, bg="white", pady=10)
        f.pack(fill="x", padx=10)
        tk.Button(f, text="Tout Vider", command=self.clear_queue, bg="#ff7675", fg="white", relief="flat", padx=10).pack(side="left")
        self.lbl_total = tk.Label(f, text="Total: 0", font=("Segoe UI", 9, "bold"), bg="white", fg="#2c3e50")
        self.lbl_total.pack(side="right")

    def create_settings_pane(self, parent):
        # Section A: Settings
        s_card = tk.Frame(parent, bg="white", bd=1, relief="solid")
        s_card.pack(fill="x", pady=(0, 10))
        
        tk.Label(s_card, text="3. Configuration", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", anchor="w", padx=10, pady=8).pack(fill="x")
        
        f_ops = tk.Frame(s_card, bg="white", padx=15, pady=15)
        f_ops.pack(fill="x")
        
        tk.Label(f_ops, text="Format Papier:", font=("Segoe UI", 9, "bold"), bg="white").pack(anchor="w")
        cb_fmt = ttk.Combobox(f_ops, textvariable=self.format_var, state="readonly", 
                             values=["Roll 50x30mm", "Roll 40x20mm", "Shelf Edge 70x35mm", "A4 Sheet (21/page)"])
        cb_fmt.pack(fill="x", pady=(2, 10))
        cb_fmt.bind("<<ComboboxSelected>>", self.update_preview)
        
        tk.Checkbutton(f_ops, text="Imprimer Prix", variable=self.show_price_var, bg="white", command=self.update_preview).pack(anchor="w")
        tk.Checkbutton(f_ops, text="Imprimer Code-barres", variable=self.show_barcode_var, bg="white", command=self.update_preview).pack(anchor="w")
        tk.Checkbutton(f_ops, text="Imprimer Nom Produit", variable=self.show_name_var, bg="white", command=self.update_preview).pack(anchor="w")

        # Section B: Live Preview
        p_card = tk.Frame(parent, bg="white", bd=1, relief="solid")
        p_card.pack(fill="both", expand=True, pady=(0, 10))
        
        tk.Label(p_card, text="Aperçu Visuel (Simulation)", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", anchor="w", padx=10, pady=8).pack(fill="x")
        
        self.preview_canvas = tk.Canvas(p_card, bg="#bdc3c7", width=250, height=150) # Grey background for contrast
        self.preview_canvas.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Section C: Master Print Button
        self.btn_print = tk.Button(parent, text="🖨️ IMPRIMER MAINTENANT", command=self.print_now,
                                  bg="#1e3799", fg="white", font=("Segoe UI", 12, "bold"), 
                                  relief="raised", bd=3, pady=15, cursor="hand2")
        self.btn_print.pack(fill="x")
        
        self.window.after(500, self.update_preview) # Initial draw

    def update_preview(self, event=None):
        self.preview_canvas.delete("all")
        w = self.preview_canvas.winfo_width()
        h = self.preview_canvas.winfo_height()
        if w < 50: w=250 # Fallback if not mapped
        
        # Simulate label paper (White rect centered)
        lw, lh = 200, 120 # Default relatively 50x30 ratio
        fmt = self.format_var.get()
        if "40x20" in fmt: lw, lh = 180, 90
        elif "Shelf" in fmt: lw, lh = 220, 100
        
        cx, cy = w//2, h//2
        x1, y1 = cx - lw//2, cy - lh//2
        x2, y2 = cx + lw//2, cy + lh//2
        
        # Draw Label Paper
        self.preview_canvas.create_rectangle(x1, y1, x2, y2, fill="white", outline="#7f8c8d", width=2)
        
        # Draw Content
        curr_y = y1 + 15
        if self.show_name_var.get():
            self.preview_canvas.create_text(cx, curr_y, text="Produit Exemple", font=("Segoe UI", 10, "bold"), width=lw-10)
            curr_y += 25
            
        if self.show_barcode_var.get():
            self.preview_canvas.create_rectangle(cx-60, curr_y, cx+60, curr_y+30, fill="black") # Barcode bars
            self.preview_canvas.create_rectangle(cx-60, curr_y+25, cx+60, curr_y+35, fill="white", outline="") # Text area
            self.preview_canvas.create_text(cx, curr_y+30, text="123456789", font=("Courier", 8))
            curr_y += 45
            
        if self.show_price_var.get():
            self.preview_canvas.create_text(cx, curr_y, text="125.000 TND", font=("Segoe UI", 14, "bold"), fill="black")

    def search_products(self):
        term = self.search_ent.get().strip()
        for i in self.search_tree.get_children(): self.search_tree.delete(i)
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Real Search in stock table
            query = "SELECT id, product_name, price, barcode FROM stock WHERE 1=1"
            params = []
            if term:
                query += " AND (product_name LIKE ? OR barcode LIKE ?)"
                params.extend([f"%{term}%", f"%{term}%"])
            
            query += " LIMIT 50"
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            for idx, r in enumerate(rows):
                tags = ('evenrow',) if idx % 2 == 0 else ('oddrow',)
                # Store barcode in a hidden way or use it
                self.search_tree.insert("", "end", values=(r[0], r[1], f"{r[2]:.3f}", r[3]), tags=tags)
                
            conn.close()
        except Exception as e:
            print(f"Search Error: {e}")
            
        if len(self.tree_get_all_rows(self.search_tree)) < 20: 
            add_placeholder_rows(self.search_tree, 20)

    def tree_get_all_rows(self, tree):
        return tree.get_children()

    def add_selected(self):
        sel = self.search_tree.selection()
        if not sel: return
        item = self.search_tree.item(sel[0], "values")
        if not item or item[0] == "": return
        
        qty = simpledialog.askinteger("Quantité", "Nombre d'étiquettes:", parent=self.window, minvalue=1, initialvalue=1)
        if qty:
            self.add_single_item(item[0], item[1], "", item[2], qty) # Barcode not in tree but ok

    def add_single_item(self, pid, name, barcode, price, qty):
        # We store just needed info
        self.queue.append({'name': name, 'qty': qty, 'price': price})
        self.refresh_queue()

    def refresh_queue(self):
        for i in self.queue_tree.get_children(): self.queue_tree.delete(i)
        total = 0
        for idx, item in enumerate(self.queue):
            tags = ('evenrow',) if idx % 2 == 0 else ('oddrow',)
            self.queue_tree.insert("", "end", values=(item['name'], item['qty'], self.format_var.get()), tags=tags)
            total += item['qty']
            
        self.lbl_total.config(text=f"Total: {total} étiquettes")
        if len(self.queue) < 20: add_placeholder_rows(self.queue_tree, 20-len(self.queue))
        self.update_preview()

    def clear_queue(self):
        self.queue = []
        self.refresh_queue()

    def print_now(self):
        if not self.queue:
            messagebox.showwarning("Vide", "Rien à imprimer.", parent=self.window)
            return

        fmt     = self.format_var.get()
        do_prix = self.show_price_var.get()
        do_bc   = self.show_barcode_var.get()
        do_nom  = self.show_name_var.get()

        # Label dimensions in mm (visual only)
        size_map = {
            "Roll 50x30mm":          ("50mm", "30mm"),
            "Roll 40x20mm":          ("40mm", "20mm"),
            "Shelf Edge 70x35mm":    ("70mm", "35mm"),
            "A4 Sheet (21/page)":    ("63mm", "38mm"),
        }
        lw, lh = size_map.get(fmt, ("60mm", "35mm"))

        # Build label cards
        cards_html = ""
        for item in self.queue:
            for _ in range(item['qty']):
                lines = ""
                if do_nom:
                    lines += f'<div class="name">{item["name"]}</div>'
                if do_bc:
                    lines += f'<div class="barcode">||||| ||| || ||||| ||</div><div class="bc-num">CODE-BARRES</div>'
                if do_prix:
                    lines += f'<div class="price">{item["price"]} TND</div>'
                cards_html += f'<div class="label">{lines}</div>'

        html = f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<title>Aperçu Étiquettes — {fmt}</title>
<style>
  body {{ font-family: Arial, sans-serif; background:#eee; padding:20px; }}
  h2   {{ color:#1e3799; }}
  .info{{ background:#1e3799; color:white; padding:10px 15px; border-radius:6px; margin-bottom:20px; }}
  .sheet{{ display:flex; flex-wrap:wrap; gap:8px; }}
  .label{{
    width:{lw}; height:{lh};
    background:white; border:1px solid #333;
    display:flex; flex-direction:column;
    align-items:center; justify-content:center;
    padding:4px; box-sizing:border-box;
    page-break-inside:avoid;
    border-radius:3px;
    box-shadow:1px 1px 3px rgba(0,0,0,0.2);
  }}
  .name   {{ font-size:10px; font-weight:bold; text-align:center; margin-bottom:2px; }}
  .barcode{{ font-size:16px; letter-spacing:2px; font-family:monospace; color:#000; }}
  .bc-num {{ font-size:7px; color:#555; margin-bottom:2px; }}
  .price  {{ font-size:13px; font-weight:bold; color:#c0392b; }}
  @media print {{ body{{ background:white; }} .info{{ display:none; }} }}
</style>
</head><body>
<div class="info">
  ℹ️ &nbsp;Aperçu des étiquettes — Format: <b>{fmt}</b> — Total: <b>{sum(i['qty'] for i in self.queue)} étiquettes</b>
  &nbsp;&nbsp;|&nbsp;&nbsp; 🖨️ <b>Ctrl+P</b> pour imprimer
</div>
<div class="sheet">{cards_html}</div>
</body></html>"""

        import tempfile, os, webbrowser
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html',
                                         delete=False, encoding='utf-8') as f:
            f.write(html)
            path = f.name
        webbrowser.open(f"file:///{path}")
        self.clear_queue()
