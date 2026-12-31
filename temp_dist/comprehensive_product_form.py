"""
Complete TicTaac Product Form - Based on HTML/CSS Reference
Exact implementation matching the provided design with full database integration
"""
import tkinter as tk
from tkinter import ttk, filedialog
import pro_dialog as messagebox
from tkcalendar import DateEntry
import sqlite3
from database import DB_NAME
from datetime import datetime

# ================= DATABASE HELPERS =================

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def get_all_brands():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM brands ORDER BY name")
        rows = [r[0] for r in cursor.fetchall()]
        conn.close()
        return rows
    except: return []

def get_all_categories(): # Families
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM families ORDER BY name")
        rows = [r[0] for r in cursor.fetchall()]
        conn.close()
        return rows
    except: return []

def get_all_departments(): # Rayons/Shelves
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM shelves ORDER BY name")
        rows = [r[0] for r in cursor.fetchall()]
        conn.close()
        return rows
    except: return []

def get_all_sous_familles():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM sub_families ORDER BY name")
        rows = cursor.fetchall() # Returns list of (id, name)
        conn.close()
        return rows
    except: return []

def get_all_gammes():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM gammes ORDER BY name")
        rows = cursor.fetchall()
        conn.close()
        return rows
    except: return []

def get_article_by_id(pid):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM stock WHERE id=?", (pid,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    except: return None

def create_article(data):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Map form data to stock table columns
        keys = []
        values = []
        
        mapping = {
            'product_name': data.get('designation'),
            'barcode': data.get('barcode'),
            'quantity': data.get('quantity', 0),
            'price': data.get('price_ttc', 0), # Retail Price
            'purchase_price': data.get('purchase_price', 0),
            'prix_gros': data.get('wholesale_price', 0),
            'category': data.get('family'),
            'famille': data.get('famille'),
            'marque': data.get('marque'),
            'sous_famille': data.get('sous_famille'),
            'gamme': data.get('gamme'),
            'fournisseur': data.get('main_supplier'),
            'seuil': data.get('alert_stock', 5),
            'seuil_max': data.get('max_stock', 100),
            'numero_serie': data.get('imei'),
            'warranty_months': data.get('warranty', 12),
            'tva_rate': data.get('tva_rate', 0.0),
            'fodec': data.get('fodec', 0),
            'is_price_ht': 0,
            # New Fields
            'unit': data.get('unit', 'U'),
            'size': data.get('size'),
            'color': data.get('color'),
            'expiry_date': data.get('expiry_date'),
            'is_simple_mode': 1 if data.get('is_simple_mode') else 0,
            'last_purchase_price_ttc': data.get('last_purchase_price_ttc', 0),
            'sub_family_id': data.get('sub_family_id'),
            'gamme_id': data.get('gamme_id'),
            'rayon': data.get('rayon'),
            'location': data.get('location'),
            'detailed_description': data.get('detailed_description'),
            'image_path': data.get('image_path')
        }
        
        # Check explicit columns in DB to avoid errors
        cursor.execute("PRAGMA table_info(stock)")
        db_cols = [row[1] for row in cursor.fetchall()]
        
        for col, val in mapping.items():
            if col in db_cols:
                keys.append(col)
                values.append(val)
                
        placeholders = ', '.join(['?'] * len(keys))
        cols_str = ', '.join(keys)
        
        cursor.execute(f"INSERT INTO stock ({cols_str}) VALUES ({placeholders})", values)
        new_id = cursor.lastrowid
        
        # Bridge to stock_depots (Assuming Depot 1 is Main)
        if mapping.get('barcode'):
            try:
                cursor.execute("""
                    INSERT OR REPLACE INTO stock_depots (product_barcode, depot_id, quantity)
                    VALUES (?, 1, ?)
                """, (mapping['barcode'], mapping.get('quantity', 0)))
            except: pass
            
        conn.commit()
        conn.close()
        return new_id
    except Exception as e:
        print(f"Error creating article: {e}")
        return None

def update_article(pid, data, update_quantity=False):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        mapping = {
            'product_name': data.get('designation'),
            'barcode': data.get('barcode'),
            'price': data.get('price_ttc', 0),
            'purchase_price': data.get('purchase_price', 0),
            'prix_gros': data.get('wholesale_price', 0),
            'category': data.get('family'), 
            'famille': data.get('famille'),
            'marque': data.get('marque'),
            'sous_famille': data.get('sous_famille'),
            'gamme': data.get('gamme'),
            'fournisseur': data.get('main_supplier'),
            'seuil': data.get('alert_stock'),
            'seuil_max': data.get('max_stock'),
            'numero_serie': data.get('imei'),
            'warranty_months': data.get('warranty'),
            'tva_rate': data.get('tva_rate'),
            'fodec': data.get('fodec'),
            # New Fields
            'unit': data.get('unit'),
            'size': data.get('size'),
            'color': data.get('color'),
            'expiry_date': data.get('expiry_date'),
            'last_purchase_price_ttc': data.get('last_purchase_price_ttc'),
            'sub_family_id': data.get('sub_family_id'),
            'gamme_id': data.get('gamme_id'),
            'rayon': data.get('rayon'),
            'location': data.get('location'),
            'detailed_description': data.get('detailed_description'),
            'image_path': data.get('image_path')
        }
        
        cursor.execute("PRAGMA table_info(stock)")
        db_cols = [row[1] for row in cursor.fetchall()]
        
        if update_quantity:
            mapping['quantity'] = data.get('quantity', 0)
        
        set_parts = []
        values = []
        
        for col, val in mapping.items():
            if col in db_cols:
                set_parts.append(f"{col}=?")
                values.append(val)
        
        values.append(pid)
        set_str = ', '.join(set_parts)
        
        cursor.execute(f"UPDATE stock SET {set_str} WHERE id=?", values)
        
        # Bridge to stock_depots if quantity updated
        if update_quantity and mapping.get('barcode'):
            try:
                cursor.execute("""
                    UPDATE stock_depots SET quantity = ? 
                    WHERE product_barcode = ? AND depot_id = 1
                """, (mapping['quantity'], mapping['barcode']))
            except: pass
            
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error updating article: {e}")
        return False

# ================= FORM CLASS =================

class ComprehensiveProductForm:
    """Complete TicTaac product form matching HTML reference with database integration"""
    def __init__(self, parent, product_id=None):
        self.window = tk.Toplevel(parent)
        self.product_id = product_id
        self.window.title("Article ..." if not product_id else f"Modifier Article #{product_id}")
        self.window.geometry("1200x750")
        self.window.state("zoomed")
        self.window.configure(bg="#ececec")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 750) // 2
        self.window.geometry(f"1200x750+{x}+{y}")
        
        try:
            from table_styling import apply_global_style
            apply_global_style(self.window)
        except: pass
        
        # Initialize widget storage
        self.widgets = {}
        self.tab_frames = []
        
        self.build_form()
        self.load_dropdowns()
        
        # Load data if editing
        if self.product_id:
            self.load_data()
    
    def build_form(self):
        # Main container with padding
        main = tk.Frame(self.window, bg="#ececec")
        main.pack(fill="both", expand=True, padx=8, pady=8)
        
        # Scrollable canvas
        canvas = tk.Canvas(main, bg="#ececec", highlightthickness=0)
        scrollbar = ttk.Scrollbar(main, orient="vertical", command=canvas.yview)
        content = tk.Frame(canvas, bg="#ececec")
        
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # TOP SECTION
        self.create_top_section(content)
        
        # TABS (creates tab buttons and content container)
        self.create_tabs(content)
        
        # PRICING GRID (goes into tab 0 frame)
        self.create_pricing_grid(self.tab_frames[0])
        
        # Show tab 0 by default (pricing grid)
        self.tab_frames[0].pack(fill="both", expand=True)
        
        # FOOTER
        self.create_footer(content)
    
    def create_top_section(self, parent):
        """Top fields section"""
        top = tk.Frame(parent, bg="#ececec")
        top.pack(fill="x", padx=5, pady=5)
        
        # Row 1: Code Article
        row1 = tk.Frame(top, bg="#ececec")
        row1.pack(fill="x", pady=(0, 8))
        
        # Code Article
        code_frame = tk.Frame(row1, bg="#ececec")
        code_frame.pack(side="left", fill="x", expand=True)
        tk.Label(code_frame, text="Code Article:", bg="#ececec", font=("Segoe UI", 10)).pack(anchor="w")
        self.widgets['code_article'] = tk.Entry(code_frame, bg="white", font=("Segoe UI", 10), bd=1, relief="sunken")
        self.widgets['code_article'].pack(fill="x", pady=(2, 0), ipady=3)
        
        # Row 2: Code-barres + Référence
        row2 = tk.Frame(top, bg="#ececec")
        row2.pack(fill="x", pady=(0, 8))
        
        # Code-barres System
        cb_frame = tk.Frame(row2, bg="#ececec")
        cb_frame.pack(side="left", fill="x", expand=True)
        tk.Label(cb_frame, text="Code-barres Systém", bg="#ececec", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        
        cb_input = tk.Frame(cb_frame, bg="#ececec")
        cb_input.pack(fill="x", pady=(2, 0))
        self.widgets['barcode'] = tk.Entry(cb_input, font=("Segoe UI", 10), bd=1, relief="sunken")
        self.widgets['barcode'].pack(side="left", fill="x", expand=True, ipady=3)
        self.widgets['barcode'].bind("<Return>", self.on_barcode_scan)
        
        # Simplified Search Button
        tk.Button(cb_input, text="🔍", bg="#3498db", fg="white", font=("Segoe UI", 10), width=4, 
                 bd=0, cursor="hand2").pack(side="left", padx=(5, 0))
        
        # Référence Interne
        ref_frame = tk.Frame(row2, bg="#ececec")
        ref_frame.pack(side="left", padx=(15, 0))
        tk.Label(ref_frame, text="Référence Interne / IMEI", bg="#ececec", font=("Segoe UI", 10)).pack(anchor="w")
        
        ref_input = tk.Frame(ref_frame, bg="#ececec")
        ref_input.pack(pady=(2, 0), fill="x")
        self.widgets['reference_interne'] = tk.Entry(ref_input, font=("Segoe UI", 10), width=25, bd=1, relief="sunken")
        self.widgets['reference_interne'].pack(side="left", ipady=3)
        
        # Row 3: Désignation
        row3 = tk.Frame(top, bg="#ececec")
        row3.pack(fill="x", pady=(0, 8))
        tk.Label(row3, text="Désignation", bg="#ececec", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.widgets['designation'] = tk.Text(row3, height=2, font=("Segoe UI", 9), bd=1, relief="sunken")
        self.widgets['designation'].pack(fill="x", pady=(2, 0))
        
        # Row 4: Classification Grid (5 columns)
        row4 = tk.Frame(top, bg="#ececec")
        row4.pack(fill="x", pady=(8, 0))
        
        classifications = ["rayon", "famille", "sous_famille", "gamme", "marque"]
        labels = ["Rayon", "Famille", "Sous -Famille", "Gamme", "Marque"]
        
        for i, (key, label) in enumerate(zip(classifications, labels)):
            col = tk.Frame(row4, bg="#ececec")
            col.grid(row=0, column=i, padx=3, sticky="ew")
            row4.columnconfigure(i, weight=1)
            
            tk.Label(col, text=label, bg="#ececec", font=("Segoe UI", 9, "bold")).pack(anchor="w")
            
            select_wrap = tk.Frame(col, bg="#ececec")
            select_wrap.pack(fill="x", pady=(2, 0))
            
            # state="normal" allows typing new values for auto-sync
            self.widgets[f'{key}_id'] = ttk.Combobox(select_wrap, font=("Segoe UI", 8), height=22, state="normal")
            self.widgets[f'{key}_id'].pack(side="left", fill="x", expand=True)
            tk.Button(select_wrap, text="≡", bg="#88b0a0", fg="white", width=2, font=("Segoe UI", 8), 
                     bd=0, cursor="hand2").pack(side="left")
            
            # Save reference to container for toggling visibility
            self.widgets[f'container_{key}'] = col
    
    def create_tabs(self, parent):
        """Tab navigation with switching functionality"""
        tabs_header = tk.Frame(parent, bg="#ececec")
        tabs_header.pack(fill="x", padx=5, pady=(10, 0))
        
        self.tab_content_container = tk.Frame(parent, bg="#ececec")
        self.tab_content_container.pack(fill="both", expand=True, padx=5, pady=(0, 5))
        
        tab_names = ["Prix / Tarif UNT", "Divers", "Image/Description", "Stock", 
                    "Fournisseurs", "Historiques d'achat", "Variantes", "Sécurité"]
        
        self.tab_buttons = []
        
        for i, name in enumerate(tab_names):
            bg = "#fff" if i == 0 else "#ddd"
            fw = "bold" if i == 0 else "normal"
            btn = tk.Button(tabs_header, text=name, bg=bg, font=("Segoe UI", 9, fw), 
                           bd=1, relief="solid", padx=12, pady=4,
                           command=lambda idx=i: self.switch_tab(idx))
            btn.pack(side="left", padx=(0, 2))
            self.tab_buttons.append(btn)
        
        # Create tab content frames
        for i in range(8):
            frame = tk.Frame(self.tab_content_container, bg="#ececec")
            self.tab_frames.append(frame)
        
        self.current_tab = 0
    
    def switch_tab(self, tab_index):
        for frame in self.tab_frames:
            frame.pack_forget()
        
        for i, btn in enumerate(self.tab_buttons):
            if i == tab_index:
                btn.config(bg="#fff", font=("Segoe UI", 9, "bold"))
            else:
                btn.config(bg="#ddd", font=("Segoe UI", 9, "normal"))
        
        if not self.tab_frames[tab_index].winfo_children():
            self.create_tab_content(tab_index)
        self.tab_frames[tab_index].pack(fill="both", expand=True)
        
        self.current_tab = tab_index
    
    def create_tab_content(self, tab_index):
        frame = self.tab_frames[tab_index]
        if tab_index == 1: self.create_divers_tab(frame)
        elif tab_index == 2: self.create_image_tab(frame)
        elif tab_index == 3: self.create_stock_tab(frame)
        elif tab_index == 4: self.create_fournisseurs_tab(frame)
        elif tab_index == 5: self.create_historiques_tab(frame)
        elif tab_index == 6: self.create_variants_tab(frame) # Was Tags
        elif tab_index == 7: self.create_security_tab(frame) # Was Arabe

    # ... [Tab content creation methods - Simplified for brevity but functional] ...

    
    def create_divers_tab(self, parent):
        # Card-like container
        card = tk.Frame(parent, bg="white", bd=1, relief="solid")
        card.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(card, text="📦 Détails Logistiques", bg="white", font=("Segoe UI", 12, "bold"), fg="#2c3e50").pack(anchor="w", padx=20, pady=(20,10))

        tk.Label(card, text="Unité de mesure:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(5,0))
        # Combobox for Unit
        unit_values = ['U', 'kg', 'g', 'L', 'mL', 'm', 'm2', 'Paquet', 'Boîte', 'Palette']
        self.widgets['unit'] = ttk.Combobox(card, values=unit_values, font=("Segoe UI", 10))
        self.widgets['unit'].pack(fill="x", padx=20, pady=5)
        
        tk.Label(card, text="Rayon / Emplacement:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(10,0))
        # Combobox for Rayon
        self.widgets['rayon_id'] = ttk.Combobox(card, font=("Segoe UI", 10))
        self.widgets['rayon_id'].pack(fill="x", padx=20, pady=5)

    def create_image_tab(self, parent):
        card = tk.Frame(parent, bg="white", bd=1, relief="solid")
        card.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(card, text="🖼️ Image & Description", bg="white", font=("Segoe UI", 12, "bold"), fg="#2c3e50").pack(anchor="w", padx=20, pady=(20,10))

        # Image Path
        tk.Label(card, text="Chemin Image:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(5,0))
        
        img_frame = tk.Frame(card, bg="white")
        img_frame.pack(fill="x", padx=20, pady=5)
        
        self.widgets['image_path'] = ttk.Entry(img_frame, font=("Segoe UI", 10))
        self.widgets['image_path'].pack(side="left", fill="x", expand=True)
        
        tk.Button(img_frame, text="📂 Parcourir", command=self.browse_image, bg="#ecf0f1", relief="flat", padx=10).pack(side="left", padx=5)
        
        # Detailed Description
        tk.Label(card, text="Description Détaillée (Fiche Technique):", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(15,0))
        self.widgets['detailed_description'] = tk.Text(card, height=10, font=("Segoe UI", 9), bd=1, relief="solid", bg="#f9f9f9")
        self.widgets['detailed_description'].pack(fill="both", expand=True, padx=20, pady=5)

    def browse_image(self):
        f = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg")], parent=self.window)
        if f:
            self.widgets['image_path'].delete(0, tk.END)
            self.widgets['image_path'].insert(0, f)

    def create_stock_tab(self, parent):
        card = tk.Frame(parent, bg="white", bd=1, relief="solid")
        card.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(card, text="📊 Paramètres de Stock", bg="white", font=("Segoe UI", 12, "bold"), fg="#2c3e50").pack(anchor="w", padx=20, pady=(20,10))

        tk.Label(card, text="Stock Max:", bg="white", font=("Segoe UI", 9)).pack(anchor="w", padx=20)
        self.widgets['max_stock'] = ttk.Entry(card); self.widgets['max_stock'].pack(fill="x", padx=20, pady=5)
        
        tk.Label(card, text="Stock Alerte (Min):", bg="white", font=("Segoe UI", 9)).pack(anchor="w", padx=20, pady=(10,0))
        self.widgets['alert_stock'] = ttk.Entry(card); self.widgets['alert_stock'].pack(fill="x", padx=20, pady=5)

    def create_fournisseurs_tab(self, parent):
        card = tk.Frame(parent, bg="white", bd=1, relief="solid")
        card.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(card, text="🚚 Information Fournisseur", bg="white", font=("Segoe UI", 12, "bold"), fg="#2c3e50").pack(anchor="w", padx=20, pady=(20,10))

        tk.Label(card, text="Fournisseur Principal:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(5,0))
        self.widgets['main_supplier'] = ttk.Combobox(card, font=("Segoe UI", 10))
        self.widgets['main_supplier'].pack(fill="x", padx=20, pady=5)
        
        tk.Label(card, text="Dernier Prix Achat TTC (Indicatif):", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(15,0))
        self.widgets['last_purchase_price_ttc'] = ttk.Entry(card, font=("Segoe UI", 10), state="readonly")
        self.widgets['last_purchase_price_ttc'].pack(fill="x", padx=20, pady=5)

    def create_historiques_tab(self, parent): 
        # Purchase History Table
        cols = ("Date", "Fournisseur", "Qté", "P.U. Achat")
        tree = ttk.Treeview(parent, columns=cols, show="headings")
        for c in cols: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Placeholder data - In real app, query purchase_lines
        # tree.insert("", "end", values=("2023-10-01", "Fournisseur A", "10", "12.500"))
        self.widgets['history_tree'] = tree
    def create_variants_tab(self, parent):
        """Size and Color Management"""
        tk.Label(parent, text="Gestion des Variantes (Textile)", bg=parent['bg'], font=("Segoe UI", 9, "bold")).pack(pady=10)
        
        f = tk.Frame(parent, bg=parent['bg'])
        f.pack(fill="x", padx=20)
        
        tk.Label(f, text="Taille:", bg=parent['bg']).pack(anchor="w")
        self.widgets['size'] = ttk.Combobox(f, values=["XS", "S", "M", "L", "XL", "XXL", "3XL"], state="readonly")
        self.widgets['size'].pack(fill="x", pady=(0, 10))
        
        tk.Label(f, text="Couleur:", bg=parent['bg']).pack(anchor="w")
        self.widgets['color'] = tk.Entry(f)
        self.widgets['color'].pack(fill="x")

    def create_security_tab(self, parent):
        """Security and Expiry with DateEntry"""
        card = tk.Frame(parent, bg="white", bd=1, relief="solid")
        card.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(card, text="🔒 Sécurité & DLC", bg="white", font=("Segoe UI", 12, "bold"), fg="#2c3e50").pack(pady=(20,10))
        
        f = tk.Frame(card, bg="white")
        f.pack(fill="x", padx=40)
        
        tk.Label(f, text="Date Limite de Consommation (DLC):", bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0,5))
        
        # Calendar Widget
        self.widgets['expiry_date'] = DateEntry(f, width=20, background='#2c3e50', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd', font=("Segoe UI", 10))
        self.widgets['expiry_date'].pack(fill="x", pady=(0, 10))
        
        tk.Label(f, text="Note: Utile pour alerter avant expiration.", bg="white", fg="gray", font=("Segoe UI", 9, "italic")).pack(anchor="w")

    def create_pricing_grid(self, parent):
        """Pricing Grid with correct widget keys"""
        # Flat container
        container = tk.Frame(parent, bg="white")
        container.pack(fill="both", expand=True, padx=0, pady=0)
        
        grid = tk.Frame(container, bg="white")
        grid.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Col 1: Cost - Lighter yellow, no border
        col1 = tk.Frame(grid, bg="#fffde7")
        col1.grid(row=0, column=0, sticky="nsew", padx=10, pady=5)
        
        self.add_field_row(col1, "Prix Achat HT", "prix_ht", with_calc="ht")
        self.add_field_row(col1, "Prix Achat TTC", "achat_ttc", with_calc="ttc")
        
        # Flexible VAT
        row_tva = tk.Frame(col1, bg=col1["bg"])
        row_tva.pack(fill="x", padx=5, pady=5)
        tk.Label(row_tva, text="Taux TVA (%)", bg=col1["bg"], font=("Segoe UI", 9)).pack(side="left")
        self.widgets['taux_tva'] = ttk.Combobox(row_tva, values=["0.0", "7.0", "13.0", "19.0"], font=("Segoe UI", 9), width=5)
        self.widgets['taux_tva'].pack(side="right", expand=True, fill="x")
        self.widgets['taux_tva'].set("0.0")
        self.widgets['taux_tva'].bind("<<ComboboxSelected>>", lambda e: self.auto_calc(None))

        # Col 2: Retail - Lighter blue, no border
        col2 = tk.Frame(grid, bg="#e3f2fd")
        col2.grid(row=0, column=1, sticky="nsew", padx=10, pady=5)
        tk.Label(col2, text="Prix Vente Public", bg="#e3f2fd", font=("Segoe UI", 11, "bold")).pack(pady=(10, 5))
        self.add_field_row(col2, "Prix HT", "prix_public_ht")
        self.add_field_row(col2, "Prix TTC", "prix_public_ttc", with_calc="margin") 
        
        # NEW: Quantité field moved here for better visibility
        self.add_field_row(col2, "📦 Quantité Initiale", "quantity")
        self.widgets['quantity'].config(bg="#fef9e7") # Highlight it
        
        # Margin Display
        self.margin_label = tk.Label(col2, text="Marge: -", bg="#e3f2fd", fg="#2980b9", font=("Segoe UI", 10, "bold"))
        self.margin_label.pack(pady=5)

        # Unit Selection
        row_unit = tk.Frame(col2, bg=col2["bg"])
        row_unit.pack(fill="x", padx=5, pady=5)
        tk.Label(row_unit, text="Unité de vente", bg=col2["bg"], font=("Segoe UI", 9)).pack(side="left")
        self.widgets['unit'] = ttk.Combobox(row_unit, values=["U", "Kg", "L", "M"], font=("Segoe UI", 9), width=5)
        self.widgets['unit'].pack(side="right", expand=True, fill="x")
        self.widgets['unit'].set("U")

        # Col 3: Wholesale - Saved to container for hiding - Lighter orange, no border
        col3 = tk.Frame(grid, bg="#fff3e0")
        col3.grid(row=0, column=2, sticky="nsew", padx=10, pady=5)
        self.widgets['container_wholesale'] = col3
        tk.Label(col3, text="Prix Gros", bg="#fff3e0", font=("Segoe UI", 9, "bold")).pack()
        self.add_field_row(col3, "Prix HT", "prix_marche_ht")
        self.add_field_row(col3, "Prix TTC", "prix_marche_ttc") 
        
        for i in range(3): grid.columnconfigure(i, weight=1)

    def add_field_row(self, parent, label, widget_key, with_calc=None, value=""):
        row = tk.Frame(parent, bg=parent["bg"])
        row.pack(fill="x", padx=5, pady=2)
        tk.Label(row, text=label, bg=parent["bg"], font=("Segoe UI", 8)).pack(side="left")
        e = tk.Entry(row, font=("Segoe UI", 8), justify="right")
        e.pack(side="right", fill="x", expand=True)
        if value: e.insert(0, value)
        self.widgets[widget_key] = e
        # Calc hooks
        if with_calc == "ht":
            e.bind("<FocusOut>", lambda event: self.auto_calc_from_ht())
        elif with_calc == "ttc":
            e.bind("<FocusOut>", self.on_purchase_ttc_change)
        elif with_calc == "margin":
             e.bind("<FocusOut>", self.auto_calc_margin)

    def auto_calc_margin(self, event=None):
        try:
            p_vente_ttc = float(self.widgets['prix_public_ttc'].get() or 0)
            p_achat_ht = float(self.widgets['prix_ht'].get() or 0)
            tva = float(self.widgets['taux_tva'].get() or 0)
            
            p_vente_ht = p_vente_ttc / (1 + tva/100)
            
            if p_achat_ht > 0:
                marge = p_vente_ht - p_achat_ht
                taux_marge = (marge / p_achat_ht) * 100
                self.margin_label.config(text=f"Marge: {marge:.2f} ({taux_marge:.1f}%)", fg="green" if marge > 0 else "red")
            else:
                 self.margin_label.config(text="Marge: -")
        except: 
             self.margin_label.config(text="Marge: Err")

    def auto_calc_from_ht(self):
        try:
            p_ht = float(self.widgets['prix_ht'].get() or 0)
            tva = float(self.widgets['taux_tva'].get() or 0)
            
            p_ttc = p_ht * (1 + tva/100)
            
            # Update Purchase TTC Field
            if 'achat_ttc' in self.widgets:
                self.filter_set(self.widgets['achat_ttc'], f"{p_ttc:.3f}")
                
            self.auto_calc_margin() # Update margin too
        except: pass

    def on_purchase_ttc_change(self, event):
        try:
            p_ttc = float(self.widgets['achat_ttc'].get())
            tva = float(self.widgets['taux_tva'].get() or 0)
            p_ht = p_ttc / (1 + tva/100)
            self.widgets['prix_ht'].delete(0, tk.END)
            self.widgets['prix_ht'].insert(0, f"{p_ht:.3f}")
            self.auto_calc_margin()
        except: pass

    def auto_calc(self, event):
        # Triggered by VAT change -> Update TTCs if HTs exist
        self.auto_calc_from_ht()

    def create_footer(self, parent):
        footer = tk.Frame(parent, bg="white", bd=1, relief="raised")
        footer.pack(fill="x", side="bottom") # Use side bottom to ensure it sticks
        
        # Status Label for non-intrusive feedback
        self.status_label = tk.Label(footer, text="", font=("Segoe UI", 10, "bold"), bg="white")
        self.status_label.pack(side="left", padx=20, pady=15)
        
        # Container for centering or right-aligning
        btn_container = tk.Frame(footer, bg="white")
        btn_container.pack(side="right", padx=20, pady=15)
        
        # Modern Cancel Button
        tk.Button(btn_container, text="Annuler", command=self.window.destroy, 
                 bg="#e74c3c", fg="white", font=("Segoe UI", 11), relief="flat", padx=20, pady=8, cursor="hand2").pack(side="left", padx=10)

        # Big Modern Validation Button
        tk.Button(btn_container, text="✅ ENREGISTRER L'ARTICLE", 
                  bg="#2ecc71", fg="white", font=("Segoe UI", 11, "bold"),
                  command=self.save, padx=25, pady=8, relief="flat", cursor="hand2").pack(side="left", padx=10)

    # ... Data Handling ...

    def collect_data(self):
        data = {}
        data['designation'] = self.widgets['designation'].get("1.0", "end-1c").strip()
        data['barcode'] = self.widgets['barcode'].get().strip()
        # Reference Interne mapped to IMEI/Serial since stock has numero_serie column
        data['imei'] = self.widgets['reference_interne'].get().strip()
        data['reference_interne'] = data['imei']
        
        # Classification (Names)
        # We need to ensure 'family' key exists for create_article
        if 'famille_id' in self.widgets:
             data['family'] = self.widgets['famille_id'].get().strip()
             data['famille'] = data['family']
        
        if 'marque_id' in self.widgets:
             data['brand'] = self.widgets['marque_id'].get().strip()
             data['marque'] = data['brand']
             
        if 'rayon_id' in self.widgets:
             data['department'] = self.widgets['rayon_id'].get().strip()
             data['rayon'] = data['department']
        
        # Prices
        try: data['price_ttc'] = float(self.widgets['prix_public_ttc'].get() or 0)
        except: data['price_ttc'] = 0
        try: data['purchase_price'] = float(self.widgets['prix_ht'].get() or 0)
        except: data['purchase_price'] = 0
        try: data['wholesale_price'] = float(self.widgets['prix_marche_ttc'].get() or 0)
        except: data['wholesale_price'] = 0
        try: data['tva_rate'] = float(self.widgets['taux_tva'].get() or 0)
        except: data['tva_rate'] = 0
        
        # Sub-Family & Gamme Linking
        if 'sous_famille_id' in self.widgets:
            val = self.widgets['sous_famille_id'].get().strip()
            data['sous_famille'] = val
            data['sub_family_id'] = self.get_id_from_name('sub_families', val)
            
        if 'gamme_id' in self.widgets:
            val = self.widgets['gamme_id'].get().strip()
            data['gamme'] = val
            data['gamme_id'] = self.get_id_from_name('gammes', val)
        
        # Others
        if 'quantity' in self.widgets: 
            try: data['quantity'] = int(self.widgets['quantity'].get() or 0)
            except: data['quantity'] = 0
        if 'alert_stock' in self.widgets:
            try: data['alert_stock'] = int(self.widgets['alert_stock'].get() or 5)
            except: data['alert_stock'] = 5
        if 'max_stock' in self.widgets:
            try: data['max_stock'] = int(self.widgets['max_stock'].get() or 100)
            except: data['max_stock'] = 100
            
        if 'main_supplier' in self.widgets:
            data['main_supplier'] = self.widgets['main_supplier'].get().strip()
            
        # New Fields Linking
        if 'unit' in self.widgets: data['unit'] = self.widgets['unit'].get()
        if 'size' in self.widgets: data['size'] = self.widgets['size'].get()
        if 'color' in self.widgets: data['color'] = self.widgets['color'].get()
        if 'expiry_date' in self.widgets: data['expiry_date'] = self.widgets['expiry_date'].get()
        
        if 'location' in self.widgets: data['location'] = self.widgets['location'].get().strip()
        if 'image_path' in self.widgets: data['image_path'] = self.widgets['image_path'].get().strip()
        if 'detailed_description' in self.widgets: 
            try: data['detailed_description'] = self.widgets['detailed_description'].get("1.0", "end-1c").strip()
            except: data['detailed_description'] = ""

        if 'achat_ttc' in self.widgets: 
            try: data['last_purchase_price_ttc'] = float(self.widgets['achat_ttc'].get() or 0)
            except: data['last_purchase_price_ttc'] = 0
        
        return data

    def get_name_from_id(self, table, id_val):
        if not id_val: return ""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(f"SELECT name FROM {table} WHERE id=?", (id_val,))
            row = cursor.fetchone()
            conn.close()
            return row[0] if row else ""
        except: return ""

    def sync_classifications(self, data):
        """Automatically add new Rayon, Famille, etc. to reference tables"""
        mapping = {
            'rayon': ('shelves', data.get('department')),
            'famille': ('families', data.get('family')),
            'sous_famille': ('sub_families', data.get('sous_famille')),
            'gamme': ('gammes', data.get('gamme')),
            'marque': ('brands', data.get('brand'))
        }
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            updated = False
            for key, (table, val) in mapping.items():
                if val:
                    val = val.strip()
                    if not val: continue
                    # Check if exists
                    cursor.execute(f"SELECT id FROM {table} WHERE name=?", (val,))
                    if not cursor.fetchone():
                        cursor.execute(f"INSERT INTO {table} (name) VALUES (?)", (val,))
                        updated = True
            if updated:
                conn.commit()
                # Refresh current dropdowns
                self.load_dropdowns()
            conn.close()
        except Exception as e:
            print(f"Sync error: {e}")

    def save(self):
        try:
            # First pass: collect text values for syncing
            temp_data = self.collect_data()
            self.sync_classifications(temp_data)
            
            # Second pass: pick up new IDs from reference tables after sync
            data = self.collect_data()
            
            # Audit Fix: Stronger Validation - REMOVED PER USER REQUEST
            if not data['designation']:
                data['designation'] = "Article Sans Nom"
            
            if not data['barcode']:
                import time
                data['barcode'] = f"GEN-{int(time.time())}"

            if data['price_ttc'] <= 0:
                if not messagebox.askyesno("Attention", "Le Prix Vente est à 0.000. Confirmer ?", parent=self.window):
                    return

            # Audit Fix: Unique Barcode Check
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                if self.product_id:
                    # Check if barcode exists on OTHER products
                    cursor.execute("SELECT id FROM stock WHERE barcode=? AND id!=?", (data['barcode'], self.product_id))
                else:
                    # Check if barcode exists ANYWHERE
                    cursor.execute("SELECT id FROM stock WHERE barcode=?", (data['barcode'],))
                
                existing = cursor.fetchone()
                conn.close()
                
                if existing:
                    self.show_status(f"Code-barres '{data['barcode']}' déjà utilisé (# {existing[0]}).", "error")
                    return
            except Exception as e:
                print(f"Validation Error: {e}")

            if self.product_id:
                # Data Integrity Fix: Check if quantity was manually changed
                force_qty = False
                old_qty = getattr(self, 'initial_quantity', None)
                new_qty = data.get('quantity')
                
                if old_qty is not None and new_qty is not None and int(new_qty) != int(old_qty):
                    if messagebox.askyesno("Correction de Stock", 
                                         f"La quantité a été modifiée ({old_qty} -> {new_qty}).\n"
                                         "Confirmer la correction manuelle du stock ?", parent=self.window):
                        force_qty = True
                    else:
                        force_qty = False

                if update_article(self.product_id, data, update_quantity=force_qty):
                    self.show_status("✅ Article mis à jour avec succès !", "success")
                    if force_qty:
                        self.initial_quantity = new_qty
            else:
                new_id = create_article(data)
                if new_id:
                    self.show_status(f"✅ Article #{new_id} créé avec succès !", "success")
                    self.clear_fields_for_next()
        except Exception as e:
            self.show_status(f"Erreur: {e}", "error")

    def show_status(self, message, mode="info"):
        color = "#2c3e50"
        if mode == "error": color = "#e74c3c"
        elif mode == "success": color = "#27ae60"
        
        self.status_label.config(text=message, fg=color)
        # Clear status after 5 seconds if it's a success message
        if mode == "success":
            self.window.after(4000, lambda: self.status_label.config(text=""))

    def clear_fields_for_next(self):
        """Clear specific fields to allow adding many products quickly"""
        to_clear = ['designation', 'barcode', 'purchase_price', 'prix_ht', 'achat_ttc', 'prix_public_ttc', 'quantity']
        for key in to_clear:
            if key in self.widgets:
                if isinstance(self.widgets[key], tk.Entry):
                    self.widgets[key].delete(0, 'end')
        
        # Focus back on designation for next entry
        if 'designation' in self.widgets:
            self.widgets['designation'].focus_set()

    def load_dropdowns(self):
        try:
            if 'marque_id' in self.widgets: self.widgets['marque_id']['values'] = get_all_brands()
            if 'famille_id' in self.widgets: self.widgets['famille_id']['values'] = get_all_categories()
            if 'rayon_id' in self.widgets: self.widgets['rayon_id']['values'] = get_all_departments()
            
            # Sub-Families
            sub_fams = get_all_sous_familles() # [(id, name), ...]
            if 'sous_famille_id' in self.widgets: 
                self.widgets['sous_famille_id']['values'] = [item[1] for item in sub_fams]
                
            # Gammes
            gammes = get_all_gammes()
            if 'gamme_id' in self.widgets:
                self.widgets['gamme_id']['values'] = [item[1] for item in gammes]
                
        except Exception as e:
            print(f"Dropdown load error: {e}")

    def get_id_from_name(self, table, name):
        if not name: return None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(f"SELECT id FROM {table} WHERE name=?", (name,))
            row = cursor.fetchone()
            conn.close()
            return row[0] if row else None
        except: return None

    def load_data(self):
        art = get_article_by_id(self.product_id)
        if not art: return
        
        self.widgets['designation'].delete("1.0", "end")
        self.widgets['designation'].insert("1.0", art['product_name'] or "")
        
        self.filter_set(self.widgets['barcode'], art['barcode'])
        
        # New Fields Load
        if 'rayon_id' in self.widgets: self.widgets['rayon_id'].set(art.get('rayon') or art.get('location') or "")
        if 'image_path' in self.widgets: self.filter_set(self.widgets['image_path'], art.get('image_path'))
        if 'detailed_description' in self.widgets:
            self.widgets['detailed_description'].delete("1.0", "end")
            self.widgets['detailed_description'].insert("1.0", art.get('detailed_description') or "")
            
        if 'last_purchase_price_ttc' in self.widgets:
            val = art.get('last_purchase_price_ttc', 0)
            self.widgets['last_purchase_price_ttc'].config(state="normal")
            self.widgets['last_purchase_price_ttc'].delete(0, tk.END)
            self.widgets['last_purchase_price_ttc'].insert(0, str(val))
            self.widgets['last_purchase_price_ttc'].config(state="readonly")
        self.filter_set(self.widgets['reference_interne'], art['numero_serie']) # IMEI as Ref
        
        self.filter_set(self.widgets['prix_ht'], art['purchase_price'])
        self.filter_set(self.widgets['prix_public_ttc'], art['price'])
        self.filter_set(self.widgets['prix_marche_ttc'], art['prix_gros'])
        self.filter_set(self.widgets['taux_tva'], art['tva_rate'])
        
        if 'quantity' in self.widgets: 
            self.filter_set(self.widgets['quantity'], art['quantity'])
            self.initial_quantity = art['quantity']
            
        if 'max_stock' in self.widgets: self.filter_set(self.widgets['max_stock'], art.get('seuil_max'))
        if 'alert_stock' in self.widgets: self.filter_set(self.widgets['alert_stock'], art['seuil'])
        
        if 'famille_id' in self.widgets: self.widgets['famille_id'].set(art['category'] or "")
        if 'main_supplier' in self.widgets: self.widgets['main_supplier'].set(art['fournisseur'] or "")
        
        # Load Sub-Family & Gamme
        if 'sous_famille_id' in self.widgets: 
            sf_name = self.get_name_from_id('sub_families', art.get('sub_family_id'))
            self.widgets['sous_famille_id'].set(sf_name)
            
        if 'gamme_id' in self.widgets:
            g_name = self.get_name_from_id('gammes', art.get('gamme_id'))
            self.widgets['gamme_id'].set(g_name)
        
        # New Fields
        if 'unit' in self.widgets: self.widgets['unit'].set(art.get('unit') or "U")
        if 'taux_tva' in self.widgets: self.widgets['taux_tva'].set(art.get('tva_rate') or "19.0")
        if 'size' in self.widgets: self.widgets['size'].set(art.get('size') or "")
        if 'color' in self.widgets: self.filter_set(self.widgets['color'], art.get('color'))
        if 'expiry_date' in self.widgets: self.filter_set(self.widgets['expiry_date'], art.get('expiry_date'))
        
        # Calculate Purchase TTC for display
        try:
            p_ht = float(art.get('purchase_price') or 0)
            tva = float(art.get('tva_rate') or 19)
            p_ttc = p_ht * (1 + tva/100)
            self.filter_set(self.widgets['achat_ttc'], f"{p_ttc:.3f}")
        except: pass

    def filter_set(self, widget, value):
        if not widget or value is None: return
        widget.delete(0, tk.END)
        widget.insert(0, str(value))
    
    def on_barcode_scan(self, e): 
        # Optional: Check if barcode exists and load data if in creation mode
        if self.product_id: return # Edit mode, no scan loading
        
        code = self.widgets['barcode'].get().strip()
        if not code: return
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM stock WHERE barcode=?", (code,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                if messagebox.askyesno("Produit trouvé", "Ce code-barre existe déjà. Voulez-vous charger l'article ?", parent=self.window):
                    self.product_id = row[0]
                    self.window.title(f"Modifier Article #{self.product_id}")
                    self.load_data()
        except: pass

