import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class WithholdingTaxView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_history()

    def setup_ui(self):
        # Master Layout
        main_layout = tk.Frame(self.parent, bg="#f5f6fa")
        main_layout.pack(fill="both", expand=True, padx=15, pady=15)

        # 1. Official Document Header
        header_frame = tk.Frame(main_layout, bg="white", relief="solid", bd=1, padx=20, pady=20)
        header_frame.pack(fill="x", pady=(0, 15))
        
        # Title and Creation
        top_row = tk.Frame(header_frame, bg="white")
        top_row.pack(fill="x", pady=(0, 15))
        tk.Label(top_row, text="⚖️ CERTIFICAT DE RETENUE À LA SOURCE", font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        tk.Button(top_row, text="➕ Nouveau Certificat", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), command=self.new_certificate, padx=15).pack(side="right")

        # Form fields
        form_frame = tk.Frame(header_frame, bg="white")
        form_frame.pack(fill="x")
        
        tk.Label(form_frame, text="Fournisseur:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        self.cb_supplier = ttk.Combobox(form_frame, width=30)
        self.cb_supplier.grid(row=0, column=1, padx=10, pady=5)
        self.cb_supplier.bind("<<ComboboxSelected>>", self.on_supplier_change)
        
        tk.Label(form_frame, text="N° Certificat:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", padx=(20, 0), pady=5)
        self.ent_number = tk.Entry(form_frame, width=20)
        self.ent_number.grid(row=0, column=3, padx=10, pady=5)
        self.ent_number.insert(0, f"RS-{datetime.now().strftime('%Y%j%H%M')}")
        
        tk.Label(form_frame, text="Taux de Retenue:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        self.cb_rate = ttk.Combobox(form_frame, values=["1.5%", "15%", "1%", "3%"], width=10, state="readonly")
        self.cb_rate.grid(row=1, column=1, sticky="w", padx=10, pady=5); self.cb_rate.set("1.5%")
        self.cb_rate.bind("<<ComboboxSelected>>", lambda e: self.recalculate_retenue())
        
        tk.Label(form_frame, text="Date Émission:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=1, column=2, sticky="w", padx=(20, 0), pady=5)
        import tkcalendar
        self.ent_date = tkcalendar.DateEntry(form_frame, width=20, background='darkblue',
                                           foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_date.grid(row=1, column=3, padx=10, pady=5)

        # 2. Detail Grid (Invoices included in certificate)
        grid_section = tk.LabelFrame(main_layout, text="Invoices à Certifier", bg="white", padx=10, pady=10)
        grid_section.pack(fill="both", expand=True)
        
        toolbar = tk.Frame(grid_section, bg="white")
        toolbar.pack(fill="x", pady=(0, 5))
        tk.Button(toolbar, text="🔗 Importer Factures Impayées", bg="#3498db", fg="white", font=("Segoe UI", 8, "bold"), command=self.import_unpaid_invoices).pack(side="left")
        
        cols = ("Facture N°", "Date", "Montant TTC", "Assiette RS", "Taux", "Montant Retenu")
        self.tree = ttk.Treeview(grid_section, columns=cols, show="headings", height=8)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120, anchor="center")
        self.tree.column("Facture N°", width=150, anchor="w")
        
        self.tree.pack(fill="both", expand=True)

        # 3. History section (List of past certificates)
        history_frame = tk.LabelFrame(main_layout, text="Historique des Certificats Émis", bg="white", padx=10, pady=10)
        history_frame.pack(fill="both", expand=True, pady=(15, 0))
        
        h_cols = ("N° Certificat", "Date", "Fournisseur", "Taux", "Total TTC", "Total Retenu", "Status")
        self.h_tree = ttk.Treeview(history_frame, columns=h_cols, show="headings", height=5)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.h_tree)
        for c in h_cols:
            self.h_tree.heading(c, text=c)
            self.h_tree.column(c, width=120, anchor="center")
        self.h_tree.pack(fill="both", expand=True)

        # 4. Action Sidebar
        self.sidebar = tk.Frame(main_layout, bg="#f5f6fa", width=220)
        self.sidebar.pack(side="right", fill="y", padx=(15, 0))
        self.sidebar.pack_propagate(False)
        
        tk.Label(self.sidebar, text="VALORISATION RS", font=("Segoe UI", 9, "bold"), bg="#f5f6fa", fg="#7f8c8d", pady=10).pack(anchor="w", padx=10)
        
        btns = [
            ("💾 Enregistrer RS", "#2980b9", self.save_certificate),
            ("🖨️ Imprimer Certificat", "#2c3e50", self.print_certificate),
            ("📋 Journal des Retenues", "#7f8c8d", self.show_journal),
            ("📂 Voir Corbeille", "#e74c3c", lambda: messagebox.showinfo("Corbeille", "L'accès à l'archive des certificats annulés est en cours d'activation."))
        ]
        
        for txt, col, cmd in btns:
            tk.Button(self.sidebar, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", padx=15, pady=5, ipady=5)

        # Summary Display
        summ_frame = tk.Frame(self.sidebar, bg="#ecf0f1", pady=15)
        summ_frame.pack(fill="x", side="bottom")
        tk.Label(summ_frame, text="TOTAL RETENU", font=("Segoe UI", 8, "bold"), bg="#ecf0f1").pack()
        self.lbl_total_retenu = tk.Label(summ_frame, text="0.000 DT", font=("Segoe UI", 12, "bold"), bg="#ecf0f1", fg="#c0392b")
        self.lbl_total_retenu.pack()

        # Initial data
        self.refresh_suppliers()

    def refresh_suppliers(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT tiers_name FROM purchase_documents LIMIT 500")
            self.cb_supplier['values'] = [r[0] for r in cursor.fetchall()]
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] withholding_tax_view.py:130: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def on_supplier_change(self, event=None):
        for i in self.tree.get_children(): self.tree.delete(i)
        self.lbl_total_retenu.config(text="0.000 DT")

    def import_unpaid_invoices(self):
        supplier = self.cb_supplier.get()
        if not supplier:
            messagebox.showwarning("Incomplet", "Veuillez choisir un fournisseur.", parent=self.parent)
            return
            
        conn = None
        try:
            # Clear existing rows to avoid duplicate entries on repeated clicks
            for item in self.tree.get_children():
                self.tree.delete(item)

            conn = get_db_connection()
            cursor = conn.cursor()
            # Find unpaid invoices for this supplier, excluding already-certified invoices
            try:
                cursor.execute("""
                    SELECT reference, created_at, total_ttc
                    FROM purchase_documents
                    WHERE tiers_name = ?
                      AND doc_type = 'facture'
                      AND ABS(total_ttc - COALESCE(paid_amount, 0)) > 0.001
                      AND reference NOT IN (
                          SELECT invoice_ref FROM withholding_certificate_lines WHERE invoice_ref IS NOT NULL
                      )
                """, (supplier,))
            except sqlite3.OperationalError:
                cursor.execute("""
                    SELECT reference, created_at, total_ttc
                    FROM purchase_documents
                    WHERE tiers_name = ?
                      AND doc_type = 'facture'
                      AND ABS(total_ttc - COALESCE(paid_amount, 0)) > 0.001
                """, (supplier,))
            rows = cursor.fetchall()
            
            for i, r in enumerate(rows):
                # Calculate initial RS
                rate_str = self.cb_rate.get().replace("%", "")
                rate = float(rate_str) / 100
                rs_amt = r[2] * rate
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(r[0], r[1], f"{float(r[2] or 0):.3f}", f"{float(r[2] or 0):.3f}", self.cb_rate.get(), f"{rs_amt:.3f}"), tags=(zebra_tag,))
                
            conn.close()
            self.calculate_totals()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e), parent=self.parent)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def recalculate_retenue(self):
        rate_str = self.cb_rate.get().replace("%", "")
        rate = float(rate_str) / 100
        for i in self.tree.get_children():
            v = list(self.tree.item(i)['values'])
            ttc = float(v[2])
            rs = ttc * rate
            v[4] = self.cb_rate.get()
            v[5] = f"{rs:.3f}"
            self.tree.item(i, values=v)
        self.calculate_totals()

    def calculate_totals(self):
        total_rs = 0
        for i in self.tree.get_children():
            total_rs += float(self.tree.item(i)['values'][5])
        self.lbl_total_retenu.config(text=f"{total_rs:.3f} DT")

    def save_certificate(self):
        if not self.tree.get_children():
            messagebox.showwarning("Incomplet", "Aucune facture à certifier.", parent=self.parent)
            return
            
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            num = self.ent_number.get()
            dt = self.ent_date.get()
            supp = self.cb_supplier.get()
            rate = float(self.cb_rate.get().replace("%", ""))
            
            total_ttc = sum(float(self.tree.item(i)['values'][2]) for i in self.tree.get_children())
            total_rs = sum(float(self.tree.item(i)['values'][5]) for i in self.tree.get_children())
            
            cursor.execute("""
                INSERT INTO withholding_certificates (cert_number, date_issue, supplier_name, total_ttc, total_withheld, tax_rate)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (num, dt, supp, total_ttc, total_rs, rate))
            
            cert_id = cursor.lastrowid
            
            for i in self.tree.get_children():
                v = self.tree.item(i)['values']
                cursor.execute("""
                    INSERT INTO withholding_certificate_lines (cert_id, invoice_ref, invoice_date, amount_ttc, base_amount, withheld_amount)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (cert_id, v[0], v[1], v[2], v[3], v[5]))
                
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", f"Certificat {num} enregistré avec succès.", parent=self.parent)
            self.load_history()
            self.new_certificate()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e), parent=self.parent)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def load_history(self):
        for i in self.h_tree.get_children(): self.h_tree.delete(i)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT cert_number, date_issue, supplier_name, tax_rate, total_ttc, total_withheld, status FROM withholding_certificates ORDER BY created_at DESC")
            for i, r in enumerate(cursor.fetchall()):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.h_tree.insert("", "end", values=(r[0], r[1], r[2], f"{r[3]}%", f"{float(r[4] or 0):.3f}", f"{float(r[5] or 0):.3f}", r[6]), tags=(zebra_tag,))
            conn.close()
        except Exception as _db_err:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] withholding_tax_view.py:251: {_db_err}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def new_certificate(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        self.ent_number.delete(0, tk.END)
        self.ent_number.insert(0, f"RS-{datetime.now().strftime('%Y%j%H%M')}")
        self.lbl_total_retenu.config(text="0.000 DT")

    def print_certificate(self):
        messagebox.showinfo("Impression", "Le module d'impression du Certificat de Retenue est en cours de finalisation.", parent=self.parent)

    def show_journal(self):
        messagebox.showinfo("Journal", "L'accès au journal des retenues sera activé après la validation comptable.", parent=self.parent)
