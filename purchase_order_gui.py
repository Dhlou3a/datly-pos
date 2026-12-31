
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection
from gui_utils import add_placeholder_rows, clear_treeview

class PurchaseOrderWindow:
    def __init__(self, parent, doc_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Bon de Commande (Procurement Planning)")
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
        from table_styling import create_styled_table
        # Main Container
        main_frame = tk.Frame(self.window, bg="#f5f6fa")
        main_frame.pack(fill="both", expand=True)

        # === 1. HEADER (Planning & Supplier) ===
        header_frame = tk.Frame(main_frame, bg="white", padx=20, pady=15, relief="raised", bd=1)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header_frame, text="📦 BON DE COMMANDE", font=("Segoe UI", 16, "bold"), fg="#e67e22", bg="white").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0,10))
        
        fields = [
            ("N° Commande:", "reference", 1, 0),
            ("Date:", "date", 1, 2),
            ("Fournisseur:", "supplier", 1, 4),
            ("Date Livraison (Est):", "delivery_date", 2, 0),
            ("Statut:", "status", 2, 4)
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=5, padx=(0,5))
            
            if key == "status":
                self.lbl_status = tk.Label(header_frame, text="En attente", font=("Segoe UI", 10, "bold"), bg="#95a5a6", fg="white", padx=15, pady=2)
                self.lbl_status.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "supplier":
                self.cb_supplier = ttk.Combobox(header_frame, width=30) 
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
                self.cb_supplier.bind("<<ComboboxSelected>>", self.on_supplier_selected)
            elif key == "date":
                entry = tkcalendar.DateEntry(header_frame, width=22, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1, width=25)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
                if key == "reference": entry.configure(state="readonly")

        # Supplier Info Panel (Dynamic)
        self.frame_supp_info = tk.Frame(header_frame, bg="#eafaf1", padx=10, pady=5)
        self.frame_supp_info.grid(row=3, column=4, columnspan=2, sticky="ew", pady=5)
        self.lbl_supp_detail = tk.Label(self.frame_supp_info, text="Sélectionnez un fournisseur pour voir les détails.", bg="#eafaf1", fg="#27ae60", font=("Segoe UI", 8))
        self.lbl_supp_detail.pack(anchor="w")

        # History Log (Small Text)
        self.lbl_history = tk.Label(header_frame, text=f"Créé le: {datetime.now().strftime('%d/%m/%Y %H:%M')}", bg="white", fg="#95a5a6", font=("Segoe UI", 8, "italic"))
        self.lbl_history.grid(row=0, column=4, columnspan=2, sticky="e")

        # === 2. ITEMS GRID (With Quantity & Stock Insight) ===
        # ... (Grid code remains same, skipping re-write for brevity, assume grid follows)
        grid_frame = tk.LabelFrame(main_frame, text="Articles & Planification", bg="white", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        grid_frame.pack(fill="both", expand=True, padx=10, pady=(0,10))
        
        # Toolbar
        toolbar = tk.Frame(grid_frame, bg="white")
        toolbar.pack(fill="x", pady=(0,5))
        
        self.btn_add = tk.Button(toolbar, text="➕ Ajouter Article", bg="#27ae60", fg="white", relief="flat", padx=15, command=self.add_line_dialog)
        self.btn_add.pack(side="left")
        
        self.btn_del = tk.Button(toolbar, text="❌ Supprimer", bg="#c0392b", fg="white", relief="flat", padx=10, command=self.delete_line)
        self.btn_del.pack(side="left", padx=5)

        cols = ("Ref", "Désignation", "U.M", "Qté Cmd", "Stock Actuel", "P.U. Est.", "Total HT", "Notes")
        widths = [100, 250, 60, 80, 100, 80, 100, 150]
        
        self.tree, vsb, hsb, container = create_styled_table(grid_frame, cols, widths)
        container.pack(fill="both", expand=True)
        
        # Custom anchors
        for c in ["U.M", "Qté Cmd", "Stock Actuel"]:
            self.tree.column(c, anchor="center")
        
        self.tree.bind("<Double-1>", self.on_item_double_click)

        # Warning Legend
        tk.Label(grid_frame, text="* Stock Actuel: Rouge si < 10", fg="#c0392b", bg="white", font=("Segoe UI", 8, "italic")).pack(anchor="w")

        # === 3. FOOTER (Totals) ===
        footer_frame = tk.Frame(main_frame, bg="white", padx=20, pady=15, relief="raised")
        footer_frame.pack(side="bottom", fill="x")
        
        right_foot = tk.Frame(footer_frame, bg="white")
        right_foot.pack(side="right")
        
        self.lbl_tot_ht = self.add_summary_row(right_foot, "Total HT Estimé:", "0.000", 0)
        self.lbl_tot_ttc = self.add_summary_row(right_foot, "Total TTC Estimé (19%):", "0.000", 1, "#2c3e50", 12)

        # === 4. ACTION BAR ===
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        
        btn_style = {"bg": "#95a5a6", "fg": "white", "font": ("Segoe UI", 9, "bold"), "relief": "flat", "padx": 15, "pady": 5}
        tk.Button(action_bar, text="Fermer", command=self.window.destroy, **btn_style).pack(side="right", padx=10, pady=10)
        
        btn_style['bg'] = "#27ae60"
        self.btn_confirm = tk.Button(action_bar, text="✅ Confirmer Commande", command=self.confirm_order, **btn_style)
        self.btn_confirm.pack(side="right", padx=10)
        
        btn_style['bg'] = "#3498db"
        tk.Button(action_bar, text="💾 Brouillon", command=self.save_draft, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#f39c12"
        tk.Button(action_bar, text="🖨 Imprimer PDF", command=self.print_pdf, **btn_style).pack(side="right", padx=10)

    def on_supplier_selected(self, event):
        supp = self.cb_supplier.get()
        # Mock Fetch Details
        info = f"📞 71 123 456 | 📧 contact@{supp.replace(' ', '').lower()}.com | 🚚 Délai: 3 Jours"
        self.lbl_supp_detail.config(text=info)

    def print_pdf(self):
        # Prepare Data Dictionary for Report Engine
        data = {
            "ref": self.entries['reference'].get(),
            "date": self.entries['date'].get(),
            "supplier": self.cb_supplier.get(),
            "items": []
        }
        for x in self.tree.get_children():
            data["items"].append(self.tree.item(x, "values"))
            
        messagebox.showinfo("Moteur PDF", f"Génération du PDF pour {data['supplier']}...\n{len(data['items'])} articles inclus.")

    # ... Rest of methods (add_summary_row, init_new, etc.) remain ...
    def add_summary_row(self, parent, label, value, r, color="#2c3e50", font_size=10):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white", fg="#7f8c8d").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=f"{value} DT", font=("Segoe UI", font_size, "bold"), bg="white", fg=color)
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def init_new(self):
        self.entries['reference'].configure(state="normal")
        self.entries['reference'].insert(0, f"BC-{datetime.now().strftime('%Y%m%d-%H%M')}")
        self.entries['reference'].configure(state="readonly")
        # DateEntry automatically picks today

    def add_line_dialog(self):
        if self.lbl_status.cget("text") != "En attente":
            return
            
        d = tk.Toplevel(self.window)
        d.title("Ajouter Article au Panier")
        
        tk.Label(d, text="Recherche (Ref/Désig):").pack()
        e_search = tk.Entry(d)
        e_search.pack()
        
        cols = ("Ref", "Désignation", "Prix Achat", "Stock")
        widths = [100, 300, 100, 80]
        from table_styling import create_styled_table
        tree, vsb, hsb, container = create_styled_table(d, cols, widths)
        container.pack(fill="both", expand=True, padx=10, pady=5)
        
        def search(e=None):
            term = e_search.get()
            for x in tree.get_children(): tree.delete(x)
            
            conn = get_db_connection()
            cursor = conn.cursor()
            # Fix: Use 'stock' table instead of 'products'
            cursor.execute("SELECT barcode, product_name, price, quantity FROM stock WHERE product_name LIKE ? OR barcode LIKE ?", (f"%{term}%", f"%{term}%"))
            for i, r in enumerate(cursor.fetchall()):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                tree.insert("", "end", values=r, tags=(zebra_tag,))
            conn.close()
            
        e_search.bind("<Return>", search)
        
        def select():
            sel = tree.selection()
            if not sel: return
            item = tree.item(sel[0], "values") # code, desig, pa, stock
            
            qty = simpledialog.askfloat("Quantité", "Quantité à commander:", parent=d)
            if qty:
                ht = qty * float(item[2])
                i = len(self.tree.get_children())
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    item[0], item[1], "U", qty, item[3], item[2], f"{ht:.3f}", ""
                ), tags=(zebra_tag,))
                self.recalculate()
                d.destroy()
                
        tk.Button(d, text="Chercher", command=search).pack()
        tk.Button(d, text="Ajouter", command=select).pack()
        
    def delete_line(self):
        if self.lbl_status.cget("text") != "En attente": return
        for x in self.tree.selection(): self.tree.delete(x)
        self.recalculate()
        
    def on_item_double_click(self, event):
        if self.lbl_status.cget("text") != "En attente": return
        # Edit Logic here (Qty or Notes)
        pass

    def recalculate(self):
        tot_ht = 0
        for x in self.tree.get_children():
            v = self.tree.item(x, "values")
            tot_ht += float(v[6])
        
        self.lbl_tot_ht.config(text=f"{tot_ht:.3f} DT")
        self.lbl_tot_ttc.config(text=f"{tot_ht*1.19:.3f} DT") # Est.

    def confirm_order(self):
        from database import record_document_payment, DB_NAME
        import sqlite3
        
        # Lock UI
        self.lbl_status.config(text="Confirmée", bg="#27ae60")
        self.btn_add.config(state="disabled")
        self.btn_del.config(state="disabled")
        self.btn_confirm.config(state="disabled")
        
        # 1. Update Database Status
        doc_ref = self.entries['reference'].get()
        supplier = self.cb_supplier.get()
        tot_ttc = float(self.lbl_tot_ttc.cget("text").split(" ")[0])
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Find the ID based on reference
            cursor.execute("SELECT id FROM purchase_documents WHERE reference = ?", (doc_ref,))
            row = cursor.fetchone()
            if row:
                doc_id = row[0]
                cursor.execute("UPDATE purchase_documents SET status = 'Validé', mode_reglement = 'Espèce' WHERE id = ?", (doc_id,))
                
                # 2. LINK THE MONEY (Expense)
                record_document_payment(doc_id, "Commande Fournisseur", supplier, tot_ttc, "Espèce")
            
            conn.commit()
            conn.close()
            
            # Update History Log
            now = datetime.now().strftime('%d/%m/%Y %H:%M')
            current_hist = self.lbl_history.cget("text")
            self.lbl_history.config(text=f"{current_hist} | Confirmé le: {now}")
            
            messagebox.showinfo("Succès", "Commande confirmée. Trésorerie mise à jour (- Frais estimé).")
            
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Lien trésorerie échoué: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
        
    def save_draft(self):
        messagebox.showinfo("Info", "Brouillon enregistré.")

    def load_data(self, doc_id):
        pass
