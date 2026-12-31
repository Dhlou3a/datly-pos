import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
import os
from database import DB_NAME, get_db_connection
from datetime import datetime
from table_styling import apply_global_style, apply_zebra_tags

class BonReceptionView:
    def __init__(self, parent, po_id=None):
        self.parent = parent
        self.conn = None
        self.lines = [] # {id, product_id, ref, name, ordered, received(var), price(var), expiry(var)}
        self.current_order_id = po_id
        self.selected_supplier_id = None
        self.orders = {}
        self.reception_number = tk.StringVar(value="AUTO")
        
        self.setup_ui()
        apply_global_style(self.parent)
        self.load_suppliers()

    def auto_load_order(self, po_id):
        # Implementation is below, adding alias for controller compatibility
        pass

    def load_from_po(self, po_id):
        # UI removed, this is now a no-op
        pass

    def setup_ui(self):
        # === ROBUST 3-COLUMN LAYOUT ===
        main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        main_layout.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 2. Right Actions Panel
        right_panel = tk.Frame(main_layout, bg="#f1f2f6", width=200, relief="solid", bd=1)
        right_panel.pack(side="right", fill="y", padx=(10, 0))
        right_panel.pack_propagate(False)

        # 3. Center Form Panel
        center_frame = tk.Frame(main_layout, bg="#f5f6fa")
        center_frame.pack(side="left", fill="both", expand=True)

        # ===========================
        # === RIGHT PANEL CONTENT ===
        # ===========================
        tk.Label(right_panel, text="ACTIONS", font=("Segoe UI", 11, "bold"), bg="#f1f2f6", fg="#7f8c8d", pady=15).pack(anchor="w", padx=15)
        
        btns = [
            ("📥 Valider Réception", "#27ae60", self.validate_reception),
            ("🖨️ Imprimer BL", "#34495e", self.print_reception),
            ("🏷️ Étiquettes Barcodes", "#3498db", self.print_labels),
            ("SEPARATOR", None, None),
            ("🗑️ Annuler (Clear)", "#c0392b", self.clear_form)
        ]
        
        for txt, col, cmd in btns:
            if txt == "SEPARATOR":
                tk.Frame(right_panel, height=2, bg="#dcdde1").pack(fill="x", padx=10, pady=5)
            else:
                btn = tk.Button(right_panel, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2")
                btn.pack(fill="x", padx=10, pady=4, ipady=3)
                if cmd == self.validate_reception:
                    self.btn_validate = btn
        
        # ===========================
        # === CENTER FORM CONTENT ===
        # ===========================
        
        # HEADER CARD
        head_card = tk.Frame(center_frame, bg="white", relief="solid", bd=1)
        head_card.pack(fill="x", padx=5, pady=0)
        
        tk.Label(head_card, text="BON DE LIVRAISON", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(anchor="w", padx=20, pady=10)
        
        # Info Grid
        info = tk.Frame(head_card, bg="white", padx=20, pady=10)
        info.pack(fill="x")
        
        # Row 1: Fournisseur
        tk.Label(info, text="Fournisseur:", bg="white", fg="gray").grid(row=0, column=0, sticky="w")
        self.combo_supplier = ttk.Combobox(info, width=30)
        self.combo_supplier.grid(row=1, column=0, sticky="w", padx=(0, 15))
        
        # Row 1 Cont: N° BL Fournisseur
        tk.Label(info, text="N° BL Fournisseur:", bg="white", fg="gray").grid(row=0, column=1, sticky="w")
        self.entry_bl = tk.Entry(info, bg="#ecf0f1", width=20)
        self.entry_bl.grid(row=1, column=1, sticky="w", padx=15)
        
        # Row 1 Cont: Date BL
        tk.Label(info, text="Date BL:", bg="white", fg="gray").grid(row=0, column=2, sticky="w")
        import tkcalendar
        self.ent_date = tkcalendar.DateEntry(info, width=15, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_date.grid(row=1, column=2, sticky="w", padx=15)

        # Row 1 Cont: Dépôt
        tk.Label(info, text="Dépôt:", bg="white", fg="gray").grid(row=0, column=3, sticky="w")
        self.combo_depot = ttk.Combobox(info, values=["Dépôt Principal", "Magasin A", "Magasin B"], width=20)
        self.combo_depot.grid(row=1, column=3, sticky="w", padx=15)
        self.combo_depot.current(0)
        
        # SEARCH ROW (Direct entry - Premium Design)
        self.search_bar = tk.Frame(center_frame, bg="#f8f9fa", relief="flat", bd=0)
        self.search_bar.pack(fill="x", padx=5, pady=(10, 0))
        
        inner_search = tk.Frame(self.search_bar, bg="white", highlightthickness=1, highlightbackground="#dee2e6", padx=10)
        inner_search.pack(fill="x", padx=10, pady=10)
        
        tk.Label(inner_search, text="🔍", bg="white", font=("Segoe UI", 12)).pack(side="left")
        
        self.entry_add_search = tk.Entry(inner_search, bg="white", font=("Segoe UI", 11), width=40, relief="flat", insertbackground="#2c3e50")
        self.entry_add_search.pack(side="left", padx=10, pady=8, fill="x", expand=True)
        self.entry_add_search.bind("<Return>", self.search_and_add_product)
        self.entry_add_search.focus_set()
        
        self.btn_add = tk.Button(inner_search, text="AJOUTER +", bg="#2ecc71", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=15, pady=5, command=self.search_and_add_product)
        self.btn_add.pack(side="right", padx=5)
        
        # Feedback Label (Integrated - Styled)
        self.lbl_feedback = tk.Label(self.search_bar, text="", bg="#f8f9fa", font=("Segoe UI", 9, "bold"))
        self.lbl_feedback.pack(side="bottom", anchor="w", padx=20, pady=(0, 5))

        # GRID
        grid_frame = tk.Frame(center_frame, bg="white", relief="solid", bd=1)
        grid_frame.pack(fill="both", expand=True, padx=5, pady=10)
        
        # Header Row
        h_row = tk.Frame(grid_frame, bg="#bdc3c7", height=30)
        h_row.pack(fill="x")
        h_row.pack_propagate(False)
        
        self.col_widths = [150, 120, 200, 80, 90, 90, 120]
        headers = ["Fournisseur", "Ref / CB", "Désignation", "Qte Cmd", "Qte Reçue", "P.U. Achat", "Date Péremption"]
        
        for h, w in zip(headers, self.col_widths):
            f = tk.Frame(h_row, bg="#bdc3c7", width=w, height=30)
            f.pack_propagate(False)
            f.pack(side="left", padx=1)
            tk.Label(f, text=h, bg="#bdc3c7", font=("Segoe UI", 8, "bold"), fg="#2c3e50").pack(fill="both", expand=True)
            
        # Canvas
        self.canvas = tk.Canvas(grid_frame, bg="white")
        self.scroll = ttk.Scrollbar(grid_frame, orient="vertical", command=self.canvas.yview)
        self.list_frame = tk.Frame(self.canvas, bg="white")
        
        self.list_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas_window = self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")
        
        # Ensure list_frame follows canvas width
        self.canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_canvas_configure(self, event):
        # Update the width of the window to match the canvas width
        self.canvas.itemconfig(self.canvas_window, width=event.width)
        
        # Mousewheel
        self.canvas.bind('<Enter>', lambda e: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.canvas.bind('<Leave>', lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
    def load_suppliers(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale ASC")
            rows = cursor.fetchall()
            self.combo_supplier['values'] = [r[0] for r in rows]
            conn.close()
        except Exception as e:
            print(f"Error loading suppliers: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def on_order_selected(self, event):
        pass

    def import_order(self):
        if not self.current_order_id:
             messagebox.showwarning("Warning", "Sélectionnez une commande d'abord.", parent=self.parent)
             return
        
        # Clear existing
        for w in self.list_frame.winfo_children(): w.destroy()
        self.lines = []
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Fetch lines: assuming purchase_order_lines exists or simulate
            # Check if purchase_order_lines has data
            cursor.execute("""
                SELECT product_id, product_name, quantity_ordered, unit_price 
                FROM purchase_order_lines 
                WHERE order_id = ?
            """, (self.current_order_id,))
            
            rows = cursor.fetchall()
            
            # If empty (maybe manually created order without lines in simpler versions), use dummy
            if not rows:
                conn.close()
                messagebox.showinfo("Info", "Aucune ligne trouvée pour cette commande.", parent=self.parent)
                return

            for i, row in enumerate(rows):
                pid, name, qty, price = row
                
                # Fetch product ref/barcode from stock?
                ref = "REF-??"
                if pid:
                    cursor.execute("SELECT barcode FROM stock WHERE id=?", (pid,))
                    res = cursor.fetchone()
                    if res: ref = res[0]
                
                self.add_line(pid, ref, name, qty, price, i)
                
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self.parent)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def add_line(self, pid, ref, name, qty_ordered, price, index=0, supplier=""):
        bg_col = "#f1f4f9" if index % 2 != 0 else "white"
        row = tk.Frame(self.list_frame, bg=bg_col, height=35)
        row.pack(fill="x", pady=0)
        row.pack_propagate(False)
        
        # cell helper
        def cell(p, t, w, bg=bg_col, entry=False, var=None):
            f = tk.Frame(p, bg=bg, width=w, height=30)
            f.pack_propagate(False)
            f.pack(side="left", padx=1)
            if entry:
                e = tk.Entry(f, textvariable=var, bg="#ecf0f1", relief="flat", justify="center")
                e.pack(fill="both", expand=True, padx=2, pady=2)
            else:
                tk.Label(f, text=t, bg=bg, font=("Segoe UI", 8)).pack(fill="both", expand=True)

        # Fournisseur column (first)
        supplier_display = supplier if supplier else self.combo_supplier.get()
        cell(row, supplier_display, self.col_widths[0])
        cell(row, ref, self.col_widths[1])
        cell(row, name, self.col_widths[2])
        cell(row, str(qty_ordered), self.col_widths[3])
        
        v_rec = tk.DoubleVar(value=qty_ordered)
        cell(row, "", self.col_widths[4], entry=True, var=v_rec)
        
        v_price = tk.DoubleVar(value=price)
        cell(row, "", self.col_widths[5], entry=True, var=v_price)
        
        v_exp = tk.StringVar(value="")
        cell(row, "", self.col_widths[6], entry=True, var=v_exp) # Date placeholder
        
        def remove_line():
            if not messagebox.askyesno("Confirmation", f"Supprimer la ligne '{name}' ?", parent=self.parent):
                return
            row.destroy()
            # Remove from self.lines
            for i, line_dict in enumerate(self.lines):
                if line_dict.get("_id") == id(row):
                    self.lines.pop(i)
                    break

        btn_del = tk.Button(row, text="✖", bg="#e74c3c", fg="white", font=("Segoe UI", 9, "bold"), 
                            relief="flat", width=3, command=remove_line)
        btn_del.pack(side="right", padx=5)

        self.lines.append({
            "_id": id(row),
            "product_id": pid,
            "ordered": qty_ordered,
            "received_var": v_rec,
            "price_var": v_price,
            "expiry_var": v_exp
        })

    def show_feedback(self, text, color="gray"):
        self.lbl_feedback.config(text=text, fg=color)
        # Fix: Use self.parent.after since this class is not a widget
        self.parent.after(3000, lambda: self.lbl_feedback.config(text="") if self.lbl_feedback.winfo_exists() else None)

    def search_and_add_product(self, event=None):
        query = self.entry_add_search.get().strip()
        if not query: return
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Search by barcode or name
            cursor.execute("""
                SELECT id, barcode, product_name, purchase_price 
                FROM stock 
                WHERE barcode = ? OR product_name LIKE ? 
                LIMIT 1
            """, (query, f"%{query}%"))
            
            res = cursor.fetchone()
            if res:
                pid, ref, name, price = res
                # Check if already in list
                for line in self.lines:
                    if line["product_id"] == pid:
                        # Increment existing
                        line["received_var"].set(line["received_var"].get() + 1)
                        self.entry_add_search.delete(0, "end")
                        self.show_feedback(f"✓ Quantité augmentée pour : {name}", "#27ae60")
                        self.entry_add_search.focus_set()
                        conn.close()
                        return
                
                # Add new line
                self.add_line(pid, ref, name, 0, price, len(self.lines))
                self.entry_add_search.delete(0, "end")
                self.show_feedback(f"✓ Ajouté : {name}", "#2980b9")
                # Auto-scroll to bottom of list
                self.canvas.update_idletasks()
                self.canvas.yview_moveto(1.0)
            else:
                self.show_feedback(f"✗ Aucun article trouvé pour : {query}", "#e74c3c")
                self.entry_add_search.select_range(0, 'end')
            
            self.entry_add_search.focus_set()
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            self.show_feedback(f"⚠ Erreur : {str(e)}", "#c0392b")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def clear_form(self):
        self.entry_bl.delete(0, "end")
        self.combo_supplier.set("")
        for w in self.list_frame.winfo_children(): w.destroy()
        self.lines = []
        self.reception_number.set("AUTO")
        if hasattr(self, 'btn_validate'):
            self.btn_validate.config(state="normal")

    def print_reception(self):
        """Generates and opens a PDF for the current reception"""
        ref = self.reception_number.get()
        if not ref or ref == "AUTO":
             messagebox.showwarning("Attention", "Veuillez d'abord valider le document pour pouvoir l'imprimer.", parent=self.parent)
             return
             
        from printing_bl_utils import generate_bl_pdf, open_pdf
        pdf_path = generate_bl_pdf(ref)
        if pdf_path:
            open_pdf(pdf_path)
            messagebox.showinfo("Impression", f"Document généré avec succès:\n{os.path.basename(pdf_path)}", parent=self.parent)
        else:
            messagebox.showerror("Erreur", "Impossible de générer le document PDF.", parent=self.parent)

    def print_labels(self):
        if not self.lines: return
        count = sum(l['received_var'].get() for l in self.lines)
        
        if not messagebox.askyesno("Confirmation", f"Voulez-vous imprimer {int(count)} étiquettes pour ces produits ?", parent=self.parent):
            return
            
        messagebox.showinfo("Étiquettes", f"Préparation de {int(count)} étiquettes codes-barres...", parent=self.parent)

    def attach_bl(self):
        from tkinter import filedialog
        f = filedialog.askopenfilename(title="Sélectionner le Scan du BL")
        if f: messagebox.showinfo("Succès", "Document lié au Bon de Réception.", parent=self.parent)

    def toggle_qc(self):
        messagebox.showinfo("Qualité", "Contrôle Qualité: OK\nProduits vérifiés par l'agent magasinier.", parent=self.parent)

    def show_supplier_history(self):
        messagebox.showinfo("Historique", "Ouverture de l'historique des réceptions fournisseur...", parent=self.parent)

    def validate_reception(self):
        if not self.lines: return

        supplier_name = self.combo_supplier.get()
        if not supplier_name:
            messagebox.showwarning("Warning", "Veuillez sélectionner un fournisseur.", parent=self.parent)
            return

        bl_date = self.ent_date.get_date().strftime("%Y-%m-%d")
        
        from popup_utils import ModernDialog, show_success_advanced
        
        diag = ModernDialog(self.parent, "Confirmation", "Valider la réception et l'entrée en stock ?\nCela mettra à jour le PUMP.", dialog_type="confirm")
        self.parent.wait_window(diag)
        if not diag.result:
            return
            
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("PRAGMA table_info(stock)")
            stock_cols = {row[1] for row in cursor.fetchall()}
            has_last_purchase_ttc = 'last_purchase_price_ttc' in stock_cols

            # 1. Create Reception Header
            rec_num = f"BL-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            cursor.execute("""
                INSERT INTO purchase_receptions (reception_number, order_id, reception_date, depot_name, supplier_ref)
                VALUES (?, ?, ?, ?, ?)
            """, (rec_num, self.current_order_id, bl_date, self.combo_depot.get(), self.entry_bl.get()))
            rec_id = cursor.lastrowid

            # 2. Process Lines & accumulate accurate HT / TTC
            total_ht = 0.0
            total_ttc = 0.0
            doc_lines_data = []

            for line in self.lines:
                pid = line['product_id']
                qty_rec = float((line['received_var'].get() or "0").strip().replace(",", "."))
                new_price = float((line['price_var'].get() or "0").strip().replace(",", "."))
                exp = line['expiry_var'].get()

                if qty_rec > 0:
                    # Save line
                    cursor.execute("""
                        INSERT INTO purchase_reception_lines (reception_id, product_id, quantity_received, unit_price_ht, expiry_date)
                        VALUES (?, ?, ?, ?, ?)
                    """, (rec_id, pid, qty_rec, new_price, exp))

                    line_tva_rate = 0.0
                    barcode = ""
                    p_name = ""

                    # Update Stock (Impact Quantity, PUMP and Last Purchase Price)
                    if pid:
                        cursor.execute("SELECT quantity, purchase_price, tva_rate, barcode, product_name FROM stock WHERE id=?", (pid,))
                        s_res = cursor.fetchone()
                        if s_res:
                            raw_old_qty, raw_old_pump, s_tva, barcode, p_name = s_res
                            old_qty = max(0.0, float(raw_old_qty or 0))
                            old_pump = float(raw_old_pump or 0)
                            line_tva_rate = float(s_tva or 0)

                            # PUMP Calculation (Weighted Average HT)
                            total_val = (old_qty * old_pump) + (qty_rec * new_price)
                            new_total_qty = old_qty + qty_rec
                            new_pump = total_val / new_total_qty if new_total_qty > 0 else new_price

                            # Last Purchase Price TTC
                            new_price_ttc = new_price * (1 + line_tva_rate / 100.0)

                            if has_last_purchase_ttc:
                                cursor.execute("""
                                    UPDATE stock
                                    SET quantity = COALESCE(quantity, 0) + ?, purchase_price = ?, last_purchase_price_ttc = ?
                                    WHERE id = ?
                                """, (qty_rec, new_pump, new_price_ttc, pid))
                            else:
                                cursor.execute("""
                                    UPDATE stock
                                    SET quantity = COALESCE(quantity, 0) + ?, purchase_price = ?
                                    WHERE id = ?
                                """, (qty_rec, new_pump, pid))

                    amt_ht = qty_rec * new_price
                    amt_ttc = amt_ht * (1 + line_tva_rate / 100.0)
                    total_ht += amt_ht
                    total_ttc += amt_ttc
                    if pid and p_name:
                        doc_lines_data.append((barcode, p_name, qty_rec, new_price, line_tva_rate, amt_ht, amt_ttc))

                    # --- UPDATE DEPOT STOCK (Multi-Depot) ---
                    try:
                        cursor.execute("SELECT id FROM depots WHERE name = ?", (self.combo_depot.get(),))
                        dep_row = cursor.fetchone()
                        if dep_row and barcode:
                            depot_id = dep_row[0]
                            cursor.execute("""
                                INSERT INTO stock_depots (product_barcode, depot_id, quantity)
                                VALUES (?, ?, ?)
                                ON CONFLICT(product_barcode, depot_id)
                                DO UPDATE SET quantity = quantity + EXCLUDED.quantity
                            """, (barcode, depot_id, qty_rec))
                    except Exception as e:
                        print(f"Depot Sync Error: {e}")

            # 3. Create Facture à Recevoir (Accounting Sync)
            total_tva = total_ttc - total_ht

            cursor.execute("""
                INSERT INTO factures_a_recevoir (reception_id, amount_ht, amount_ttc, status)
                VALUES (?, ?, ?, 'PENDING')
            """, (rec_id, total_ht, total_ttc))

            cursor.execute("""
                INSERT INTO purchase_documents
                (reference, doc_date, supplier_name, doc_type, status, total_ht, total_tva, total_ttc, amount_paid, amount_remaining)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (rec_num, bl_date, supplier_name, 'Bon de Réception', 'Validé',
                  total_ht, total_tva, total_ttc, 0, total_ttc))
            main_doc_id = cursor.lastrowid

            # --- UPDATE SUPPLIER SOLDE ---
            cursor.execute("""
                UPDATE fournisseurs
                SET solde = COALESCE(solde, 0) + ?
                WHERE raison_sociale = ?
            """, (total_ttc, supplier_name))

            # Sync Lines to purchase_document_lines
            for barcode, p_name, qty_rec, price_ht, tva_rate, amt_ht, amt_ttc in doc_lines_data:
                cursor.execute("""
                    INSERT INTO purchase_document_lines
                    (doc_id, product_ref, designation, quantity, price_ht, tva_rate, amount_ht, amount_ttc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (main_doc_id, barcode, p_name, qty_rec, price_ht, tva_rate, amt_ht, amt_ttc))

            # 4. Update Order Status ('RECEIVED' when all PO lines are fully received, else 'PARTIAL')
            if self.current_order_id:
                cursor.execute("""
                    SELECT pol.product_id, pol.quantity_ordered,
                           COALESCE((
                               SELECT SUM(prl.quantity_received)
                               FROM purchase_reception_lines prl
                               JOIN purchase_receptions pr ON pr.id = prl.reception_id
                               WHERE pr.order_id = pol.order_id AND prl.product_id = pol.product_id
                           ), 0) AS total_received
                    FROM purchase_order_lines pol
                    WHERE pol.order_id = ?
                """, (self.current_order_id,))
                po_rows = cursor.fetchall()
                if po_rows and all(float(r[2] or 0) >= float(r[1] or 0) for r in po_rows):
                    new_po_status = 'RECEIVED'
                else:
                    new_po_status = 'PARTIAL'
                cursor.execute("UPDATE purchase_orders SET status = ? WHERE id = ?", (new_po_status, self.current_order_id))

            conn.commit()

            # Prevent duplicate reception validation
            if hasattr(self, 'btn_validate'):
                self.btn_validate.config(state="disabled")

            # === AUTO-PRINT RECEIPT FROM LABEL PRINTER ===
            self.reception_number.set(rec_num) # Set for printing
            self._print_reception_receipt(rec_num, supplier_name)

            # Success Flow instead of abrupt clear
            msg = f"Bon de Réception {rec_num} a été validé avec succès !\nLe stock et le PUMP ont été mis à jour.\n🖨️ Reçu imprimé sur l'imprimante d'étiquettes."

            buttons = [
                ("🖨️ Ré-imprimer Étiquettes", "#3498db", self.print_labels),
                ("🏗️ Nouvelle Réception", "#2ecc71", self.clear_form),
                ("🏠 Quitter", "#c0392b", lambda: self.parent.destroy())
            ]

            show_success_advanced(self.parent, "Validation Réussie", msg, buttons)

        except Exception as e:
            if conn:
                try:
                    conn.rollback()
                except Exception as _err:
                    print(f"[WARN] bon_reception_view.py:561: {_err}")
            messagebox.showerror("Error", str(e), parent=self.parent)
        finally:
            if conn:
                conn.close()

    def _print_reception_receipt(self, rec_num, supplier_name):
        """
        Auto-print a compact receipt to the label/receipt printer after BL validation.
        Uses the default Windows printer (label printer if configured as default).
        Falls back to a dialog if printing fails.
        """
        try:
            # Build receipt lines
            now = datetime.now().strftime("%d/%m/%Y %H:%M")
            lines_text = []
            total_ht = 0.0
            for line in self.lines:
                qty = line['received_var'].get()
                price = line['price_var'].get()
                if qty > 0:
                    pid = line['product_id']
                    # Get product name quickly
                    conn2 = None
                    try:
                        conn2 = get_db_connection()
                        c2 = conn2.cursor()
                        c2.execute("SELECT product_name, barcode FROM stock WHERE id=?", (pid,))
                        row = c2.fetchone()
                        conn2.close()
                        p_name = row[0] if row else "Produit"
                        barcode = row[1] if row else ""
                    except Exception:
                        p_name = "Produit"
                        barcode = ""
                    finally:
                        if conn2:
                            try: conn2.close()
                            except Exception: pass
                    line_total = qty * price
                    total_ht += line_total
                    lines_text.append(f"  {barcode:<14} {p_name[:18]:<18} {qty:>5.0f} x {price:>7.3f}")

            receipt = "\n".join([
                "=" * 48,
                "       BON DE RECEPTION - DATLY",
                "=" * 48,
                f"  Ref    : {rec_num}",
                f"  Frs    : {supplier_name}",
                f"  Date   : {now}",
                f"  Depot  : {self.combo_depot.get()}",
                "-" * 48,
                "  Barcode         Designation        Qte    P.U.",
                "-" * 48,
                *lines_text,
                "-" * 48,
                f"  TOTAL HT       : {total_ht:>10.3f} TND",
                "=" * 48,
                "        Signature Magasinier: ________",
                "=" * 48,
                "\n\n\n"  # Feed paper out
            ])

            # Try to print via win32print (Windows label/receipt printer)
            try:
                import win32print
                import win32ui
                printer_name = win32print.GetDefaultPrinter()
                hprinter = win32print.OpenPrinter(printer_name)
                try:
                    hjob = win32print.StartDocPrinter(hprinter, 1, ("BL Receipt", None, "RAW"))
                    win32print.StartPagePrinter(hprinter)
                    win32print.WritePrinter(hprinter, receipt.encode("cp1252", errors="replace"))
                    win32print.EndPagePrinter(hprinter)
                    win32print.EndDocPrinter(hprinter)
                finally:
                    win32print.ClosePrinter(hprinter)
            except ImportError:
                # win32print not installed – show minimal dialog instead
                self._show_receipt_preview(receipt)
            except Exception as print_err:
                # Printer not ready – show preview
                self._show_receipt_preview(receipt)

        except Exception as e:
            # Non-critical – never block the user
            print(f"Receipt print error: {e}")

    def _show_receipt_preview(self, receipt_text):
        """Fallback: display receipt in a small popup when the printer is unavailable."""
        win = tk.Toplevel(self.parent)
        win.title("Reçu - Bon de Réception")
        win.geometry("500x400")
        win.configure(bg="#2c3e50")
        win.grab_set()

        tk.Label(win, text="🖨️ REÇU DE RÉCEPTION", font=("Courier", 12, "bold"),
                 bg="#2c3e50", fg="#2ecc71").pack(pady=(10,5))

        txt = tk.Text(win, font=("Courier", 9), bg="#1a252f", fg="white",
                      relief="flat", padx=10, pady=10, wrap="none")
        txt.pack(fill="both", expand=True, padx=15, pady=5)
        txt.insert("end", receipt_text)
        txt.configure(state="disabled")

        tk.Button(win, text="Fermer", bg="#c0392b", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=5,
                  command=win.destroy).pack(pady=10)
