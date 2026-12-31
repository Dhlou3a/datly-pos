import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class PaymentLinkerView:
    def __init__(self, parent):
        self.parent = parent
        self.conn = None
        self.selected_payment_id = None
        self.selected_payment_amount = 0.0
        self.selected_payment_remaining = 0.0
        
        # Data containers
        self.documents = []  # List of dicts
        self.allocations = {} # map doc_id -> entry_widget
        
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_partners()

    def setup_ui(self):
        # === FILTER BAR ===
        filter_bar = tk.Frame(self.parent, bg="white", pady=10, padx=10)
        filter_bar.pack(fill="x")
        
        tk.Label(filter_bar, text="Fournisseur:", bg="white", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.cb_partner = ttk.Combobox(filter_bar, state="readonly", width=30)
        self.cb_partner.pack(side="left", padx=10)
        self.cb_partner.bind("<<ComboboxSelected>>", self.on_partner_change)
        
        tk.Button(filter_bar, text="🔄 Actualiser", command=self.load_data, bg="#f1c40f", relief="flat").pack(side="left", padx=10)

        # === MAIN CONTENT (Dual Pane) ===
        paned = tk.PanedWindow(self.parent, orient="horizontal", bg="#ecf0f1")
        paned.pack(fill="both", expand=True, padx=10, pady=5)
        
        # LEFT PANE: Payments
        left_frame = tk.Frame(paned, bg="white", relief="solid", bd=1)
        paned.add(left_frame, width=400)
        
        tk.Label(left_frame, text="💰 Règlements Dispos", bg="#f39c12", fg="white", font=("Segoe UI", 10, "bold"), pady=5).pack(fill="x")
        
        cols_pay = ("Date", "Mode", "Reste", "Total")
        self.tree_pay = ttk.Treeview(left_frame, columns=cols_pay, show="headings", height=15)
        self.tree_pay.heading("Date", text="Date")
        self.tree_pay.heading("Mode", text="Mode")
        self.tree_pay.heading("Reste", text="Reste à Aff.")
        self.tree_pay.heading("Total", text="Total")
        
        self.tree_pay.column("Total", width=80)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_pay)
        
        self.tree_pay.pack(fill="both", expand=True, padx=5, pady=5)
        self.tree_pay.bind("<<TreeviewSelect>>", self.on_payment_select)
        
        # RIGHT PANE: Documents
        right_frame = tk.Frame(paned, bg="white", relief="solid", bd=1)
        paned.add(right_frame)
        
        # Right Header
        r_header = tk.Frame(right_frame, bg="#2c3e50")
        r_header.pack(fill="x")
        tk.Label(r_header, text="📄 Documents A Payer", bg="#2c3e50", fg="white", font=("Segoe UI", 10, "bold"), pady=5).pack(side="left", padx=10)
        
        tk.Button(r_header, text="✨ Auto-Match", bg="#9b59b6", fg="white", relief="flat", font=("Segoe UI", 8), command=self.auto_match).pack(side="right", padx=5, pady=2)
        
        # Doc Grid (Treeview + separate entry NOT ideal for high density editing)
        # Using Canvas for Scrollable Frame
        
        # Columns Configuration
        self.col_widths = [140, 90, 90, 90, 90, 110] # Pixels
        self.headers = ["Ref", "Date", "Total TTC", "Déjà Payé", "Reste", "Montant Affecté"]
        
        # Header Row
        h_row = tk.Frame(right_frame, bg="#bdc3c7", height=30)
        h_row.pack(fill="x")
        h_row.pack_propagate(False) # Keep height fixed
        
        for i, (h, w) in enumerate(zip(self.headers, self.col_widths)):
            # Cell Frame
            f = tk.Frame(h_row, bg="#bdc3c7", width=w, height=30)
            f.pack_propagate(False)
            f.pack(side="left", padx=1)
            
            lbl = tk.Label(f, text=h, bg="#bdc3c7", font=("Segoe UI", 9, "bold"), fg="#2c3e50")
            lbl.pack(fill="both", expand=True)

        self.doc_canvas = tk.Canvas(right_frame, bg="white")
        self.doc_scroll = ttk.Scrollbar(right_frame, orient="vertical", command=self.doc_canvas.yview)
        
        self.doc_list_frame = tk.Frame(self.doc_canvas, bg="white")
        
        self.doc_list_frame.bind("<Configure>", lambda e: self.doc_canvas.configure(scrollregion=self.doc_canvas.bbox("all")))
        self.doc_canvas_window = self.doc_canvas.create_window((0, 0), window=self.doc_list_frame, anchor="nw")
        self.doc_canvas.configure(yscrollcommand=self.doc_scroll.set)
        
        self.doc_canvas.pack(side="left", fill="both", expand=True)
        self.doc_scroll.pack(side="right", fill="y")
        
        # Bind MouseWheel to canvas only when hovering
        self.doc_canvas.bind('<Enter>', self._bind_mouse_scroll)
        self.doc_canvas.bind('<Leave>', self._unbind_mouse_scroll)
        
        # === SIDEBAR (Extremely Right - Outside Splits? Or Floating?) ===
        # The prompt says "Sidebar Action Wall".
        # I'll put it on the far right of parent
        sidebar = tk.Frame(self.parent, bg="#f1f2f6", width=150, padx=10, pady=10)
        sidebar.pack(side="right", fill="y")
        
        tk.Label(sidebar, text="ACTIONS", font=("Segoe UI", 10, "bold"), bg="#f1f2f6", fg="#7f8c8d").pack(anchor="w", pady=(0, 10))
        
        btns = [
             ("🔗 Valider", "#27ae60", self.validate_allocation),
             ("🔄 Réinitialiser", "#e67e22", self.reset_allocations),
             ("⚠️ Alerte Écart", "#c0392b", None), # Status badge essentially
             ("📄 Bordereau", "#34495e", self.print_linking_report),
        ]
        
        for txt, col, cmd in btns:
             tk.Button(sidebar, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, padx=10, pady=5).pack(fill="x", pady=5)
             
        # Status Label
        self.lbl_status = tk.Label(sidebar, text="Reste à Affecter:\n0.000", font=("Segoe UI", 11, "bold"), bg="#f1f2f6", fg="#2c3e50")
        self.lbl_status.pack(side="bottom", pady=20)


    def _bind_mouse_scroll(self, event):
        self.doc_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        
    def _unbind_mouse_scroll(self, event):
        self.doc_canvas.unbind_all("<MouseWheel>")
        
    def _on_mousewheel(self, event):
        self.doc_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def load_partners(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT partner FROM caisse WHERE partner IS NOT NULL AND partner != '' UNION SELECT tiers_name FROM purchase_documents")
            rows = cursor.fetchall()
            partners = sorted([r[0] for r in rows if r[0]])
            self.cb_partner['values'] = partners
            conn.close()
        except Exception as e:
            print(e)

    def on_partner_change(self, event):
        self.load_data()

    def load_data(self):
        # Clear UI
        for i in self.tree_pay.get_children():
            self.tree_pay.delete(i)
        for w in self.doc_list_frame.winfo_children():
            w.destroy()
        
        self.documents = []
        self.allocations = {}
        self.selected_payment_id = None
        self.selected_payment_remaining = 0.0
        self.lbl_status.config(text="Select Payment")
        
        partner = self.cb_partner.get()
        if not partner: return
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Fetch Payments (Unallocated or Partially)
        # Assuming caisse status 'Validé'
        cursor.execute("""
            SELECT c.id, c.date, c.payment_method, c.amount, IFNULL(SUM(pa.amount), 0) as allocated
            FROM caisse c 
            LEFT JOIN payment_allocations pa ON c.id = pa.payment_id
            WHERE c.type='expense' AND c.partner = ?
            GROUP BY c.id
            HAVING allocated < c.amount - 0.001
            ORDER BY c.date
        """, (partner,))
        
        payments = cursor.fetchall()
        for p in payments:
            pid, date, mode, total, alloc = p
            rem = total - alloc
            zebra_tag = "evenrow" if len(self.tree_pay.get_children()) % 2 == 0 else "oddrow"
            self.tree_pay.insert("", "end", values=(date, mode, f"{rem:.3f}", f"{total:.3f}"), iid=str(pid), tags=(zebra_tag,))
            
        # 2. Fetch Unpaid Documents
        cursor.execute("SELECT id, reference, date, total_ttc, paid_amount FROM purchase_documents WHERE tiers_name = ? AND total_ttc > paid_amount + 0.001 ORDER BY date", (partner,))
        docs = cursor.fetchall()
        
        for i, d in enumerate(docs):
            did, ref, date, total, paid = d
            remaining_doc = total - paid
            
            # Row Frame
            bg_col = "#f1f4f9" if i % 2 != 0 else "white"
            row = tk.Frame(self.doc_list_frame, bg=bg_col, height=35)
            row.pack(fill="x", pady=0)
            row.pack_propagate(False)
            
            # Use defined col_widths
            # ["Ref", "Date", "Total TTC", "Déjà Payé", "Reste", "Montant Affecté"]
            
            # Helper for cell
            def make_cell(parent, text, width, bg=bg_col, is_input=False):
                f = tk.Frame(parent, bg=bg, width=width, height=35)
                f.pack_propagate(False)
                f.pack(side="left", padx=1)
                
                if is_input:
                     entry = tk.Entry(f, textvariable=var, bg="#ecf0f1", justify="right", relief="flat")
                     entry.pack(fill="both", expand=True, padx=2, pady=2)
                     return entry
                else:
                     tk.Label(f, text=text, bg=bg, font=("Segoe UI", 9)).pack(fill="both", expand=True)
                     return None
            
            # Var needs to be created before calls
            var = tk.DoubleVar(value=0.0)
            
            # 1. Ref
            make_cell(row, ref, self.col_widths[0])
            # 2. Date
            make_cell(row, date, self.col_widths[1])
            # 3. Total
            make_cell(row, f"{total:.3f}", self.col_widths[2])
            # 4. Paid
            make_cell(row, f"{paid:.3f}", self.col_widths[3])
            # 5. Remaining
            make_cell(row, f"{remaining_doc:.3f}", self.col_widths[4], bg="#ecf0f1")
            
            # 6. Input
            entry = make_cell(row, "", self.col_widths[5], is_input=True)
            
            # Trace changes
            var.trace_add("write", lambda *args, v=var, r=remaining_doc: self.on_allocation_change(v, r))
            
            self.documents.append({
                "id": did,
                "remaining": remaining_doc,
                "var": var,
                "entry": entry
            })
        
        conn.close()

    def on_payment_select(self, event):
        sel = self.tree_pay.selection()
        if not sel: return
        
        item = self.tree_pay.item(sel[0])
        vals = item['values']
        self.selected_payment_id = int(sel[0])
        self.selected_payment_remaining = float(str(vals[2] or 0).replace(",", ".").replace("DT", "").strip() or 0) # Reste
        self.selected_payment_amount = float(str(vals[3] or 0).replace(",", ".").replace("DT", "").strip() or 0) # Total
        
        self.update_status()

    def on_allocation_change(self, var, max_val):
        try:
             # Ensure precision or just trigger update
             pass
        except Exception: pass
        self.update_status()

    def update_status(self):
        if not self.selected_payment_id:
            self.lbl_status.config(text="Select Pay", fg="gray")
            return
            
        current_alloc_sum = 0.0
        for doc in self.documents:
            try:
                val = doc["var"].get()
                current_alloc_sum += val
                # Verify validity per doc
                if val > doc["remaining"] + 0.001:
                    doc["entry"].config(bg="#ffcccc")
                else:
                    doc["entry"].config(bg="#ecf0f1")
            except Exception: pass
            
        remaining_pay = self.selected_payment_remaining - current_alloc_sum
        
        self.lbl_status.config(text=f"Reste du Règl.:\n{remaining_pay:.3f}")
        
        if remaining_pay < -0.001:
            self.lbl_status.config(fg="#c0392b") # Error (Over allocated)
        elif remaining_pay > 0.001:
             self.lbl_status.config(fg="#f39c12") # Pending
        else:
             self.lbl_status.config(fg="#27ae60") # Perfect match

    def auto_match(self):
        if not self.selected_payment_id: return
        
        self.reset_allocations()
        
        money_left = self.selected_payment_remaining
        
        for doc in self.documents:
            if money_left <= 0: break
            
            to_pay = min(money_left, doc["remaining"])
            doc["var"].set(to_pay)
            money_left -= to_pay
            
        self.update_status()

    def reset_allocations(self):
        for doc in self.documents:
            doc["var"].set(0.0)

    def validate_allocation(self):
        if not self.selected_payment_id:
             messagebox.showwarning("Warning", "Sélectionnez un règlement d'abord.")
             return
             
        # Check totals
        current_alloc_sum = 0.0
        allocations_to_save = []
        
        for doc in self.documents:
            try:
                amount = doc["var"].get()
                if amount > 0:
                    if amount > doc["remaining"] + 0.001:
                         messagebox.showerror("Erreur", "Montant affecté supérieur au reste du document!")
                         return
                    allocations_to_save.append((doc["id"], amount))
                    current_alloc_sum += amount
            except Exception:
                messagebox.showerror("Erreur", "Valeur invalide.")
                return
        
        if current_alloc_sum > self.selected_payment_remaining + 0.001:
             messagebox.showerror("Erreur", "Total affecté dépasse le montant disponible du règlement!")
             return
             
        if not allocations_to_save:
             return
             
        # Save to DB
        try:
            conn = get_db_connection()
            try:
                cursor = conn.cursor()
                for doc_id, amount in allocations_to_save:
                    # 1. Insert Allocation
                    cursor.execute("INSERT INTO payment_allocations (payment_id, document_id, amount) VALUES (?, ?, ?)",
                                   (self.selected_payment_id, doc_id, amount))
                    
                    # 2. Update Document (correct column is amount_paid, NULL-safe)
                    cursor.execute("UPDATE purchase_documents SET amount_paid = COALESCE(amount_paid, 0) + ?, amount_remaining = MAX(0, COALESCE(total_ttc, 0) - (COALESCE(amount_paid, 0) + ?)) WHERE id = ?", (amount, amount, doc_id))
                    
                    # 3. Check Status
                    cursor.execute("SELECT COALESCE(total_ttc, 0), COALESCE(amount_paid, 0) FROM purchase_documents WHERE id = ?", (doc_id,))
                    row = cursor.fetchone()
                    if row and row[1] >= row[0] - 0.001:
                        cursor.execute("UPDATE purchase_documents SET status = 'Payé' WHERE id = ?", (doc_id,))
                    else:
                        cursor.execute("UPDATE purchase_documents SET status = 'Partiel' WHERE id = ?", (doc_id,))
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
            
            messagebox.showinfo("Succès", "Affectation validée !")
            self.load_data() # Refresh
            
        except Exception as e:
            messagebox.showerror("Erreur SQL", str(e))
    def print_linking_report(self):
        if not self.selected_payment_id: return
        from purchase_report_gen import show_print_preview
        
        # Gather currently typed allocations
        allocs = []
        for doc in self.documents:
            if doc["var"].get() > 0:
                allocs.append([doc["id"], doc["var"].get()])
        
        if not allocs:
             messagebox.showwarning("Impression", "Aucune affectation à imprimer.")
             return

        data = {
            'header': {
                'Document': 'BORDEREAU D\'AFFECTATION',
                'Fournisseur': self.cb_partner.get(),
                'Date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'Règlement Source': f"ID {self.selected_payment_id}"
            },
            'table': {
                'cols': ["Document ID", "Montant Affecté (TND)"],
                'rows': [[str(a[0]), f"{a[1]:.3f}"] for a in allocs]
            },
            'footer': {
                'TOTAL AFFECTE': f"{sum(a[1] for a in allocs):.3f} TND"
            }
        }
        show_print_preview("Bordereau Affectation", data)
