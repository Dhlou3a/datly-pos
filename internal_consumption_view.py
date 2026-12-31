import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from datetime import datetime
from database import DB_NAME, get_db_connection

from database import (
    DB_NAME, 
    get_next_consumption_ref, 
    save_consumption_draft, 
    validate_consumption
)

class InternalConsumptionView:
    def __init__(self, parent_frame):
        self.parent = parent_frame
        self.items = [] # Current draft items
        self._ensure_tables()
        self.setup_styles()
        self.create_layout()
        self.reset_form()

    def _ensure_tables(self):
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS internal_consumption_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT UNIQUE,
                    date_creation TEXT,
                    beneficiary TEXT,
                    motif TEXT,
                    status TEXT DEFAULT 'Brouillon',
                    total_value REAL DEFAULT 0
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS internal_consumption_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id INTEGER,
                    product_barcode TEXT,
                    product_name TEXT,
                    quantity REAL,
                    pump REAL
                )
            """)
            conn.commit()
        except Exception:
            pass
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.parent)

    def create_layout(self):
        self.parent.configure(bg="#f1f5f9")

        # --- TOP DATLY HEADER BAR ---
        header = tk.Frame(self.parent, bg="#0f172a", height=56)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="Consommation Interne",
            font=("Segoe UI", 14, "bold"), bg="#0f172a", fg="#ffffff"
        ).pack(side="left", padx=22, pady=14)
        tk.Button(
            header, text="Historique / Modifier", bg="#1e293b", fg="#f8fafc",
            activebackground="#334155", activeforeground="#ffffff",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0,
            padx=14, pady=6, cursor="hand2", command=self.open_modifier
        ).pack(side="right", padx=20, pady=12)

        # --- MAIN BODY ---
        main_body = tk.Frame(self.parent, bg="#f1f5f9")
        main_body.pack(fill="both", expand=True, padx=20, pady=16)

        # Left Side: Search + Table Card
        grid_container = tk.Frame(
            main_body, bg="#ffffff", bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0",
            padx=16, pady=14
        )
        grid_container.pack(side="left", fill="both", expand=True)

        # Form Area (Above Grid)
        form_frame = tk.Frame(grid_container, bg="#ffffff")
        form_frame.pack(fill="x", pady=(0, 12))

        tk.Label(
            form_frame, text="ARTICLE / CODE-BARRES", bg="#ffffff",
            fg="#64748b", font=("Segoe UI", 8, "bold")
        ).pack(side="left", padx=(0, 8))
        self.barcode_entry = tk.Entry(
            form_frame, width=28, font=("Segoe UI", 10),
            bg="#f8fafc", fg="#0f172a", insertbackground="#0f172a",
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground="#cbd5e1", highlightcolor="#2563eb"
        )
        self.barcode_entry.pack(side="left", padx=(0, 14), ipady=6)
        self.barcode_entry.bind("<Return>", self.on_barcode_scan)

        tk.Label(
            form_frame, text="QTÉ", bg="#ffffff",
            fg="#64748b", font=("Segoe UI", 8, "bold")
        ).pack(side="left", padx=(0, 6))
        self.qty_entry = tk.Entry(
            form_frame, width=8, justify="center", font=("Segoe UI", 10),
            bg="#f8fafc", fg="#0f172a", insertbackground="#0f172a",
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground="#cbd5e1", highlightcolor="#2563eb"
        )
        self.qty_entry.pack(side="left", padx=(0, 12), ipady=6)
        self.qty_entry.insert(0, "1")
        self.qty_entry.bind("<Return>", lambda _e: self.add_item())

        tk.Button(
            form_frame, text="+ Ajouter", bg="#2563eb", fg="#ffffff",
            activebackground="#1d4ed8", activeforeground="#ffffff",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0,
            padx=16, pady=6, cursor="hand2", command=self.add_item
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            form_frame, text="Supprimer", bg="#fee2e2", fg="#b91c1c",
            activebackground="#fecaca", activeforeground="#b91c1c",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0,
            padx=14, pady=6, cursor="hand2", command=self.remove_selected_item
        ).pack(side="left", padx=4)

        # Grid Table
        cols = ("Ref", "Désignation", "Qté", "PUMP (TND)", "Valeur Totale")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings")
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=130, anchor="center")
        self.tree.column("Désignation", width=260, anchor="w")
        self.tree.pack(fill="both", expand=True)

        # Right Sidebar Card (Clean — No Motif / No Bénéficiaire)
        sidebar = tk.Frame(
            main_body, bg="#ffffff", width=260, bd=0,
            highlightthickness=1, highlightbackground="#e2e8f0",
            padx=18, pady=18
        )
        sidebar.pack(side="right", fill="y", padx=(16, 0))
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar, text="RÉFÉRENCE DOCUMENT", font=("Segoe UI", 8, "bold"),
            bg="#ffffff", fg="#64748b"
        ).pack(anchor="w")
        
        self.ref_var = tk.StringVar()
        tk.Entry(
            sidebar, textvariable=self.ref_var, state="readonly",
            font=("Segoe UI", 10, "bold"), readonlybackground="#f8fafc",
            fg="#0f172a", relief="flat", bd=0,
            highlightthickness=1, highlightbackground="#cbd5e1"
        ).pack(fill="x", pady=(6, 18), ipady=6)

        tk.Label(
            sidebar, text="VALEUR TOTALE", font=("Segoe UI", 8, "bold"),
            bg="#ffffff", fg="#64748b"
        ).pack(anchor="w")
        self.total_var = tk.StringVar(value="0.000 DT")
        tk.Label(
            sidebar, textvariable=self.total_var,
            font=("Segoe UI", 20, "bold"), bg="#ffffff", fg="#0f172a"
        ).pack(anchor="w", pady=(4, 18))

        tk.Frame(sidebar, height=1, bg="#e2e8f0").pack(fill="x", pady=(0, 18))

        tk.Button(
            sidebar, text="Valider le Bon", bg="#2563eb", fg="#ffffff",
            activebackground="#1d4ed8", activeforeground="#ffffff",
            font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
            pady=11, cursor="hand2", command=self.submit_consumption
        ).pack(fill="x", pady=(0, 8))
        
        tk.Button(
            sidebar, text="Nouveau Bon", bg="#f1f5f9", fg="#334155",
            activebackground="#e2e8f0", activeforeground="#0f172a",
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0,
            pady=9, cursor="hand2", command=self.reset_form
        ).pack(fill="x")

    def _update_total(self):
        total = sum(float(i.get("qty", 0)) * float(i.get("pump", 0)) for i in self.items)
        if hasattr(self, "total_var"):
            self.total_var.set(f"{total:.3f} DT")

    def remove_selected_item(self):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        self.tree.delete(sel[0])
        if 0 <= idx < len(self.items):
            self.items.pop(idx)
        self._update_total()

    def on_barcode_scan(self, event=None):
        query = self.barcode_entry.get().strip()
        if not query: return
        
        conn = None
        try:
            conn = get_db_connection(); c = conn.cursor()
            
            # Layered search:
            # 1. Exact Barcode
            c.execute("SELECT id, product_name, barcode, quantity, purchase_price FROM stock WHERE barcode=?", (query,))
            res = c.fetchone()
            
            if not res:
                # 2. Smart partial search
                lk = f"%{query}%"
                c.execute("""SELECT id, product_name, barcode, quantity, purchase_price 
                             FROM stock 
                             WHERE barcode LIKE ? OR product_name LIKE ? 
                             ORDER BY (CASE WHEN product_name LIKE ? THEN 0 ELSE 1 END), product_name ASC LIMIT 20""", 
                             (lk, lk, f"{query}%"))
                matches = c.fetchall()
                
                if len(matches) == 1:
                    res = matches[0]
                elif len(matches) > 1:
                    self.choose_from_results(matches)
                    conn.close()
                    return
            
            conn.close()
            
            if res:
                self.selected_product = {'id': res[0], 'name': res[1], 'barcode': res[2], 'stock': res[3], 'pump': res[4]}
                self.add_item()
            else:
                messagebox.showerror("Erreur", "Article non trouvé.", parent=self.parent)
        except Exception as e:
            print(f"Consommation Search Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def choose_from_results(self, results):
        """Selection popup if multiple products match"""
        from table_styling import apply_global_style, apply_zebra_tags
        top = tk.Toplevel(self.parent)
        top.title("🔍 Sélection du produit")
        top.geometry("700x480")
        top.transient(self.parent); top.grab_set()
        top.configure(bg="#f8f9fa")
        
        # Center popup
        top.update_idletasks()
        x = self.parent.winfo_rootx() + (self.parent.winfo_width()//2) - 350
        y = self.parent.winfo_rooty() + (self.parent.winfo_height()//2) - 240
        top.geometry(f"+{x}+{y}")

        title_f = tk.Frame(top, bg="#0f172a", height=52)
        title_f.pack(fill="x")
        title_f.pack_propagate(False)
        tk.Label(title_f, text="Plusieurs articles trouvés", font=("Segoe UI", 12, "bold"), fg="white", bg="#0f172a").pack(side="left", padx=20, pady=12)

        main_f = tk.Frame(top, bg="#f8f9fa", padx=20, pady=20)
        main_f.pack(fill="both", expand=True)

        cols = ("Barcode", "Désignation", "Stock Actuel", "PUMP (TND)")
        tree = ttk.Treeview(main_f, columns=cols, show="headings", height=10)
        apply_zebra_tags(tree)
        
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=150, anchor="center")
        tree.column("Désignation", width=250, anchor="w")
        
        tree.pack(fill="both", expand=True)
        sb = ttk.Scrollbar(main_f, orient="vertical", command=tree.yview)
        tree.configure(yscroll=sb.set); sb.pack(side="right", fill="y")

        for r in results:
            tree.insert("", "end", values=(r[2] or "-", r[1], f"{float(r[3] or 0):.2f}", f"{float(r[4] or 0):.3f}"), tags=(r[0],))

        def confirm_selection(evt=None):
            sel = tree.selection()
            if not sel: return
            pid = tree.item(sel[0])['tags'][0]
            match = next((r for r in results if r[0] == pid), None)
            if match:
                self.selected_product = {'id': match[0], 'name': match[1], 'barcode': match[2], 'stock': match[3], 'pump': match[4]}
                top.destroy()
                self.add_item()

        tree.bind("<Double-1>", confirm_selection)
        tk.Button(top, text="Sélectionner & Ajouter", bg="#2563eb", fg="white", font=("Segoe UI", 10, "bold"),
                  pady=10, relief="flat", bd=0, cursor="hand2", command=confirm_selection).pack(fill="x", padx=24, pady=16)

    def add_item(self):
        if not hasattr(self, 'selected_product'):
            self.on_barcode_scan()
            return
        prod = self.selected_product
        try:
            qty = float((self.qty_entry.get() or "0").strip().replace(",", "."))
            if qty <= 0: raise ValueError
            item_total = qty * prod['pump']
            self.items.append({'id': prod['id'], 'name': prod['name'], 'barcode': prod['barcode'], 'qty': qty, 'pump': prod['pump']})
            
            row_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(prod['barcode'], prod['name'], qty, f"{prod['pump']:.3f}", f"{item_total:.3f}"), tags=(row_tag,))
            self.barcode_entry.delete(0, tk.END); self.qty_entry.delete(0, tk.END); self.qty_entry.insert(0, "1")
            del self.selected_product
            self._update_total()
        except Exception: messagebox.showerror("Erreur", "Quantité invalide.", parent=self.parent)

    def reset_form(self):
        self.items = []
        if hasattr(self, 'current_doc_id'):
            del self.current_doc_id
        for i in self.tree.get_children(): self.tree.delete(i)
        self.ref_var.set(get_next_consumption_ref())
        self._update_total()

    def open_modifier(self):
        """Open a list of existing consumptions to select and modify"""
        top = tk.Toplevel(self.parent)
        top.title("Historique des Consommations — Datly")
        top.geometry("760x480")
        top.transient(self.parent); top.grab_set()
        top.configure(bg="#f1f5f9")

        top.update_idletasks()
        x = max(20, (top.winfo_screenwidth() - 760) // 2)
        y = max(40, (top.winfo_screenheight() - 480) // 2 - 20)
        top.geometry(f"760x480+{x}+{y}")

        hdr = tk.Frame(top, bg="#0f172a", height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="Historique des Consommations", font=("Segoe UI", 12, "bold"), bg="#0f172a", fg="#ffffff").pack(side="left", padx=20, pady=12)

        cols = ("ID", "Date", "Référence", "Statut", "Total")
        tree = ttk.Treeview(top, columns=cols, show="headings")
        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree)
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=130, anchor="center")
        tree.pack(fill="both", expand=True, padx=20, pady=14)

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, date_creation, reference, status, total_value FROM internal_consumption_documents ORDER BY date_creation DESC LIMIT 50")
            for row in cursor.fetchall():
                tree.insert("", "end", values=row)
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] internal_consumption_view.py:245: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        def load_selected():
            sel = tree.selection()
            if not sel: return
            doc_id = tree.item(sel[0])['values'][0]
            self.load_consumption(doc_id)
            top.destroy()

        tree.bind("<Double-1>", lambda e: load_selected())
        tk.Button(top, text="Charger pour Modification", bg="#2563eb", fg="white", font=("Segoe UI", 10, "bold"),
                  pady=10, relief="flat", bd=0, cursor="hand2", command=load_selected).pack(fill="x", padx=20, pady=(0, 16))

    def load_consumption(self, doc_id):
        """Load an existing consumption document into the form"""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT reference, beneficiary, motif, status FROM internal_consumption_documents WHERE id = ?", (doc_id,))
            doc = cursor.fetchone()
            if not doc:
                conn.close()
                return
            
            if doc[3] == "Validé":
                if not messagebox.askyesno("Attention", "Ce document est déjà validé. Le modifier pourrait fausser le stock si vous ne faites pas attention. Continuer?", parent=self.parent):
                    conn.close()
                    return

            self.reset_form()
            self.ref_var.set(doc[0])
            self.current_doc_id = doc_id
            
            cursor.execute("SELECT product_barcode, product_name, quantity, pump FROM internal_consumption_lines WHERE doc_id = ?", (doc_id,))
            lines = cursor.fetchall()
            for barcode, name, qty, pump in lines:
                item_total = qty * pump
                self.items.append({'barcode': barcode, 'name': name, 'qty': qty, 'pump': pump})
                row_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(barcode, name, qty, f"{pump:.3f}", f"{item_total:.3f}"), tags=(row_tag,))
            self._update_total()
            
            conn.close()
            messagebox.showinfo("Chargé", f"Bon {doc[0]} chargé pour modification.", parent=self.parent)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Erreur lors du chargement: {e}", parent=self.parent)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def submit_consumption(self):
        if not self.items:
            messagebox.showwarning("Attention", "Ajoutez au moins un article avant de valider.", parent=self.parent)
            return
        if messagebox.askyesno("Validation", "Valider ce bon de consommation ?", parent=self.parent):
            if hasattr(self, 'current_doc_id'):
                doc_id = self.current_doc_id
            else:
                doc_id = save_consumption_draft("Interne", "Consommation", self.items)
            
            if validate_consumption(doc_id):
                messagebox.showinfo("Succès", "Document validé et stock mis à jour.", parent=self.parent)
                self.reset_form()
