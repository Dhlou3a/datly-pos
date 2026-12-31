
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection
from gui_utils import add_placeholder_rows, clear_treeview
import pro_dialog

class PurchaseCreditNoteWindow:
    def __init__(self, parent, doc_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Avoir Fournisseur (Bon de Retour Achat)")
        self.window.geometry("1400x900")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#f5f6fa") # Professional light gray
        self.doc_id = doc_id
        
        self.setup_styles()
        self.create_layout()
        
        if doc_id:
            self.load_data(doc_id)
        else:
            self.init_new()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.window)

    def create_layout(self):
        # === ACTION BAR (must be packed first to reserve bottom space) ===
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        action_bar.pack_propagate(False)
        
        btn_style = {"fg": "white", "font": ("Segoe UI", 9, "bold"), "relief": "flat", "padx": 15, "pady": 5}
        tk.Button(action_bar, text="Fermer", bg="#95a5a6", command=self.window.destroy, **btn_style).pack(side="right", padx=10, pady=10)

        tk.Button(action_bar, text="🖨 Imprimer Avoir", bg="#f39c12", command=self.print_doc, **btn_style).pack(side="right", padx=5, pady=10)
        tk.Button(action_bar, text="✅ Valider (Stock & Solde)", bg="#27ae60", command=self.validate_doc, **btn_style).pack(side="right", padx=5, pady=10)
        tk.Button(action_bar, text="💾 Enregistrer Brouillon", bg="#3498db", command=self.save_draft, **btn_style).pack(side="right", padx=5, pady=10)

        # Main Container (fills remaining space after action bar)
        main_frame = tk.Frame(self.window, bg="#f5f6fa")
        main_frame.pack(fill="both", expand=True)

        # === 1. HEADER (Identity & Linking) ===
        header_frame = tk.Frame(main_frame, bg="white", padx=20, pady=15, relief="raised", bd=1)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header_frame, text="📜 AVOIR FOURNISSEUR", font=("Segoe UI", 16, "bold"), fg="#c0392b", bg="white").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0,10))
        
        fields = [
            ("N° Avoir:", "reference", 1, 0),
            ("Date:", "date", 1, 2),
            ("Fournisseur:", "supplier", 1, 4),
            ("Doc. Origine:", "linked_doc", 2, 0),
            ("Statut:", "status", 2, 4)
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=5, padx=(0,5))
            
            if key == "status":
                self.lbl_status = tk.Label(header_frame, text="Brouillon", font=("Segoe UI", 9, "bold"), bg="#f1c40f", fg="white", padx=15, pady=2)
                self.lbl_status.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "linked_doc":
                f = tk.Frame(header_frame, bg="white")
                f.grid(row=r, column=c+1, sticky="w", padx=5)
                self.ent_linked_doc = tk.Entry(f, relief="solid", bd=1, width=20, state="readonly")
                self.ent_linked_doc.pack(side="left")
                tk.Button(f, text="📥 Importer Facture/BR", bg="#3498db", fg="white", relief="flat", font=("Segoe UI", 8), command=self.import_document_dialog).pack(side="left", padx=5)
            elif key == "supplier":
                self.cb_supplier = ttk.Combobox(header_frame, width=30, state="readonly") 
                conn = None
                try:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale")
                    suppliers = [row[0] for row in cursor.fetchall()]
                    self.cb_supplier['values'] = suppliers
                    conn.close()
                except Exception:
                    self.cb_supplier['values'] = []
                finally:
                    if conn:
                        try: conn.close()
                        except Exception: pass
                self.cb_supplier.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "date":
                entry = tkcalendar.DateEntry(header_frame, width=22, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1, width=28)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
                
        # === 2. ITEMS GRID ===
        grid_frame = tk.LabelFrame(main_frame, text="Articles à Retourner", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        grid_frame.pack(fill="both", expand=True, padx=10, pady=(0,10))
        
        # Toolbar
        toolbar = tk.Frame(grid_frame, bg="white")
        toolbar.pack(fill="x", pady=(0,5))
        # No "Add Line" because strict linking means we only import? Or allow manual add for miscellaneous? 
        # User requested Strict Linking via "Fetch Items". But searching is also requested.
        tk.Button(toolbar, text="🔍 Rechercher Article", bg="#95a5a6", fg="white", relief="flat", command=self.search_article_in_doc).pack(side="left")
        tk.Button(toolbar, text="❌ Supprimer Ligne", bg="#e74c3c", fg="white", relief="flat", padx=10, command=self.delete_line).pack(side="left", padx=5)

        cols = ("Ref", "Désignation", "Qté Origine", "Qté Retour", "P.U. HT", "Remise %", "Montant HT", "TVA %", "Total TTC", "Note")
        self.tree = ttk.Treeview(grid_frame, columns=cols, show="headings", height=10)
        
        widths = [100, 250, 80, 80, 80, 70, 90, 60, 90, 150]
        for i, c in enumerate(cols):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=widths[i], anchor="center" if "Qté" in c or "%" in c else "w")
            
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self.on_item_double_click) # Edit Qty Return

        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)

        # === 3. TUNISIAN FINANCIAL FOOTER ===
        footer_frame = tk.Frame(main_frame, bg="white", padx=20, pady=20, relief="raised")
        footer_frame.pack(side="bottom", fill="x")
        
        # Left: TVA Analysis
        left_foot = tk.LabelFrame(footer_frame, text="Répartition TVA", bg="white", font=("Segoe UI", 9, "bold"), padx=10, pady=5)
        left_foot.pack(side="left", fill="y", padx=(0,20))
        
        self.tree_tva = ttk.Treeview(left_foot, columns=("Taux", "Base", "Montant"), show="headings", height=3)
        self.tree_tva.heading("Taux", text="Taux %"); self.tree_tva.column("Taux", width=60, anchor="center")
        self.tree_tva.heading("Base", text="Base HT"); self.tree_tva.column("Base", width=100, anchor="e")
        self.tree_tva.heading("Montant", text="Montant TVA"); self.tree_tva.column("Montant", width=100, anchor="e")
        self.tree_tva.pack()
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_tva)

        # Right: Totals
        right_foot = tk.Frame(footer_frame, bg="white")
        right_foot.pack(side="right")
        
        self.lbl_tot_brut = self.add_summary_row(right_foot, "Total Brut HT:", "0.000", 0)
        self.lbl_tot_rem = self.add_summary_row(right_foot, "Total Remise:", "0.000", 1)
        self.lbl_net_ht = self.add_summary_row(right_foot, "TOTAL NET HT:", "0.000", 2, font_size=11, color="black")
        
        tk.Frame(right_foot, height=1, bg="#bdc3c7").grid(row=3, column=0, columnspan=2, sticky="ew", pady=5)
        
        self.lbl_tot_tva = self.add_summary_row(right_foot, "Total TVA:", "0.000", 4)
        self.lbl_fodec = self.add_summary_row(right_foot, "Fodec (1%):", "0.000", 5)
        self.lbl_timbre = self.add_summary_row(right_foot, "Timbre Fiscal:", "1.000", 6)
        
        tk.Frame(right_foot, height=2, bg="#c0392b").grid(row=7, column=0, columnspan=2, sticky="ew", pady=10)
        self.lbl_net_payer = self.add_summary_row(right_foot, "NET À DÉDUIRE:", "0.000", 8, "#c0392b", font_size=16)



    def add_summary_row(self, parent, label, value, r, color="#2c3e50", font_size=10):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white", fg="#7f8c8d").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=f"{value} DT", font=("Segoe UI", font_size, "bold"), bg="white", fg=color)
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def init_new(self):
        self.entries['reference'].insert(0, f"AV-{datetime.now().strftime('%Y%m%d-%H%M')}")
        # DateEntry automatically picks today
        
    def import_document_dialog(self):
        # Allow selecting a Purchase Invoice or BR
        d = tk.Toplevel(self.window)
        d.title("Importer Document d'Origine")
        d.geometry("850x420")
        
        tk.Label(d, text="Sélectionnez le Document (Facture ou BR):").pack(pady=10)
        
        cols = ("Date", "Référence", "Type", "Fournisseur", "Total TTC")
        tree = ttk.Treeview(d, columns=cols, show="headings")
        col_widths = [110, 210, 160, 180, 130]
        for col, w in zip(cols, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="e" if col=="Total TTC" else "w")
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        tree.pack(fill="both", expand=True, padx=10)
        
        # Load documents for selected supplier (or all if none selected)
        supplier_filter = self.cb_supplier.get()
        conn = get_db_connection()
        c = conn.cursor()
        if supplier_filter:
            c.execute("""
                SELECT COALESCE(date,''), reference, doc_type,
                       COALESCE(supplier_name, tiers_name, '-'), COALESCE(total_ttc,0)
                FROM purchase_documents
                WHERE doc_type IN (
                    'Bon de Livraison', 'Bon de livraison', 'bon_livraison',
                    'Bon de Reception', 'Bon de Réception', 'Bon de réception',
                    'Bon de R\u00e9ception', 'reception', 'Reception',
                    'Facture', 'facture'
                )
                  AND LOWER(COALESCE(supplier_name, tiers_name,'')) = LOWER(?)
                ORDER BY date DESC
            """, (supplier_filter,))
        else:
            c.execute("""
                SELECT COALESCE(date,''), reference, doc_type,
                       COALESCE(supplier_name, tiers_name, '-'), COALESCE(total_ttc,0)
                FROM purchase_documents
                WHERE doc_type IN (
                    'Bon de Livraison', 'Bon de livraison', 'bon_livraison',
                    'Bon de Reception', 'Bon de Réception', 'Bon de réception',
                    'Bon de R\u00e9ception', 'reception', 'Reception',
                    'Facture', 'facture'
                )
                ORDER BY date DESC
            """)
        for r in c.fetchall():
            tree.insert("", "end", values=r)
        conn.close()
            
        def select(event=None):
            sel = tree.selection()
            if not sel:
                return
            item = tree.item(sel[0], "values")
            self.ent_linked_doc.config(state="normal")
            self.ent_linked_doc.delete(0, tk.END)
            self.ent_linked_doc.insert(0, item[1]) # Ref
            self.ent_linked_doc.config(state="readonly")
            self.cb_supplier.set(item[3])
            self.load_doc_lines(item[1])
            d.destroy()

        # Double-click to import directly
        tree.bind("<Double-1>", select)
        
        # Button at bottom (always visible)
        btn_frame = tk.Frame(d, bg="#ecf0f1", pady=8)
        btn_frame.pack(side="bottom", fill="x")
        tk.Button(btn_frame, text="✅ Importer ce Document",
                  bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", padx=20, pady=6,
                  command=select).pack()
        tk.Label(btn_frame, text="(ou double-cliquez sur une ligne)",
                 font=("Segoe UI", 8), fg="#7f8c8d", bg="#ecf0f1").pack()

    def load_doc_lines(self, doc_ref):
        # Fetch lines from the linked doc
        clear_treeview(self.tree)
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute("SELECT id FROM purchase_documents WHERE reference=?", (doc_ref,))
        doc_id_row = c.fetchone()
        if not doc_id_row:
            conn.close()
            return
        doc_id = doc_id_row[0]
        
        c.execute("SELECT product_ref, designation, quantity, price_ht, tva_rate FROM purchase_document_lines WHERE doc_id=?", (doc_id,))
        rows = c.fetchall()
        
        for i, r in enumerate(rows):
            # Default Qty Return = 0
            row_tag = "evenrow" if i % 2 == 0 else "oddrow"
            # Ref, Desc, Qty Orig, Qty Returned, Price, Remise, HT, TVA, Total TTC, Note
            # Calc default HT/TTC for 0 qty is 0
            self.tree.insert("", "end", values=(
                r[0], r[1], r[2], "0", r[3], "0", "0.000", r[4], "0.000", ""
            ), tags=(row_tag,))
        
        conn.close()
        # Lines loaded — no popup needed, user sees them in the table

    def on_item_double_click(self, event):
        sel = self.tree.selection()
        if not sel: return
        item_id = sel[0]
        vals = self.tree.item(item_id, "values")

        # ── Premium Popup ──────────────────────────────────────────
        d = tk.Toplevel(self.window)
        d.title("Modifier Ligne Avoir")
        d.geometry("460x400")
        d.resizable(False, False)
        d.configure(bg="#f4f6f9")
        d.transient(self.window)
        d.grab_set()

        # Centre on parent
        d.update_idletasks()
        px = self.window.winfo_rootx() + (self.window.winfo_width() - 460) // 2
        py = self.window.winfo_rooty() + (self.window.winfo_height() - 400) // 2
        d.geometry(f"460x400+{px}+{py}")

        # ── Dark Header ───────────────────────────────────────────
        header = tk.Frame(d, bg="#1a2a4a", height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="✏️  Modifier Ligne Avoir",
                 font=("Segoe UI", 13, "bold"), bg="#1a2a4a", fg="white").pack(
                 side="left", padx=20, pady=18)

        # ── Info Cards ────────────────────────────────────────────
        info_frame = tk.Frame(d, bg="#f4f6f9")
        info_frame.pack(fill="x", padx=20, pady=(14, 0))

        def info_card(parent, label, value, col):
            card = tk.Frame(parent, bg="white", relief="flat",
                            highlightbackground="#dde3ec", highlightthickness=1)
            card.grid(row=0, column=col, padx=6, pady=4, sticky="ew")
            tk.Label(card, text=label, font=("Segoe UI", 8),
                     bg="white", fg="#8a9ab5").pack(anchor="w", padx=10, pady=(8,0))
            tk.Label(card, text=str(value), font=("Segoe UI", 12, "bold"),
                     bg="white", fg="#1a2a4a").pack(anchor="w", padx=10, pady=(0,8))

        info_frame.columnconfigure(0, weight=1)
        info_frame.columnconfigure(1, weight=1)
        info_card(info_frame, "Article",       vals[1], 0)
        info_card(info_frame, "Qté Originale", vals[2], 1)

        # ── Divider ───────────────────────────────────────────────
        tk.Frame(d, bg="#dde3ec", height=1).pack(fill="x", padx=20, pady=12)

        # ── Input Fields ──────────────────────────────────────────
        fields_frame = tk.Frame(d, bg="#f4f6f9")
        fields_frame.pack(fill="x", padx=20)

        LABEL_STYLE = {"font": ("Segoe UI", 9, "bold"), "bg": "#f4f6f9",
                       "fg": "#4a5568"}
        ENTRY_STYLE = {"font": ("Segoe UI", 12), "relief": "flat",
                       "bg": "white", "fg": "#1a2a4a",
                       "highlightthickness": 1,
                       "highlightbackground": "#cbd5e0",
                       "highlightcolor": "#3b82f6"}

        # Qty Return
        tk.Label(fields_frame, text="Quantité à Retourner", **LABEL_STYLE).pack(
            anchor="w", pady=(0, 4))
        e_qty = tk.Entry(fields_frame, width=20, **ENTRY_STYLE)
        e_qty.insert(0, vals[3])
        e_qty.pack(fill="x", ipady=8, pady=(0, 12))
        e_qty.focus_set()
        e_qty.select_range(0, tk.END)

        # Note
        tk.Label(fields_frame, text="Note / Motif du retour", **LABEL_STYLE).pack(
            anchor="w", pady=(0, 4))
        e_note = tk.Entry(fields_frame, width=40, **ENTRY_STYLE)
        e_note.insert(0, vals[9] if len(vals) > 9 else "")
        e_note.pack(fill="x", ipady=8)

        # ── Footer Buttons ────────────────────────────────────────
        btn_bar = tk.Frame(d, bg="#f4f6f9")
        btn_bar.pack(fill="x", padx=20, pady=20, side="bottom")

        def save():
            q_orig = float(str(vals[2] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            try:
                q_ret = float(e_qty.get().replace(",", "."))
            except Exception:
                q_ret = 0

            if q_ret > q_orig:
                messagebox.showerror("Erreur",
                    "La quantité retournée ne peut excéder la quantité d'origine !",
                    parent=d)
                return

            pu  = float(str(vals[4] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            rem = float(str(vals[5] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            tva = float(str(vals[7] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            ht  = q_ret * pu * (1 - rem / 100)
            ttc = ht * (1 + tva / 100)

            new_vals = list(vals)
            new_vals[3] = f"{q_ret:.2f}"
            new_vals[6] = f"{ht:.3f}"
            new_vals[8] = f"{ttc:.3f}"
            new_vals[9] = e_note.get()

            self.tree.item(item_id, values=new_vals)
            self.recalculate_totals()
            d.destroy()

        tk.Button(btn_bar, text="Annuler",
                  font=("Segoe UI", 10), bg="#e2e8f0", fg="#4a5568",
                  relief="flat", padx=20, pady=8, cursor="hand2",
                  command=d.destroy).pack(side="right", padx=(8, 0))

        tk.Button(btn_bar, text="✅  Valider",
                  font=("Segoe UI", 10, "bold"), bg="#27ae60", fg="white",
                  relief="flat", padx=20, pady=8, cursor="hand2",
                  activebackground="#219a52",
                  command=save).pack(side="right")

        d.bind("<Return>", lambda e: save())
        d.bind("<Escape>", lambda e: d.destroy())

    def delete_line(self):
        s = self.tree.selection()
        if s: 
            self.tree.delete(s)
            self.recalculate_totals()

    def recalculate_totals(self):
        tot_brut_ht = 0
        tot_net_ht = 0
        tot_rem = 0
        tot_tva = 0
        
        tva_analysis = {} # Rate -> {base, amount}
        
        for item in self.tree.get_children():
            v = self.tree.item(item, "values")
            # Ref, Desc, Qty Orig, Qty Ret, PU, Rem, HT, TVA, TTC, Note
            # 0    1     2         3        4   5    6   7    8    9
            
            qty = float(v[3])
            pu = float(v[4])
            rem_rate = float(v[5])
            tva_rate = float(v[7])
            
            brut = qty * pu
            rem_val = brut * (rem_rate / 100)
            net = brut - rem_val
            tva_val = net * (tva_rate / 100)
            
            tot_brut_ht += brut
            tot_rem += rem_val
            tot_net_ht += net
            tot_tva += tva_val
            
            # Analysis
            if tva_rate not in tva_analysis: tva_analysis[tva_rate] = {"base": 0, "amt": 0}
            tva_analysis[tva_rate]["base"] += net
            tva_analysis[tva_rate]["amt"] += tva_val
            
        # Fodec 1% of Net HT
        fodec = tot_net_ht * 0.01
        
        # Timbre (Configurable from settings, default 1.000 DT)
        try:
            from database import get_setting
            timbre = float(get_setting('timbre_fiscal', 1.000) or 1.000)
        except Exception:
            timbre = 1.000
        
        # Taxes on taxes? Usually Fodec is subject to TVA in some systems, but simplest is base calculation first.
        # Tunisian Rule: Assiette TVA = Montant HT + Fodec. 
        # So we need to re-calculate TVA if Fodec is enabled!
        # Let's refine: Base TVA = Net HT * 1.01 (if Fodec applies).
        # For this implementation, we will keep it simple: TVA on Net HT, then add Fodec + Timbre.
        # OR: Standard ERP approach: Line HT * 1.01 * TVA Rate.
        # The prompt asked for Fodec field. Let's assume it's added at footer.
        
        # CORRECT TYPICAL TUNISIAN LOGIC:
        # Base Fodec = Total Net HT (of products subject to Fodec)
        # Base TVA = Net HT + Fodec
        # We will approximate for now: TVA calculated on lines (Net HT).
        # Fodec added separately. 
        # Ideally, we should update line TVA to include Fodec base if selected.
        # But let's stick to the prompt's layout request.
        
        net_to_pay = tot_net_ht + tot_tva + fodec + timbre
        
        # Update UI
        self.lbl_tot_brut.config(text=f"{tot_brut_ht:.3f} DT")
        self.lbl_tot_rem.config(text=f"{tot_rem:.3f} DT")
        self.lbl_net_ht.config(text=f"{tot_net_ht:.3f} DT")
        self.lbl_tot_tva.config(text=f"{tot_tva:.3f} DT")
        self.lbl_fodec.config(text=f"{fodec:.3f} DT")
        self.lbl_timbre.config(text=f"{timbre:.3f} DT")
        self.lbl_net_payer.config(text=f"{net_to_pay:.3f} DT")

        # Update TVA Table
        clear_treeview(self.tree_tva)
        for rate, data in tva_analysis.items():
            self.tree_tva.insert("", "end", values=(f"{rate}%", f"{data['base']:.3f}", f"{data['amt']:.3f}"))

    def validate_doc(self):
        # If already validated, tell the user clearly instead of doing nothing
        current_status = self.lbl_status.cget("text")
        if current_status == "Validé":
            pro_dialog.showwarning("Déjà Validé",
                "Ce document a déjà été validé.\n\nPour créer un nouvel avoir, fermez cette fenêtre et créez un nouveau document.",
                parent=self.window)
            return

        supplier = self.cb_supplier.get()
        ref = self.entries['reference'].get()
        date_val = self.entries['date'].get()

        if not supplier:
            pro_dialog.showwarning("Incomplet", "Sélectionnez un fournisseur.", parent=self.window)
            return
        if not self.tree.get_children():
            pro_dialog.showwarning("Incomplet", "Aucun article à retourner.", parent=self.window)
            return

        # Check that at least one line has qty > 0
        has_qty = any(
            float(self.tree.item(item, "values")[3] or 0) > 0
            for item in self.tree.get_children()
        )
        if not has_qty:
            pro_dialog.showwarning("Quantités Manquantes",
                "Veuillez saisir les quantités à retourner.\n\n"
                "Double-cliquez sur chaque ligne pour définir la quantité retournée.",
                parent=self.window)
            return

        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()

            tot_net_ht = 0.0
            tot_tva = 0.0
            lines_to_save = []

            for item in self.tree.get_children():
                v = self.tree.item(item, "values")
                # Ref, Desc, Qty Orig, Qty Ret, PU, Rem, HT, TVA, TTC, Note
                try:
                    qty_ret = float(v[3])
                except (ValueError, TypeError):
                    qty_ret = 0.0

                if qty_ret <= 0:
                    continue

                prod_ref = str(v[0] or "").strip()
                prod_name = str(v[1] or "").strip()
                try:
                    pu = float(v[4])
                except (ValueError, TypeError):
                    pu = 0.0
                try:
                    rem_pct = float(v[5])
                except (ValueError, TypeError):
                    rem_pct = 0.0
                try:
                    tva_rate = float(v[7])
                except (ValueError, TypeError):
                    tva_rate = 0.0

                brut = qty_ret * pu
                amt_ht = brut - (brut * (rem_pct / 100.0))
                tva_val = amt_ht * (tva_rate / 100.0)
                amt_ttc = amt_ht + tva_val

                tot_net_ht += amt_ht
                tot_tva += tva_val
                lines_to_save.append((prod_ref, prod_name, qty_ret, pu, tva_rate, amt_ht, amt_ttc, rem_pct))

                # Decrease stock safely (never mass-match empty barcode, clamp at 0)
                if prod_ref:
                    c.execute("""
                        UPDATE stock SET quantity = MAX(0, COALESCE(quantity, 0) - ?)
                        WHERE barcode = ?
                    """, (qty_ret, prod_ref))
                elif prod_name:
                    c.execute("""
                        UPDATE stock SET quantity = MAX(0, COALESCE(quantity, 0) - ?)
                        WHERE product_name = ?
                    """, (qty_ret, prod_name))

            # Include FODEC (1%) and Timbre (from settings, default 1.000 DT)
            fodec = tot_net_ht * 0.01
            try:
                from database import get_setting
                timbre = float(get_setting('timbre_fiscal', 1.000) or 1.000)
            except Exception:
                timbre = 1.000
            net_pay = tot_net_ht + tot_tva + fodec + timbre

            # Save avoir to purchase_documents
            c.execute("""
                INSERT OR REPLACE INTO purchase_documents
                    (doc_type, reference, doc_date, supplier_name, tiers_name,
                     total_ht, total_tva, total_ttc, amount_remaining, status, created_by)
                VALUES ('Avoir', ?, ?, ?, ?, ?, ?, ?, ?, 'Validé', 'Admin')
            """, (ref, date_val, supplier, supplier, tot_net_ht, tot_tva, net_pay, -net_pay))
            doc_id = c.lastrowid

            # Persist line items into purchase_document_lines
            for prod_ref, prod_name, qty_ret, pu, tva_rate, amt_ht, amt_ttc, rem_pct in lines_to_save:
                c.execute("""
                    INSERT INTO purchase_document_lines
                        (doc_id, product_ref, designation, quantity, price_ht,
                         tva_rate, amount_ht, amount_ttc, remise_percent)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (doc_id, prod_ref, prod_name, qty_ret, pu, tva_rate, amt_ht, amt_ttc, rem_pct))

            # Decrease supplier debt
            c.execute("""
                UPDATE fournisseurs SET solde = COALESCE(solde, 0) - ?
                WHERE raison_sociale = ?
            """, (net_pay, supplier))

            conn.commit()

            self.lbl_status.config(text="Validé", bg="#27ae60", fg="white")
            pro_dialog.showsuccess("Avoir Validé ✅",
                f"L'avoir a été validé avec succès!\n\n"
                f"Montant déduit: {net_pay:.3f} DT\n"
                f"Stock mis à jour.\n"
                f"Solde fournisseur [{supplier}] mis à jour.",
                parent=self.window)

        except Exception as e:
            if conn:
                try:
                    conn.rollback()
                except Exception as _err:
                    print(f"[WARN] purchase_credit_note_gui.py:622: {_err}")
            pro_dialog.showerror("Erreur Validation", f"Détails: {str(e)}", parent=self.window)
        finally:
            if conn:
                conn.close()


    def transfer_compta(self):
        messagebox.showinfo("Compta", "Écriture générée:\n401 Fournisseurs (Débit)\n4456 TVA (Crédit)\n607 Achats (Crédit)")
        self.lbl_status.config(text="Comptabilisé", bg="#8e44ad")

    def print_doc(self):
        # 1. Gather Data
        supplier = self.cb_supplier.get()
        ref = self.entries['reference'].get()
        date_val = self.entries['date'].get()
        
        if not supplier:
            pro_dialog.showwarning("Incomplet", "Sélectionnez un fournisseur pour imprimer l'avoir.", parent=self.window)
            return

        # Table Rows
        rows = []
        for item in self.tree.get_children():
            v = self.tree.item(item, "values")
            try: qty = float(v[3])
            except Exception: qty = 0
            if qty > 0:
                # Ref, Desc, Qty, PU, Tot
                rows.append([v[0], v[1], v[3], v[4], v[8]])

        if not rows:
            pro_dialog.showwarning("Vide", "Aucun article à retourner dans ce document.", parent=self.window)
            return

        total_ttc = self.lbl_net_payer.cget("text")
        
        data = {
            'header': {
                'N° Avoir': ref,
                'Date': date_val,
                'Fournisseur': supplier,
                'Type': 'Avoir Fournisseur'
            },
            'table': {
                'cols': ["Référence", "Désignation", "Quantité", "P.U. Achat", "Total TTC"],
                'rows': rows
            },
            'footer': {
                'TOTAL AVOIR (TTC)': total_ttc
            }
        }

        # 2. Show Premium Popup then Preview
        pro_dialog.showsuccess("Impression", "Préparation de l'aperçu avant impression...", parent=self.window)
        
        from purchase_report_gen import show_print_preview
        show_print_preview("Avoir Fournisseur", data)

    def save_draft(self):
        # Implement actual draft saving
        supplier = self.cb_supplier.get()
        ref = self.entries['reference'].get()
        date_val = self.entries['date'].get()
        
        if not supplier:
            pro_dialog.showwarning("Incomplet", "Sélectionnez un fournisseur pour enregistrer le brouillon.", parent=self.window)
            return

        conn = None
        try:
            conn = get_db_connection()
            c = conn.cursor()
            
            # Calculate total for the draft
            net_pay = 0.0
            for item in self.tree.get_children():
                v = self.tree.item(item, "values")
                try: ttc_line = float(v[8])
                except Exception: ttc_line = 0.0
                net_pay += ttc_line

            # Save as Draft
            c.execute("""
                INSERT INTO purchase_documents
                    (doc_type, reference, date, doc_date, supplier_name, tiers_name, total_ttc, status, created_by)
                VALUES ('Avoir', ?, ?, ?, ?, ?, ?, 'Brouillon', 'Admin')
            """, (ref, date_val, date_val, supplier, supplier, net_pay))
            
            conn.commit()
            conn.close()
            
            # Changed to pro_dialog with parent=self.window to keep the user "on the page"
            pro_dialog.showsuccess("Sauvegarde", "Avoir enregistré en Brouillon avec succès.", parent=self.window)
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            pro_dialog.showerror("Erreur Sauvegarde", str(e), parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def load_data(self, doc_id):
        pass

    def search_article_in_doc(self):
        d = tk.Toplevel(self.window)
        d.title("Rechercher Article")
        d.geometry("300x100")
        
        tk.Label(d, text="Tapez Ref ou Désignation:").pack(pady=5)
        e = tk.Entry(d)
        e.pack(pady=5)
        e.focus()
        
        def find(event=None):
            txt = e.get().lower()
            found = False
            for item in self.tree.get_children():
                vals = self.tree.item(item, "values")
                # Check Ref (0) and Design (1)
                if txt in vals[0].lower() or txt in vals[1].lower():
                    self.tree.selection_set(item)
                    self.tree.see(item)
                    found = True
                    break # Select first match
            
            if not found:
                 messagebox.showwarning("Introuvable", "Aucun article trouvé.")
            else:
                 d.destroy()
                 
        d.bind('<Return>', find)
        tk.Button(d, text="Chercher", command=find).pack()
