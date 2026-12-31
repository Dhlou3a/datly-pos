from database import get_db_connection
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
from table_styling import apply_global_style, apply_zebra_tags, create_styled_table
import time
from datetime import datetime
from datetime import datetime
from utils_fournisseur import FournisseurForm
from accounting_payment_gui import AccountingPaymentWindow
from supplier_statement_gui import SupplierStatementWindow
from payment_depot_view import PaymentDepotView
from disbursement_view import DisbursementWindow
from master_payment_ledger import MasterPaymentLedgerView
from purchase_stats_view import PurchaseStatsView
from payment_linker_view import PaymentLinkerView
from ordre_paiement_view import OrdrePaiementView
from bon_reception_view import BonReceptionView
from accounts_payable_view import AccountsPayableView
from pending_arrivals_view import PendingArrivalsView
from supplier_return_view import SupplierReturnView
from financial_credit_view import FinancialCreditView
from archive_documents_view import ArchiveDocumentsView
from inter_depot_transfer_view import InterDepotTransferView
from procurement_planning_view import ProcurementPlanningView

from packing_list_view import PackingListView
from tax_audit_view import TaxAuditView
from withholding_tax_view import WithholdingTaxView
from deposit_contract_view import DepositContractView
from reception_history_view import ReceptionHistoryView

class GestionAchatsWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion d'achats")
        self.window.geometry("1400x850")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1400) // 2
        y = (self.window.winfo_screenheight() - 850) // 2
        self.window.geometry(f"1400x850+{x}+{y}")
        
        self.window.geometry(f"1400x850+{x}+{y}")
        
        # Shortcuts
        self.window.bind("<F7>", lambda e: self.show_fiche_retour())
        
        # Load suppliers from database
        self.fournisseurs_data = []
        self.filtered_data = []
        self.load_fournisseurs_from_db()

        from table_styling import apply_global_style
        apply_global_style(self.window)

        self.create_layout()
        self.show_liste_fournisseurs()

    def create_layout(self):
        # === SIDEBAR ===
        self.sidebar_container = tk.Frame(self.window, bg="#f5f6fa", width=250)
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
        
        # Header "Gestion d'achats"
        tk.Label(self.sidebar, text="Gestion d'achats", font=("Segoe UI", 9, "bold"), 
                 bg="#f5f6fa", fg="#2c3e50", anchor="w", padx=10, pady=5).pack(fill="x")

        # Sidebar Sections (Data Structure for Expandable Menus)
        # Format: (Title, [Items])
        # Item Format: (Icon, Text, Command/SubItems, Badge)
        
        from feature_config import is_feature_enabled
        
        if is_feature_enabled("simplified_ui"):
            self.sidebar_sections = [
                ("Opération", [
                    ("👥", "Liste Fournisseurs", self.show_liste_fournisseurs),
                    ("📊", "État de crédit", self.show_etat_credit),
                ]),
                ("Règlements Fournisseur", [
                    ("📋", "Listes des règlements", self.show_liste_reglements),
                    ("➕", "Ajouter règlement", self.show_ajouter_reglement),
                    ("👤", "Extrait Fournisseur", self.open_extrait_popup),
                ]),
                ("Documents d'achat", [
                    ("⏳", "En attente de règlement", self.show_en_attente_reglement),
                    ("📄", "Bon de livraison", self.show_reception),
                    ("🗄️", "Historique B.L", self.show_reception_history),
                    ("🧾", "Facture", self.open_purchase_invoice),
                    ("📜", "Avoir", self.open_purchase_credit_note),
                    ("📑", "Tous les documents", self.show_tous_les_documents),
                ])
            ]
        else:
            self.sidebar_sections = [
                ("Opération", [
                    ("👥", "Liste Fournisseurs", self.show_liste_fournisseurs),
                    ("📊", "État de crédit", self.show_etat_credit),
                ]),
                ("Règlements Fournisseur", [
                    ("📋", "Listes des règlements", self.show_liste_reglements),
                    ("➕", "Ajouter règlement", self.show_ajouter_reglement),
                    ("☰", "Règlement / Documents", self.show_payment_linker),
                    ("👤", "Extrait Fournisseur", self.open_extrait_popup),
                ]),
                ("Documents d'achat", [
                    ("📥", "En attente de réception", self.show_en_attente_reception),
                    ("⏳", "En attente de règlement", self.show_en_attente_reglement),
                    ("📦", "Commandes", self.open_purchase_order),
                    ("📄", "Bon de livraison", self.show_reception),
                    ("🗄️", "Historique B.L", self.show_reception_history),
                    ("↩️", "Bon de retour", lambda: self.show_document_editor("Bon de Retour", "retour")),
                    ("🧾", "Facture", self.open_purchase_invoice),
                    ("📜", "Avoir (Création)", self.open_purchase_credit_note),
                    ("🗂️", "Historique Avoirs", self.show_avoir_history),
                    ("📑", "Tous les documents", self.show_tous_les_documents),
                ]),
                ("Impression & Rapports", [
                    ("⚖️", "Certificat de retenue", self.show_withholding_tax),
                    ("📊", "TAXE / Achats", self.show_tax_audit),
                ])
            ]
        
        for title, items in self.sidebar_sections:
            self.create_section(self.sidebar, title, items)

        # === RIGHT SIDEBAR (Audit/Actions) ===
        self.right_sidebar = tk.Frame(self.window, bg="#f5f6fa", width=120)
        self.right_sidebar.pack(side="right", fill="y")
        self.right_sidebar.pack_propagate(False)

        # === MAIN CONTENT (Auto-sizing scrollable container so tall touch forms never clip) ===
        self.main_content_wrap = tk.Frame(self.window, bg="white")
        self.main_content_wrap.pack(side="left", fill="both", expand=True)

        self._main_canvas = tk.Canvas(self.main_content_wrap, bg="white", highlightthickness=0, bd=0)
        self._main_vsb = ttk.Scrollbar(self.main_content_wrap, orient="vertical", command=self._main_canvas.yview)
        self._main_canvas.configure(yscrollcommand=self._main_vsb.set)

        self._main_canvas.pack(side="left", fill="both", expand=True)
        self._main_vsb.pack(side="right", fill="y")

        self.main_content = tk.Frame(self._main_canvas, bg="white")
        self._main_win_id = self._main_canvas.create_window((0, 0), window=self.main_content, anchor="nw")

        def _sync_main_scroll(_event=None):
            if not self._main_canvas.winfo_exists() or not self.main_content.winfo_exists():
                return
            self.main_content.update_idletasks()
            cw = self._main_canvas.winfo_width()
            ch = self._main_canvas.winfo_height()
            req_h = self.main_content.winfo_reqheight()
            target_h = max(ch, req_h)
            if cw > 10:
                self._main_canvas.itemconfigure(self._main_win_id, width=cw, height=target_h)
            self._main_canvas.configure(scrollregion=(0, 0, max(cw, 1), target_h))

        self._sync_main_scroll = _sync_main_scroll
        self.main_content.bind("<Configure>", _sync_main_scroll)
        self._main_canvas.bind("<Configure>", _sync_main_scroll)
        self.main_content.bind("<Map>", lambda _e: self.window.after_idle(_sync_main_scroll), add="+")

        def _on_main_wheel(e):
            if not self._main_canvas.winfo_exists():
                return
            if self.main_content.winfo_reqheight() <= self._main_canvas.winfo_height() + 4:
                return
            delta = -1 * int(e.delta / 120) if abs(e.delta) >= 120 else (-1 if e.delta > 0 else 1)
            self._main_canvas.yview_scroll(delta, "units")

        self._main_canvas.bind("<Enter>", lambda _e: self._main_canvas.bind_all("<MouseWheel>", _on_main_wheel))
        self._main_canvas.bind("<Leave>", lambda _e: self._main_canvas.unbind_all("<MouseWheel>"))

        # Status Bar
        self.statusbar = tk.Label(self.window, text="", bd=1, relief=tk.SUNKEN, anchor="w", bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 9))
        self.statusbar.pack(side="bottom", fill="x")
        self.setup_right_sidebar()

    def show_inline_message(self, message, is_error=True):
        color = "#e74c3c" if is_error else "#27ae60"
        self.statusbar.config(text=message, fg=color)
        self.window.after(3000, lambda: self.statusbar.config(text="") if self.statusbar.winfo_exists() else None)
        
    def setup_right_sidebar(self):
        # Clear any existing widgets
        for w in self.right_sidebar.winfo_children():
            w.destroy()

        # Action buttons relevant to Gestion d'Achats
        action_buttons = [
            ("➕\nAjouter\nRèglement",   "#27ae60", self.show_ajouter_reglement),
            ("📋\nListe\nRèglements",    "#3498db", self.show_liste_reglements),
            ("👤\nExtrait\nFournisseur", "#8e44ad", self.open_extrait_popup),
            ("🖨\nImprimer\nRelevé",     "#f39c12", lambda: self.print_liste_fournisseurs(getattr(self, 'tree', None))),
            ("⏳\nEn Attente",           "#e67e22", self.show_en_attente_reglement),
            ("📑\nTous les\nDocuments",  "#e74c3c", self.show_tous_les_documents),
        ]

        for text, color, command in action_buttons:
            btn = tk.Button(
                self.right_sidebar,
                text=text,
                bg=color, fg="white",
                font=("Segoe UI", 8, "bold"),
                relief="flat",
                cursor="hand2",
                wraplength=85,
                justify="center",
                pady=8,
                command=command
            )
            btn.pack(fill="x", padx=5, pady=4, ipady=4)
            btn.bind("<Enter>", lambda e, b=btn, c=color: b.config(bg=self._darken(c)))
            btn.bind("<Leave>", lambda e, b=btn, c=color: b.config(bg=c))

    def _darken(self, hex_color):
        """Return a slightly darker shade of a hex color for hover effect."""
        try:
            r = int(hex_color[1:3], 16)
            g = int(hex_color[3:5], 16)
            b = int(hex_color[5:7], 16)
            r = max(0, r - 25)
            g = max(0, g - 25)
            b = max(0, b - 25)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color


    def create_section(self, parent, title, items):
        # Section Header
        lbl = tk.Label(parent, text=title, font=("Segoe UI", 9, "bold"), 
                 bg="#f5f6fa", fg="#34495e", anchor="w", padx=10)
        lbl.pack(fill="x", pady=(10, 5))
        
        # Items logic
        for item in items:
            # Unpack based on length
            if len(item) == 4:
                icon, text, cmd, badge = item
                subitems = None
            elif len(item) == 3:
                icon, text, content = item
                if isinstance(content, list):
                    cmd = None
                    subitems = content
                    badge = None
                else:
                    cmd = content
                    subitems = None
                    badge = None
            else:
                 # Default fallback
                 icon = "•"
                 text = str(item)
                 cmd = None
                 subitems = None
                 badge = None

            # Wrapper for the item (Header + Submenu)
            wrapper = tk.Frame(parent, bg="#f5f6fa")
            wrapper.pack(fill="x")

            # Container for the button (Header)
            btn_frame = tk.Frame(wrapper, bg="#f5f6fa", cursor="hand2")
            btn_frame.pack(fill="x", pady=0)
            
            # Content Row
            row = tk.Frame(btn_frame, bg="#f5f6fa")
            row.pack(fill="x", padx=15, pady=4)
            
            # Badge logic (Counts)
            if badge:
                color = "red" if title == "Documents d'achat" and "réception" in text else "orange"
                tk.Label(row, text=str(badge), font=("Segoe UI", 7, "bold"), bg=color, fg="white", 
                         padx=4, pady=0).pack(side="left", padx=(0, 5))

            # Icon & Text
            item_lbl = tk.Label(row, text=f"{icon}  {text}", font=("Segoe UI", 9), 
                     bg="#f5f6fa", fg="#2c3e50", anchor="w")
            item_lbl.pack(side="left", fill="x", expand=True)

            # Dropdown arrow if submenu
            if subitems:
                arrow = tk.Label(row, text="▼", font=("Segoe UI", 8), bg="#f5f6fa", fg="#7f8c8d")
                arrow.pack(side="right")
            
            # Container for subitems (initially hidden, child of wrapper)
            sub_container = tk.Frame(wrapper, bg="#f5f6fa") 
            
            # Click Handler
            def on_click(e, c=cmd, s=subitems, sc=sub_container, a=arrow if subitems else None):
                if s:
                    # Toggle submenu
                    if sc.winfo_ismapped():
                        sc.pack_forget()
                        a.config(text="▼")
                    else:
                        sc.pack(fill="x", padx=(20, 0)) # Indentation
                        self.populate_submenu(sc, s)
                        a.config(text="▲")
                elif c:
                    if callable(c):
                        c()
            
            def on_enter(e, b=btn_frame, r=row):
                b.config(bg="#dfe6e9")
                r.config(bg="#dfe6e9")
                for child in r.winfo_children():
                    child.config(bg="#dfe6e9")
            
            def on_leave(e, b=btn_frame, r=row):
                x, y = b.winfo_pointerxy()
                target = b.winfo_containing(x, y)
                # Check if we are still within the button frame or its children
                if target not in [b, r] and target not in r.winfo_children():
                    b.config(bg="#f5f6fa")
                    r.config(bg="#f5f6fa")
                    for child in r.winfo_children():
                        child.config(bg="#f5f6fa")

            # Bind events
            for w in [btn_frame, row] + row.winfo_children():
                w.bind("<Button-1>", on_click)
                if not subitems: # Simple hover for links
                    w.bind("<Enter>", on_enter)
                    w.bind("<Leave>", on_leave)
                # Ensure no highlightthickness
                try: w.config(highlightthickness=0)
                except Exception as _err:
                    print(f"[WARN] gestion_achats.py:316: {_err}")

    def populate_submenu(self, parent, items):
        # Clear first
        for w in parent.winfo_children():
            w.destroy()
            
        for icon, text, cmd in items:
            sub_btn = tk.Frame(parent, bg="#f5f6fa", cursor="hand2")
            sub_btn.pack(fill="x", pady=1)
            
            # Hover
            sub_btn.bind("<Enter>", lambda e, f=sub_btn: f.config(bg="#e1e1e1"))
            sub_btn.bind("<Leave>", lambda e, f=sub_btn: f.config(bg="#f5f6fa"))
            
            lbl = tk.Label(sub_btn, text=f"{icon} {text}", font=("Segoe UI", 8), bg="#f5f6fa", fg="#34495e", anchor="w")
            lbl.pack(fill="x", padx=10, pady=3)
            
            lbl.bind("<Enter>", lambda e, f=sub_btn: f.config(bg="#e1e1e1"))
            lbl.bind("<Leave>", lambda e, f=sub_btn: f.config(bg="#f5f6fa"))
            
            if cmd and callable(cmd):
                sub_btn.bind("<Button-1>", lambda e, c=cmd: c())
                lbl.bind("<Button-1>", lambda e, c=cmd: c())

    def set_right_sidebar_visibility(self, visible):
        """Robustly set visibility and ensure correct layout packing"""
        self.right_sidebar.pack_forget()
        self.main_content_wrap.pack_forget()
        
        if visible:
            self.right_sidebar.pack(side="right", fill="y")
            
        self.main_content_wrap.pack(side="left", fill="both", expand=True)

    def show_liste_fournisseurs(self):
        """Visual Card-Based Supplier List"""
        self.clear_content()
        self.set_right_sidebar_visibility(False)
        
        # 1. Header & Search
        top_bar = tk.Frame(self.main_content, bg="white", pady=15, padx=20)
        top_bar.pack(fill="x")
        
        tk.Label(top_bar, text="👥 Mes Fournisseurs", font=("Segoe UI", 18, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        # Search Entry
        search_frame = tk.Frame(top_bar, bg="#f1f2f6", padx=10)
        search_frame.pack(side="right", padx=20)
        tk.Label(search_frame, text="🔍", bg="#f1f2f6").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.filter_fournisseurs_cards)
        tk.Entry(search_frame, width=35, textvariable=self.search_var, relief="flat", bg="#f1f2f6", font=("Segoe UI", 10)).pack(side="left", pady=5)

        # 2. Add New Button
        tk.Button(top_bar, text="Nouveau +", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", cursor="hand2", padx=15, command=lambda: self.open_fournisseur_popup("new")).pack(side="right")

        # 3. Scrollable Card Container
        self.card_canvas = tk.Canvas(self.main_content, bg="#f5f6fa", highlightthickness=0)
        self.card_scroll = ttk.Scrollbar(self.main_content, orient="vertical", command=self.card_canvas.yview)
        self.card_container = tk.Frame(self.card_canvas, bg="#f5f6fa")
        
        self.card_container.bind("<Configure>", lambda e: self.card_canvas.configure(scrollregion=self.card_canvas.bbox("all")))
        self.card_canvas.create_window((0, 0), window=self.card_container, anchor="nw", width=1100)
        self.card_canvas.configure(yscrollcommand=self.card_scroll.set)
        
        self.card_canvas.pack(side="left", fill="both", expand=True, padx=20, pady=10)
        self.card_scroll.pack(side="right", fill="y")

        self.refresh_fournisseur_cards()

    def refresh_fournisseur_cards(self):
        for w in self.card_container.winfo_children(): w.destroy()
        data = self.filtered_data if hasattr(self, 'filtered_data') and self.filtered_data else self.fournisseurs_data
        for i, row in enumerate(data):
            self.draw_supplier_card(i, row)

    def draw_supplier_card(self, index, data):
        r, c = index // 3, index % 3
        card = tk.Frame(self.card_container, bg="white", relief="solid", bd=1, width=340, height=180)
        card.grid(row=r, column=c, padx=15, pady=15)
        card.pack_propagate(False)
        
        header = tk.Frame(card, bg="white", pady=10, padx=10)
        header.pack(fill="x")
        
        name = data.get('raison', 'Nouveau Fournisseur')
        initials = "".join([w[0] for w in name.split()[:2]]).upper() if name else "?"
        
        tk.Label(header, text=initials, bg="#3498db", fg="white", font=("Segoe UI", 12, "bold"), width=3, height=1).pack(side="left")
        tk.Label(header, text=name, font=("Segoe UI", 11, "bold"), bg="white", fg="#2c3e50", wraplength=200, justify="left").pack(side="left", padx=10)
        
        body = tk.Frame(card, bg="white", padx=15)
        body.pack(fill="both", expand=True)
        
        contact = data.get('mobile') or data.get('tel') or "N/A"
        tk.Label(body, text=f"📞 {contact}", font=("Segoe UI", 9), bg="white", fg="#7f8c8d").pack(anchor="w")
        
        addr = data.get('adresse') or "N/A"
        tk.Label(body, text=f"📍 {addr}", font=("Segoe UI", 8), bg="white", fg="gray", wraplength=300, justify="left").pack(anchor="w", pady=2)
        
        footer = tk.Frame(card, bg="#f8f9fa", pady=8, padx=10)
        footer.pack(fill="x", side="bottom")
        
        # Balanced display
        solde_val = data.get('solde', "0.000")
        try:
            # Handle both "1,234.56" and "1.234.56" (from earlier bugs)
            if isinstance(solde_val, str):
                solde_clean = solde_val.replace(" ", "").replace(",", "")
                # If there were multiple dots from previous bugs (e.g. 1.000.500), 
                # we try to keep only the last one as decimal
                if solde_clean.count('.') > 1:
                    parts = solde_clean.split('.')
                    solde_clean = "".join(parts[:-1]) + "." + parts[-1]
                solde = float(solde_clean)
            else:
                solde = float(solde_val)
        except (ValueError, TypeError):
            solde = 0.0
            
        solde_col = "#c0392b" if solde > 0 else "#27ae60"
        tk.Label(footer, text=f"{solde:.3f} DT", font=("Segoe UI", 10, "bold"), bg="#f8f9fa", fg=solde_col).pack(side="left")
        
        actions = tk.Frame(footer, bg="#f8f9fa")
        actions.pack(side="right")
        
        tk.Button(actions, text="✏️", bg="#f8f9fa", relief="flat", 
                  command=lambda d=data: self.open_fournisseur_popup("edit", d)).pack(side="left", padx=2)
        tk.Button(actions, text="🗑️", bg="#f8f9fa", relief="flat", 
                  command=lambda d=data: self.delete_fournisseur_card(d)).pack(side="left", padx=2)

    def filter_fournisseurs_cards(self, *args):
        q = self.search_var.get().lower()
        self.filtered_data = [f for f in self.fournisseurs_data if q in f.get('raison', '').lower() or q in f.get('code', '').lower()]
        self.refresh_fournisseur_cards()

    def delete_fournisseur_card(self, data):
        name = data.get('raison', 'Inconnu')
        if messagebox.askyesno("Supprimer", f"Supprimer le fournisseur {name} ?", parent=self.window):
             conn = None
             try:
                 import sqlite3
                 from database import DB_NAME
                 conn = get_db_connection()
                 # Extract ID from code F001 -> 1
                 supplier_id = int(data.get('code', 'F000')[1:])
                 conn.execute("DELETE FROM fournisseurs WHERE id=?", (supplier_id,))
                 conn.commit()
                 conn.close()
                 self.load_fournisseurs_from_db()
                 self.refresh_fournisseur_cards()
             except Exception as e:
                 if conn:
                     try: conn.rollback()
                     except Exception: pass
                 messagebox.showerror("Erreur", f"Erreur lors de la suppression: {e}", parent=self.window)
             finally:
                 if conn:
                     try: conn.close()
                     except Exception: pass

    def load_fournisseurs_from_db(self):
        """Load suppliers from database"""
        import sqlite3
        from database import DB_NAME
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, matricule_fiscal, raison_sociale, mobile, tel, 
                       COALESCE(ville, adresse) as adresse, solde
                FROM fournisseurs
                ORDER BY raison_sociale
            """)
            
            self.fournisseurs_data = []
            for row in cursor.fetchall():
                self.fournisseurs_data.append({
                    "id": row[0],
                    "code": f"F{row[0]:03d}",  # Generate code from ID
                    "raison": row[2] or "Nouveau Fournisseur",
                    "mf": row[1] or "",
                    "mobile": row[3] or "",
                    "tel": row[4] or "",
                    "fax": "",
                    "email": "",
                    "adresse": row[5] or "",
                    "solde": row[6] if row[6] is not None else 0.0  # Keep as float/raw
                })
            
            conn.close()
            self.filtered_data = list(self.fournisseurs_data)
            
        except Exception as e:
            print(f"Error loading suppliers: {e}")
            self.fournisseurs_data = []
            self.filtered_data = []
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def refresh_fournisseur_table(self):
        # Clear
        for item in self.tree_fournisseurs.get_children():
            self.tree_fournisseurs.delete(item)
            
        # Insert
        for i, item in enumerate(self.filtered_data):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            values = (
                item.get("code", ""),
                item.get("raison", ""),
                item.get("mf", ""),
                item.get("mobile", ""),
                item.get("tel", ""),
                item.get("adresse", ""),
                item.get("solde", "")
            )
            self.tree_fournisseurs.insert("", "end", values=values, tags=(tag,))

    def filter_fournisseurs(self, *args):
        query = self.search_var.get().lower()
        if not query:
            self.filtered_data = list(self.fournisseurs_data)
        else:
            self.filtered_data = [
                d for d in self.fournisseurs_data 
                if query in d.get("code", "").lower() or query in d.get("raison", "").lower()
            ]
        self.refresh_fournisseur_table()

    def open_fournisseur_popup(self, mode="new", data=None):
        if mode == "edit":
            if data:
                # Direct data from Card View
                original_data = data
            elif hasattr(self, 'tree_fournisseurs'):
                selected = self.tree_fournisseurs.selection()
                if not selected:
                    self.show_inline_message("⚠️ Veuillez sélectionner un fournisseur à modifier")
                    return
                # Find data from Treeview
                item_vals = self.tree_fournisseurs.item(selected[0])['values']
                code = str(item_vals[0])
                original_data = next((d for d in self.fournisseurs_data if d.get("code") == code), None)
            else:
                return

            def save_handler(new_data):
                # UI REFRESH: The form handles its own saving via database.save_supplier
                self.load_fournisseurs_from_db()
                if hasattr(self, 'tree_fournisseurs'):
                    self.filter_fournisseurs()
                if hasattr(self, 'card_container') and self.card_container.winfo_exists():
                    self.refresh_fournisseur_cards()
            
            FournisseurForm(self.window, data=original_data, on_save=save_handler)
        else:
            def save_handler(new_data):
                # UI REFRESH: The form handles its own saving via database.save_supplier
                self.load_fournisseurs_from_db()
                if hasattr(self, 'tree_fournisseurs'):
                    self.filter_fournisseurs()
                if hasattr(self, 'card_container') and self.card_container.winfo_exists():
                    self.refresh_fournisseur_cards()
            
            FournisseurForm(self.window, on_save=save_handler)

    def delete_fournisseur(self):
        selected = self.tree_fournisseurs.selection()
        if not selected:
             self.show_inline_message("⚠️ Veuillez sélectionner un fournisseur à supprimer")
             return
             
        if messagebox.askyesno("Confirmation", "Voulez-vous vraiment supprimer ce fournisseur ?", parent=self.window):
            # ...
            item_vals = self.tree_fournisseurs.item(selected[0])['values']
            code = str(item_vals[0])
            # Delete from database
            from fournisseur_db import delete_fournisseur
            supplier_id = int(code[1:])  # F001 -> 1
            delete_fournisseur(supplier_id)
            self.load_fournisseurs_from_db()
            self.filter_fournisseurs()

    def print_liste_fournisseurs(self, source_tree):
        """Create a print preview popup for the suppliers list"""
        preview = tk.Toplevel(self.window)
        preview.title("Aperçu avant impression - Liste Fournisseurs")
        preview.geometry("1000x800")
        preview.configure(bg="white")
        
        # === Header with Logo Top Right ===
        header = tk.Frame(preview, bg="white", height=100)
        header.pack(fill="x", padx=20, pady=20)
        
        # Title Left
        tk.Label(header, text="Liste des Fournisseurs", font=("Segoe UI", 24, "bold"), 
                 bg="white", fg="#2c3e50").pack(side="left", anchor="nw")
        
        # Logo Right
        logo_frame = tk.Frame(header, bg="white")
        logo_frame.pack(side="right", anchor="ne")
        
        # Recreating the Datly Logo Style from Homepage
        # "C" Blue Box
        logo_box = tk.Label(logo_frame, text="C", font=("Segoe UI", 24, "bold"),
                           bg="#0984e3", fg="white", width=3, height=1)
        logo_box.pack(side="left", padx=(0, 10))
        
        # "DATLY SHOP" Text stack
        text_frame = tk.Frame(logo_frame, bg="white")
        text_frame.pack(side="left")
        tk.Label(text_frame, text="DATLY SHOP", font=("Segoe UI", 16, "bold"),
                 bg="white", fg="#0c2340").pack(anchor="w")
        tk.Label(text_frame, text="Gestion Commerciale", font=("Segoe UI", 10),
                 bg="white", fg="#7f8c8d").pack(anchor="w")
        
        # === Meta Info ===
        meta = tk.Frame(preview, bg="white")
        meta.pack(fill="x", padx=20, pady=(0, 20))
        from datetime import datetime
        date_str = datetime.now().strftime("%d/%m/%Y %H:%M")
        tk.Label(meta, text=f"Imprimé le: {date_str}", font=("Segoe UI", 10), bg="white").pack(anchor="w")

        # === Table Content ===
        # We start a new Treeview for printing or just a clean grid
        # Treeview is easier to make look like the screen
        content_frame = tk.Frame(preview, bg="white")
        content_frame.pack(fill="both", expand=True, padx=20)
        
        # Table
        cols = ("Code", "Raison Sociale", "Matricule Fiscale", "Mobile", "Ville", "Solde")
        
        # Use styled table helper
        col_widths_list = [80, 300, 150, 120, 120, 120]
        tree, vsb, hsb, container = create_styled_table(content_frame, cols, col_widths_list, height=20)
        container.pack(fill="both", expand=True)
        
        # Custom Headings configuration
        for c, w in zip(cols, col_widths_list):
            tree.heading(c, text=c)
            tree.column(c, width=w) # Wider for print
            tree.column(c, anchor="center" if c not in ["Raison Sociale", "Ville"] else "w")
        
        # Copy data from source tree
        for item in source_tree.get_children():
            vals = source_tree.item(item)['values']
            # Only copy the relevant columns for the print view
            # Original: ("Code", "Raison Sociale", "Matricule Fiscale", "Mobile", "Téléphone", "Ville/Adresse", "Solde")
            # Print:    ("Code", "Raison Sociale", "Matricule Fiscale", "Mobile", "Ville", "Solde")
            # Need to map vals[0], vals[1], vals[2], vals[3], vals[5], vals[6]
            mapped_vals = (vals[0], vals[1], vals[2], vals[3], vals[5], vals[6])
            tree.insert("", "end", values=mapped_vals)
            
        # === Print Actions ===
        actions = tk.Frame(preview, bg="#ecf0f1", height=50)
        actions.pack(fill="x", side="bottom")
        
        tk.Button(actions, text="Imprimer (Système) 🖨️", bg="#0984e3", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", padx=20, pady=5, command=preview.destroy).pack(side="right", padx=20, pady=10)
        tk.Button(actions, text="Fermer", bg="#bdc3c7", fg="black", 
                  relief="flat", padx=20, pady=5, command=preview.destroy).pack(side="right", padx=10, pady=10)

    def show_tous_les_documents(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        # Professional Archive View (Central Document Repository)
        ArchiveDocumentsView(self.main_content)








    def show_bon_livraison(self):
        self.clear_content()
        
        # --- Tab Bar ---
        tab_frame = tk.Frame(self.main_content, bg="#ecf0f1", height=30)
        tab_frame.pack(fill="x")
        tk.Label(tab_frame, text="Bon de livraison ✕", font=("Segoe UI", 9), bg="white", 
                 padx=10, pady=5, relief="solid", bd=1).pack(side="left")
        
        body = tk.Frame(self.main_content, bg="white")
        body.pack(fill="both", expand=True, padx=10, pady=10)
        
        # --- Header Section ---
        header = tk.Frame(body, bg="white")
        header.pack(fill="x", pady=5)
        
        # Logo/Icon
        tk.Label(header, text="🔶", font=("Segoe UI", 16), bg="white").pack(side="left", padx=5)
        tk.Label(header, text="Bon de livraison", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left", padx=5)
        
        # Fields
        fields = [
            ("Numero:", "1", 5),
            ("Date:", "24/06/2021", 12),
            ("Statut:", "Confirmé", 15),
            ("Fournisseur:", "JAMLI MOBILE", 30),
        ]
        
        for label, val, width in fields:
            f = tk.Frame(header, bg="white")
            f.pack(side="left", padx=10)
            tk.Label(f, text=label, bg="white", font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
            if label == "Statut:":
                e = ttk.Combobox(f, values=["Confirmé", "Brouillon"], width=width)
                e.set(val)
                e.pack()
            elif label == "Fournisseur:":
                row = tk.Frame(f, bg="white")
                row.pack()
                f_ent = tk.Entry(row, width=width)
                f_ent.pack(side="left")
                def _pick_fourn(entry=f_ent):
                    from tkinter import simpledialog
                    val = simpledialog.askstring("Fournisseur", "Nom du fournisseur :", initialvalue=entry.get(), parent=self.window)
                    if val is not None:
                        entry.delete(0, "end"); entry.insert(0, val.strip())
                tk.Button(row, text="👤", bg="#0984e3", fg="white", relief="flat", command=_pick_fourn).pack(side="left")
            else:
                tk.Entry(f, width=width).pack()
                if val: 
                    # simple insert for entry
                    pass
        
        # Solde (Yellow)
        solde_frame = tk.Frame(header, bg="white")
        solde_frame.pack(side="left", padx=10)
        tk.Label(solde_frame, text="Solde", bg="white", font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
        tk.Label(solde_frame, text="0,000", bg="#f1c40f", font=("Segoe UI", 10, "bold"), width=15, anchor="e").pack()
        
        # Sub-Header Checkboxes
        sub_header = tk.Frame(body, bg="white")
        sub_header.pack(fill="x", pady=(0, 10))
        tk.Checkbutton(sub_header, text="Remise sur tout les articles", bg="white", font=("Segoe UI", 8)).pack(side="left", padx=20)
        tk.Checkbutton(sub_header, text="Chercher Prix par Fournisseur ,Dernier document", bg="white", font=("Segoe UI", 8)).pack(side="left", padx=20)

        # --- Article Input Row ---
        input_row = tk.Frame(body, bg="white")
        input_row.pack(fill="x", pady=5)
        
        inputs = [
            ("Ref/ Cb", 10), ("Désignation", 30), ("Sac/Cart", 8), ("Qté:", 8),
            ("Prix H.TAX", 10), ("TVA", 5), ("Remise(%)", 8), ("Prix TTC", 10)
        ]
        
        for label, w in inputs:
            f = tk.Frame(input_row, bg="white")
            f.pack(side="left", padx=1, fill="x", expand=True if label=="Désignation" else False)
            tk.Label(f, text=label, bg="white", font=("Segoe UI", 8), anchor="w").pack(fill="x")
            tk.Entry(f, width=w).pack(fill="x")

        # --- Main Table ---
        cols = ("Sel", "Code", "Désignation", "Qnt", "Pix U.HT", "R(%)", "TVA", "Total HT", "Prix UTC", "Total TTC")
        col_widths_list = [30, 80, 300, 60, 80, 50, 50, 80, 80, 80]
        tree, vsb, hsb, container = create_styled_table(body, cols, col_widths_list, height=10)
        container.pack(fill="both", expand=True, pady=5)
        
        # Custom Headings and Anchors
        tree.heading("Sel", text="✔")
        for c in ["Sel", "Code", "Qnt", "Pix U.HT", "R(%)", "TVA", "Total HT", "Prix UTC", "Total TTC"]:
             tree.column(c, anchor="center")

        # --- Action Bar (Above Tabs) ---
        action_bar = tk.Frame(body, bg="#ecf0f1", height=35)
        action_bar.pack(fill="x", pady=5)
        
        tk.Label(action_bar, text="Recherche F1", bg="#ecf0f1").pack(side="left", padx=5)
        bl_search_ent = tk.Entry(action_bar, width=15)
        bl_search_ent.pack(side="left", padx=2)
        def _search_bl_tree():
            q = bl_search_ent.get().strip().lower()
            for iid in tree.get_children():
                if q and q in " ".join(str(x).lower() for x in tree.item(iid, "values")):
                    tree.selection_set(iid); tree.see(iid); break
        tk.Button(action_bar, text="🔍", relief="flat", command=_search_bl_tree).pack(side="left", padx=1)
        
        
        tk.Button(action_bar, text="Nv Article +", bg="#bdc3c7", relief="flat",
                 command=self.open_article_editor).pack(side="left", padx=10)
        tk.Button(action_bar, text="Pointage 👁", bg="#ffeaa7", relief="flat",
                  command=lambda: messagebox.showinfo("Pointage", f"{len(tree.get_children())} ligne(s) dans le document.", parent=self.window)).pack(side="left", padx=10)
        
        tk.Label(action_bar, text="Remise Globale %", bg="#ecf0f1").pack(side="left", padx=10)
        tk.Entry(action_bar, width=8).pack(side="left")
        
        # Right Actions
        def delete_selected_line():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Sélection", "Veuillez sélectionner une ligne à supprimer.", parent=self.window)
                return
            
            # Get item name (Désignation is column 2)
            vals = tree.item(sel[0], "values")
            if messagebox.askyesno("Supprimer Ligne", f"Voulez-vous supprimer l'article '{vals[2]}' de ce document ?", parent=self.window):
                for item in sel:
                    tree.delete(item)
                # Note: Any total update function should be called here if it exists

        tk.Button(action_bar, text="Supprimer Ligne 🗑", bg="#c0392b", fg="white", relief="flat",
                  command=delete_selected_line).pack(side="right", padx=1)
        tk.Button(action_bar, text="Editer Fiche Article ✏", bg="#ffeaa7", relief="flat",
                  command=self.open_article_editor).pack(side="right", padx=1)
        def _edit_bl_line():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Sélection", "Veuillez sélectionner une ligne à éditer.", parent=self.window)
                return
            from tkinter import simpledialog
            vals = list(tree.item(sel[0], "values"))
            new_q = simpledialog.askstring("Modifier Quantité", f"Nouvelle quantité pour {vals[2]} :", initialvalue=str(vals[3]), parent=self.window)
            if new_q is not None and new_q.strip():
                vals[3] = new_q.strip()
                tree.item(sel[0], values=vals)
        tk.Button(action_bar, text="Editer Ligne ✏", bg="#ecf0f1", relief="flat", command=_edit_bl_line).pack(side="right", padx=1)

        # --- Bottom Tabs Area ---
        bottom_frame = tk.Frame(body, bg="white")
        bottom_frame.pack(fill="x", pady=5, side="bottom")
        
        # Tabs headers
        tabs_header = tk.Frame(bottom_frame, bg="white")
        tabs_header.pack(fill="x")
        
        tabs = ["Totaux", "Tax", "Compléments", "Règlements", "Transfert / Comptabilité"]
        for t in tabs:
            bg = "#ecf0f1" if t == "Totaux" else "white"
            tk.Label(tabs_header, text=t, bg=bg, padx=10, pady=5,  relief="solid", bd=1).pack(side="left", padx=1)

        # Tabs Content (Totaux)
        tab_content = tk.Frame(bottom_frame, bg="#ecf0f1", relief="solid", bd=1)
        tab_content.pack(fill="x", expand=True)
        
        # Left Side (Details)
        left = tk.Frame(tab_content, bg="#ecf0f1")
        left.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        
        # Grid of Totals
        # Col 1
        labels_1 = ["Total H.T", "Total Remise", "Total H.T Net", "Total Taxe (TVA)"]
        for i, l in enumerate(labels_1):
            tk.Label(left, text=l, bg="#ecf0f1", anchor="w").grid(row=i, column=0, sticky="w", pady=2)
            tk.Entry(left, width=15).grid(row=i, column=1, padx=5, pady=2)
            
        # Col 2
        tk.Label(left, text="Total TTC", bg="#ecf0f1", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", padx=10)
        tk.Entry(left, width=15).grid(row=0, column=3, pady=2)
        
        tk.Label(left, text="ESCOMTPE REM SUR BASE TTC", bg="#ecf0f1", font=("Segoe UI", 7)).grid(row=1, column=2, sticky="w", padx=10)
        
        tk.Label(left, text="Rem / Escom %", bg="#ecf0f1").grid(row=2, column=2, sticky="w", padx=10)
        tk.Entry(left, width=15).grid(row=2, column=3, pady=2)
        
        tk.Label(left, text="Mnt Rem / Escom", bg="#ecf0f1").grid(row=3, column=2, sticky="w", padx=10)
        tk.Entry(left, width=15).grid(row=3, column=3, pady=2)
        
        tk.Label(left, text="Net à payer", bg="#ecf0f1", fg="#0984e3", font=("Segoe UI", 9, "bold")).grid(row=4, column=2, sticky="w", padx=10)
        tk.Label(left, text="0.000", bg="#fff176", width=15, font=("Segoe UI", 9, "bold")).grid(row=4, column=3, pady=2)

        # Col 3 (Checkboxes)
        col3 = tk.Frame(left, bg="#ecf0f1")
        col3.grid(row=0, column=4, rowspan=5, padx=20, sticky="n")
        
        tk.Checkbutton(col3, text="CERTIFICAT DE RETENUE D'IMPOTS", bg="#ecf0f1", font=("Segoe UI", 7)).pack(anchor="w")
        tk.Checkbutton(col3, text="BASE DE R.S AVEC TIMBRE FISCAL", bg="#ecf0f1", font=("Segoe UI", 7)).pack(anchor="w")
        
        tk.Label(col3, text="Base de Retnue", bg="#ecf0f1", font=("Segoe UI", 8)).pack(anchor="w", pady=(5,0))
        tk.Entry(col3, width=15).pack(anchor="w")
        
        tk.Label(col3, text="Taux de Retenue", bg="#ecf0f1", font=("Segoe UI", 8)).pack(anchor="w", pady=(5,0))
        tk.Entry(col3, width=15).pack(anchor="w")

        # Right Side (Buttons)
        right = tk.Frame(tab_content, bg="#ecf0f1")
        right.pack(side="right", fill="y", padx=10, pady=10)
        
        tk.Checkbutton(right, text="Avec Règlement", bg="#b2bec3").pack(fill="x", pady=1)
        tk.Checkbutton(right, text="A comptabilité", bg="#b2bec3").pack(fill="x", pady=1)
        
        tk.Label(right, text="Date d'échéance", bg="#ecf0f1", font=("Segoe UI", 8)).pack(anchor="w", pady=(5,0))
        tk.Entry(right, width=15).pack(fill="x")
        
        tk.Label(right, text="Alerte avant (jours)", bg="#ecf0f1", font=("Segoe UI", 8)).pack(anchor="w", pady=(5,0))
        tk.Entry(right, width=15).pack(fill="x")
        
        # Action Buttons (Touch-sized Datly palette)
        tk.Button(right, text="Enregistrer +", bg="#2563eb", fg="white", relief="flat", font=("Segoe UI", 10, "bold"),
                  pady=8, cursor="hand2", command=lambda: self.save_bon_livraison(tree)).pack(fill="x", pady=(10, 4))
        tk.Button(right, text="Régler", bg="#f1f5f9", fg="#1e293b", relief="flat", font=("Segoe UI", 10),
                  pady=7, cursor="hand2", command=self.open_reglement_bon_livraison_popup).pack(fill="x", pady=2)
        tk.Button(right, text="Imprimer", bg="#f1f5f9", fg="#1e293b", relief="flat", font=("Segoe UI", 10),
                  pady=7, cursor="hand2").pack(fill="x", pady=2)
        tk.Button(right, text="Imprimer Sans Prix", bg="#f1f5f9", fg="#1e293b", relief="flat", font=("Segoe UI", 9),
                  pady=7, cursor="hand2").pack(fill="x", pady=2)
        tk.Button(right, text="Tickets de prix", bg="#f1f5f9", fg="#1e293b", relief="flat", font=("Segoe UI", 10),
                  pady=7, cursor="hand2", command=lambda: self.open_labels_from_tree(tree)).pack(fill="x", pady=2)

    def show_ajouter_reglement(self):
        self.clear_content()
        self.set_right_sidebar_visibility(False)
        import sqlite3
        from database import DB_NAME

        # Tabs Header
        tab_frame = tk.Frame(self.main_content, bg="white", height=30)
        tab_frame.pack(fill="x")
        tk.Label(tab_frame, text="Tous les documents ✕", font=("Segoe UI", 9), bg="#bdc3c7", fg="white",
                 padx=10, pady=5, relief="solid", bd=1).pack(side="left")
        tk.Label(tab_frame, text="Ajouter Règlement ✕", font=("Segoe UI", 9), bg="white",
                 padx=10, pady=5, relief="solid", bd=1).pack(side="left")

        # Split Pane (Left Form, Right History)
        paned = tk.PanedWindow(self.main_content, orient="horizontal", bg="white", sashwidth=5)
        paned.pack(fill="both", expand=True, padx=5, pady=5)

        # ============================================================
        # ===== LEFT PANE ============================================
        # ============================================================
        left_frame = tk.Frame(paned, bg="white", width=400)
        paned.add(left_frame)

        # ── Fournisseur / Solde ──────────────────────────────────────
        tk.Label(left_frame, text="Fournisseur/Solde", font=("Segoe UI", 8, "bold"),
                 bg="white", anchor="w").pack(fill="x", padx=5)

        f_row = tk.Frame(left_frame, bg="white")
        f_row.pack(fill="x", padx=5)

        # Load real suppliers
        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("SELECT raison_sociale, COALESCE(solde,0) FROM fournisseurs ORDER BY raison_sociale")
            supplier_rows = c.fetchall()
            conn.close()
            supplier_names = [r[0] for r in supplier_rows]
            supplier_soldes = {r[0]: r[1] for r in supplier_rows}
        except Exception:
            supplier_names = []
            supplier_soldes = {}
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        f_cb = ttk.Combobox(f_row, values=supplier_names, font=("Segoe UI", 10), state="normal")
        f_cb.set("")
        f_cb.pack(side="left", fill="x", expand=True)

        lbl_solde = tk.Entry(left_frame, font=("Segoe UI", 14, "bold"), bg="#ecf0f1",
                             relief="flat", state="readonly")
        lbl_solde.pack(fill="x", padx=5, pady=2)

        # ── Purple Buttons ───────────────────────────────────────────
        btn_row = tk.Frame(left_frame, bg="white")
        btn_row.pack(fill="x", padx=5, pady=3)

        def open_releve():
            supplier = f_cb.get()
            if supplier:
                self.open_extrait_popup(supplier_name=supplier)

        tk.Button(btn_row, text="Relevé d'Achats", bg="#f1f5f9", fg="#1e293b",
                  relief="flat", font=("Segoe UI", 9, "bold"), pady=7, cursor="hand2",
                  command=open_releve).pack(side="left", padx=2, fill="x", expand=True)
        tk.Button(btn_row, text="Extrait", bg="#f1f5f9", fg="#1e293b",
                  relief="flat", font=("Segoe UI", 9, "bold"), pady=7, cursor="hand2",
                  command=open_releve).pack(side="right", padx=2, fill="x", expand=True)

        # ── Règlement Form ───────────────────────────────────────────
        tk.Label(left_frame, text="Règlement sur compte Fournisseur",
                 bg="#dff9fb", font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=5, pady=(8, 3))

        pay_type = ttk.Combobox(left_frame, values=[
            "ESPECE",
            "CHEQUE",
            "VIREMENT",
            "CREDIT",
        ], state="readonly", font=("Segoe UI", 10))
        pay_type.set("ESPECE")
        pay_type.pack(fill="x", padx=5)

        tk.Label(left_frame, text="Montant", bg="white", font=("Segoe UI", 8)).pack(anchor="w", padx=5)
        ent_montant = tk.Entry(left_frame, font=("Segoe UI", 10))
        ent_montant.pack(fill="x", padx=5)

        tk.Label(left_frame, text="Date", bg="white", font=("Segoe UI", 8)).pack(anchor="w", padx=5)
        try:
            import tkcalendar
            ent_date_reg = tkcalendar.DateEntry(left_frame, font=("Segoe UI", 10),
                                                date_pattern='yyyy-mm-dd')
        except Exception:
            ent_date_reg = tk.Entry(left_frame, font=("Segoe UI", 10))
            ent_date_reg.insert(0, datetime.now().strftime("%Y-%m-%d"))
        ent_date_reg.pack(fill="x", padx=5)

        tk.Label(left_frame, text="Notice", bg="white", font=("Segoe UI", 8)).pack(anchor="w", padx=5)
        ent_notice = tk.Entry(left_frame, font=("Segoe UI", 10))
        ent_notice.pack(fill="x", padx=5)

        tk.Label(left_frame, text="Si chèque — Numéro:", bg="white",
                 fg="#7f8c8d", font=("Segoe UI", 8)).pack(anchor="w", padx=5, pady=(6, 0))
        ent_cheque = tk.Entry(left_frame, bg="#bdc3c7")
        ent_cheque.pack(fill="x", padx=5)

        # ── Document (Crédit) ────────────────────────────────────────
        tk.Label(left_frame, text="Document (Crédit)", fg="#0984e3", bg="white",
                 font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=5, pady=(10, 2))

        cols_cred = ("Date", "Référence", "Montant Dû")
        tree_cred = ttk.Treeview(left_frame, columns=cols_cred, show="headings", height=5)
        tree_cred.heading("Date", text="Date"); tree_cred.column("Date", width=80)
        tree_cred.heading("Référence", text="Référence"); tree_cred.column("Référence", width=130)
        tree_cred.heading("Montant Dû", text="Montant Dû"); tree_cred.column("Montant Dû", width=90, anchor="e")
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree_cred)
        tree_cred.pack(fill="both", expand=True, padx=5)

        lbl_total_sel = tk.Label(left_frame, text="Total Sélection: 0.000", font=("Segoe UI", 8, "bold"),
                                 bg="white", fg="#2c3e50", anchor="e")
        lbl_total_sel.pack(fill="x", padx=10, pady=2)

        # ============================================================
        # ===== RIGHT PANE ===========================================
        # ============================================================
        right_frame = tk.Frame(paned, bg="white")
        paned.add(right_frame)

        # Top Tabs
        rt_tabs = tk.Frame(right_frame, bg="white")
        rt_tabs.pack(fill="x")
        tk.Label(rt_tabs, text="Historiques des paiements", bg="#ecf0f1",
                 padx=10, pady=5, relief="solid", bd=1).pack(side="left")

        # Filter Bar with real DateEntry
        filter_bar = tk.Frame(right_frame, bg="#ecf0f1", pady=4)
        filter_bar.pack(fill="x")

        try:
            import tkcalendar as tc2
            ent_df = tc2.DateEntry(filter_bar, width=11, background="darkblue",
                                   foreground="white", borderwidth=2, date_pattern="dd/mm/yyyy")
            ent_df.set_date(datetime.now().replace(day=1))
            ent_df.pack(side="left", padx=5)
            ent_dt = tc2.DateEntry(filter_bar, width=11, background="darkblue",
                                   foreground="white", borderwidth=2, date_pattern="dd/mm/yyyy")
            ent_dt.pack(side="left", padx=5)
        except Exception:
            ent_df = tk.Entry(filter_bar, width=11)
            ent_df.insert(0, "2026-01-01"); ent_df.pack(side="left", padx=5)
            ent_dt = tk.Entry(filter_bar, width=11)
            ent_dt.insert(0, datetime.now().strftime("%Y-%m-%d")); ent_dt.pack(side="left", padx=5)

        # ── Main history table ───────────────────────────────────────
        cols_hist = ("ID", "Date", "Heure", "Règlement", "Montant", "Notice", "Référence", "JUSTIF.")
        hist_table_outer = tk.Frame(right_frame, bg="white")
        hist_table_outer.pack(fill="both", expand=True, padx=(5, 0))

        tree_hist = ttk.Treeview(hist_table_outer, columns=cols_hist, show="headings", height=15)
        widths_hist = [50, 90, 70, 90, 90, 160, 130, 70]
        for col, w in zip(cols_hist, widths_hist):
            tree_hist.heading(col, text=col)
            tree_hist.column(col, width=w, anchor="e" if col == "Montant" else "w")
        apply_zebra_tags(tree_hist)
        hist_scroll = ttk.Scrollbar(hist_table_outer, orient="vertical", command=tree_hist.yview)
        tree_hist.configure(yscrollcommand=hist_scroll.set)
        tree_hist.pack(side="left", fill="both", expand=True)
        hist_scroll.pack(side="left", fill="y")

        def remove_hist_cross():
            sel = tree_hist.selection()
            if not sel: return
            do_delete()

        btn_del_hist = tk.Button(hist_table_outer, text="✖", bg="#c0392b", fg="white", font=("Segoe UI", 12, "bold"), 
                                command=remove_hist_cross, width=3, relief="flat")
        btn_del_hist.pack(side="right", fill="y", padx=(5, 0))

        # Sum footer
        sum_row = tk.Frame(right_frame, bg="white")
        sum_row.pack(fill="x", pady=3, padx=5)
        tk.Label(sum_row, text="Somme", font=("Segoe UI", 9, "bold"), bg="white").pack(side="left", padx=10)
        lbl_somme = tk.Label(sum_row, text="0.000", font=("Segoe UI", 9, "bold"),
                             bg="white", fg="#c0392b")
        lbl_somme.pack(side="right", padx=20)

        # Legend
        legend = tk.Frame(right_frame, bg="white")
        legend.pack(fill="x", pady=3)
        for txt, col in [("En attente", "white"), ("En remise", "#b2bec3"),
                         ("Sous Préavis", "#b8e994"), ("Impayé", "#e74c3c")]:
            tk.Label(legend, text="   ", bg=col, relief="solid", bd=1).pack(side="left", padx=2)
            tk.Label(legend, text=txt, bg="white", font=("Segoe UI", 8)).pack(side="left", padx=(0, 8))

        # Bottom Actions
        actions_row = tk.Frame(right_frame, bg="white")
        actions_row.pack(fill="x", pady=3)

        # ============================================================
        # ===== DATA LOADING FUNCTIONS ===============================
        # ============================================================

        def load_solde_and_credit(event=None):
            """Update solde and Document Crédit table when supplier changes."""
            name = f_cb.get()
            # Refresh solde from DB (in case it changed)
            conn2 = None
            try:
                conn2 = get_db_connection()
                c2 = conn2.cursor()
                c2.execute("SELECT COALESCE(solde,0) FROM fournisseurs WHERE raison_sociale=?", (name,))
                row = c2.fetchone()
                conn2.close()
                solde_val = row[0] if row else 0.0
            except Exception:
                solde_val = supplier_soldes.get(name, 0.0)
            finally:
                if conn2:
                    try: conn2.close()
                    except Exception: pass

            lbl_solde.configure(state="normal")
            lbl_solde.delete(0, tk.END)
            lbl_solde.insert(0, f"{solde_val:.3f}")
            lbl_solde.configure(state="readonly")

            # Load pending docs (Crédit)
            for item in tree_cred.get_children():
                tree_cred.delete(item)
            conn3 = None
            try:
                conn3 = get_db_connection()
                c3 = conn3.cursor()
                c3.execute("""
                    SELECT COALESCE(doc_date,''), reference,
                           total_ttc - COALESCE(amount_paid,0),
                           doc_type
                    FROM purchase_documents
                    WHERE supplier_name=? AND status != 'Payé'
                    ORDER BY doc_date DESC
                """, (name,))
                docs = c3.fetchall()
                conn3.close()
                for i, d in enumerate(docs):
                    # If it's an Avoir, it's a negative debt (credit to us)
                    # We negate the value so the SUM of the list matches the SOLDE
                    due_amt = d[2]
                    if d[3] and 'avoir' in d[3].lower():
                        due_amt = -abs(due_amt)
                    
                    tag = "evenrow" if i % 2 == 0 else "oddrow"
                    # We can use a special tag for negative values to color them red/green
                    if due_amt < 0:
                        tag = "avoir_row"
                    
                    tree_cred.insert("", "end",
                                     values=(d[0], d[1], f"{due_amt:.3f}"),
                                     tags=(tag,))
                
                # Apply color styling for Avoir rows
                tree_cred.tag_configure("avoir_row", foreground="#27ae60", background="#f1f9f1")
            except Exception as e:
                if conn3:
                    try: conn3.rollback()
                    except Exception: pass
                print(f"load_credit error: {e}")
            finally:
                if conn3:
                    try: conn3.close()
                    except Exception: pass

            load_history()

        def load_history(*args):
            """Load payment history for selected supplier filtered by date."""
            name = f_cb.get()
            for item in tree_hist.get_children():
                tree_hist.delete(item)
            lbl_somme.config(text="0.000")

            if not name:
                return
            conn4 = None
            try:
                # Get date range
                try:
                    df = ent_df.get_date().strftime("%Y-%m-%d") \
                        if hasattr(ent_df, "get_date") else ent_df.get()
                    dt = ent_dt.get_date().strftime("%Y-%m-%d") \
                        if hasattr(ent_dt, "get_date") else ent_dt.get()
                except Exception:
                    df = "2000-01-01"
                    dt = datetime.now().strftime("%Y-%m-%d")

                conn4 = get_db_connection()
                c4 = conn4.cursor()
                c4.execute("""
                    SELECT id, date,
                           COALESCE(payment_method,'ESPECE'),
                           COALESCE(amount,0),
                           COALESCE(description,''),
                           COALESCE(reference,'')
                    FROM caisse
                    WHERE partner = ? COLLATE NOCASE
                      AND type = 'expense'
                      AND date BETWEEN ? AND ?
                    ORDER BY date DESC
                """, (name, df, dt))
                rows4 = c4.fetchall()
                conn4.close()

                total = 0.0
                for i, r in enumerate(rows4):
                    rid, rdate, rmode, ramt, rdesc, rref = r
                    total += float(ramt)
                    # Extract heure from description if available
                    heure = ""
                    tag = "evenrow" if i % 2 == 0 else "oddrow"
                    tree_hist.insert("", "end", values=(
                        rid, rdate, heure, rmode,
                        f"{float(ramt):.3f}", rdesc, rref, ""
                    ), tags=(tag,))

                lbl_somme.config(text=f"{total:.3f}")

            except Exception as e:
                if conn4:
                    try: conn4.rollback()
                    except Exception: pass
                print(f"load_history error: {e}")
            finally:
                if conn4:
                    try: conn4.close()
                    except Exception: pass

        def do_save_reglement():
            """Save payment to DB and refresh."""
            supplier = f_cb.get()
            if not supplier:
                messagebox.showwarning("Erreur", "Sélectionnez un fournisseur.", parent=self.window)
                return
            mode = pay_type.get()
            try:
                montant_str = ent_montant.get().replace(",", ".")
                montant = float(montant_str)
            except Exception:
                messagebox.showwarning("Erreur", "Montant invalide.", parent=self.window)
                return
            if montant <= 0:
                messagebox.showwarning("Erreur", "Montant doit être positif.", parent=self.window)
                return
            try:
                date_val = ent_date_reg.get_date().strftime("%Y-%m-%d") \
                    if hasattr(ent_date_reg, "get_date") else ent_date_reg.get()
            except Exception:
                date_val = datetime.now().strftime("%Y-%m-%d")
            notice = ent_notice.get()
            ref_ch = ent_cheque.get() if mode == "CHEQUE" else ""
            
            # Check for document selection in tree_cred
            selected_docs = tree_cred.selection()
            
            conn5 = None
            try:
                conn5 = get_db_connection()
                c5 = conn5.cursor()
                
                # 1. Distribute payment to purchase_documents
                remaining_montant = montant
                docs_to_pay = []
                
                if selected_docs:
                    for item_id in selected_docs:
                        v = tree_cred.item(item_id, 'values')
                        docs_to_pay.append(v[1]) # doc_ref
                else:
                    # Auto-apply to oldest unpaid documents (FIFO) — exclude credit notes (Avoir) and cancelled docs
                    c5.execute("""
                        SELECT reference 
                        FROM purchase_documents 
                        WHERE supplier_name=? AND status NOT IN ('Payé', 'Annulé')
                          AND LOWER(COALESCE(doc_type, '')) NOT LIKE '%avoir%'
                        ORDER BY doc_date ASC
                    """, (supplier,))
                    docs_to_pay = [row[0] for row in c5.fetchall()]

                for doc_ref in docs_to_pay:
                    if remaining_montant <= 0: break
                    
                    # Get full total and current paid
                    c5.execute("SELECT id, total_ttc, COALESCE(amount_paid,0) FROM purchase_documents WHERE reference=?", (doc_ref,))
                    d_info = c5.fetchone()
                    if d_info:
                        d_id, d_total, d_paid = d_info
                        d_due = d_total - d_paid
                        
                        if d_due > 0:
                            pay_now = min(remaining_montant, d_due)
                            new_paid = d_paid + pay_now
                            remaining_montant -= pay_now
                            
                            # If fully paid, change status to 'Payé'
                            new_status = 'Payé' if new_paid >= d_total - 0.001 else 'Validé'
                            
                            c5.execute("""
                                UPDATE purchase_documents 
                                SET amount_paid = ?, amount_remaining = total_ttc - ?, status = ?
                                WHERE id = ?
                            """, (new_paid, new_paid, new_status, d_id))

                # 2. Insert main payment into caisse
                c5.execute("""
                    INSERT INTO caisse (date, type, description, amount, payment_method, partner, reference)
                    VALUES (?, 'expense', ?, ?, ?, ?, ?)
                """, (date_val,
                      f"Règlement Fourn. {supplier} - {notice}",
                      montant, mode, supplier, ref_ch))
                
                # 3. Update overall supplier balance (solde)
                c5.execute("""
                    UPDATE fournisseurs
                    SET solde = COALESCE(solde,0) - ?
                    WHERE raison_sociale = ?
                """, (montant, supplier))
                
                conn5.commit()
                conn5.close()
                messagebox.showinfo("Succès",
                                    f"Règlement de {montant:.3f} TND enregistré pour {supplier}.",
                                    parent=self.window)
                ent_montant.delete(0, tk.END)
                ent_notice.delete(0, tk.END)
                ent_cheque.delete(0, tk.END)
                load_solde_and_credit()   # Refresh everything
            except Exception as ex:
                if conn5:
                    try: conn5.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur DB", str(ex), parent=self.window)
            finally:
                if conn5:
                    try: conn5.close()
                    except Exception: pass

        def on_doc_select(event):
            """Auto-fill montant and update total selection label"""
            selected = tree_cred.selection()
            total_selected = 0.0
            for item_id in selected:
                v = tree_cred.item(item_id, 'values')
                try:
                    total_selected += float(v[2].replace(" ", ""))
                except Exception as _err:
                    print(f"[WARN] gestion_achats.py:1330: {_err}")
            
            lbl_total_sel.config(text=f"Total Sélection: {total_selected:.3f}")

            if selected:
                v = tree_cred.item(selected[0], 'values')
                try:
                    # Column index 2 is "Montant Dû"
                    due = v[2].replace(" ", "")
                    # For a single selection, we might want the absolute value for the payment entry
                    val = abs(float(due))
                    ent_montant.delete(0, tk.END)
                    ent_montant.insert(0, f"{val:.3f}")
                except Exception as _err:
                    print(f"[WARN] gestion_achats.py:1343: {_err}")

        tree_cred.bind("<<TreeviewSelect>>", on_doc_select)

        def do_delete():
            """Delete selected payment from history."""
            sel = tree_hist.selection()
            if not sel:
                messagebox.showwarning("Sélection", "Sélectionnez un paiement à supprimer.",
                                       parent=self.window)
                return
            rid = tree_hist.item(sel[0], "values")[0]
            if messagebox.askyesno("Confirmer", f"Supprimer le paiement ID {rid}?",
                                   parent=self.window):
                conn6 = None
                try:
                    conn6 = get_db_connection()
                    c6 = conn6.cursor()
                    # Also restore supplier solde
                    c6.execute("SELECT amount, partner FROM caisse WHERE id=?", (rid,))
                    r6 = c6.fetchone()
                    if r6:
                        c6.execute("UPDATE fournisseurs SET solde = COALESCE(solde,0) + ? WHERE raison_sociale=?",
                                   (r6[0], r6[1]))
                    c6.execute("DELETE FROM caisse WHERE id=?", (rid,))
                    conn6.commit()
                    conn6.close()
                    load_solde_and_credit()
                except Exception as ex:
                    if conn6:
                        try: conn6.rollback()
                        except Exception: pass
                    messagebox.showerror("Erreur", str(ex), parent=self.window)
                finally:
                    if conn6:
                        try: conn6.close()
                        except Exception: pass

        # Wire the save button (Clean Datly palette)
        tk.Button(left_frame, text="Ajouter Règlement ✓",
                  bg="#2563eb", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", pady=6,
                  command=do_save_reglement).pack(fill="x", padx=5, pady=12)
        
        tk.Button(left_frame, text="Imprimer Étiquettes",
                  bg="#f1f5f9", fg="#1e293b", font=("Segoe UI", 9, "bold"),
                  relief="flat", pady=6,
                  command=lambda: self.open_labels_from_cred(tree_cred)).pack(fill="x", padx=5, pady=2)

        # Wire Rechercher and Période buttons
        tk.Button(filter_bar, text="Période ▼", bg="#f1f5f9", fg="#1e293b",
                  relief="flat", font=("Segoe UI", 8, "bold")).pack(side="left", padx=8)
        tk.Button(filter_bar, text="Rechercher", bg="#f1f5f9", fg="#1e293b",
                  relief="flat", font=("Segoe UI", 8, "bold"),
                  command=load_history).pack(side="left", padx=3)

        # Wire Supprimer/Modifier
        tk.Button(actions_row, text="Modifier", bg="#f1f5f9", fg="#1e293b",
                  relief="flat", font=("Segoe UI", 9)).pack(side="right", padx=5)
        tk.Button(actions_row, text="Supprimer", bg="#fee2e2", fg="#b91c1c",
                  relief="flat", font=("Segoe UI", 9),
                  command=do_delete).pack(side="right", padx=5)

        # Wire supplier change
        f_cb.bind("<<ComboboxSelected>>", load_solde_and_credit)

        # Initial load (Disabled for manual selection)
        # load_solde_and_credit() 


    def open_extrait_popup(self, supplier_name=None):
        """Open supplier account statement with real data from DB."""
        import sqlite3
        from database import DB_NAME
        
        # Determine supplier (from show_ajouter_reglement context or use first)
        if not supplier_name:
            conn = None
            try:
                conn = get_db_connection()
                c = conn.cursor()
                c.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale LIMIT 1")
                row = c.fetchone()
                conn.close()
                supplier_name = row[0] if row else "Fournisseur"
            except Exception:
                supplier_name = "Fournisseur"
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        popup = tk.Toplevel(self.window)
        popup.title(f"RELEV\u00c9 FOURNISSEUR: {supplier_name.upper()}")
        popup.geometry("900x600")
        popup.configure(bg="#ecf0f1")
        
        # Header
        header = tk.Frame(popup, bg="white")
        header.pack(fill="x")
        
        tk.Button(header, text="01/01/2021", bg="#0984e3", fg="white", relief="flat",
                  command=lambda: messagebox.showinfo("Période", "Période active: depuis 01/01/2021", parent=popup)).pack(side="left", padx=5, pady=5)
        tk.Label(header, text="📅").pack(side="left")
        tk.Label(header, text="24/06/2021", bg="white").pack(side="left", padx=5)
        tk.Label(header, text="📅").pack(side="left")
        
        tk.Button(header, text="Période ▼", bg="#74b9ff", fg="white", relief="flat",
                  command=lambda: messagebox.showinfo("Période", "Tous les mouvements du fournisseur sont affichés.", parent=popup)).pack(side="left", padx=10)
        tk.Button(header, text="Rechercher", bg="#ecf0f1", relief="flat",
                  command=lambda: self.open_extrait_popup(supplier_name)).pack(side="left", padx=5)
        tk.Label(header, text="🔍", bg="#ecf0f1").pack(side="left")

        # Table
        cols = ("SD", "CODE", "DATE", "Libellé", "ECHIEANCE", "DEBIT", "CREDIT", "SOLDE", "Notice", "CAISSIER")
        col_widths_list = [30, 30, 80, 200, 80, 80, 80, 80, 100, 80] # Adjusted to match original widths
        tree, vsb, hsb, container = create_styled_table(popup, cols, col_widths_list, height=10)
        container.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Custom Headings (applying original column configurations)
        for c, w in zip(cols, col_widths_list):
            tree.heading(c, text=c)
            tree.column(c, width=w, anchor="center" if c not in ["Libellé"] else "w")
        
        # Sample Data
        data = [
            # ("1", "", "24/06/2021", "Bon de livraison 1:", "", "3 000,000", "", "3 000,000", "", "ADMIN"),
            # ("3", "", "24/06/2021", "ESPECE", "24/06/2021", "", "500,000", "3 000,000", "(500)", "ADMIN"),
        ]
        
        for i, item in enumerate(data):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            tree.insert("", "end", values=item, tags=(tag,))
        
        # ✅ Load real data from caisse for this supplier
        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute("""
                SELECT date, type, description, amount, payment_method
                FROM caisse
                WHERE partner = ? COLLATE NOCASE
                ORDER BY date
            """, (supplier_name,))
            rows = c.fetchall()
            conn.close()
            total_debit = 0.0
            total_credit = 0.0
            solde = 0.0
            for i, r in enumerate(rows):
                dt, typ, desc, amt, mode = r
                debit = amt if typ == 'SORTIE' else 0.0
                credit = amt if typ == 'ENTREE' else 0.0
                total_debit += debit
                total_credit += credit
                solde = total_debit - total_credit
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                tree.insert("", "end", values=(
                    "", "", dt, desc or "",
                    "",
                    f"{debit:.3f}" if debit else "",
                    f"{credit:.3f}" if credit else "",
                    f"{solde:.3f}",
                    "", mode or ""
                ), tags=(tag,))
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Extrait load error: {e}")
            total_debit = total_credit = solde = 0.0
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        # Footer Sums
        footer = tk.Frame(popup, bg="white")
        footer.pack(fill="x", side="bottom")
        
        sum_row = tk.Frame(footer, bg="white")
        sum_row.pack(fill="x", pady=5, padx=10)
        tk.Label(sum_row, text="Somme", bg="white").pack(side="left")
        tk.Label(sum_row, text=f"{total_debit:.3f}", bg="white").pack(side="left", padx=200)
        tk.Label(sum_row, text=f"{total_credit:.3f}", bg="white").pack(side="left", padx=50)

        solde_row = tk.Frame(footer, bg="white", height=40)
        solde_row.pack(fill="x", pady=5, padx=10)
        solde_val = solde if 'solde' in dir() else 0.0
        color = "#c0392b" if solde_val > 0 else "#27ae60"
        tk.Label(solde_row, text=f"Solde Global: {solde_val:.3f} TND", font=("Segoe UI", 12, "bold"), bg="white", fg=color).pack(side="left")
        
        # Action Buttons
        def _print_extrait():
            try:
                from export_utils import export_treeview_to_excel
                export_treeview_to_excel(tree, f"Extrait_{supplier_name or 'Fournisseur'}")
            except Exception as _e:
                messagebox.showinfo("Impression", f"Export extrait: {_e}", parent=popup)
        tk.Button(solde_row, text="Imprimer", bg="#b8e994", relief="flat", padx=20, command=_print_extrait).pack(side="right", padx=5)
        tk.Button(solde_row, text="Info F7", bg="#dfe6e9", relief="flat", padx=20,
                  command=lambda: messagebox.showinfo("Info Fournisseur", f"Fournisseur: {supplier_name}\nDébit: {total_debit:.3f} DT\nCrédit: {total_credit:.3f} DT\nSolde: {solde_val:.3f} DT", parent=popup)).pack(side="right", padx=5)
        tk.Button(solde_row, text="Chèques En cours ℹ", bg="#dfe6e9", relief="flat", padx=20,
                  command=self.open_liste_cheques_popup).pack(side="right", padx=5)

    def open_labels_from_tree(self, tree):
        """Extract items from a Treeview for StockLabelsWindow."""
        items = []
        for row in tree.get_children():
            v = tree.item(row, 'values')
            # Assuming standard purchase tree columns (Ref, Name, Qty, Price...)
            try:
                items.append({
                    'id': 0, 'name': v[1], 'barcode': v[0], 
                    'price': float(v[3].replace(',', '')), 
                    'qty': int(float(v[2]))
                })
            except Exception: continue
        if not items: return messagebox.showwarning("Vidé", "Aucun article.")
        from stock_labels_gui import StockLabelsWindow
        StockLabelsWindow(self.main_content, initial_items=items)

    def open_labels_from_cred(self, tree_cred):
        """Extract items from multiple documents for labels."""
        sel = tree_cred.selection()
        if not sel: return messagebox.showwarning("Sélection", "Sélectionnez un ou plusieurs documents.")
        
        items = []
        conn = None
        try:
            import sqlite3
            from database import DB_NAME
            conn = get_db_connection()
            c = conn.cursor()
            for s in sel:
                doc_ref = tree_cred.item(s, 'values')[1]
                # Get lines for this doc
                # We need to find the doc_id first or use ref
                c.execute("SELECT id FROM purchase_documents WHERE reference=?", (doc_ref,))
                res = c.fetchone()
                if not res: continue
                doc_id = res[0]
                
                c.execute("SELECT product_ref, designation, quantity, amount_ttc/quantity FROM purchase_document_lines WHERE doc_id=?", (doc_id,))
                lines = c.fetchall()
                for l in lines:
                    items.append({'id':0, 'barcode': l[0], 'name': l[1], 'qty': int(l[2]), 'price': l[3]})
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        if not items: return
        from stock_labels_gui import StockLabelsWindow
        StockLabelsWindow(self.main_content, initial_items=items)

    def show_document_editor(self, title, doc_type):
        """Full Featured Document Editor (List & Edit Modes)"""
        self.clear_content()
        from database import get_purchase_docs, create_purchase_doc, add_purchase_line, get_purchase_lines, count_purchase_docs
        
        # === LIST VIEW ===
        # Tab Header
        tab_frame = tk.Frame(self.main_content, bg="#ecf0f1", height=30)
        tab_frame.pack(fill="x")
        tk.Label(tab_frame, text=f"Liste {title} ✕", font=("Segoe UI", 9), bg="white", 
                 padx=10, pady=5, relief="solid", bd=1).pack(side="left")
        
        # Actions
        actions = tk.Frame(self.main_content, bg="white", pady=10)
        actions.pack(fill="x", padx=10)
        
        tk.Button(actions, text=f"+ Créer {title}", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"),
                  command=lambda: self.open_editor(title, doc_type)).pack(side="left")
        
        # Table of existing docs
        cols = ("ID", "Date", "Référence", "Fournisseur", "Total TTC", "Statut")
        tree = ttk.Treeview(self.main_content, columns=cols, show="headings")
        for c in cols: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Load Data
        docs = get_purchase_docs(doc_type)
        for d in docs:
            tree.insert("", "end", values=(d[0], d[3], d[2], d[4], f"{float(d[8] or 0):.3f}", d[5]))

    def show_avoir_history(self):
        """Dedicated view for Credit Note (Avoir) History"""
        self.show_document_editor("Avoirs Fournisseur", "Avoir")
            
    def open_editor(self, title, doc_type):
        """Opens the editor for a new document"""
        popup = tk.Toplevel(self.window)
        popup.title(f"Nouveau {title}")
        popup.geometry("900x700")
        popup.configure(bg="#ecf0f1")
        
        # Header Fields
        header = tk.Frame(popup, bg="white", pady=20)
        header.pack(fill="x")
        
        tk.Label(header, text=f"📝 Nouveau {title}", font=("Segoe UI", 14, "bold"), bg="white").grid(row=0, column=0, padx=20)
        
        tk.Label(header, text="Fournisseur:", bg="white").grid(row=0, column=1)
        e_tiers = ttk.Combobox(header)
        e_tiers.grid(row=0, column=2, padx=5)
        
        # Load suppliers from DB
        conn = None
        try:
            import sqlite3
            from database import DB_NAME
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale ASC")
            suppliers = [r[0] for r in cursor.fetchall()]
            e_tiers['values'] = suppliers
            if suppliers: e_tiers.set(suppliers[0])
            conn.close()
        except Exception:
            e_tiers['values'] = ["JAMLI MOBILE", "SOCIETE TOP"]
            e_tiers.set("JAMLI MOBILE")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        tk.Label(header, text="Date:", bg="white").grid(row=0, column=3)
        e_date = tk.Entry(header, width=12)
        e_date.grid(row=0, column=4, padx=5)
        e_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        # Lines Table
        lines_frame = tk.Frame(popup, bg="white", padx=10, pady=10)
        lines_frame.pack(fill="both", expand=True, pady=10)
        
        cols = ("Produit", "Qté", "Prix U.", "TVA(%)", "Total")
        tree_lines = ttk.Treeview(lines_frame, columns=cols, show="headings", height=10)
        for c in cols: tree_lines.heading(c, text=c)
        tree_lines.pack(fill="both", expand=True)
        
        # Temporary storage for lines
        msg_lines = []
        
        def add_line_popup():
            p = tk.Toplevel(popup)
            p.title("Ajouter Ligne")
            tk.Label(p, text="Produit/Désignation:").pack(); e_prod = tk.Entry(p); e_prod.pack()
            tk.Label(p, text="Quantité:").pack(); e_qty = tk.Entry(p); e_qty.pack()
            tk.Label(p, text="Prix Unitaire:").pack(); e_price = tk.Entry(p); e_price.pack()
            
            def confirm():
                try:
                    q = float((e_qty.get() or "0").strip().replace(",", "."))
                    pr = float((e_price.get() or "0").strip().replace(",", "."))
                    tot = q * pr
                    tree_lines.insert("", "end", values=(e_prod.get(), q, pr, 0, tot))
                    msg_lines.append({"name": e_prod.get(), "qty": q, "price": pr, "tva": 0})
                    p.destroy()
                except Exception:
                    pass
            tk.Button(p, text="Ajouter", command=confirm).pack()

        tk.Button(lines_frame, text="+ Ajouter Ligne", command=add_line_popup).pack(anchor="w", pady=5)
        
        # Footer Actions
        footer = tk.Frame(popup, bg="#ecf0f1", height=50)
        footer.pack(fill="x", side="bottom")
        
        def save_doc():
            from database import create_purchase_doc, add_purchase_line
            # Create Header
            doc_id = create_purchase_doc(doc_type, e_tiers.get(), e_date.get(), f"REF-{int(time.time())}")
            # Add Lines
            for l in msg_lines:
                add_purchase_line(doc_id, "REF", l['name'], l['qty'], l['price'], l['tva'])
            
            messagebox.showinfo("Succès", "Document enregistré !", parent=self.window)
            popup.destroy()
        tk.Button(footer, text="Enregistrer 💾", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), 
                  command=save_doc).pack(side="right", padx=20, pady=10)


    def draw_dashboard_card(self, parent, title, value, color, icon):
        card = tk.Frame(parent, bg="white", relief="solid", bd=1, width=220, height=100)
        card.pack(side="left", padx=10, expand=True, fill="both")
        card.pack_propagate(False)
        
        accent = tk.Frame(card, bg=color, width=4)
        accent.pack(side="left", fill="y")
        
        inner = tk.Frame(card, bg="white", padx=15, pady=10)
        inner.pack(fill="both", expand=True)
        
        tk.Label(inner, text=f"{icon} {title}", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w")
        tk.Label(inner, text=value, font=("Segoe UI", 16, "bold"), bg="white", fg=color).pack(anchor="w", pady=5)

    def show_generic_report(self, title):
        """Generic view for Reports and Lists"""
        self.clear_content()
        
        header = tk.Frame(self.main_content, bg="white", height=50)
        header.pack(fill="x", padx=10, pady=10)
        tk.Label(header, text=f"📊 {title}", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        # Filters
        filters = tk.Frame(self.main_content, bg="#f1f2f6", pady=10)
        filters.pack(fill="x", padx=10)
        tk.Label(filters, text="Du:", bg="#f1f2f6").pack(side="left", padx=5)
        tk.Entry(filters, width=10).pack(side="left")
        tk.Label(filters, text="Au:", bg="#f1f2f6").pack(side="left", padx=5)
        tk.Entry(filters, width=10).pack(side="left")
        tk.Button(filters, text="Actualiser", bg="#0984e3", fg="white",
                  command=lambda: self.show_generic_report(title)).pack(side="left", padx=10)
        
        # Placeholder Table
        table_frame = tk.Frame(self.main_content, bg="white")
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        cols = ("Date", "Référence", "Tiers / Détails", "Montant")
        tree = ttk.Treeview(table_frame, columns=cols, show="headings")
        for c in cols: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True)
        
        # Dummy Data
        tree.insert("", "end", values=("01/01/2023", "DOC-001", "Détail exemple", "150.000"))

    # Method removed as requested

    def show_etat_credit(self):
        """Analytical Debt Dashboard"""
        self.clear_content()
        self.set_right_sidebar_visibility(False)
        
        import sqlite3
        from database import DB_NAME
        suppliers = {} 
        oldest_dates = {}
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Accurate computation of remaining debt per supplier (only from Unpaid documents)
            cursor.execute("""
                SELECT supplier_name, SUM(total_ttc - COALESCE(amount_paid, 0))
                FROM purchase_documents
                WHERE status != 'Payé' AND doc_type IN ('Facture', 'facture', 'facture_achat', 'Bon de Réception')
                GROUP BY supplier_name
            """)
            for row in cursor.fetchall():
                name = row[0] or "Fournisseur Inconnu"
                amt = float(row[1] or 0)
                if amt > 0.001:
                    suppliers[name] = amt
                    
            # Oldest unpaid document for aging calculation
            cursor.execute("""
                SELECT supplier_name, MIN(doc_date)
                FROM purchase_documents
                WHERE status != 'Payé' AND doc_type IN ('Facture', 'facture', 'facture_achat', 'Bon de Réception')
                GROUP BY supplier_name
            """)
            for row in cursor.fetchall():
                name = row[0] or "Fournisseur Inconnu"
                d_date_str = str(row[1] or "")
                if d_date_str:
                    try:
                        oldest_dates[name] = datetime.strptime(d_date_str.split(" ")[0], "%Y-%m-%d")
                    except Exception as _err:
                        print(f"[WARN] gestion_achats.py:1785: {_err}")
            
            conn.close()
        except Exception as e:
            print("Erreur État Crédit:", e)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
        # 1. Header with Visual Focus
        header = tk.Frame(self.main_content, bg="#f5f6fa", pady=20, padx=30)
        header.pack(fill="x")
        
        tk.Label(header, text="📊 Analyse de la Dette", font=("Segoe UI", 20, "bold"), bg="#f5f6fa", fg="#2c3e50").pack(side="left")
        
        total_debt = sum(suppliers.values())
        debt_status = "CRITIQUE" if total_debt > 10000 else "NORMAL"
        status_col = "#c0392b" if debt_status == "CRITIQUE" else "#27ae60"
        
        badge = tk.Frame(header, bg=status_col, padx=15, pady=5)
        badge.pack(side="right", padx=10)
        tk.Label(badge, text=f"{total_debt:,.3f} DT", font=("Segoe UI", 12, "bold"), bg=status_col, fg="white").pack()

        # 2. Analytics Row
        stats_row = tk.Frame(self.main_content, bg="#f5f6fa", padx=30)
        stats_row.pack(fill="x")
        
        high_debt_count = len([v for v in suppliers.values() if v > 1000])
        self.draw_dashboard_card(stats_row, "Fournisseurs Critiques (>1k)", str(high_debt_count), "#e67e22", "⚠️")
        self.draw_dashboard_card(stats_row, "Moyenne Dette / Fourn.", f"{(total_debt/len(suppliers) if suppliers else 0):.3f}", "#3498db", "📉")
        
        # 3. Main List (Visual Tiles for Debtors)
        list_container = tk.Frame(self.main_content, bg="white", relief="solid", bd=1)
        list_container.pack(fill="both", expand=True, padx=30, pady=20)
        
        # Header for List
        list_header = tk.Frame(list_container, bg="white", pady=10)
        list_header.pack(fill="x")
        tk.Label(list_header, text="Détails de la Dette par Fournisseur", font=("Segoe UI", 11, "bold"), bg="white", fg="#7f8c8d", padx=15).pack(side="left")
        tk.Label(list_header, text="Ancienneté (Âge)", font=("Segoe UI", 9, "bold"), bg="white", fg="#95a5a6", padx=150).pack(side="right")
        
        # Scrollable area for debt items
        canvas = tk.Canvas(list_container, bg="white", highlightthickness=0)
        scroll = ttk.Scrollbar(list_container, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg="white")
        
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw", width=1050)
        canvas.configure(yscrollcommand=scroll.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        
        # Populate Debt Tiles
        sorted_suppliers = sorted(suppliers.items(), key=lambda x: x[1], reverse=True)
        now = datetime.now()
        for name, debt in sorted_suppliers:
            item = tk.Frame(scroll_frame, bg="white", pady=10, highlightbackground="#f1f2f6", highlightthickness=1)
            item.pack(fill="x", padx=15, pady=5)
            
            # Name & Indicator
            tk.Label(item, text=name, font=("Segoe UI", 10, "bold"), bg="white", width=25, anchor="w").pack(side="left", padx=10)
            
            # AGE CALCULATION
            age_str = "Récidive"
            age_days = 0
            if name in oldest_dates:
                age_days = (now - oldest_dates[name]).days
                age_str = f"{age_days} Jours"
            
            age_col = "#2ecc71" if age_days < 30 else "#f39c12" if age_days < 90 else "#e74c3c"
            tk.Label(item, text=age_str, font=("Segoe UI", 9, "bold"), bg=age_col, fg="white", width=12).pack(side="left", padx=10)

            # Progress Bar vibe (Relative Debt)
            p_frame = tk.Frame(item, bg="#f1f2f6", height=8, width=200)
            p_frame.pack(side="left", padx=20)
            p_frame.pack_propagate(False)
            
            # Calculate width based on proportion of total debt
            prop = (debt / total_debt) if total_debt > 0 else 0
            bar = tk.Frame(p_frame, bg="#e74c3c" if debt > 1000 else "#3498db", width=int(200 * prop))
            bar.pack(side="left", fill="y")
            
            # Amount
            tk.Label(item, text=f"{debt:,.3f} DT", font=("Segoe UI", 11, "bold"), bg="white", fg="#c0392b", width=15, anchor="e").pack(side="right", padx=10)
            


    def cancel_selected_doc(self):
        messagebox.showwarning("Sécurité", "Annulation restreinte. Veuillez passer par le module Archive pour annuler un document validé.", parent=self.window)

    def print_credit_report(self):
        from purchase_report_gen import show_print_preview
        from database import get_purchase_docs
        docs = get_purchase_docs()
        suppliers = {}
        for d in docs:
            if d[5] != "Payé": 
                name = d[4]
                amount = d[8]
                suppliers[name] = suppliers.get(name, 0) + amount
        
        data = {
            'header': {'Document': 'BALANCE AGEE FOURNISSEURS', 'Date': datetime.now().strftime("%Y-%m-%d")},
            'table': {
                'cols': ["Fournisseur", "Solde Créditeur (TND)"],
                'rows': [[k, f"{v:.3f}"] for k, v in suppliers.items()]
            },
            'footer': {'TOTAL DETTE': f"{sum(suppliers.values()):.3f} TND"}
        }
        show_print_preview("Balance Fournisseurs", data)

    def show_supplier_statement_from_credit(self):
        self.open_extrait_popup()

    def create_documents_table(self, parent, highlight_totals=False):
        # Search bar row
        search_row = tk.Frame(parent, bg="white")
        search_row.pack(fill="x", padx=5, pady=5)
        tk.Label(search_row, text="Recherche par Raison Commercial", font=("Segoe UI", 8, "italic"), fg="gray", bg="white").pack(anchor="w")

        # Treeview with columns matching reference
        columns = ("Place", "Numero", "N° d'ordre", "C.F.R.N.S", "Raison Commercial", "Date Achat", "Statut", "C.A")
        
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=20)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        col_widths = {
            "Place": 80, 
            "Numero": 80, 
            "N° d'ordre": 100, 
            "C.F.R.N.S": 100, 
            "Raison Commercial": 200, 
            "Date Achat": 100, 
            "Statut": 100, 
            "C.A": 100
        }
        
        for col, width in col_widths.items():
            tree.heading(col, text=col)
            tree.column(col, width=width, anchor="center" if col != "Raison Commercial" else "w")

        tree.pack(fill="both", expand=True, padx=5, pady=5)

        # Sample Data matching reference structure
        data = []

        for item in data:
            status = item[6]
            tag = "success" if status == "Confirmé" else "warning" if status == "Brouillon" else "alert"
            zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
            tree.insert("", "end", values=item, tags=(tag, zebra_tag))
        
        # Add scrollbars
        vsb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        vsb.pack(side="right", fill="y")
        tree.configure(yscrollcommand=vsb.set)
        
        # Bottom sums
        footer = tk.Frame(parent, bg="white")
        footer.pack(fill="x", padx=5, pady=5)
        tk.Label(footer, text="Summe: 6 625,000", bg="white", font=("Segoe UI", 8, "bold")).pack(side="right", padx=20)


    def open_reglement_popup(self, supplier_name="", doc_ref="-", total_ttc=0.0, solde=0.0):
        popup = tk.Toplevel(self.window)
        popup.title("Règlement")
        popup.geometry("800x560")
        popup.configure(bg="#ecf0f1")
        
        # Header
        header = tk.Frame(popup, bg="#0984e3", height=40)
        header.pack(fill="x")
        tk.Label(header, text=f"📑 Règlement: {doc_ref}",
                 font=("Segoe UI", 12, "bold"), bg="#0984e3", fg="white").pack(side="left", padx=10)
        
        content = tk.Frame(popup, bg="white")
        content.pack(fill="both", expand=True, padx=10, pady=10)
        
        # ── Fournisseur section ──────────────────────────────────────────
        f_frame = tk.LabelFrame(content, text="Fournisseur",
                                font=("Segoe UI", 9, "bold"), bg="white", fg="#0984e3")
        f_frame.pack(fill="x", padx=5, pady=5)
        f_inner = tk.Frame(f_frame, bg="white")
        f_inner.pack(fill="x", padx=5, pady=5)
        
        for label, value, w in [("Fournisseur", supplier_name, 300), ("Solde", f"{solde:.3f}", 150)]:
            col = tk.Frame(f_inner, bg="white")
            col.pack(side="left", padx=10)
            tk.Label(col, text=label, bg="white", font=("Segoe UI", 8), fg="gray").pack(anchor="w")
            tk.Label(col, text=value, bg="white", font=("Segoe UI", 10, "bold"),
                     width=w//10).pack(anchor="w")
        
        # ── Document section ─────────────────────────────────────────────
        d_frame = tk.LabelFrame(content, text="Document (Pièce d'achat)",
                                font=("Segoe UI", 9, "bold"), bg="white", fg="#0984e3")
        d_frame.pack(fill="x", padx=5, pady=5)
        d_inner = tk.Frame(d_frame, bg="white")
        d_inner.pack(fill="x", padx=5, pady=5)
        
        for label, value, w in [("Numéro Document", doc_ref, 200),
                                 ("Total",           f"{total_ttc:.3f}", 150),
                                 ("Reste à payer",   f"{total_ttc:.3f}", 150)]:
            col = tk.Frame(d_inner, bg="white")
            col.pack(side="left", padx=10)
            tk.Label(col, text=label, bg="white", font=("Segoe UI", 8), fg="gray").pack(anchor="w")
            tk.Label(col, text=value, bg="white", font=("Segoe UI", 10, "bold"),
                     width=w//10).pack(anchor="w")
        
        # ── Nouveau Règlement section ─────────────────────────────────────
        reg_frame = tk.LabelFrame(content, text="Nouveau Règlement",
                                  font=("Segoe UI", 9, "bold"), bg="white", fg="#0984e3")
        reg_frame.pack(fill="x", padx=5, pady=5)
        
        inner = tk.Frame(reg_frame, bg="white")
        inner.pack(fill="x", padx=5, pady=8)
        
        tk.Label(inner, text="Mode",    bg="white").grid(row=0, column=0, sticky="w", padx=5)
        tk.Label(inner, text="Montant", bg="white").grid(row=0, column=1, sticky="w", padx=5)
        tk.Label(inner, text="Date",    bg="white").grid(row=0, column=2, sticky="w", padx=5)
        
        cb_mode = ttk.Combobox(inner, values=["ESPECE", "CHEQUE", "VIREMENT", "CREDIT"],
                               width=18, state="readonly")
        cb_mode.set("ESPECE")
        cb_mode.grid(row=1, column=0, padx=5, pady=3)
        
        ent_montant = tk.Entry(inner, width=18, justify="right")
        ent_montant.insert(0, f"{total_ttc:.3f}")
        ent_montant.grid(row=1, column=1, padx=5, pady=3)
        
        from datetime import datetime
        ent_date = tk.Entry(inner, width=18)
        ent_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        ent_date.grid(row=1, column=2, padx=5, pady=3)
        
        tk.Label(inner, text="Notice", bg="white").grid(row=2, column=0, sticky="w", padx=5, pady=(8,0))
        ent_notice = tk.Entry(inner, width=50)
        ent_notice.grid(row=3, column=0, columnspan=3, sticky="w", padx=5, pady=3)
        
        # ── Buttons ──────────────────────────────────────────────────────
        btn_frame = tk.Frame(reg_frame, bg="white")
        btn_frame.pack(fill="x", padx=5, pady=8)
        
        def do_valider():
            conn = None
            try:
                montant = float(ent_montant.get().replace(",", "."))
                if montant <= 0:
                    import pro_dialog
                    pro_dialog.showerror("Erreur", "Le montant du règlement doit être strictement positif.", parent=popup)
                    return
                mode    = cb_mode.get()
                date_v  = ent_date.get()
                notice  = ent_notice.get()
                import sqlite3
                from database import DB_NAME
                conn = get_db_connection()
                try:
                    c = conn.cursor()
                    c.execute("""
                        INSERT INTO caisse (date, type, description, amount, payment_method, partner, reference)
                        VALUES (?, 'expense', ?, ?, ?, ?, ?)
                    """, (date_v, f"Règlement {doc_ref} - {notice}", montant, mode, supplier_name, doc_ref))
                    c.execute("""
                        UPDATE fournisseurs SET solde = COALESCE(solde,0) - ?
                        WHERE raison_sociale = ?
                    """, (montant, supplier_name))
                    c.execute("SELECT id, total_ttc, COALESCE(amount_paid, 0) FROM purchase_documents WHERE reference = ?", (doc_ref,))
                    drow = c.fetchone()
                    if drow:
                        did, dtot, dpaid = drow
                        new_paid = float(dpaid or 0) + montant
                        new_rem = max(0.0, float(dtot or 0) - new_paid)
                        new_st = "Payé" if new_rem <= 0.001 else "Partiel"
                        c.execute("UPDATE purchase_documents SET amount_paid = ?, amount_remaining = ?, status = ? WHERE id = ?", (new_paid, new_rem, new_st, did))
                    conn.commit()
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.close()
                import pro_dialog
                pro_dialog.showinfo("Succès", f"Règlement de {montant:.3f} TND enregistré!", parent=popup)
                popup.destroy()
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                import pro_dialog
                pro_dialog.showerror("Erreur", str(e), parent=popup)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass
        
        tk.Button(btn_frame, text="Fermer ✕",   bg="#c0392b", fg="white", relief="flat",
                  command=popup.destroy).pack(side="right", padx=4)
        tk.Button(btn_frame, text="Valider ✔",  bg="#27ae60", fg="white", relief="flat",
                  command=do_valider).pack(side="right", padx=4)
        def _print_reg_hist():
            try:
                from export_utils import export_treeview_to_excel
                export_treeview_to_excel(tree_pay, f"Reglements_{doc_ref}")
            except Exception as _e:
                messagebox.showinfo("Impression", f"Export: {_e}", parent=popup)
        tk.Button(btn_frame, text="Imprimer 🖨️", bg="#3498db", fg="white", relief="flat",
                  command=_print_reg_hist).pack(side="right", padx=4)
        
        # ── Payment history table ─────────────────────────────────────────
        cols_pay = ("Date", "Règlement", "Montant", "Caisse", "Par")
        tree_pay = ttk.Treeview(content, columns=cols_pay, show="headings", height=5)
        for c in cols_pay:
            tree_pay.heading(c, text=c)
            tree_pay.column(c, width=120)
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree_pay)
        tree_pay.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Load existing payments for this doc
        conn = None
        try:
            import sqlite3
            from database import DB_NAME
            conn = get_db_connection()
            rows = conn.execute("""
                SELECT date, payment_method, amount, category, author
                FROM caisse
                WHERE type='expense'
                  AND LOWER(COALESCE(partner,''))=LOWER(?)
                  AND COALESCE(reference,'')=?
                ORDER BY date DESC
            """, (supplier_name, doc_ref)).fetchall()
            conn.close()
            for i, r in enumerate(rows):
                tag = "evenrow" if i % 2 == 0 else "oddrow"
                tree_pay.insert("", "end",
                    values=(r[0], r[1] or "ESPECE", f"{float(r[2] or 0):.3f}", r[3] or "-", r[4] or "Admin"),
                    tags=(tag,))
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] gestion_achats.py:2071: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass


    def check_reglement_type(self, event, combobox):
        val = combobox.get()
        if val == "CHEQUE":
            self.cheque_entry.config(state="normal")
            self.open_liste_cheques_popup()
        else:
            self.cheque_entry.config(state="disabled")

    def open_liste_cheques_popup(self):
        popup = tk.Toplevel(self.window)
        popup.title("Liste des chèques")
        popup.geometry("900x500")
        popup.configure(bg="white")
        
        # Header
        header = tk.Frame(popup, bg="#0984e3", height=40)
        header.pack(fill="x")
        tk.Label(header, text="💰Liste des chèques", font=("Segoe UI", 12, "bold"), bg="#0984e3", fg="white").pack(side="left", padx=10)
        
        # Toolbar
        toolbar = tk.Frame(popup, bg="white")
        toolbar.pack(fill="x", padx=5, pady=5)
        
        tk.Label(toolbar, text="Recherche par Raison Commercial", font=("Segoe UI", 8), bg="white").pack(anchor="w")
        entry_row = tk.Frame(toolbar, bg="white")
        entry_row.pack(fill="x")
        tk.Entry(entry_row, width=50).pack(side="left", fill="x", expand=True)
        
        tk.Button(entry_row, text="Nouveau +", bg="#27ae60", fg="white", relief="flat", padx=10,
                  command=self.open_cheque_create_popup).pack(side="right", padx=2)
        tk.Button(entry_row, text="Annuler ✕", bg="#c0392b", fg="white", relief="flat", padx=10,
                  command=popup.destroy).pack(side="right", padx=2)
        tk.Button(entry_row, text="Ok ✔", bg="#0984e3", fg="white", relief="flat", padx=10,
                  command=popup.destroy).pack(side="right", padx=2)

        # Table
        cols = ("Numero", "Fournisseur", "Montant", "Le (Date)", "Date d'encaissement", "Encaissé", "Alerte", "Reste(Non Utilisé)", "Image")
        tree = ttk.Treeview(popup, columns=cols, show="headings")
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=100)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True, padx=5, pady=5)

    def open_cheque_create_popup(self):
        popup = tk.Toplevel(self.window)
        popup.title("Chèque")
        popup.geometry("600x350")
        popup.configure(bg="#ecf0f1")
        
        # Header
        header = tk.Frame(popup, bg="#0984e3", height=40)
        header.pack(fill="x")
        
        icon_lbl = tk.Label(header, text="💰", font=("Segoe UI", 12), bg="#0984e3", fg="white")
        icon_lbl.pack(side="left", padx=(10, 5))
        
        title_lbl = tk.Label(header, text="Chèque", font=("Segoe UI", 12, "bold"), bg="#0984e3", fg="white")
        title_lbl.pack(side="left")
        
        # Window controls
        tk.Button(header, text="❐", bg="#0984e3", fg="white", relief="flat", font=("Segoe UI", 10),
                  command=lambda: popup.state("zoomed")).pack(side="right", padx=5)
        tk.Button(header, text="—", bg="#0984e3", fg="white", relief="flat", font=("Segoe UI", 10, "bold"),
                  command=popup.iconify).pack(side="right")
        
        content = tk.Frame(popup, bg="white")
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Row 1: Fournisseur & Souche
        row1 = tk.Frame(content, bg="white")
        row1.pack(fill="x", pady=5)
        
        # Fournisseur
        f_frame = tk.Frame(row1, bg="white")
        f_frame.pack(side="left", fill="x", expand=True, padx=(5, 5))
        tk.Label(f_frame, text="Chèque Pour (Fournisseur)", bg="white", font=("Segoe UI", 8), anchor="w").pack(fill="x")
        f_entry = tk.Entry(f_frame, bg="#ecf0f1", relief="solid", bd=1)
        f_entry.pack(fill="x", pady=(2, 0), ipady=2)
        f_entry.insert(0, "")
        f_entry.config(state="disabled")
        
        # Souche
        s_frame = tk.Frame(row1, bg="white")
        s_frame.pack(side="left", fill="x", expand=True, padx=(5, 5))
        tk.Label(s_frame, text="Souche", bg="white", font=("Segoe UI", 8), anchor="w").pack(fill="x")
        s_combo = ttk.Combobox(s_frame)
        s_combo.pack(fill="x", pady=(2, 0), ipady=2)
        
        # Row 2: Num, Montant, Dates
        row2 = tk.Frame(content, bg="white")
        row2.pack(fill="x", pady=5)
        
        # Widget helper
        def create_field(parent, label, width, val=None, is_date=False):
            f = tk.Frame(parent, bg="white")
            f.pack(side="left", padx=5)
            tk.Label(f, text=label, bg="white", font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
            e = tk.Entry(f, width=width, relief="solid", bd=1)
            e.pack(pady=(2, 0), ipady=2)
            if val: e.insert(0, val)
            if is_date:
                # Add calendar icon inside or next to entry? For simplicity, we just style entry
                pass
            return e

        e_chq_num = create_field(row2, "Numero", 20)
        e_chq_mnt = create_field(row2, "Montant", 20, "0.000")
        e_chq_dt  = create_field(row2, "Le (Date)", 15, "", True)
        e_chq_enc = create_field(row2, "Date d'encaissement", 20, "", True)

        # Row 3: Details & Text Area
        row3 = tk.Frame(content, bg="white")
        row3.pack(fill="both", expand=True, pady=10, padx=5)
        
        # Left Options
        left_opts = tk.Frame(row3, bg="white")
        left_opts.pack(side="left", fill="y", anchor="n")
        
        tk.Checkbutton(left_opts, text="Alerte Avant", bg="white", font=("Segoe UI", 8, "bold"), 
                       variable=tk.IntVar(value=1)).pack(anchor="w")
        
        tk.Label(left_opts, text="Nombre des Jours", bg="white", font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(5, 0))
        tk.Entry(left_opts, width=22, relief="solid", bd=1).pack(anchor="w")
        
        tk.Checkbutton(left_opts, text="Encaissé", bg="white", font=("Segoe UI", 8, "bold"),
                       variable=tk.IntVar(value=1)).pack(anchor="w", pady=(10, 0))

        # Center Text Area
        txt_frame = tk.Frame(row3, bg="white", relief="solid", bd=1)
        txt_frame.pack(side="left", fill="both", expand=True, padx=10)
        tk.Text(txt_frame, height=5, width=40, relief="flat").pack(fill="both", expand=True, padx=1, pady=1)

        # Right Buttons
        right_btns = tk.Frame(row3, bg="white")
        right_btns.pack(side="left", fill="y", anchor="n")
        
        tk.Button(right_btns, text="≡", bg="#a4b0be", fg="white", relief="flat", width=4, height=2,
                  command=self.open_liste_cheques_popup).pack(pady=1)
        tk.Button(right_btns, text="🔍", bg="#a4b0be", fg="white", relief="flat", width=4, height=2,
                  command=self.open_liste_cheques_popup).pack(pady=1)

        # Footer Actions
        footer = tk.Frame(popup, bg="white")
        footer.pack(fill="x", side="bottom", pady=10, padx=10)
        
        def _save_cheque():
            num = e_chq_num.get().strip()
            try: mnt = float((e_chq_mnt.get() or "0").strip().replace(",", "."))
            except ValueError: mnt = 0.0
            if not num or mnt <= 0:
                messagebox.showwarning("Chèque", "Veuillez saisir un numéro et un montant > 0.", parent=popup)
                return
            conn = None
            try:
                conn = get_db_connection()
                conn.execute(
                    "INSERT INTO cheques (numero, montant, date_encaissement, etat, type) VALUES (?, ?, ?, 'En attente', 'fournisseur')",
                    (num, mnt, e_chq_enc.get().strip() or e_chq_dt.get().strip())
                )
                conn.commit()
                messagebox.showinfo("Succès", f"Chèque {num} ({mnt:.3f} DT) enregistré.", parent=popup)
                popup.destroy()
            except Exception as _e:
                if conn: conn.rollback()
                messagebox.showerror("Erreur", f"Erreur enregistrement chèque: {_e}", parent=popup)
            finally:
                if conn: conn.close()
        valider_btn = tk.Button(footer, text="Valider ✔", bg="#27ae60", fg="white", relief="flat", 
                                font=("Segoe UI", 9, "bold"), padx=15, command=_save_cheque)
        valider_btn.pack(side="right")
        
        cancel_btn = tk.Button(footer, text="✕ Annuler", bg="#ecf0f1", fg="#e74c3c", relief="flat", 
                               font=("Segoe UI", 9), padx=15, command=popup.destroy)
        cancel_btn.pack(side="right", padx=10)

    def open_nouveau_document_popup(self):
        popup = tk.Toplevel(self.window)
        popup.title("Nouveau Document")
        popup.geometry("300x320")
        popup.configure(bg="white")
        
        # Center in parent
        x = self.window.winfo_x() + (self.window.winfo_width() // 2) - 150
        y = self.window.winfo_y() + (self.window.winfo_height() // 2) - 160
        popup.geometry(f"300x320+{x}+{y}")
        
        tk.Label(popup, text="Nouveau Document", font=("Segoe UI", 10, "bold"), bg="white", fg="#2c3e50").pack(pady=10)
        
        opts = [
            ("Commandes", "F1", None),
            ("Bon de reception", "F2", None),
            ("Bon de livraison", "F3", lambda: [popup.destroy(), self.show_bon_livraison()]),
            ("Bon de retour", "F4", None),
            ("Facture", "F5", None),
            ("Avoir", "F6", None),
        ]
        
        for text, key, cmd in opts:
            btn = tk.Button(popup, text=text, bg="white", relief="flat", anchor="w", font=("Segoe UI", 9), padx=15)
            if cmd: btn.config(command=cmd)
            btn.pack(fill="x", pady=2)
            tk.Label(btn, text=key, fg="#0984e3", bg="white", font=("Segoe UI", 9, "bold")).pack(side="right", padx=15)
            
        tk.Label(popup, text="Sélectionner type document", bg="white", fg="gray", font=("Segoe UI", 8)).pack(side="bottom", pady=10)

    def open_reglement_bon_livraison_popup(self):
        popup = tk.Toplevel(self.window)
        popup.title("Règlement:s Bon de livraison N: 4")
        popup.geometry("800x600")
        popup.configure(bg="#ecf0f1")
        
        # Header
        header = tk.Frame(popup, bg="#0984e3", height=40)
        header.pack(fill="x")
        tk.Label(header, text="📑 Règlement:s Bon de livraison N: 4", font=("Segoe UI", 12, "bold"), bg="#0984e3", fg="white").pack(side="left", padx=10)
        # Window controls
        tk.Button(header, text="❐", bg="#0984e3", fg="white", relief="flat",
                  command=lambda: popup.state("zoomed")).pack(side="right", padx=5)

        content = tk.Frame(popup, bg="white")
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Fournisseur Section
        f_group = tk.LabelFrame(content, text="Fournisseur", font=("Segoe UI", 8, "bold"), bg="white", fg="#0984e3")
        f_group.pack(fill="x", padx=5, pady=5)
        
        f_inner = tk.Frame(f_group, bg="white")
        f_inner.pack(fill="x", padx=5, pady=5)
        tk.Label(f_inner, text="Code:", bg="white").grid(row=0, column=0, sticky="w")
        tk.Entry(f_inner, width=10).grid(row=1, column=0, padx=2)
        tk.Label(f_inner, text="Fournisseur:", bg="white").grid(row=0, column=1, sticky="w")
        tk.Entry(f_inner, width=40).grid(row=1, column=1, padx=2) 
        tk.Label(f_inner, text="Solde:", bg="white").grid(row=0, column=2, sticky="w")
        tk.Entry(f_inner, width=20, justify="right").grid(row=1, column=2, padx=2)

        # Document Section
        d_group = tk.LabelFrame(content, text="Document(Pièce d'achat)", font=("Segoe UI", 8, "bold"), bg="white", fg="#0984e3")
        d_group.pack(fill="x", padx=5, pady=5)
        
        d_inner = tk.Frame(d_group, bg="white")
        d_inner.pack(fill="x", padx=5, pady=5)
        tk.Label(d_inner, text="BON DE LIVRAISON", bg="white").pack(side="left", padx=10)
        tk.Label(d_inner, text="-", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=10)
        tk.Entry(d_inner, width=15).pack(side="right", padx=10) # Reste à payer
        tk.Label(d_inner, text="Reste à payer:", bg="white").pack(side="right")
        tk.Entry(d_inner, width=15).pack(side="right", padx=10) # Total
        tk.Label(d_inner, text="Total:", bg="white").pack(side="right")

        # Nouveau Règlement Section
        n_group = tk.LabelFrame(content, text="Nouveau Règlement", font=("Segoe UI", 8, "bold"), bg="white", fg="#0984e3")
        n_group.pack(fill="x", padx=5, pady=5)
        
        n_inner = tk.Frame(n_group, bg="white")
        n_inner.pack(fill="x", padx=5, pady=5)
        tk.Label(n_inner, text="Règlement", bg="white").grid(row=0, column=0, sticky="w")
        tk.Label(n_inner, text="Montant", bg="white").grid(row=0, column=1, sticky="w")
        tk.Label(n_inner, text="Date", bg="white").grid(row=0, column=2, sticky="w")
        
        cb_mode_bl = ttk.Combobox(n_inner, values=["ESPECE", "CHEQUE"])
        cb_mode_bl.set("ESPECE")
        cb_mode_bl.grid(row=1, column=0, padx=2)
        e_mnt_bl = tk.Entry(n_inner, width=20); e_mnt_bl.grid(row=1, column=1, padx=2)
        e_dt_bl = tk.Entry(n_inner, width=20); e_dt_bl.grid(row=1, column=2, padx=2)
        
        tk.Label(n_inner, text="Notice", bg="white").grid(row=2, column=0, sticky="w")
        e_not_bl = tk.Entry(n_inner, width=50); e_not_bl.grid(row=3, column=0, columnspan=2, sticky="w", padx=2, pady=2)
        
        # Bottom Buttons (Red/Blue/Green)
        btn_row = tk.Frame(n_group, bg="white")
        btn_row.pack(anchor="e", padx=5, pady=8)
        
        def _valider_bl_reg():
            try: mnt = float((e_mnt_bl.get() or "0").strip().replace(",", "."))
            except ValueError: mnt = 0.0
            if mnt <= 0:
                messagebox.showwarning("Montant", "Saisissez un montant > 0.", parent=popup)
                return
            from datetime import datetime
            dt = e_dt_bl.get().strip() or datetime.now().strftime("%Y-%m-%d")
            mode = cb_mode_bl.get() or "ESPECE"
            tree.insert("", "end", values=(dt, mode, f"{mnt:.3f}", "Caisse", "Admin"))
            messagebox.showinfo("Succès", f"Règlement de {mnt:.3f} DT ({mode}) enregistré.", parent=popup)
        def _print_bl_reg():
            try:
                from export_utils import export_treeview_to_excel
                export_treeview_to_excel(tree, "Reglement_BL")
            except Exception as _e:
                messagebox.showinfo("Impression", f"Export: {_e}", parent=popup)
        tk.Button(btn_row, text="Fermer ✕", bg="#c0392b", fg="white", relief="flat", width=15, command=popup.destroy).pack(side="left")
        tk.Button(btn_row, text="Imprimer 🖨️", bg="#0984e3", fg="white", relief="flat", width=15, command=_print_bl_reg).pack(side="left")
        tk.Button(btn_row, text="Valider ✔", bg="#27ae60", fg="white", relief="flat", width=15, command=_valider_bl_reg).pack(side="left")

        # History Table
        cols = ("Date", "Règlement", "Montant", "Caisse", "Par")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=5)
        for c in cols:
            tree.heading(c, text=c)
            
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Purple Header Row
        tree.tag_configure("header", background="#574b90", foreground="white")
        zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
        # tree.insert("", "end", values=("24/06/2021", "CREDIT", "300,000", "☐", "ADMIN"), tags=("header", zebra_tag))

    def show_reglement_comptable(self):
        self.clear_content()

        # Tabs Header
        tab_frame = tk.Frame(self.main_content, bg="white", height=30)
        tab_frame.pack(fill="x")
        tk.Label(tab_frame, text="Tous les documents ✕", font=("Segoe UI", 9), bg="#bdc3c7", fg="white", 
                 padx=10, pady=5, relief="solid", bd=1).pack(side="left")
        tk.Label(tab_frame, text="Documents par fournisseur ✕", font=("Segoe UI", 9), bg="white", 
                 padx=10, pady=5, relief="solid", bd=1).pack(side="left")
        
        # Filter Bar
        filter_bar = tk.Frame(self.main_content, bg="white")
        filter_bar.pack(fill="x", padx=5, pady=5)
        
        e_rc_d1 = tk.Entry(filter_bar, width=12); e_rc_d1.pack(side="left")
        tk.Label(filter_bar, text="📅").pack(side="left")
        e_rc_d2 = tk.Entry(filter_bar, width=12); e_rc_d2.pack(side="left", padx=5)
        def _load_rc_docs():
            for i in tree.get_children(): tree.delete(i)
            q_sup = e_rc_sup.get().strip().lower()
            conn = None
            try:
                conn = get_db_connection()
                rows = conn.execute("SELECT doc_type, reference, COALESCE(doc_date, date), status, COALESCE(total_ht,0), COALESCE(total_remise,0), COALESCE(timbre_fiscal,0), COALESCE(total_ttc,0), COALESCE(amount_remaining,0), COALESCE(supplier_name, tiers_name, '') FROM purchase_documents ORDER BY id DESC LIMIT 200").fetchall()
                for idx, r in enumerate(rows):
                    if q_sup and q_sup not in str(r[9]).lower():
                        continue
                    tag = "evenrow" if idx % 2 == 0 else "oddrow"
                    tree.insert("", "end", values=("☐", r[0], r[1], r[2], r[3], f"{r[4]:.3f}", f"{r[5]:.3f}", f"{r[4]-r[5]:.3f}", f"{r[6]:.3f}", f"{r[7]:.3f}", f"{r[7]:.3f}", f"{r[8]:.3f}", "0.000"), tags=(tag,))
            except Exception as _e:
                print(f"[DB WARN] reglement_comptable: {_e}")
            finally:
                if conn: conn.close()
        tk.Button(filter_bar, text="Période ▼", bg="#f1f5f9", fg="#1e293b", relief="flat", command=_load_rc_docs).pack(side="left", padx=2)
        
        tk.Label(filter_bar, text="Fournisseur:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=10)
        e_rc_sup = tk.Entry(filter_bar, width=30); e_rc_sup.pack(side="left")
        tk.Button(filter_bar, text="👤", bg="#f1f5f9", fg="#1e293b", relief="flat", command=_load_rc_docs).pack(side="left", padx=2)
        
        tk.Button(filter_bar, text="Rechercher", bg="#f1f5f9", fg="#1e293b", relief="flat", command=_load_rc_docs).pack(side="left", padx=10)
        
        # Sub Tabs
        sub_tabs = tk.Frame(self.main_content, bg="white")
        sub_tabs.pack(fill="x", padx=5, pady=(10, 0))
        tk.Label(sub_tabs, text="TOUTES LES DOCUMENTS", font=("Segoe UI", 8, "bold"), bg="white", padx=10, pady=5, relief="solid", bd=1).pack(side="left")
        tk.Label(sub_tabs, text="ORDRE DE PAIEMENT", font=("Segoe UI", 8), bg="#ecf0f1", padx=10, pady=5, relief="solid", bd=1).pack(side="left", padx=2)
        
        # Action Bar
        actions = tk.Frame(self.main_content, bg="white")
        actions.pack(fill="x", padx=5, pady=5)
        
        tk.Label(actions, text="Type", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Entry(actions, width=20).pack(side="left", padx=5)
        tk.Button(actions, text="▼", bg="#0984e3", fg="white", relief="flat", command=_load_rc_docs).pack(side="left")
        
        def _export_rc():
            try:
                from export_utils import export_treeview_to_excel
                export_treeview_to_excel(tree, "Reglement_Comptable")
            except Exception as _e:
                messagebox.showinfo("Impression", f"Export: {_e}", parent=self.window)
        # Right Actions (Clean Datly palette)
        tk.Button(actions, text="États", bg="#f1f5f9", fg="#1e293b", relief="flat", padx=10, command=_export_rc).pack(side="right", padx=3)
        tk.Button(actions, text="Imprimer", bg="#f1f5f9", fg="#1e293b", relief="flat", padx=10, command=_export_rc).pack(side="right", padx=3)
        tk.Button(actions, text="+ Ordre de paiement", bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=12,
                  command=self.open_ordre_paiement_popup).pack(side="right", padx=3)
        
        # Table
        cols = ("Sel", "Pièce", "Numero", "Date", "Statut", "Total H.T", "Total Remise", "Total H.T net", "TF", "Total TTC", "Net a payer", "Reste", "Montant (+/-)")
        tree = ttk.Treeview(self.main_content, columns=cols, show="headings", height=15)
        
        tree.heading("Sel", text="☐")
        tree.column("Sel", width=30)
        for c in cols[1:]:
            tree.heading(c, text=c)
            tree.column(c, width=80)
            
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
            
        tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Bottom Checkbox
        bottom_box = tk.Frame(self.main_content, bg="#ffa5ca", height=30)
        bottom_box.pack(side="bottom", fill="x", padx=5, pady=5)
        tk.Checkbutton(bottom_box, text="Afficher les documents ayant montant +/-", bg="#ffa5ca").pack(side="left", padx=10)

    def open_ordre_paiement_popup(self):
        popup = tk.Toplevel(self.window)
        popup.title("Ordre de paiement")
        popup.geometry("900x650")
        popup.configure(bg="#ecf0f1")

        # Header
        header = tk.Frame(popup, bg="#0984e3", height=30)
        header.pack(fill="x")
        tk.Label(header, text="📑 Ordre de paiement", font=("Segoe UI", 10, "bold"), bg="#0984e3", fg="white").pack(side="left", padx=10)
        # Window controls
        tk.Button(header, text="❐", bg="#0984e3", fg="white", relief="flat", command=lambda: popup.state("zoomed")).pack(side="right")
        tk.Button(header, text="—", bg="#0984e3", fg="white", relief="flat", command=popup.iconify).pack(side="right")

        content = tk.Frame(popup, bg="white")
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Nouveau Section
        top = tk.LabelFrame(content, text="Nouveau", font=("Segoe UI", 9), bg="white")
        top.pack(fill="x", padx=5, pady=5)
        
        tk.Label(top, text="FOURNISSEUR", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)
        tk.Entry(top, width=30).pack(side="left", padx=5)
        tk.Label(top, text="M.F", bg="white").pack(side="left", padx=10)
        tk.Entry(top, width=15).pack(side="left", padx=5)
        tk.Label(top, text="Date", bg="white").pack(side="left", padx=10)
        e_op_date = tk.Entry(top, width=15); e_op_date.pack(side="left", padx=5) # date
        def _fill_op_today():
            from datetime import datetime
            e_op_date.delete(0, "end"); e_op_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        tk.Button(top, text="📅", relief="flat", command=_fill_op_today).pack(side="left")

        # Table
        cols = ("OK", "DOCUMENT", "NUMERO", "DATE", "TOTAL HT", "T.F", "TOTAL TTC", "NET A PAYER", "RESTE A PAYER", "Montant (+/-)")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=8)
        
        tree.heading("OK", text="☑")
        tree.column("OK", width=30, anchor="center")
        for c in cols[1:]:
            tree.heading(c, text=c)
            tree.column(c, width=90, anchor="e")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        
        tree.pack(fill="x", padx=5, pady=5)
        
        # Sample Data
        data = []
        for item in data:
            zebra_tag = "evenrow" if len(tree.get_children()) % 2 == 0 else "oddrow"
            tree.insert("", "end", values=item, tags=(zebra_tag,))

        # Middle Section (Totals, Reglement Form, Observation)
        mid = tk.Frame(content, bg="white")
        mid.pack(fill="x", padx=5, pady=10)
        
        # Left: Totals
        left = tk.Frame(mid, bg="white")
        left.pack(side="left", fill="y")
        
        tk.Label(left, text="Somme", bg="white").pack(anchor="w")
        tk.Label(left, text="0.000", font=("Segoe UI", 9, "bold"), bg="white").pack(anchor="w")
        
        def add_total_row(lbl, val):
            row = tk.Frame(left, bg="white")
            row.pack(fill="x", pady=2)
            tk.Label(row, text=lbl, bg="white").pack(side="left")
            tk.Label(row, text=val, bg="#ffeaa7", width=15, anchor="e").pack(side="right")
            
        add_total_row("TOTAL A PAYER", "0,000")
        add_total_row("TOTAL T.F", "0,000")
        add_total_row("RESTE A PAYER", "0,000")

        # Center: Nouveau Reglement
        center = tk.LabelFrame(mid, text="NOUVEAU REGLEMENT", font=("Segoe UI", 9, "bold"), bg="white", fg="black")
        center.pack(side="left", padx=20, fill="y")
        
        c_row1 = tk.Frame(center, bg="white")
        c_row1.pack(fill="x", pady=5)
        ttk.Combobox(c_row1, values=["ESPECE", "CHEQUE"], width=15).pack(side="left", padx=2) # Type
        tk.Label(c_row1, text="Date", bg="white").pack(side="left")
        tk.Entry(c_row1, width=12).pack(side="left", padx=2)
        
        c_row2 = tk.Frame(center, bg="white")
        c_row2.pack(fill="x", pady=5)
        tk.Label(c_row2, text="Si chèque:", bg="white", font=("Segoe UI", 7)).pack(anchor="w")
        tk.Entry(c_row2, width=20, bg="#ecf0f1").pack(fill="x") # Num cheque
        
        tk.Label(center, text="Montant", bg="white").pack(anchor="w")
        e_op_mnt = tk.Entry(center, width=20); e_op_mnt.pack(fill="x")
        
        # Right: Observation & Add Button
        right = tk.Frame(mid, bg="white")
        right.pack(side="left", fill="both", expand=True)
        
        tk.Label(right, text="OBSERVATION", bg="white").pack(anchor="w")
        e_op_obs = tk.Entry(right, width=30); e_op_obs.pack(anchor="w")
        
        op_total_lbl = None
        def _add_op_line():
            try: mnt = float((e_op_mnt.get() or "0").strip().replace(",", "."))
            except ValueError: mnt = 0.0
            if mnt <= 0:
                messagebox.showwarning("Montant", "Saisissez un montant > 0.", parent=popup)
                return
            from datetime import datetime
            tree_reg.insert("", "end", values=("ESPECE", datetime.now().strftime("%Y-%m-%d"), f"{mnt:.3f}", "", e_op_obs.get().strip(), "✕"))
            tot = 0.0
            for iid in tree_reg.get_children():
                try: tot += float(str(tree_reg.item(iid, "values")[2]).replace(",", "."))
                except Exception as _err:
                    print(f"[WARN] gestion_achats.py:2634: {_err}")
            if op_total_lbl is not None:
                op_total_lbl.config(text=f"{tot:.3f}")
            e_op_mnt.delete(0, "end"); e_op_obs.delete(0, "end")
        tk.Button(right, text="AJOUTER +", bg="#badc58", fg="#2c3e50", relief="flat", font=("Segoe UI", 9, "bold"), command=_add_op_line).pack(side="right", anchor="s", pady=10)

        # Reglement List Table
        cols_reg = ("TYPE", "DATE", "MONTANT", "JUSTIFICATION", "OBSERVATION", "SUPP")
        tree_reg = ttk.Treeview(content, columns=cols_reg, show="headings", height=5)
        for c in cols_reg:
            tree_reg.heading(c, text=c)
            tree_reg.column(c, width=100)
            
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree_reg)
        
        tree_reg.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Footer
        footer = tk.Frame(content, bg="white")
        footer.pack(fill="x", pady=10)
        
        tk.Label(footer, text="Somme", bg="white").pack(anchor="w")
        
        f_row = tk.Frame(footer, bg="white")
        f_row.pack(fill="x")
        
        tk.Label(f_row, text="TOTAL REGLEMENT", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
        op_total_lbl = tk.Label(f_row, text="0,000", bg="#b8e994", width=15, font=("Segoe UI", 10, "bold"))
        op_total_lbl.pack(side="left", padx=10)
        
        def _valider_op():
            rows_cnt = len(tree_reg.get_children())
            if rows_cnt == 0:
                messagebox.showwarning("Ordre de paiement", "Ajoutez au moins un règlement.", parent=popup)
                return
            messagebox.showinfo("Succès", f"Ordre de paiement validé ({rows_cnt} ligne(s), Total: {op_total_lbl.cget('text')} DT).", parent=popup)
            popup.destroy()
        tk.Button(f_row, text="VALIDER +", bg="#0984e3", fg="white", relief="flat", font=("Segoe UI", 9, "bold"), padx=20, command=_valider_op).pack(side="right")


    def create_border_section(self, parent, title, items):
        frame = tk.LabelFrame(parent, text=title, font=("Segoe UI", 9, "bold"), bg="white", fg="#0984e3")
        frame.pack(fill="x", padx=5, pady=5)
        
        inner = tk.Frame(frame, bg="white")
        inner.pack(fill="x", padx=5, pady=5)
        
        for i, (label, val, width) in enumerate(items):
            container = tk.Frame(inner, bg="white")
            container.pack(side="left", padx=10)
            tk.Label(container, text=label, bg="white", font=("Segoe UI", 8)).pack(anchor="w")
            e = tk.Entry(container, width=int(width/10))
            e.insert(0, val)
            e.pack(anchor="w")

    def open_article_editor(self):
        """Open the real ComprehensiveProductForm article editor"""
        from comprehensive_product_form import ComprehensiveProductForm
        ComprehensiveProductForm(self.window)
        return
        editor = tk.Toplevel(self.window)
        editor.title("Editer Fiche Article")
        editor.geometry("600x700")
        editor.configure(bg="white")
        
        # Main container with scrollbar
        main_frame = tk.Frame(editor, bg="white")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Left column - Main fields
        left_col = tk.Frame(main_frame, bg="white")
        left_col.pack(side="left", fill="both", expand=True, padx=5)
        
        # Checkboxes at top
        tk.Checkbutton(left_col, text="Hors Stock (Service, Ligne texte...)", bg="white").pack(anchor="w")
        tk.Checkbutton(left_col, text="Composé", bg="white").pack(anchor="w")
        
        # Price fields
        fields_left = [
            "Prix / Tarif UNT",
            "Prix d'Achat",
            "Prix HT Brut",
            "Remise Achat (Auto)",
            "Divers",
            "Taux TVA"
        ]
        
        for field in fields_left:
            frame = tk.Frame(left_col, bg="white")
            frame.pack(fill="x", pady=2)
            tk.Label(frame, text=field, bg="white", width=20, anchor="w").pack(side="left")
            tk.Entry(frame, width=15).pack(side="left", padx=5)
        
        # Checkboxes
        tk.Checkbutton(left_col, text="Droit Cons", bg="white").pack(anchor="w", pady=2)
        tk.Checkbutton(left_col, text="FODEC (Achat)", bg="white").pack(anchor="w")
        tk.Checkbutton(left_col, text="TPE (Achat)", bg="white").pack(anchor="w")
        tk.Checkbutton(left_col, text="(Ce.Ach)", bg="white").pack(anchor="w")
        
        # More price fields
        more_fields = [
            "Prix TTC S.T",
            "Transport",
            "Prix Bors TTC",
            "Le-compte",
            "Prix Net HT (G.Ach)",
            "Prix Net (G.Ach)",
            "Droit Prix % (Bors TTC)",
            "Prix Bors % (Bors TTC)",
            "Bénéfice Brut",
            "Bénéfice Brut %"
        ]
        
        for field in more_fields:
            frame = tk.Frame(left_col, bg="white")
            frame.pack(fill="x", pady=2)
            tk.Label(frame, text=field, bg="white", width=20, anchor="w", font=("Segoe UI", 8)).pack(side="left")
            tk.Entry(frame, width=15).pack(side="left", padx=5)
        
        # Right column - Additional fields
        right_col = tk.Frame(main_frame, bg="white")
        right_col.pack(side="right", fill="both", expand=True, padx=5)
        
        # Tabs
        tabs_frame = tk.Frame(right_col, bg="white")
        tabs_frame.pack(fill="x")
        tk.Button(tabs_frame, text="Divers", bg="#ecf0f1", relief="flat", padx=10).pack(side="left")
        tk.Button(tabs_frame, text="Photo / Description", bg="white", relief="flat", padx=10).pack(side="left")
        tk.Button(tabs_frame, text="Fournisseur", bg="white", relief="flat", padx=10).pack(side="left")
        
        # Tax and pricing fields
        tk.Label(right_col, text="#Tags", bg="white").pack(anchor="w", pady=5)
        tk.Entry(right_col).pack(fill="x", pady=2)
        
        tk.Label(right_col, text="Désignation", bg="white").pack(anchor="w", pady=5)
        tk.Entry(right_col).pack(fill="x", pady=2)
        
        # TVA section
        tva_frame = tk.Frame(right_col, bg="white")
        tva_frame.pack(fill="x", pady=5)
        
        tk.Checkbutton(tva_frame, text="TVA Achat", bg="white").pack(side="left")
        tk.Checkbutton(tva_frame, text="TVA Vente", bg="white").pack(side="left")
        
        # Tax fields
        tax_fields = [
            ("H.Tax", "H.Tax", "H.Tax"),
            ("Prix TTC", "Prix TTC", "Prix TTC"),
        ]
        
        for f1, f2, f3 in tax_fields:
            frame = tk.Frame(right_col, bg="white")
            frame.pack(fill="x", pady=2)
            tk.Entry(frame, width=10).pack(side="left", padx=2)
            tk.Entry(frame, width=10).pack(side="left", padx=2)
            tk.Entry(frame, width=10).pack(side="left", padx=2)
        
        # Stock fields
        tk.Label(right_col, text="Base de poids", bg="white").pack(anchor="w", pady=5)
        tk.Entry(right_col).pack(fill="x", pady=2)
        
        tk.Label(right_col, text="Suivie de stock", bg="white").pack(anchor="w", pady=5)
        tk.Entry(right_col).pack(fill="x", pady=2)
        
        # Price fields with buttons
        price_fields = [
            "Prix moyenne pondérée",
            "Réévaluation marge",
            "Prix moyenne pondérée"
        ]
        
        for field in price_fields:
            frame = tk.Frame(right_col, bg="white")
            frame.pack(fill="x", pady=2)
            tk.Label(frame, text=field, bg="white", width=20, anchor="w", font=("Segoe UI", 8)).pack(side="left")
            tk.Entry(frame, width=10).pack(side="left", padx=2)
            tk.Button(frame, text="📋", relief="flat", width=2).pack(side="left")
        
        # Checkboxes at bottom
        tk.Checkbutton(right_col, text="Hors état (TVA Achat)", bg="white").pack(anchor="w")
        tk.Checkbutton(right_col, text="À vendre en article disponible", bg="white").pack(anchor="w")
        tk.Checkbutton(right_col, text="Divers (Prix en vente = Prix d'achat)", bg="white").pack(anchor="w")
        
        # Bottom buttons
        btn_frame = tk.Frame(editor, bg="#ecf0f1")
        btn_frame.pack(fill="x", side="bottom", pady=10)
        
        tk.Button(btn_frame, text="Enregistrer", bg="#27ae60", fg="white", 
                 font=("Segoe UI", 10, "bold"), padx=20, pady=5,
                 command=editor.destroy).pack(side="right", padx=5)
        tk.Button(btn_frame, text="Annuler", bg="#95a5a6", fg="white",
                 padx=20, pady=5, command=editor.destroy).pack(side="right", padx=5)
    
    
    def create_new_retenue(self):
        """Create new tax withholding certificate"""
        form = tk.Toplevel(self.window)
        form.title("CERTIFICAT DE RETENUE D'IMPOTS")
        form.geometry("450x400")
        form.configure(bg="white")
        
        # Center the window
        form.update_idletasks()
        x = (form.winfo_screenwidth() - 450) // 2
        y = (form.winfo_screenheight() - 400) // 2
        form.geometry(f"450x400+{x}+{y}")
        
        # Main container
        main = tk.Frame(form, bg="white", padx=20, pady=20)
        main.pack(fill="both", expand=True)
        
        # Date
        date_frame = tk.Frame(main, bg="white")
        date_frame.pack(fill="x", pady=5)
        tk.Label(date_frame, text="Date", bg="white", width=20, anchor="w").pack(side="left")
        date_entry = tk.Entry(date_frame, width=20)
        date_entry.pack(side="left", padx=5)
        date_entry.insert(0, "03/01/2026")
        
        # Société d'ournissement (Supplier)
        supplier_frame = tk.Frame(main, bg="white")
        supplier_frame.pack(fill="x", pady=5)
        tk.Label(supplier_frame, text="Société d'ournissement", bg="white", width=20, anchor="w").pack(side="left")
        supplier_combo = ttk.Combobox(supplier_frame, width=25)
        supplier_combo.pack(side="left", padx=5)
        
        # Montant Brut (Gross Amount)
        brut_frame = tk.Frame(main, bg="white")
        brut_frame.pack(fill="x", pady=5)
        tk.Label(brut_frame, text="Montant Brut", bg="white", width=20, anchor="w").pack(side="left")
        brut_entry = tk.Entry(brut_frame, width=20)
        brut_entry.pack(side="left", padx=5)
        brut_entry.insert(0, "0,000")
        
        # Valeur Retenue (Withholding Value)
        valeur_frame = tk.Frame(main, bg="white")
        valeur_frame.pack(fill="x", pady=5)
        tk.Label(valeur_frame, text="Valeur Retenue", bg="white", width=20, anchor="w").pack(side="left")
        valeur_entry = tk.Entry(valeur_frame, width=20)
        valeur_entry.pack(side="left", padx=5)
        
        # Retenue (Withholding %)
        retenue_frame = tk.Frame(main, bg="white")
        retenue_frame.pack(fill="x", pady=5)
        tk.Label(retenue_frame, text="Retenue", bg="white", width=20, anchor="w").pack(side="left")
        retenue_entry = tk.Entry(retenue_frame, width=20)
        retenue_entry.pack(side="left", padx=5)
        
        # Montant Net (Net Amount)
        net_frame = tk.Frame(main, bg="white")
        net_frame.pack(fill="x", pady=5)
        tk.Label(net_frame, text="Montant Net", bg="white", width=20, anchor="w").pack(side="left")
        net_entry = tk.Entry(net_frame, width=20, bg="#fff9c4")
        net_entry.pack(side="left", padx=5)
        net_entry.insert(0, "0,000")
        
        # Numero Facture (Invoice Number)
        facture_frame = tk.Frame(main, bg="white")
        facture_frame.pack(fill="x", pady=5)
        tk.Label(facture_frame, text="Numero Facture", bg="white", width=20, anchor="w").pack(side="left")
        facture_entry = tk.Entry(facture_frame, width=20)
        facture_entry.pack(side="left", padx=5)
        
        # Checkbox
        tk.Checkbutton(main, text="Annexé comme Règlement Fournisseur", 
                      bg="white", font=("Segoe UI", 9)).pack(anchor="w", pady=10)
        
        # Buttons
        btn_frame = tk.Frame(main, bg="white")
        btn_frame.pack(fill="x", pady=20)
        
        tk.Button(btn_frame, text="📄 Imprimer", bg="#3498db", fg="white",
                 font=("Segoe UI", 9), padx=15, pady=5, relief="flat").pack(side="left", padx=5)
        tk.Button(btn_frame, text="❌ Annuler", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 9), padx=15, pady=5, relief="flat",
                 command=form.destroy).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✓ Valider", bg="#27ae60", fg="white",
                 font=("Segoe UI", 9, "bold"), padx=15, pady=5, relief="flat",
                 command=form.destroy).pack(side="right", padx=5)
    
    def clear_content(self):
        for widget in self.main_content.winfo_children():
            widget.destroy()
        try:
            if hasattr(self, "_main_canvas") and self._main_canvas.winfo_exists():
                self._main_canvas.yview_moveto(0)
            if hasattr(self, "_sync_main_scroll"):
                self.window.after_idle(self._sync_main_scroll)
                self.window.after(80, self._sync_main_scroll)
        except Exception:
            pass
    
    def save_bon_livraison(self, tree):
        """Save Bon de livraison to database"""
        from tkinter import messagebox
        from database import create_purchase_doc, add_purchase_line
        from datetime import datetime
        
        # Get items from tree
        items = tree.get_children()
        if not items:
            messagebox.showwarning("Attention", "Veuillez ajouter au moins un article!", parent=self.window)
            return
        
        try:
            # Create purchase document
            doc_id = create_purchase_doc(
                doc_type="Bon de livraison",
                tiers="JAMLI MOBILE",  # TODO: Get from form
                date=datetime.now().strftime("%Y-%m-%d"),
                ref="BL001"  # TODO: Auto-generate
            )
            
            # Add all lines
            for item in items:
                values = tree.item(item)['values']
                # values: (Sel, Réf, Désignation, Qnt, Pix U.HT, R(%), TVA, Total HT, Prix UTC, Total TTC)
                if len(values) >= 10:
                    add_purchase_line(
                        doc_id=doc_id,
                        ref=values[1],  # Réf
                        name=values[2],  # Désignation
                        qty=float(str(values[3] or 0).replace(",", ".").replace("DT", "").strip() or 0) if values[3] else 1,  # Qnt
                        price=float(str(values[4] or 0).replace(",", ".").replace("DT", "").strip() or 0) if values[4] else 0,  # Prix U.HT
                        tva=float(str(values[6] or 0).replace(",", ".").replace("DT", "").strip() or 0) if values[6] else 19  # TVA
                    )
            
            messagebox.showinfo("Succès", f"Bon de livraison #{doc_id} enregistré!", parent=self.window)
            
            # Clear the form
            for item in items:
                tree.delete(item)
                
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {str(e)}", parent=self.window)
    
    def show_nouveau_menu(self):
        """Show dropdown menu for creating new documents"""
        menu_window = tk.Toplevel(self.window)
        menu_window.title("Nouveau Document")
        menu_window.geometry("250x300")
        menu_window.configure(bg="white")
        menu_window.transient(self.window)
        
        # Position near the Nouveau button
        x = self.window.winfo_x() + self.window.winfo_width() - 270
        y = self.window.winfo_y() + 100
        menu_window.geometry(f"250x300+{x}+{y}")
        
        # Document types
        doc_types = [
            ("Commandes", "F1"),
            ("Bon de réception", "F2"),
            ("Bon de livraison", "F3"),
            ("Bon de retour", ""),
            ("Facture", ""),
            ("Avoir", ""),
            ("Avoir Financier", ""),
        ]
        
        for doc_type, shortcut in doc_types:
            btn_frame = tk.Frame(menu_window, bg="white", relief="solid", bd=1)
            btn_frame.pack(fill="x", padx=5, pady=2)
            
            btn = tk.Button(btn_frame, text=doc_type, font=("Segoe UI", 9), 
                          bg="white", anchor="w", relief="flat", bd=0,
                          command=lambda dt=doc_type: self.create_new_document(dt, menu_window))
            btn.pack(side="left", fill="x", expand=True, padx=5, pady=5)
            
            if shortcut:
                tk.Label(btn_frame, text=shortcut, font=("Segoe UI", 8), 
                        bg="white", fg="gray").pack(side="right", padx=5)
    

    def show_reglement_comptable_window(self):
         self.clear_content()
         # Placeholder for Accounting View
         tk.Label(self.main_content, text="Règlement Comptable (À venir)", font=("Segoe UI", 20)).pack(pady=50)

    def show_ordre_paiement_window(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        
        container = tk.Frame(self.main_content, bg="white")
        container.pack(fill="both", expand=True)
        OrdrePaiementView(container)

    def show_reception(self, po_id=None):
        self.clear_content()
        self.set_right_sidebar_visibility(False)
        container = tk.Frame(self.main_content, bg="white")
        container.pack(fill="both", expand=True)
        BonReceptionView(container, po_id=po_id)

    def show_reception_history(self):
        self.clear_content()
        self.set_right_sidebar_visibility(False)
        container = tk.Frame(self.main_content, bg="white")
        container.pack(fill="both", expand=True)
        ReceptionHistoryView(container)

    def show_delivery(self):
        """Show the Reception/Delivery entry view for purchases"""
        self.show_reception()

    def show_en_attente_reception(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        
        # Dedicated View for Logistics Radar
        PendingArrivalsView(self.main_content, controller=self)

    def show_en_attente_reglement(self):
        self.clear_content()
        self.set_right_sidebar_visibility(False)
        AccountsPayableView(self.main_content, controller=self)


    def show_fiche_retour(self):
        self.clear_content()
        self.set_right_sidebar_visibility(False)
        # Professional View for F7 Returns
        from supplier_return_view import SupplierReturnView
        SupplierReturnView(self.main_content)

    def show_avoir_financier(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        # Professional View for Financial Credits / Bonuses
        FinancialCreditView(self.main_content)

    def show_ordre_paiement(self):
        # This opens the popup for payment orders
        self.open_ordre_paiement_popup()


    def show_liste_reglements(self):
        self.clear_content()
        self.set_right_sidebar_visibility(False)
        # Header for the new page
        header = tk.Frame(self.main_content, bg="white", height=50)
        header.pack(fill="x", padx=10, pady=10)
        tk.Label(header, text="🧾 Liste des Règlements (Master Ledger)", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        container = tk.Frame(self.main_content, bg="white")
        container.pack(fill="both", expand=True)
        MasterPaymentLedgerView(container)

    def show_purchase_stats(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        container = tk.Frame(self.main_content, bg="white")
        container.pack(fill="both", expand=True)
        PurchaseStatsView(container)

    def show_payment_linker(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        # Header
        header = tk.Frame(self.main_content, bg="white", height=50)
        header.pack(fill="x", padx=10, pady=10)
        tk.Label(header, text="🔗 Affectation des Règlements", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        container = tk.Frame(self.main_content, bg="white")
        container.pack(fill="both", expand=True)
        PaymentLinkerView(container)
    
    def create_new_document(self, doc_type, menu_window):
        """Create a new document of the specified type"""
        menu_window.destroy()
        
        # Map document types to their respective methods
        if doc_type == "Commandes":
            self.show_document_editor("Commandes", "commande")
        elif doc_type == "Bon de réception":
            self.show_reception()
        elif doc_type == "Bon de livraison":
            self.show_delivery()
        elif doc_type == "Bon de retour":
            self.show_document_editor("Bon de Retour", "retour")
        elif doc_type == "Facture":
            self.show_document_editor("Facture Achat", "facture")
        elif doc_type == "Avoir":
            self.show_document_editor("Avoir", "avoir")
        elif doc_type == "Avoir Financier":
            self.show_document_editor("Avoir Financier", "avoir_fin")


    def open_purchase_order(self):
        try:
            from purchase_order_gui import PurchaseOrderWindow
            PurchaseOrderWindow(self.window)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'ouverture de la Commande: {str(e)}", parent=self.window)

    def open_purchase_invoice(self):
        try:
            from purchase_invoice_gui import PurchaseInvoiceWindow
            PurchaseInvoiceWindow(self.window)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'ouverture de la Facture: {str(e)}", parent=self.window)

    def open_purchase_credit_note(self):
        try:
            from purchase_credit_note_gui import PurchaseCreditNoteWindow
            PurchaseCreditNoteWindow(self.window)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'ouverture de l'Avoir: {str(e)}", parent=self.window)

    def show_transfer_archive(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        # Professional Inter-Depot Movement Archive
        InterDepotTransferView(self.main_content)

    # show_procurement_planning method removed

    def show_packing_list(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        # Official Certification & Packing List
        PackingListView(self.main_content)

    # show_procurement_summary method removed

    def show_tax_audit(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        # Tunisian Purchase Tax Compliance & Audit
        TaxAuditView(self.main_content)

    def show_withholding_tax(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        # Tunisian Withholding Tax Certificate (RS)
        WithholdingTaxView(self.main_content)

    def show_deposit_contract(self):
        self.clear_content()
        self.set_right_sidebar_visibility(True)
        # Consignment / Depositary Management
        DepositContractView(self.main_content)


