import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from inventory import InventoryWindow
from activity_logger import log_activity
from article_management import ManageMarquesWindow, ManageFamillesWindow, ManageRayonsWindow, ManageSubFamiliesWindow, ManageGammesWindow
from comprehensive_product_form import ComprehensiveProductForm

from labels_generator import LabelsGeneratorWindow
from article_stats import ArticleStatsWindow
from pack_management import PackManagementWindow

class ArticlesTab:
    def __init__(self, master):
        self.master = master
        # Handle both Toplevel (window) and Frame (embedded) parents
        if isinstance(master, (tk.Tk, tk.Toplevel)):
             self.window = master
             self.window.title("Gestion des Articles")
             self.window.geometry("1400x850")
             try:
                 self.window.state("zoomed")
             except tk.TclError:
                 pass
             self.frame = tk.Frame(master, bg="white")
             self.frame.pack(fill="both", expand=True)
        else:
             self.window = master.winfo_toplevel()
             self.frame = tk.Frame(master, bg="white")
             self.frame.pack(fill="both", expand=True)

        # === LEFT SIDEBAR ===
        self.sidebar_container = tk.Frame(self.frame, bg="#f5f6fa", width=250, bd=1, relief="solid")
        self.sidebar_container.pack(side="left", fill="y")
        self.sidebar_container.pack_propagate(False)

        # Scrollable area for sidebar
        self.sidebar_canvas = tk.Canvas(self.sidebar_container, bg="#f5f6fa", highlightthickness=0, width=250)
        self.sidebar_scrollbar = ttk.Scrollbar(self.sidebar_container, orient="vertical", command=self.sidebar_canvas.yview)
        self.sidebar = tk.Frame(self.sidebar_canvas, bg="#f5f6fa", width=250)

        self.sidebar.bind(
            "<Configure>",
            lambda e: self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox("all"))
        )

        self.sidebar_canvas.create_window((0, 0), window=self.sidebar, anchor="nw", width=250)
        self.sidebar_canvas.configure(yscrollcommand=self.sidebar_scrollbar.set)

        self.sidebar_canvas.pack(side="left", fill="both", expand=True)
        self.sidebar_scrollbar.pack(side="right", fill="y")

        # Sidebar Title
        tk.Label(self.sidebar, text="Gestion Articles", font=("Segoe UI", 12, "bold"), bg="#f5f6fa", fg="#2d3436", anchor="w").pack(fill="x", padx=10, pady=10)

        # === ACTIONS GROUP (Priority) ===
        tk.Label(self.sidebar, text="Actions", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", anchor="w").pack(fill="x", padx=10, pady=5)
        
        actions_items = [
            ("➕", "Nouveau Article", self.open_product_modal), # Using the internal modal as it matches the "rich" description
            ("✏️", "Modifier Article", self.edit_product),
            ("🗑️", "Supprimer Article", self.delete_product),
            ("📱", "Suivi IMEI / Série", self.open_imei_tracking),
        ]
        for icon, text, cmd in actions_items:
             self.create_sidebar_btn(icon, text, cmd)

        # Divider
        tk.Frame(self.sidebar, bg="#bdc3c7", height=1).pack(fill="x", pady=5)

        # === DONNÉES DE BASE (Crucial Match) ===
        tk.Label(self.sidebar, text="Données de base", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", anchor="w").pack(fill="x", padx=10, pady=5)
        
        config_items = [
            ("🏢", "Marques", lambda: ManageMarquesWindow(self.master)),
            ("📚", "Familles", lambda: ManageFamillesWindow(self.master)),
            ("📑", "Sous-Familles", lambda: ManageSubFamiliesWindow(self.master)),
            ("🎨", "Gammes", lambda: ManageGammesWindow(self.master)),
            ("🧱", "Rayons", lambda: ManageRayonsWindow(self.master))
        ]
        for icon, text, cmd in config_items:
             self.create_sidebar_btn(icon, text, cmd)
             
        # Divider
        tk.Frame(self.sidebar, bg="#bdc3c7", height=1).pack(fill="x", pady=5)

        # === OUTILS & RAPPORTS ===
        tk.Label(self.sidebar, text="Outils & Rapports", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", anchor="w").pack(fill="x", padx=10, pady=5)
        
        tools_items = [
            ("🏷️", "Etiquettes", lambda: LabelsGeneratorWindow(self.master)),
            ("📦", "Packs", lambda: PackManagementWindow(self.master)),
        ]
        for icon, text, cmd in tools_items:
             self.create_sidebar_btn(icon, text, cmd)


        # === MAIN CONTENT AREA ===
        self.content_area = tk.Frame(self.frame, bg="white")
        self.content_area.pack(side="left", fill="both", expand=True)

        # Initialize with Product List View
        self.create_product_list_view(self.content_area)


    def create_sidebar_btn(self, icon, text, command=None):
        btn = tk.Frame(self.sidebar, bg="#f5f6fa", cursor="hand2", highlightthickness=0)
        btn.pack(fill="x", pady=1)
        
        lbl_icon = tk.Label(btn, text=icon, font=("Segoe UI", 10), bg="#f5f6fa", width=3, highlightthickness=0)
        lbl_icon.pack(side="left", padx=(10, 5), pady=5)
        
        lbl_text = tk.Label(btn, text=text, font=("Segoe UI", 9), bg="#f5f6fa", fg="#2d3436", anchor="w", highlightthickness=0)
        lbl_text.pack(side="left", fill="x", expand=True, pady=5)

        def on_enter(e):
            for w in [btn, lbl_icon, lbl_text]:
                w.config(bg="#dfe6e9")
        def on_leave(e):
            x, y = btn.winfo_pointerxy()
            widget = btn.winfo_containing(x, y)
            if widget not in [btn, lbl_icon, lbl_text]:
                for w in [btn, lbl_icon, lbl_text]:
                    w.config(bg="#f5f6fa")

        for w in [btn, lbl_icon, lbl_text]:
            if command:
                w.bind("<Button-1>", lambda e: command())
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

    def on_hover(self, btn, icon, text, entering):
        color = "#dfe6e9" if entering else "#f5f6fa"
        btn.config(bg=color)
        icon.config(bg=color)
        text.config(bg=color)

    # ================= PRODUCT LIST VIEW (Adapted from Stock View) =================
    def create_product_list_view(self, parent):
        # Header
        header = tk.Frame(parent, bg="white", height=50)
        header.pack(fill="x", padx=10, pady=5)
        tk.Label(header, text="Liste des Articles", font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left")

        # Filters Bar
        filters_frame = tk.Frame(parent, bg="white", pady=10, padx=10)
        filters_frame.pack(fill="x")

        def create_filter(p, label, is_combobox=False):
            f = tk.Frame(p, bg="white")
            f.pack(side="left", padx=5)
            tk.Label(f, text=label, font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w")
            
            if is_combobox:
                widget = ttk.Combobox(f, width=15, font=("Segoe UI", 9), state="readonly")
                widget.bind("<<ComboboxSelected>>", lambda e: self.load_products()) 
            else:
                widget = tk.Entry(f, width=15, relief="solid", bd=1)
                
            widget.pack(pady=(2,0))
            return widget

        self.rayon_filter = create_filter(filters_frame, "Filtre par Rayon", is_combobox=True)
        self.famille_filter = create_filter(filters_frame, "Filtre par Famille", is_combobox=True)
        
        f_search = tk.Frame(filters_frame, bg="white")
        f_search.pack(side="left", padx=5, fill="x", expand=True)
        tk.Label(f_search, text="Recherche (Code, Nom, Barcode)", font=("Segoe UI", 8, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w")
        self.search_entry = tk.Entry(f_search, width=30, relief="solid", bd=1)
        self.search_entry.pack(fill="x", pady=(2,0))
        self.search_entry.bind("<Return>", lambda e: self.load_products())

        tk.Button(filters_frame, text="Actualiser 🔄", bg="#ecf0f1", bd=0, command=self.load_products).pack(side="left", padx=5, pady=(15,0))
        
        # Table
        table_container = tk.Frame(parent, bg="white")
        table_container.pack(fill="both", expand=True, padx=10, pady=5)

        # Style is managed globally
        from table_styling import apply_global_style, apply_zebra_tags
        apply_global_style()
        
        columns = ("CODE", "REF. INTERNE", "DESIGNATION", "QTE", "P.ACHAT", "P.DETAIL", "P.GROS", "TOTAL", "CATEGORIE")
        self.tree = ttk.Treeview(table_container, columns=columns, show="headings", height=20)
        apply_zebra_tags(self.tree)
        
        self.tree.column("CODE", width=100)
        self.tree.column("REF. INTERNE", width=130)
        self.tree.column("DESIGNATION", width=250)
        self.tree.column("QTE", width=60, anchor="e")
        self.tree.column("P.ACHAT", width=80, anchor="e")
        self.tree.column("P.DETAIL", width=80, anchor="e")
        self.tree.column("P.GROS", width=80, anchor="e")
        self.tree.column("TOTAL", width=100, anchor="e")
        self.tree.column("CATEGORIE", width=120)

        self.tree.column("CATEGORIE", width=120)

        # Store sort direction
        self.sort_col = None
        self.sort_desc = False

        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_treeview(c))

        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<Double-1>", self.on_double_click)

        # Footer with Status Label
        footer = tk.Frame(parent, bg="white", height=40)
        footer.pack(fill="x", side="bottom")
        
        # Pagination Controls
        self.current_page = 0
        self.items_per_page = 50
        
        pag_frame = tk.Frame(footer, bg="white")
        pag_frame.pack(side="left", padx=10)
        
        tk.Button(pag_frame, text="<", command=self.prev_page, bg="#ecf0f1", relief="flat").pack(side="left")
        self.lbl_page = tk.Label(pag_frame, text="Page 1", bg="white", font=("Segoe UI", 9))
        self.lbl_page.pack(side="left", padx=5)
        tk.Button(pag_frame, text=">", command=self.next_page, bg="#ecf0f1", relief="flat").pack(side="left")

        tk.Label(footer, text="Total:", font=("Segoe UI", 9), bg="white").pack(side="left", padx=(10, 0))
        self.lbl_count = tk.Label(footer, text="0", font=("Segoe UI", 9, "bold"), bg="white", fg="#2980b9")
        self.lbl_count.pack(side="left", padx=5)
        
        self.lbl_status = tk.Label(footer, text="", font=("Segoe UI", 9, "italic"), bg="white", fg="#e74c3c")
        self.lbl_status.pack(side="right", padx=20)
        
        # Load Data
        self.load_filter_options()
        self.load_products()

    def sort_treeview(self, col):
        """Sort treeview content when header is clicked"""
        # Toggle direction if same column
        if self.sort_col == col:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_col = col
            self.sort_desc = False
            
        # Get all items
        items = [(self.tree.set(k, col), k) for k in self.tree.get_children('')]
        
        # Try numeric sort if possible
        try:
            items.sort(key=lambda t: float(t[0].replace(' TND','').strip() or 0), reverse=self.sort_desc)
        except ValueError:
            items.sort(key=lambda t: t[0].lower(), reverse=self.sort_desc)
            
        # Reorder
        for index, (_, k) in enumerate(items):
            self.tree.move(k, '', index)
            
        # Update header arrow (Optional visual cue)
        for c in self.tree["columns"]:
            self.tree.heading(c, text=c) # Reset
        arrow = " ▼" if self.sort_desc else " ▲"
        self.tree.heading(col, text=col + arrow)

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.load_products()

    def next_page(self):
        self.current_page += 1
        self.load_products()

    def show_inline_message(self, message, is_error=True):
        color = "#e74c3c" if is_error else "#2ecc71"
        self.lbl_status.config(text=message, fg=color)
        # Clear after 3 seconds
        self.lbl_status.after(3000, lambda: self.lbl_status.config(text="") if self.lbl_status.winfo_exists() else None)

    def open_product_modal(self):
        """Open the TicTaac Comprehensive Form for new product"""
        try:
            from comprehensive_product_form import ComprehensiveProductForm
            # ComprehensiveProductForm(self.window) # No callback support yet in CompForm init
            form = ComprehensiveProductForm(self.window) 
            self.window.wait_window(form.window)
            self.load_filter_options() # REFRESH dropdown values
            self.load_products() # Refresh after close
        except Exception as e:
            self.show_inline_message(f"Erreur: {e}")

    def edit_product(self):
        selected = self.tree.selection()
        if not selected:
            self.show_inline_message("⚠️ Veuillez sélectionner un article à modifier")
            return
            
        try:
            p_id = selected[0] # This is now the database ID string
            if not p_id.isdigit(): return 
            
            from comprehensive_product_form import ComprehensiveProductForm
            form = ComprehensiveProductForm(self.window, product_id=p_id)
            self.window.wait_window(form.window)
            self.load_filter_options() # REFRESH dropdown values
            self.load_products()
        except Exception as e:
            self.show_inline_message(f"Erreur lors de l'édition: {e}")

    def delete_product(self):
        selected = self.tree.selection()
        if not selected:
            self.show_inline_message("⚠️ Veuillez sélectionner un article à supprimer")
            return
            
        p_id = selected[0]
        if not p_id.isdigit():
            return

        if messagebox.askyesno("Confirmation", f"Supprimer l'article #{p_id} ?", parent=self.window):
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT barcode FROM stock WHERE id=?", (p_id,))
                brow = cursor.fetchone()
                if brow and brow[0]:
                    cursor.execute("DELETE FROM stock_depots WHERE product_barcode=?", (brow[0],))
                    cursor.execute("DELETE FROM product_components WHERE pack_barcode=? OR component_barcode=?", (brow[0], brow[0]))
                cursor.execute("DELETE FROM stock WHERE id=?", (p_id,))
                conn.commit()
                
                log_activity("Suppression Article", f"Article ID {p_id} supprimé")
                self.show_inline_message("✅ Article supprimé", is_error=False)
                self.load_products()
            except Exception as e:
                if conn:
                    conn.rollback()
                self.show_inline_message(f"Erreur: {str(e)}")
            finally:
                if conn:
                    conn.close()

    def on_double_click(self, event):
        self.edit_product()

    def open_imei_tracking(self):
        from serial_number_ui import SerialNumberTrackingWindow
        SerialNumberTrackingWindow(self.window or self.master)

    def load_filter_options(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Load from shelves (Rayons)
            cursor.execute("SELECT name FROM shelves WHERE name IS NOT NULL AND name != '' ORDER BY name")
            rayons = [row[0] for row in cursor.fetchall()]
            rayons.insert(0, "")
            
            # Load from families (Familles)
            cursor.execute("SELECT name FROM families WHERE name IS NOT NULL AND name != '' ORDER BY name")
            familles = [row[0] for row in cursor.fetchall()]
            familles.insert(0, "")
            
            conn.close()
            
            if hasattr(self, 'rayon_filter'): self.rayon_filter['values'] = rayons
            if hasattr(self, 'famille_filter'): self.famille_filter['values'] = familles
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] articles_page.py:376: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass


    def load_products(self):
        """Load products from database into the treeview"""
        if not hasattr(self, 'tree'): return
        # Safety check for UI elements
        if not hasattr(self, 'lbl_count'): return

        # Check if we are potentially on the inventory tab by mistake
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Count Total with Filters
            count_query = "SELECT COUNT(*) FROM stock WHERE 1=1"
            query = "SELECT id, product_name, barcode, quantity, price, purchase_price, prix_gros, category, numero_serie FROM stock WHERE 1=1"
            params = []
            
            rayon = self.rayon_filter.get() if hasattr(self, 'rayon_filter') else ""
            famille = self.famille_filter.get() if hasattr(self, 'famille_filter') else ""
            search = self.search_entry.get() if hasattr(self, 'search_entry') else ""
            
            if rayon:
                count_query += " AND rayon = ?"
                query += " AND rayon = ?"
                params.append(rayon)
            if famille:
                count_query += " AND famille = ?"
                query += " AND famille = ?" 
                params.append(famille)
            if search:
                count_query += " AND (product_name LIKE ? OR barcode LIKE ?)"
                query += " AND (product_name LIKE ? OR barcode LIKE ?)"
                params.append(f"%{search}%")
                params.append(f"%{search}%")
                
            # Execute Count
            cursor.execute(count_query, params)
            cnt_row = cursor.fetchone()
            total_records = (cnt_row[0] if cnt_row else 0) or 0
            self.lbl_count.config(text=str(total_records))
            
            # Pagination Logic
            total_pages = (total_records + self.items_per_page - 1) // self.items_per_page
            if self.current_page >= total_pages: self.current_page = max(0, total_pages - 1)
            
            offset = self.current_page * self.items_per_page
            query += f" LIMIT {self.items_per_page} OFFSET {offset}"
            
            self.lbl_page.config(text=f"Page {self.current_page + 1} / {max(1, total_pages)}")

            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            for i, row in enumerate(rows):
                p_id, name, barcode, qty, retail, purchase, wholesale, category, imei = row
                
                # Fallbacks
                name = name or "N/A"
                barcode = barcode or ""
                qty = qty or 0
                retail = retail or 0.0
                purchase = purchase or 0.0
                wholesale = wholesale or 0.0
                total = qty * purchase
                
                # Use standardized zebra tags
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                
                # Use p_id as iid
                self.tree.insert("", "end", iid=str(p_id), values=(
                    barcode, imei, name, qty, 
                    f"{purchase:.3f}", f"{retail:.3f}", f"{wholesale:.3f}", 
                    f"{total:.3f}", category
                ), tags=(tag,))
                
            # Fill remaining rows with striped placeholders
            current_count = len(rows)
            if current_count < 30:
                from table_styling import add_placeholder_rows
                # add_placeholder_rows doesn't support setting IID easily to avoid collision, 
                # but it usually leaves iid empty or auto-gen. 
                # Since we use digits for p_id, auto-gen I001 style won't collide.
                add_placeholder_rows(self.tree, count=30 - current_count)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading products: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def show(self):
        self.window.deiconify() # If Toplevel
    
    def hide(self):
        self.window.withdraw() # If Toplevel
