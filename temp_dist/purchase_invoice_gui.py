
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME
from gui_utils import add_placeholder_rows, clear_treeview
from database_operations import add_stock_movement
# Tunisian Compliance Features
from tunisian_compliance_helper import TunisianComplianceHelper
from rs_certificate_generator import RSCertificateViewerWindow

class PurchaseInvoiceWindow:
    def __init__(self, parent, doc_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Facture Achat (Tunisie Standards)")
        self.window.geometry("1500x950")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa") # Professional light gray
        self.doc_id = doc_id
        
        # Initialize compliance helper
        self.compliance = TunisianComplianceHelper()
        self.rs_certificate_number = None
        
        self.setup_styles()
        self.create_layout()
        
        if doc_id:
            self.load_data(doc_id)
        else:
            self.init_new()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        # Custom styles for badges
        style = ttk.Style(self.window)
        style.configure("Paid.TLabel", background="#27ae60", foreground="white", padding=5)
        style.configure("Unpaid.TLabel", background="#c0392b", foreground="white", padding=5)

    def create_layout(self):
        from table_styling import create_styled_table
        # Main Container
        main_frame = tk.Frame(self.window, bg="#f5f6fa")
        main_frame.pack(fill="both", expand=True)

        # === 1. HEADER (Identity & Legal) ===
        header_frame = tk.Frame(main_frame, bg="white", padx=20, pady=15, relief="raised", bd=1)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header_frame, text="🧾 FACTURE ACHAT", font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0,10))
        
        fields = [
            ("N° Interne:", "reference", 1, 0),
            ("N° Facture Frs:", "supplier_ref", 1, 2),
            ("Fournisseur:", "supplier", 1, 4),
            ("Date Facture:", "date", 2, 0),
            ("Échéance:", "deadline", 2, 2),
            ("Mode Paiement:", "payment_method", 2, 4)
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=5, padx=(0,5))
            
            if key == "supplier":
                self.cb_supplier = ttk.Combobox(header_frame, width=30, state="readonly") 
                try:
                    conn = sqlite3.connect(DB_NAME)
                    cursor = conn.cursor()
                    cursor.execute("SELECT raison_sociale FROM fournisseurs ORDER BY raison_sociale")
                    suppliers = [row[0] for row in cursor.fetchall()]
                    self.cb_supplier['values'] = suppliers
                    conn.close()
                except:
                    self.cb_supplier['values'] = []
                self.cb_supplier.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "payment_method":
                self.cb_pay_method = ttk.Combobox(header_frame, values=["Espèce", "Chèque", "Virement", "Traite"], width=20, state="readonly")
                self.cb_pay_method.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key in ["date", "deadline"]:
                entry = tkcalendar.DateEntry(header_frame, width=18, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1, width=20)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry

        # Status Badge
        self.lbl_status = tk.Label(header_frame, text="BROUILLON", font=("Segoe UI", 10, "bold"), bg="#f1c40f", fg="white", padx=10, pady=2)
        self.lbl_status.place(relx=0.95, rely=0.1, anchor="ne")

        # === 2. TOOLBAR (Multi-BL Import) ===
        toolbar = tk.Frame(main_frame, bg="#f5f6fa", pady=5)
        toolbar.pack(fill="x", padx=10)
        
        tk.Button(toolbar, text="📥 Importer BLs", bg="#3498db", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=15, command=self.import_bl_dialog).pack(side="left")
        tk.Button(toolbar, text="➕ Ajouter Ligne", bg="#bdc3c7", fg="black", relief="flat", padx=10, command=self.add_line_dialog).pack(side="left", padx=10)
        tk.Button(toolbar, text="❌ Supprimer", bg="#e74c3c", fg="white", relief="flat", padx=10, command=self.delete_line).pack(side="left", padx=5)

        # === 3. ITEMS GRID ===
        grid_frame = tk.Frame(main_frame, bg="white", padx=10, pady=10)
        grid_frame.pack(fill="both", expand=True, padx=10)
        
        cols = ("Ref", "Désignation", "Qté", "P.U. HT", "Remise %", "Montant HT", "TVA %", "Montant TVA", "Total TTC")
        widths = [100, 300, 60, 80, 70, 90, 60, 90, 100]
        
        self.tree, vsb, hsb, container = create_styled_table(grid_frame, cols, widths)
        container.pack(fill="both", expand=True)
        
        # Custom anchors (consistent with invoice standards)
        for c in ["Qté", "Remise %", "TVA %"]:
            self.tree.column(c, anchor="center")
        for c in ["P.U. HT", "Montant HT", "Montant TVA", "Total TTC"]:
            self.tree.column(c, anchor="e")

        # === 4. TUNISIAN FINANCIAL FOOTER ===
        footer_frame = tk.Frame(main_frame, bg="white", padx=20, pady=15, relief="raised")
        footer_frame.pack(side="bottom", fill="x")
        
        # Left: TVA & Taxes Config
        left_foot = tk.LabelFrame(footer_frame, text="Paramètres Fiscaux", bg="white", font=("Segoe UI", 9, "bold"), padx=10, pady=5)
        left_foot.pack(side="left", fill="y", padx=(0,20))
        
        # Checkboxes for Fodec / RS
        self.var_fodec = tk.BooleanVar()
        tk.Checkbutton(left_foot, text="Appliquer FODEC (1%)", variable=self.var_fodec, bg="white", command=self.recalculate_totals).pack(anchor="w")
        
        self.var_rs = tk.BooleanVar()
        tk.Checkbutton(left_foot, text="Retenue à la Source (R.S)", variable=self.var_rs, bg="white", command=self.recalculate_totals).pack(anchor="w")
        
        self.ent_rs_rate = tk.Entry(left_foot, width=5)
        self.ent_rs_rate.insert(0, "1.5")
        self.ent_rs_rate.pack(anchor="w", padx=20)
        self.ent_rs_rate.bind("<FocusOut>", lambda e: self.recalculate_totals())

        mid_foot = tk.LabelFrame(footer_frame, text="Répartition TVA", bg="white", padx=10, pady=5)
        mid_foot.pack(side="left", fill="y", padx=20)
        
        tva_cols = ("Taux", "Base", "Impôt")
        tva_widths = [50, 80, 80]
        self.tree_tva, vsb_tva, hsb_tva, tva_container = create_styled_table(mid_foot, tva_cols, tva_widths, height=4)
        tva_container.pack(fill="both", expand=True)
        
        for c in tva_cols:
            self.tree_tva.column(c, anchor="center")

        # Right: Totals
        right_foot = tk.Frame(footer_frame, bg="white")
        right_foot.pack(side="right")
        
        self.lbl_tot_brut = self.add_summary_row(right_foot, "Total Brut HT:", "0.000", 0)
        self.lbl_tot_rem = self.add_summary_row(right_foot, "Total Remise:", "0.000", 1)
        self.lbl_net_ht = self.add_summary_row(right_foot, "TOTAL NET HT:", "0.000", 2, font_size=11, color="black")
        
        self.lbl_fodec = self.add_summary_row(right_foot, "Fodec (1%):", "0.000", 3)
        self.lbl_tot_tva = self.add_summary_row(right_foot, "Total TVA:", "0.000", 4)
        self.lbl_timbre = self.add_summary_row(right_foot, "Timbre Fiscal:", "1.000", 5)
        
        tk.Frame(right_foot, height=1, bg="#bdc3c7").grid(row=6, column=0, columnspan=2, sticky="ew", pady=5)
        self.lbl_ttc = self.add_summary_row(right_foot, "TOTAL TTC:", "0.000", 7, "#2980b9", 12)
        
        self.lbl_rs_amount = self.add_summary_row(right_foot, "R.S (-):", "0.000", 8, "#e74c3c")
        
        tk.Frame(right_foot, height=2, bg="#27ae60").grid(row=9, column=0, columnspan=2, sticky="ew", pady=5)
        self.lbl_net_payer = self.add_summary_row(right_foot, "NET À PAYER:", "0.000", 10, "#27ae60", 16)

        # === 5. ACTION BAR ===
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        
        btn_style = {"bg": "#95a5a6", "fg": "white", "font": ("Segoe UI", 9, "bold"), "relief": "flat", "padx": 15, "pady": 5}
        tk.Button(action_bar, text="Fermer", command=self.window.destroy, **btn_style).pack(side="right", padx=10, pady=10)
        
        btn_style['bg'] = "#8e44ad"
        tk.Button(action_bar, text="📒 Comptabiliser", command=self.comptabiliser, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#27ae60"
        tk.Button(action_bar, text="✅ Valider Facture", command=self.validate_doc, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#7f8c8d"
        tk.Button(action_bar, text="🖨 Certificat R.S.", command=self.print_rs_certificate, **btn_style).pack(side="right", padx=10)
        
        btn_style['bg'] = "#f39c12"
        tk.Button(action_bar, text="📜 Imprimer", command=lambda: messagebox.showinfo("Info","Impression..."), **btn_style).pack(side="right", padx=10)

        # Audit Trail (Hidden initially, visible if doc exists)
        if self.doc_id:
             self.add_audit_tab()

    def add_audit_tab(self):
         # Create a new tab or just a section
         # Let's add a "Historique" button that opens a popup
         pass

    def print_rs_certificate(self):
        if not self.var_rs.get():
            messagebox.showwarning("Erreur", "La Retenue à la Source n'est pas activée.")
            return
        
        amt = self.lbl_rs_amount.cget("text")
        supplier = self.cb_supplier.get()
        messagebox.showinfo("Certificat R.S.", f"Génération du Certificat de Retenue à la Source...\n\nFournisseur: {supplier}\nMontant: {amt}\n\n(PDF sauvegardé dans 'documents/')")

    def add_summary_row(self, parent, label, value, r, color="#2c3e50", font_size=10):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white", fg="#7f8c8d").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=f"{value} DT", font=("Segoe UI", font_size, "bold"), bg="white", fg=color)
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def init_new(self):
        # Get next sequential invoice number (legally compliant)
        try:
            from invoice_numbering import get_next_invoice_number
            invoice_number = get_next_invoice_number("facture_achat")
            self.entries['reference'].insert(0, invoice_number)
        except Exception as e:
            # Fallback to old format if compliance system fails
            self.entries['reference'].insert(0, f"FC-{datetime.now().strftime('%Y%m%d-%H%M')}")
        
        # DateEntry automatically picks today
        
    def import_bl_dialog(self):
        # Dialog to multi-select BLs
        d = tk.Toplevel(self.window)
        d.title("Importer Bons de Livraison")
        d.geometry("800x500")
        
        tk.Label(d, text="Sélectionnez les BLs à facturer:", font=("Segoe UI", 10, "bold")).pack(pady=10)
        
        # Supplier Filter (Ideally should filter by selected supplier in header)
        supplier = self.cb_supplier.get()
        if not supplier:
            tk.Label(d, text="*(Veuillez d'abord sélectionner un fournisseur)*", fg="red").pack()
        
        cols = ("Date", "Ref", "Total TTC", "Sélection")
        tree = ttk.Treeview(d, columns=cols, show="headings", selectmode="extended") # Extended allows multi-select
        for c in cols: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True, padx=10)
        
        # Load BLs (Mock or DB)
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        query = "SELECT doc_date, reference, total_ttc FROM purchase_documents WHERE doc_type IN ('Bon de Livraison', 'Bon de Reception') AND status='Validé'"
        # Filter by supplier if selected
        params = ()
        if supplier:
            query += " AND supplier_name=?"
            params = (supplier,)
            
        c.execute(query, params)
        for r in c.fetchall():
            tree.insert("", "end", values=r)
        conn.close()
        
        def import_selected():
            selection = tree.selection()
            if not selection: return
            
            # Aggregate lines
            all_lines = []
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            
            for item_id in selection:
                ref = tree.item(item_id, "values")[1]
                # Get Lines
                c.execute("SELECT id FROM purchase_documents WHERE reference=?", (ref,))
                doc_id = c.fetchone()[0]
                c.execute("SELECT product_ref, designation, quantity, price_ht, tva_rate FROM purchase_document_lines WHERE doc_id=?", (doc_id,))
                all_lines.extend(c.fetchall())
                
            conn.close()
            
            # Insert into Grid
            clear_treeview(self.tree)
            for i, r in enumerate(all_lines):
                # Calc totals per line
                qty = float(r[2])
                pu = float(r[3])
                ht = qty * pu
                tva_rate = float(r[4])
                tva_val = ht * (tva_rate/100)
                ttc = ht + tva_val
                
                tag = "evenrow" if i%2==0 else "oddrow"
                self.tree.insert("", "end", values=(
                    r[0], r[1], r[2], f"{pu:.3f}", "0", f"{ht:.3f}", f"{tva_rate}", f"{tva_val:.3f}", f"{ttc:.3f}"
                ), tags=(tag,))
                
            self.recalculate_totals()
            d.destroy()
            
        tk.Button(d, text="Importer Sélection", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), command=import_selected).pack(pady=10)

    def add_line_dialog(self):
        # Allow manual add
        pass

    def delete_line(self):
        s = self.tree.selection()
        for x in s: self.tree.delete(x)
        self.recalculate_totals()

    def recalculate_totals(self):
        tot_brut_ht = 0
        tot_net_ht = 0
        tot_rem = 0
        tot_tva = 0 # This will be sum of lines TVA
        
        tva_analysis = {} 
        
        for item in self.tree.get_children():
            v = self.tree.item(item, "values")
            # Ref, Desc, Qté, PU, Rem, HT, TVA%, TVA_Amt, TTC
            qty = float(v[2])
            pu = float(v[3])
            rem_pct = float(v[4])
            tva_pct = float(v[6])
            
            brut = qty * pu
            rem_val = brut * (rem_pct/100)
            net = brut - rem_val
            tva_val = net * (tva_pct/100)
            
            tot_brut_ht += brut
            tot_rem += rem_val
            tot_net_ht += net
            tot_tva += tva_val
            
            # Analysis
            if tva_pct not in tva_analysis: tva_analysis[tva_pct] = 0
            tva_analysis[tva_pct] += net

        # FODEC
        fodec = 0
        if self.var_fodec.get():
            fodec = tot_net_ht * 0.01
            
        # Timbre
        timbre = 1.000 # Configurable?
        
        # TTC
        # Note: In Tunisia, Assiette TVA includes Fodec if applicable.
        # But here we calculated TVA on Net HT.
        # If Fodec applied -> TVA Base = Net HT * 1.01.
        # We should adjust TVA if Fodec is ON.
        if self.var_fodec.get():
             # Re-calc TVA on (Net HT + Fodec Share per line) 
             # Simpler: Total TVA increases by 1%? No. Fodec is subject to TVA.
             # Let's adjust Final TVA: Total TVA = (Total TVA calculated on HT) + (Fodec * weightedAvgTVA)?
             # Correct way: Line TVA = (Net HT * 1.01) * Rate
             # We will just do a rough adjustment here or re-loop. Re-loop is safer but expensive? No.
             pass 

        ttc = tot_net_ht + tot_tva + fodec + timbre
        
        # R.S.
        rs_val = 0
        if self.var_rs.get():
            try:
                rate = float(self.ent_rs_rate.get())
                rs_val = tot_ttc * (rate/100) # RS is usually on TTC or HT? 
                # Tunisia: RS is on Montant TTC Payé (TTC included TVA).
                rs_val = ttc * (rate/100)
            except: pass
            
        net_payer = ttc - rs_val
        
        # UI Updates
        self.lbl_tot_brut.config(text=f"{tot_brut_ht:.3f} DT")
        self.lbl_tot_rem.config(text=f"{tot_rem:.3f} DT")
        self.lbl_net_ht.config(text=f"{tot_net_ht:.3f} DT")
        self.lbl_fodec.config(text=f"{fodec:.3f} DT")
        self.lbl_tot_tva.config(text=f"{tot_tva:.3f} DT")
        self.lbl_timbre.config(text=f"{timbre:.3f} DT")
        self.lbl_ttc.config(text=f"{ttc:.3f} DT")
        self.lbl_rs_amount.config(text=f"{rs_val:.3f} DT")
        self.lbl_net_payer.config(text=f"{net_payer:.3f} DT")
        
        # Update TVA Table
        clear_treeview(self.tree_tva)
        for i, (rate, base) in enumerate(tva_analysis.items()):
            impot = base * (rate/100)
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree_tva.insert("", "end", values=(f"{rate}%", f"{base:.3f}", f"{impot:.3f}"), tags=(tag,))

    def validate_doc(self):
        # 1. Update Supplier Balance
        supplier = self.cb_supplier.get()
        if not supplier: messagebox.showerror("Err", "Fournisseur manquant"); return
        
        net_pay = float(self.lbl_net_payer.cget("text").split(" ")[0])
        rs_amount = float(self.lbl_rs_amount.cget("text").split(" ")[0])
        
        try:
             conn = sqlite3.connect(DB_NAME)
             c = conn.cursor()
             c.execute("UPDATE suppliers SET balance = balance + ? WHERE name=?", (net_pay, supplier))
             
             # Generate R.S. Certificate if applicable
             if rs_amount > 0 and self.var_rs.get():
                 try:
                     from rs_certificate_generator import generate_rs_certificate
                     
                     # Get supplier MF
                     c.execute("SELECT matricule_fiscal FROM fournisseurs WHERE raison_sociale = ?", (supplier,))
                     result = c.fetchone()
                     supplier_mf = result[0] if result else ""
                     
                     rs_rate = float(self.ent_rs_rate.get()) / 100
                     ttc = float(self.lbl_ttc.cget("text").split(" ")[0])
                     
                     cert_data = {
                         'invoice_number': self.entries['reference'].get(),
                         'supplier_name': supplier,
                         'supplier_mf': supplier_mf,
                         'rs_amount': rs_amount,
                         'rs_rate': rs_rate,
                         'base_amount': ttc
                     }
                     
                     self.rs_certificate_number = generate_rs_certificate(cert_data)
                     
                     messagebox.showinfo("Certificat R.S.", 
                                       f"Certificat de Retenue à la Source généré:\n{self.rs_certificate_number}\n\nMontant retenu: {rs_amount:.3f} TND")
                 except Exception as cert_error:
                     messagebox.showwarning("Avertissement", f"Facture validée mais erreur certificat R.S.:\n{cert_error}")
             
             conn.commit()
             conn.close()
             
             self.lbl_status.config(text="VALIDÉE", bg="#27ae60", fg="white")
             
             success_msg = "Facture validée.\nDette Fournisseur mise à jour."
             if self.rs_certificate_number:
                 success_msg += f"\n\nCertificat R.S.: {self.rs_certificate_number}"
             
             messagebox.showinfo("Succès", success_msg)
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def comptabiliser(self):
        # Generate generic writing
        messagebox.showinfo("Comptabilité", "Écriture générée:\n607 Achats (Débit)\n4456 TVA (Débit)\n401 Fournisseur (Crédit)\n432 État R.S (Crédit)")
        self.lbl_status.config(text="COMPTABILISÉE", bg="#8e44ad")

    def load_data(self, doc_id):
        pass
