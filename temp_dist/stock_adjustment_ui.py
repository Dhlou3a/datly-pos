import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME
from ui_utils import show_toast

class StockAdjustmentView:
    def __init__(self, parent):
        self.parent = parent
        self.selected_product_id = None
        self.setup_ui()

    def setup_ui(self):
        self.main_layout = tk.Frame(self.parent, bg="#f0f2f5")
        self.main_layout.pack(fill="both", expand=True)

        # ── TOP HEADER BAR ─────────────────────────────────────────────
        header = tk.Frame(self.main_layout, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="⚖️  Correction Manuelle du Stock",
                 font=("Segoe UI", 14, "bold"), bg="#2c3e50", fg="white").pack(
                 side="left", padx=20, pady=15)

        tk.Label(header, text="Modifiez directement la quantité réelle d'un article",
                 font=("Segoe UI", 9), bg="#2c3e50", fg="#95a5a6").pack(
                 side="left", padx=5, pady=20)

        # ── MAIN BODY ──────────────────────────────────────────────────
        body = tk.Frame(self.main_layout, bg="#f0f2f5")
        body.pack(fill="both", expand=True, padx=30, pady=25)

        # ── LEFT PANEL: Search + Info ──────────────────────────────────
        left = tk.Frame(body, bg="white", relief="flat",
                        highlightbackground="#dfe6e9", highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 15))

        # Section title
        sec_head = tk.Frame(left, bg="#ecf0f1", height=40)
        sec_head.pack(fill="x")
        sec_head.pack_propagate(False)
        tk.Label(sec_head, text="🔍  Rechercher l'article",
                 font=("Segoe UI", 10, "bold"), bg="#ecf0f1", fg="#2c3e50").pack(
                 side="left", padx=15, pady=10)

        # Search bar
        search_area = tk.Frame(left, bg="white", pady=20, padx=20)
        search_area.pack(fill="x")

        search_row = tk.Frame(search_area, bg="#f1f2f6", highlightbackground="#bdc3c7",
                              highlightthickness=1)
        search_row.pack(fill="x")

        self.ent_search = tk.Entry(search_row, relief="flat", bg="#f1f2f6",
                                   font=("Segoe UI", 12), bd=0)
        self.ent_search.pack(side="left", fill="x", expand=True, padx=12, pady=10)
        self.ent_search.insert(0, "Scannez ou entrez un code / nom...")
        self.ent_search.config(fg="#95a5a6")
        self.ent_search.bind("<FocusIn>", self._on_search_focus_in)
        self.ent_search.bind("<FocusOut>", self._on_search_focus_out)
        self.ent_search.bind("<Return>", lambda e: self.search_product())

        tk.Button(search_row, text="RECHERCHER", bg="#3498db", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=15,
                  cursor="hand2", command=self.search_product).pack(side="right", padx=5, pady=5)

        # Separator
        tk.Frame(left, bg="#ecf0f1", height=1).pack(fill="x", padx=20)

        # Product info panel
        info_area = tk.Frame(left, bg="white", pady=20, padx=20)
        info_area.pack(fill="x")

        # Designation row
        tk.Label(info_area, text="DÉSIGNATION", font=("Segoe UI", 8, "bold"),
                 bg="white", fg="#95a5a6").grid(row=0, column=0, sticky="w", pady=(0, 3))
        self.lbl_name = tk.Label(info_area, text="---",
                                  font=("Segoe UI", 13, "bold"), bg="white", fg="#2980b9",
                                  wraplength=350, justify="left")
        self.lbl_name.grid(row=1, column=0, sticky="w", padx=(0, 30))

        # Current stock
        tk.Label(info_area, text="STOCK ACTUEL", font=("Segoe UI", 8, "bold"),
                 bg="white", fg="#95a5a6").grid(row=0, column=1, sticky="e")
        self.lbl_stock = tk.Label(info_area, text="0.00",
                                   font=("Segoe UI", 20, "bold"), bg="white", fg="#2c3e50")
        self.lbl_stock.grid(row=1, column=1, sticky="e")

        info_area.columnconfigure(0, weight=1)

        # Recent log panel (placeholder for context)
        log_head = tk.Frame(left, bg="#ecf0f1", height=36)
        log_head.pack(fill="x", pady=(10, 0))
        log_head.pack_propagate(False)
        tk.Label(log_head, text="📋  Derniers mouvements",
                 font=("Segoe UI", 9, "bold"), bg="#ecf0f1", fg="#2c3e50").pack(
                 side="left", padx=15, pady=8)

        log_frame = tk.Frame(left, bg="white")
        log_frame.pack(fill="both", expand=True, padx=15, pady=10)

        cols = ("date", "ancien", "nouveau", "diff", "motif")
        self.log_tree = ttk.Treeview(log_frame, columns=cols, show="headings", height=8)
        self.log_tree.heading("date",    text="Date")
        self.log_tree.heading("ancien",  text="Avant")
        self.log_tree.heading("nouveau", text="Après")
        self.log_tree.heading("diff",    text="Δ")
        self.log_tree.heading("motif",   text="Motif")
        self.log_tree.column("date",    width=130)
        self.log_tree.column("ancien",  width=70, anchor="center")
        self.log_tree.column("nouveau", width=70, anchor="center")
        self.log_tree.column("diff",    width=60, anchor="center")
        self.log_tree.column("motif",   width=200)

        try:
            from table_styling import apply_zebra_tags
            apply_zebra_tags(self.log_tree)
        except Exception:
            pass

        sb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_tree.yview)
        self.log_tree.configure(yscrollcommand=sb.set)
        self.log_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        # ── RIGHT PANEL: Correction Form ──────────────────────────────
        right = tk.Frame(body, bg="white", width=340, relief="flat",
                         highlightbackground="#dfe6e9", highlightthickness=1)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        # Right header
        r_head = tk.Frame(right, bg="#27ae60", height=40)
        r_head.pack(fill="x")
        r_head.pack_propagate(False)
        tk.Label(r_head, text="✏️  Appliquer la Correction",
                 font=("Segoe UI", 10, "bold"), bg="#27ae60", fg="white").pack(
                 side="left", padx=15, pady=10)

        form = tk.Frame(right, bg="white", padx=25, pady=25)
        form.pack(fill="both", expand=True)

        # New qty label
        tk.Label(form, text="NOUVELLE QUANTITÉ RÉELLE",
                 font=("Segoe UI", 10, "bold"), bg="white", fg="#e74c3c").pack(anchor="w")

        qty_wrap = tk.Frame(form, bg="#fff5f5", highlightbackground="#e74c3c",
                            highlightthickness=2)
        qty_wrap.pack(fill="x", pady=(8, 25))

        self.ent_new_qty = tk.Entry(qty_wrap, relief="flat", bg="#fff5f5",
                                    font=("Segoe UI", 28, "bold"), justify="center",
                                    fg="#c0392b")
        self.ent_new_qty.pack(fill="x", padx=10, pady=10)

        # Quick adjust buttons
        adj_row = tk.Frame(form, bg="white")
        adj_row.pack(fill="x", pady=(0, 20))

        for lbl, delta in [("-10", -10), ("-1", -1), ("+1", +1), ("+10", +10)]:
            clr = "#e74c3c" if delta < 0 else "#27ae60"
            tk.Button(adj_row, text=lbl, bg=clr, fg="white",
                      font=("Segoe UI", 10, "bold"), relief="flat", width=5,
                      cursor="hand2",
                      command=lambda d=delta: self._quick_adjust(d)).pack(
                      side="left", expand=True, padx=2)

        # Reason
        tk.Label(form, text="Motif (Optionnel)",
                 font=("Segoe UI", 9, "bold"), bg="white", fg="#636e72").pack(anchor="w")

        self.ent_reason = tk.Entry(form, relief="solid", bd=1,
                                   font=("Segoe UI", 10), bg="#fdfdfd")
        self.ent_reason.pack(fill="x", ipady=6, pady=(5, 30))

        # Save button
        tk.Button(form, text="✔  APPLIQUER LA CORRECTION",
                  bg="#27ae60", fg="white", font=("Segoe UI", 12, "bold"),
                  relief="flat", pady=14, cursor="hand2",
                  command=self.apply_adjustment).pack(fill="x")

        # Reset button
        tk.Button(form, text="🔄  Réinitialiser",
                  bg="#f8f9fa", fg="#636e72", font=("Segoe UI", 9),
                  relief="flat", pady=8, cursor="hand2",
                  command=self.reset_form).pack(fill="x", pady=(8, 0))

        tk.Label(form, text="L'historique est enregistré dans le journal des stocks.",
                 font=("Segoe UI", 8, "italic"), bg="white", fg="#b2bec3",
                 wraplength=280, justify="center").pack(pady=15)

        self.ent_search.focus_set()

    # ── Placeholder text helpers ──────────────────────────────────────
    PLACEHOLDER = "Scannez ou entrez un code / nom..."

    def _on_search_focus_in(self, e):
        if self.ent_search.get() == self.PLACEHOLDER:
            self.ent_search.delete(0, tk.END)
            self.ent_search.config(fg="#2c3e50")

    def _on_search_focus_out(self, e):
        if not self.ent_search.get():
            self.ent_search.insert(0, self.PLACEHOLDER)
            self.ent_search.config(fg="#95a5a6")

    # ── Quick adjust helper ───────────────────────────────────────────
    def _quick_adjust(self, delta):
        try:
            cur = float(self.ent_new_qty.get() or 0)
        except ValueError:
            cur = 0
        val = max(0, cur + delta)
        self.ent_new_qty.delete(0, tk.END)
        self.ent_new_qty.insert(0, str(val))

    # ── Search product ────────────────────────────────────────────────
    def search_product(self):
        term = self.ent_search.get().strip()
        if not term or term == self.PLACEHOLDER:
            return

        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, product_name, quantity FROM stock WHERE (barcode=? OR product_name LIKE ?)",
                (term, f"%{term}%")
            )
            prod = cursor.fetchone()
            conn.close()

            if prod:
                self.selected_product_id = prod[0]
                self.lbl_name.config(text=prod[1])
                self.lbl_stock.config(text=f"{prod[2]:.2f}")
                self.ent_new_qty.delete(0, tk.END)
                self.ent_new_qty.insert(0, str(prod[2]))
                self.ent_new_qty.focus()
                self._load_logs(prod[0])
            else:
                show_toast(self.parent, "Produit non trouvé", mode="warning")
                self.reset_form()
        except Exception as e:
            print(f"Search Error: {e}")

    # ── Load logs for selected product ────────────────────────────────
    def _load_logs(self, product_id):
        for row in self.log_tree.get_children():
            self.log_tree.delete(row)
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute(
                """SELECT created_at, old_quantity, new_quantity, quantity_change, reason
                   FROM stock_logs
                   WHERE action_type = 'Correction Manuelle'
                   ORDER BY id DESC LIMIT 20""")
            for r in cursor.fetchall():
                diff = r[3]
                tag = "zebra_even" if diff >= 0 else "zebra_odd"
                self.log_tree.insert("", "end",
                    values=(r[0], f"{r[1]:.2f}", f"{r[2]:.2f}",
                            f"{'+' if diff>=0 else ''}{diff:.2f}", r[4] or "—"),
                    tags=(tag,))
            conn.close()
        except Exception:
            pass

    # ── Reset form ────────────────────────────────────────────────────
    def reset_form(self):
        self.selected_product_id = None
        self.lbl_name.config(text="---")
        self.lbl_stock.config(text="0.00")
        self.ent_new_qty.delete(0, tk.END)
        self.ent_reason.delete(0, tk.END)
        for row in self.log_tree.get_children():
            self.log_tree.delete(row)
        self.ent_search.delete(0, tk.END)
        self.ent_search.insert(0, self.PLACEHOLDER)
        self.ent_search.config(fg="#95a5a6")
        self.ent_search.focus_set()

    # ── Apply correction ──────────────────────────────────────────────
    def apply_adjustment(self):
        if not self.selected_product_id:
            show_toast(self.parent, "Recherchez d'abord un article", mode="warning")
            return

        new_q = self.ent_new_qty.get()
        if not new_q:
            return

        try:
            val_new = float(new_q)
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()

            cursor.execute(
                "SELECT quantity, product_name, barcode FROM stock WHERE id=?",
                (self.selected_product_id,))
            res = cursor.fetchone()
            if not res:
                conn.close()
                return

            old_qty, p_name, p_barcode = res
            change = val_new - old_qty
            reason = self.ent_reason.get() or "Correction Manuelle"

            cursor.execute("UPDATE stock SET quantity = ? WHERE id = ?",
                           (val_new, self.selected_product_id))

            cursor.execute("""
                INSERT INTO stock_logs
                    (product_barcode, product_name, action_type,
                     quantity_change, old_quantity, new_quantity, user, reason)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (p_barcode, p_name, "Correction Manuelle",
                  change, old_qty, val_new, "Admin", reason))

            conn.commit()
            conn.close()

            show_toast(self.parent, f"✅ Stock mis à jour : {old_qty} → {val_new}")
            self.lbl_stock.config(text=f"{val_new:.2f}")
            self._load_logs(self.selected_product_id)
            self.ent_new_qty.delete(0, tk.END)
            self.ent_reason.delete(0, tk.END)

        except ValueError:
            show_toast(self.parent, "Quantité invalide", mode="error")
        except Exception as e:
            messagebox.showerror("Erreur", f"Une erreur est survenue : {e}", parent=self.parent)
