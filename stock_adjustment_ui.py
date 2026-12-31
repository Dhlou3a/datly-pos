import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from ui_utils import show_toast

class StockAdjustmentView:
    def __init__(self, parent):
        self.parent = parent
        self.selected_product_id = None
        self.setup_ui()

    def setup_ui(self):
        self.main_layout = tk.Frame(self.parent, bg="#f1f5f9")
        self.main_layout.pack(fill="both", expand=True)

        # ── TOP HEADER BAR (Datly Deep Slate) ──────────────────────────
        header = tk.Frame(self.main_layout, bg="#0f172a", height=58)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text="Correction Manuelle du Stock",
            font=("Segoe UI", 14, "bold"), bg="#0f172a", fg="#ffffff"
        ).pack(side="left", padx=24, pady=14)

        tk.Label(
            header, text="Ajustez directement la quantité réelle d'un article",
            font=("Segoe UI", 9), bg="#0f172a", fg="#94a3b8"
        ).pack(side="left", padx=8, pady=18)

        # ── MAIN BODY ──────────────────────────────────────────────────
        body = tk.Frame(self.main_layout, bg="#f1f5f9")
        body.pack(fill="both", expand=True, padx=24, pady=20)

        # ── LEFT PANEL: Search + Info + History ────────────────────────
        left = tk.Frame(
            body, bg="#ffffff", relief="flat", bd=0,
            highlightbackground="#e2e8f0", highlightthickness=1
        )
        left.pack(side="left", fill="both", expand=True, padx=(0, 16))

        # Section title
        sec_head = tk.Frame(left, bg="#f8fafc", height=42)
        sec_head.pack(fill="x")
        sec_head.pack_propagate(False)
        tk.Label(
            sec_head, text="Rechercher l'article",
            font=("Segoe UI", 10, "bold"), bg="#f8fafc", fg="#0f172a"
        ).pack(side="left", padx=18, pady=10)
        tk.Frame(left, bg="#e2e8f0", height=1).pack(fill="x")

        # Search bar
        search_area = tk.Frame(left, bg="#ffffff", pady=16, padx=18)
        search_area.pack(fill="x")

        search_row = tk.Frame(
            search_area, bg="#f8fafc",
            highlightbackground="#cbd5e1", highlightthickness=1
        )
        search_row.pack(fill="x")

        self.ent_search = tk.Entry(
            search_row, relief="flat", bg="#f8fafc", fg="#94a3b8",
            font=("Segoe UI", 11), bd=0, insertbackground="#0f172a"
        )
        self.ent_search.pack(side="left", fill="x", expand=True, padx=12, pady=9)
        self.ent_search.insert(0, "Scannez ou entrez un code / nom...")
        self.ent_search.bind("<FocusIn>", self._on_search_focus_in)
        self.ent_search.bind("<FocusOut>", self._on_search_focus_out)
        self.ent_search.bind("<Return>", lambda e: self.search_product())

        tk.Button(
            search_row, text="Rechercher", bg="#2563eb", fg="#ffffff",
            activebackground="#1d4ed8", activeforeground="#ffffff",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0, padx=16, pady=6,
            cursor="hand2", command=self.search_product
        ).pack(side="right", padx=5, pady=5)

        tk.Frame(left, bg="#e2e8f0", height=1).pack(fill="x", padx=18)

        # Product info panel
        info_area = tk.Frame(left, bg="#ffffff", pady=16, padx=18)
        info_area.pack(fill="x")

        tk.Label(
            info_area, text="DÉSIGNATION", font=("Segoe UI", 8, "bold"),
            bg="#ffffff", fg="#64748b"
        ).grid(row=0, column=0, sticky="w", pady=(0, 3))
        self.lbl_name = tk.Label(
            info_area, text="---", font=("Segoe UI", 13, "bold"),
            bg="#ffffff", fg="#0f172a", wraplength=420, justify="left"
        )
        self.lbl_name.grid(row=1, column=0, sticky="w", padx=(0, 30))

        tk.Label(
            info_area, text="STOCK ACTUEL", font=("Segoe UI", 8, "bold"),
            bg="#ffffff", fg="#64748b"
        ).grid(row=0, column=1, sticky="e")
        self.lbl_stock = tk.Label(
            info_area, text="0.00", font=("Segoe UI", 22, "bold"),
            bg="#ffffff", fg="#0f172a"
        )
        self.lbl_stock.grid(row=1, column=1, sticky="e")

        info_area.columnconfigure(0, weight=1)

        # Recent log panel
        tk.Frame(left, bg="#e2e8f0", height=1).pack(fill="x", pady=(6, 0))
        log_head = tk.Frame(left, bg="#f8fafc", height=38)
        log_head.pack(fill="x")
        log_head.pack_propagate(False)
        tk.Label(
            log_head, text="Derniers mouvements",
            font=("Segoe UI", 9, "bold"), bg="#f8fafc", fg="#0f172a"
        ).pack(side="left", padx=18, pady=9)
        tk.Frame(left, bg="#e2e8f0", height=1).pack(fill="x")

        log_frame = tk.Frame(left, bg="#ffffff")
        log_frame.pack(fill="both", expand=True, padx=16, pady=12)

        cols = ("date", "ancien", "nouveau", "diff", "motif")
        self.log_tree = ttk.Treeview(log_frame, columns=cols, show="headings", height=8)
        self.log_tree.heading("date",    text="Date")
        self.log_tree.heading("ancien",  text="Avant")
        self.log_tree.heading("nouveau", text="Après")
        self.log_tree.heading("diff",    text="Δ")
        self.log_tree.heading("motif",   text="Motif")
        self.log_tree.column("date",    width=140)
        self.log_tree.column("ancien",  width=80, anchor="center")
        self.log_tree.column("nouveau", width=80, anchor="center")
        self.log_tree.column("diff",    width=70, anchor="center")
        self.log_tree.column("motif",   width=220)

        try:
            from table_styling import apply_zebra_tags
            apply_zebra_tags(self.log_tree)
        except Exception as _err:
            print(f"[WARN] stock_adjustment_ui.py:120: {_err}")

        sb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_tree.yview)
        self.log_tree.configure(yscrollcommand=sb.set)
        self.log_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        # ── RIGHT PANEL: Clean Datly Correction Card ───────────────────
        right = tk.Frame(
            body, bg="#ffffff", width=360, relief="flat", bd=0,
            highlightbackground="#e2e8f0", highlightthickness=1
        )
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        r_head = tk.Frame(right, bg="#f8fafc", height=42)
        r_head.pack(fill="x")
        r_head.pack_propagate(False)
        tk.Label(
            r_head, text="Appliquer la Correction",
            font=("Segoe UI", 10, "bold"), bg="#f8fafc", fg="#0f172a"
        ).pack(side="left", padx=18, pady=10)
        tk.Frame(right, bg="#e2e8f0", height=1).pack(fill="x")

        form = tk.Frame(right, bg="#ffffff", padx=22, pady=22)
        form.pack(fill="both", expand=True)

        tk.Label(
            form, text="NOUVELLE QUANTITÉ RÉELLE",
            font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569"
        ).pack(anchor="w")

        qty_wrap = tk.Frame(
            form, bg="#f8fafc",
            highlightbackground="#cbd5e1", highlightthickness=1
        )
        qty_wrap.pack(fill="x", pady=(6, 18))

        self.ent_new_qty = tk.Entry(
            qty_wrap, relief="flat", bg="#f8fafc",
            font=("Segoe UI", 26, "bold"), justify="center",
            fg="#0f172a", insertbackground="#0f172a"
        )
        self.ent_new_qty.pack(fill="x", padx=10, pady=10)

        # Quick adjust buttons — clean white pills
        adj_row = tk.Frame(form, bg="#ffffff")
        adj_row.pack(fill="x", pady=(0, 20))

        for lbl, delta in [("-10", -10), ("-1", -1), ("+1", +1), ("+10", +10)]:
            tk.Button(
                adj_row, text=lbl, bg="#ffffff", fg="#0f172a",
                activebackground="#f1f5f9", activeforeground="#0f172a",
                font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
                highlightthickness=1, highlightbackground="#cbd5e1",
                width=5, pady=6, cursor="hand2",
                command=lambda d=delta: self._quick_adjust(d)
            ).pack(side="left", expand=True, padx=3)

        tk.Label(
            form, text="MOTIF (OPTIONNEL)",
            font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#475569"
        ).pack(anchor="w")

        self.ent_reason = tk.Entry(
            form, relief="flat", bd=0, font=("Segoe UI", 10),
            bg="#f8fafc", fg="#0f172a", insertbackground="#0f172a",
            highlightthickness=1, highlightbackground="#cbd5e1", highlightcolor="#2563eb"
        )
        self.ent_reason.pack(fill="x", ipady=7, pady=(6, 24))

        # Primary Save button (Datly Blue)
        tk.Button(
            form, text="Appliquer la Correction",
            bg="#2563eb", fg="#ffffff", activebackground="#1d4ed8", activeforeground="#ffffff",
            font=("Segoe UI", 11, "bold"), relief="flat", bd=0, pady=12, cursor="hand2",
            command=self.apply_adjustment
        ).pack(fill="x")

        # Secondary Reset button
        tk.Button(
            form, text="Réinitialiser",
            bg="#f1f5f9", fg="#334155", activebackground="#e2e8f0", activeforeground="#0f172a",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0, pady=9, cursor="hand2",
            command=self.reset_form
        ).pack(fill="x", pady=(8, 0))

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
            cur = float((self.ent_new_qty.get() or "0").strip().replace(",", "."))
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

        conn = None
        try:
            conn = get_db_connection()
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
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Search Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    # ── Load logs for selected product ────────────────────────────────
    def _load_logs(self, product_id):
        for row in self.log_tree.get_children():
            self.log_tree.delete(row)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                """SELECT timestamp, old_quantity, new_quantity, quantity_change, reason
                   FROM stock_logs
                   WHERE action_type = 'Correction Manuelle'
                   ORDER BY id DESC LIMIT 20""")
            for r in cursor.fetchall():
                diff = float(r[3] or 0)
                tag = "zebra_even" if diff >= 0 else "zebra_odd"
                self.log_tree.insert("", "end",
                    values=(r[0], f"{float(r[1] or 0):.2f}", f"{float(r[2] or 0):.2f}",
                            f"{'+' if diff>=0 else ''}{diff:.2f}", r[4] or "—"),
                    tags=(tag,))
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] stock_adjustment_ui.py:269: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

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

        conn = None
        try:
            val_new = float(new_q)
            conn = get_db_connection()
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
            if conn:
                try: conn.rollback()
                except Exception: pass
            show_toast(self.parent, "Quantité invalide", mode="error")
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Une erreur est survenue : {e}", parent=self.parent)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
