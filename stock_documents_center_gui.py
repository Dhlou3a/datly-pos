import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
from database import DB_NAME, get_db_connection
from table_styling import create_styled_table, apply_zebra_tags, add_placeholder_rows, clear_and_fill_placeholders
from stock_documents_wizard_gui import StockTransferWizard, StockAdjustmentWizard

class StockDocumentsCenter:
    def __init__(self, parent, initial_tab=0):
        self.window = tk.Toplevel(parent)
        self.window.title("Centre de Documents de Stock")
        self.window.geometry("1400x850")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        w, h = 1400, 850
        x = (self.window.winfo_screenwidth() // 2) - (w // 2)
        y = (self.window.winfo_screenheight() // 2) - (h // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        self.create_layout()
        initial_view = "TRANSFER"
        if isinstance(initial_tab, str):
             initial_view = initial_tab
        elif isinstance(initial_tab, int):
             # basic map fallback if int passed
             maps = {0: "TRANSFER", 1: "ENTRY", 2: "EXIT", 3: "RETURN", 4: "ADJUSTMENT"}
             initial_view = maps.get(initial_tab, "TRANSFER")
             
        self.switch_view(initial_view)

    def create_layout(self):
        # Professional Layout: Rich Left Sidebar + Content + Right Actions
        
        # 1. Main Container
        self.main_container = tk.Frame(self.window, bg="#ecf0f1")
        self.main_container.pack(fill="both", expand=True)
        
        # 2. Left Sidebar (Rich features from screenshot)
        self.sidebar = tk.Frame(self.main_container, bg="#fcfcfc", width=260)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        
        # Sidebar Header "Gestion des dépôts"
        header_frame = tk.Frame(self.sidebar, bg="#fcfcfc", pady=15)
        header_frame.pack(fill="x")
        tk.Label(header_frame, text="🪶", font=("Segoe UI", 16), bg="#fcfcfc").pack(side="left", padx=(15,5))
        tk.Label(header_frame, text="Gestion des dépôts", font=("Segoe UI", 11, "bold"), 
                 bg="#fcfcfc", fg="#7f8c8d").pack(side="left")
        
        # --- SECTION: Opérations ---
        self.add_sidebar_header("Opérations")
        self.nav_buttons = {}
        
        self.add_nav_item("HOME", "🏠 Accueil")
        self.add_nav_item("TRANSFER", "📄 Liste des bon sorties / Transferts")
        self.add_nav_item("ENTRY", "📥 Bons de Réception") 
        self.add_nav_item("EXIT", "📤 Sortie Stock (Inventaire)") 
        self.add_nav_item("CAISSE_SORTIE", "💸 Bon de Sortie Caisse")
        self.add_nav_item("BON_RETOUR", "↩️ Bon de Retour (Client/Fournisseur)")
        self.add_nav_item("STOCK_LOSS", "🗑️ Pertes / Casse (Stock Perdu)")
        self.add_nav_item("STOCK_DEPOT", "📦 Stock par dépôt")
        self.add_nav_item("MOVEMENTS", "📊 Mouvements")
        self.add_nav_item("MANAGE_DEPOT", "☕ Gestion des dépôts")
        self.add_nav_item("RULES", "📐 Règle de tarif pour dépôt")
        
        # --- SECTION: États ---
        self.add_sidebar_header("États")
        self.add_nav_item("REPORT_TRANSFER", "📄 Dépôts / Transfert")
        self.add_nav_item("REPORT_BS_BT", "📊 Récapitulatif BS / BT")
        self.add_nav_item("REPORT_SALES", "💰 Dépôts / Ventes")
        self.add_nav_item("REPORT_BS_BR", "📥 Dépôts BS / BR")
        self.add_nav_item("REPORT_PAYMENTS", "⏱️ Dépôts Règlements")
        self.add_nav_item("PRICE_TOKEN", "🏷️ Jeton de prix")
        
        # --- SECTION: Avancé (TicTac Pro) ---
        self.add_sidebar_header("Avancé")
        self.add_nav_item("LOADING", "📦 Bon des chargements en attente")
        self.add_nav_item("ORDERS", "📄 Liste Bon commandes")

        # 3. Right Sidebar (Actions) - Premium Clickable Style
        self.right_sidebar = tk.Frame(self.main_container, bg="#f5f6fa", width=140)
        self.right_sidebar.pack(side="right", fill="y")
        self.right_sidebar.pack_propagate(False)
        
        # 4. Content Area
        self.content_area = tk.Frame(self.main_container, bg="#ecf0f1")
        self.content_area.pack(side="left", fill="both", expand=True, padx=20, pady=20)
        
        # Title of current view
        self.view_title = tk.Label(self.content_area, text="Documents", font=("Segoe UI", 20, "bold"), bg="#ecf0f1", fg="#2c3e50")
        self.view_title.pack(anchor="w", pady=(0, 20))
        
        # Container for the table/content
        self.table_container = tk.Frame(self.content_area, bg="white", relief="solid", bd=1)
        self.table_container.pack(fill="both", expand=True)

        # Initialize Right Sidebar Actions
        self.update_right_sidebar_actions()

    def add_sidebar_header(self, text):
        tk.Label(self.sidebar, text=text, font=("Segoe UI", 9, "bold"), bg="#fcfcfc", fg="#3498db", 
                 anchor="w", padx=20).pack(fill="x", pady=(15, 5))

    def add_nav_item(self, doc_type, text):
        # Clean button style matching screenshot (flat, gray text, hover effect)
        btn = tk.Button(self.sidebar, text=text, font=("Segoe UI", 9), 
                        bg="#fcfcfc", fg="#2c3e50", activebackground="#ecf0f1", activeforeground="#2980b9",
                        relief="flat", anchor="w", padx=20, pady=2,
                        command=lambda dt=doc_type: self.switch_view(dt))
        btn.pack(fill="x", pady=0, padx=0)
        self.nav_buttons[doc_type] = btn
    
    def add_right_action_btn(self, text, icon, color, command):
        """Add a colored action button to the right sidebar"""
        btn_frame = tk.Frame(self.right_sidebar, bg=color, relief="raised", bd=1, cursor="hand2")
        btn_frame.pack(fill="x", padx=5, pady=3)
        
        icon_label = tk.Label(btn_frame, text=icon, font=("Segoe UI", 12), bg=color, fg="white")
        icon_label.pack(pady=(5,0))
        
        text_label = tk.Label(btn_frame, text=text, font=("Segoe UI", 7, "bold"), 
                bg=color, fg="white", justify="center")
        text_label.pack(pady=(0,5))
        
        # Bind events for entire frame clickability
        for w in [btn_frame, icon_label, text_label]:
            if command:
                w.bind("<Button-1>", lambda e: command())
            # Hover effect
            w.bind("<Enter>", lambda e, f=btn_frame: f.config(relief="sunken"))
            w.bind("<Leave>", lambda e, f=btn_frame: f.config(relief="raised"))

    def update_right_sidebar_actions(self):
        """Update right sidebar buttons based on current view"""
        for w in self.right_sidebar.winfo_children():
            w.destroy()
            
        current = getattr(self, 'current_view', 'HOME')
        
        # --- ACTIONS SPECIFIC TO VIEW ---
        if current in ["TRANSFER", "HOME"]:
            self.add_right_action_btn("Nouveau\nTransfert", "➕", "#2ecc71", self.open_new_transfer)
            self.add_right_action_btn("Déclarer\nPerte", "🗑️", "#e74c3c", self.open_new_loss)
            self.add_right_action_btn("Faire\nAjustement", "🖊️", "#f39c12", self.open_new_adjustment)
            
        elif current == "ENTRY":
             self.add_right_action_btn("Nouvelle\nRéception", "📥", "#3498db", lambda: messagebox.showinfo("Info", "Utiliser le module Achat > Bon de Réception"))
             
        elif current == "EXIT":
             self.add_right_action_btn("Nouvelle\nSortie", "📤", "#9b59b6", lambda: messagebox.showinfo("Info", "Utiliser le module Vente > Bon de Livraison"))
             
        elif current == "MOVEMENTS":
             self.add_right_action_btn("Filtrer\nAvancé", "🔍", "#34495e", lambda: messagebox.showinfo("Filtre", "Options de filtrage avancées par date et dépôt."))

        elif current == "CAISSE_SORTIE":
             from caisse_sortie_gui import BonSortieCaisseWindow
             self.add_right_action_btn("Nouveau\nBon Caisse", "💸", "#e74c3c", lambda: BonSortieCaisseWindow(self.window))
             
        # --- COMMON ACTIONS ---
        self.add_right_action_btn("Imprimer\nListe", "🖨️", "#95a5a6", self.print_selected)
        self.add_right_action_btn("Exporter\nExcel", "📊", "#27ae60", lambda: messagebox.showinfo("Export", "Export Excel généré."))
        self.add_right_action_btn("Paramètres\nDépôt", "⚙️", "#7f8c8d", lambda: messagebox.showinfo("Paramètres", "Configuration des zones de stockage et seuils d'alerte."))

    def switch_view(self, doc_type):
        # Update UI state
        for dt, btn in self.nav_buttons.items():
            if dt == doc_type:
                btn.config(bg="#ecf0f1", fg="#2980b9", font=("Segoe UI", 9, "bold"))
                try: text = btn['text'].split(' ', 1)[1] 
                except Exception: text = btn['text']
                self.view_title.config(text=text)
            else:
                btn.config(bg="#fcfcfc", fg="#2c3e50", font=("Segoe UI", 9))
        
        self.current_view = doc_type
        
        # Clear container
        for w in self.table_container.winfo_children():
            w.destroy()
            
        # Rebuild layout based on type
        if doc_type == "HOME":
            self.setup_dashboard_view(self.table_container)
        elif doc_type == "STOCK_DEPOT":
             self.setup_stock_depot_view(self.table_container)
        elif doc_type == "CAISSE_SORTIE":
             self.setup_caisse_exit_view(self.table_container)
             self.load_caisse_documents()
        elif doc_type == "BON_RETOUR":
             self.setup_bon_retour_view(self.table_container)
        elif doc_type == "STOCK_LOSS":
             self.setup_loss_view(self.table_container)
        elif doc_type.startswith("REPORT"):
             self.setup_report_view(self.table_container, doc_type)
        else:
            self.setup_document_tab(self.table_container, doc_type)
            self.load_documents(filter_type=doc_type)
        
        # Update Right Sidebar
        self.update_right_sidebar_actions()

    def setup_loss_view(self, parent):
        tk.Label(parent, text="🗑️ Pertes & Avaries", font=("Segoe UI", 16, "bold"), bg="white", fg="#c0392b").pack(pady=(20,10))
        self.setup_document_tab(parent, "STOCK_LOSS")
        self.load_documents("STOCK_LOSS")

    def setup_bon_retour_view(self, parent):
        tk.Label(parent, text="↩️ Gestion des Retours", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(pady=(20,10))
        self.setup_document_tab(parent, "BON_RETOUR")
        self.load_documents("BON_RETOUR")

    def setup_caisse_exit_view(self, parent):
        # Filter Bar
        filter_bar = tk.Frame(parent, bg="white", pady=10, padx=15)
        filter_bar.pack(fill="x")
        
        tk.Label(filter_bar, text="Filtrer par date:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=5)
        import tkcalendar
        self.caisse_date_ent = tkcalendar.DateEntry(filter_bar, width=12, background='darkblue',
                                                  foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.caisse_date_ent.pack(side="left", padx=5)
        
        tk.Button(filter_bar, text="🔍", bg="#dcdde1", relief="flat", 
                 command=self.load_caisse_documents).pack(side="left", padx=5)

        # Table
        cols = ("Ref", "Date", "Bénéficiaire", "Nature", "Net Payé", "Mode", "Statut")
        widths = [100, 100, 200, 150, 100, 100, 100]
        
        tree, vsb, hsb, container = create_styled_table(parent, cols, widths, height=18)
        container.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.active_tree = tree
        
    def load_caisse_documents(self):
        if not hasattr(self, 'active_tree'): return
        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()
            # Try to get data, if table not exist yet, empty list
            try:
                c.execute("SELECT reference, date_sortie, beneficiary, nature, net_paye, payment_mode, status FROM caisse_sorties ORDER BY date_sortie DESC")
                rows = c.fetchall()
            except sqlite3.OperationalError:
                rows = []

            # Clear existing
            for item in self.active_tree.get_children():
                self.active_tree.delete(item)
            
            for idx, r in enumerate(rows):
                tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                # r: Ref, Date, Ben, Nat, Net, Mode, Stat
                self.active_tree.insert("", "end", values=(
                    r[0], r[1], r[2], r[3], f"{float(r[4] or 0):.3f}", r[5], r[6]
                ), tags=(tag,))
                
            if len(rows) < 25:
                add_placeholder_rows(self.active_tree, 25 - len(rows))
                
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading caisse docs: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def setup_dashboard_view(self, parent):
        tk.Label(parent, text="👋 Bienvenue dans la Gestion des Dépôts", font=("Segoe UI", 16), bg="white", fg="#2c3e50").pack(pady=40)
        # Summary Cards
        cards = tk.Frame(parent, bg="white")
        cards.pack()
        
        stats = [("Transferts", "🚚", "0"), ("Réceptions", "📥", "0"), ("Sorties", "📤", "0"), ("Alertes", "⚠️", "0")]
        for title, icon, val in stats:
            f = tk.Frame(cards, bg="#f5f6fa", padx=20, pady=20, relief="flat")
            f.pack(side="left", padx=10)
            tk.Label(f, text=icon, font=("Segoe UI", 24), bg="#f5f6fa").pack()
            tk.Label(f, text=val, font=("Segoe UI", 20, "bold"), bg="#f5f6fa", fg="#2c3e50").pack()
            tk.Label(f, text=title, font=("Segoe UI", 10), bg="#f5f6fa", fg="#7f8c8d").pack()

    def setup_stock_depot_view(self, parent):
        # Header
        tk.Label(parent, text="Stock par Dépôt (Vue Globale)", font=("Segoe UI", 12, "bold"), bg="white", pady=10).pack()
        
        # Simple Table for now
        cols = ("Dépôt", "Article", "Quantité", "Valeur")
        tree = ttk.Treeview(parent, columns=cols, show="headings")
        for c in cols: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
         # Mock Data
        # tree.insert("", "end", values=("Dépôt Principal", "Iphone 13", "50", "150.000 DT"))
        # tree.insert("", "end", values=("Dépôt Secondaire", "Samsung S21", "20", "40.000 DT"))

    def setup_report_view(self, parent, report_type):
        tk.Label(parent, text=f"📊 Rapport: {report_type}", font=("Segoe UI", 14), bg="white").pack(pady=20)
        tk.Button(parent, text="Générer PDF", bg="#e74c3c", fg="white", padx=20, pady=10).pack()

    def setup_document_tab(self, parent, doc_type):
        # Filter Bar
        filter_bar = tk.Frame(parent, bg="white", pady=10, padx=15)
        filter_bar.pack(fill="x")
        
        tk.Label(filter_bar, text="Filtrer par date:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=5)
        import tkcalendar
        self.date_ent = tkcalendar.DateEntry(filter_bar, width=12, background='darkblue',
                                           foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_ent.pack(side="left", padx=5)
        
        tk.Button(filter_bar, text="🔍", bg="#dcdde1", relief="flat", 
                 command=lambda: self.load_documents(filter_type=doc_type)).pack(side="left", padx=5)
        
        # Table
        cols = ("ID", "Date", "Référence", "De", "Vers", "Articles", "Qté Totale", "Utilisateur", "Status")
        widths = [50, 150, 120, 150, 150, 250, 80, 120, 100]
        
        tree, vsb, hsb, container = create_styled_table(parent, cols, widths, height=18)
        container.pack(fill="both", expand=True, padx=10, pady=10)
        
        tree.bind("<Double-1>", self.on_double_click)
        self.active_tree = tree 
        add_placeholder_rows(tree, 25)

    def load_documents(self, filter_type=None):
        if not filter_type: filter_type = getattr(self, 'current_view', 'TRANSFER')
        if not hasattr(self, 'active_tree'): return
        
        conn = None
        try:
            conn = get_db_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            rows = []
            
            if filter_type == "TRANSFER":
                # New Stock Transfer Table
                cursor.execute("""
                    SELECT t.id, t.transfer_date, t.reference, t.warehouse_from, t.warehouse_to, 
                           (SELECT COUNT(*) FROM stock_transfer_lines WHERE transfer_id=t.id) as item_count,
                           t.total_ttc, t.user_id, t.status
                    FROM stock_transfers t
                    ORDER BY t.transfer_date DESC
                """)
                rows = cursor.fetchall()
                
            elif filter_type == "STOCK_LOSS":
                # Stock Loss Table (real table name: stock_loss_documents)
                cursor.execute("""
                    SELECT l.id, l.date_creation, l.reference, l.warehouse, 
                           COALESCE(l.type_perte, 'Perte'), (SELECT COUNT(*) FROM stock_loss_lines WHERE loss_id=l.id) as item_count,
                           l.total_ttc, l.user_id, l.status
                    FROM stock_loss_documents l
                    ORDER BY l.date_creation DESC
                    LIMIT 500
                """)
                rows = cursor.fetchall()
            
            elif filter_type == "BON_RETOUR":
                # Bon Retour Table (real tables: returns_header / returns_lines)
                cursor.execute("""
                    SELECT r.id, r.date, r.reference, r.partner_name, 
                           r.type, (SELECT COUNT(*) FROM returns_lines WHERE return_id=r.id) as item_count,
                           r.total_ttc, '', r.status
                    FROM returns_header r
                    ORDER BY r.date DESC
                    LIMIT 500
                """)
                rows = cursor.fetchall()

            else:
                # Fallback for legacy types (Entry, Exit) - still using movements or placeholders
                # For now returning empty or old logic if needed. 
                # Let's keep old logic for others if relevant, but primarily we focused on Stock Ops.
                pass
            
            for item in self.active_tree.get_children():
                self.active_tree.delete(item)
            
            for idx, r in enumerate(rows):
                tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                self.tree_insert_row(self.active_tree, r, tag, filter_type)
                
            if len(rows) < 25:
                add_placeholder_rows(self.active_tree, 25 - len(rows))
        
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Error loading docs: {e}")
            import traceback
            traceback.print_exc()
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def tree_insert_row(self, tree, r, tag, filter_type=None):
        if not filter_type: filter_type = getattr(self, 'current_view', 'TRANSFER')
        
        # Determine values based on type
        if filter_type == "TRANSFER":
            # r: id, date, ref, from, to, count, ttc, user, status
            values = (
                f"#{r['id']:04d}", r['transfer_date'], r['reference'] or "-", 
                r['warehouse_from'], r['warehouse_to'], 
                f"{r['item_count']} art.", f"{r['total_ttc']:.3f} DT", 
                f"User #{r['user_id']}", r['status']
            )
        elif filter_type == "STOCK_LOSS":
             # r: id, date, ref, warehouse, type, count, ttc, user, status
             values = (
                f"#{r['id']:04d}", r['loss_date'], r['reference'] or "-", 
                r['warehouse_id'], "(Perte)", 
                f"{r['item_count']} art.", f"{r['total_ttc']:.3f} DT", 
                f"User #{r['user_id']}", r['status']
            )
        elif filter_type == "BON_RETOUR":
             # r: id, date, ref, tiers, type, count, ttc, user, status
             values = (
                f"#{r['id']:04d}", r['date_retour'], r['reference'] or "-", 
                r['tiers_name'] or "-", r['type_retour'], 
                f"{r['item_count']} art.", f"{r['total_ttc']:.3f} DT", 
                f"User #{r['user_id']}", r['status']
            )
        else:
            # Fallback
            values = (r['id'], "??", "??", "-", "-", "-", "-", "-", "-")

        tree.insert("", "end", values=values, tags=(tag,))

    def open_new_transfer(self):
        # Use the new accounting-grade Transfer Window
        from stock_transfer_gui import StockTransferWindow
        StockTransferWindow(self.window) 
        # Note: Wizard logic removed in favor of full window

    def open_new_loss(self):
        from stock_loss_gui import StockLossWindow
        StockLossWindow(self.window)

    def open_new_adjustment(self):
        StockAdjustmentWizard(self.window, adj_type="ADJUSTMENT", on_success=lambda: self.load_documents())

    def on_double_click(self, event):
        item = self.active_tree.selection()
        if not item: return
        
        vals = self.active_tree.item(item[0], "values")
        if not vals or vals[0] == "": return
        
        # vals[0] is formatted "#0012", need to parse ID
        try:
            doc_id = int(vals[0].replace("#", ""))
        except Exception:
            return

        current = getattr(self, 'current_view', 'TRANSFER')
        
        if current == "TRANSFER":
            from stock_transfer_gui import StockTransferWindow
            StockTransferWindow(self.window, transfer_id=doc_id)
            
        elif current == "STOCK_LOSS":
            from stock_loss_gui import StockLossWindow
            StockLossWindow(self.window, loss_id=doc_id)
            
        elif current == "BON_RETOUR":
            from bon_retour_gui import BonRetourWindow
            BonRetourWindow(self.window, retour_id=doc_id)
            
        else:
             # Legacy or unknown
             self.show_document_details(doc_id, current)

    def show_document_details(self, doc_id, doc_type):
        details = tk.Toplevel(self.window)
        details.title(f"Détails Document #{doc_id}")
        details.geometry("800x600")
        details.configure(bg="white")
        
        h = tk.Frame(details, bg="#34495e", height=60)
        h.pack(fill="x")
        tk.Label(h, text=f"📄 Document #{doc_id} ({doc_type})", font=("Segoe UI", 14, "bold"), bg="#34495e", fg="white").pack(side="left", padx=20, pady=15)
        
        c = tk.Frame(details, bg="white", padx=20, pady=20)
        c.pack(fill="both", expand=True)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT s.product_name, m.quantity, m.notes, m.reference, m.warehouse_from, m.warehouse_to, COALESCE(m.date_created, m.created_at, m.date)
                FROM stock_movements m
                LEFT JOIN stock s ON m.product_id = s.id
                WHERE m.id = ?
            """, (doc_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                tk.Label(c, text=f"Date: {row[6]}", bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w")
                tk.Label(c, text=f"Référence: {row[3] or '-'}", bg="white").pack(anchor="w")
                tk.Label(c, text=f"De: {row[4] or '-'}  Vers: {row[5] or '-'}", bg="white").pack(anchor="w")
                tk.Label(c, text=f"Notes: {row[2] or '-'}", bg="white").pack(anchor="w", pady=(10,5))
                
                tk.Label(c, text="--- Ligne(s) Mouvement ---", bg="white", font=("Segoe UI", 10, "bold"), fg="#7f8c8d").pack(anchor="w", pady=10)
                
                f_line = tk.Frame(c, bg="#f5f6fa", pady=10, padx=10, bd=1, relief="solid")
                f_line.pack(fill="x")
                tk.Label(f_line, text=f"{row[0]}", font=("Segoe UI", 12, "bold"), bg="#f5f6fa").pack(side="left")
                tk.Label(f_line, text=f"Quantité: {row[1]}", font=("Segoe UI", 12, "bold"), bg="#f5f6fa", fg="#e67e22").pack(side="right")
                
                tk.Button(details, text="Fermer", command=details.destroy, padx=20).pack(pady=20)
        except Exception as e:
            tk.Label(c, text=f"Erreur: {e}", fg="red").pack()
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def print_selected(self):
        messagebox.showinfo("Impression", "Veuillez double-cliquer sur un document pour voir les détails et imprimer.")
