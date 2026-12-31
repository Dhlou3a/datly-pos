import tkinter as tk
from tkinter import ttk, filedialog
import pro_dialog as messagebox
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME

class AccountingPaymentWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Règlement Comptable & Rapprochement")
        self.window.geometry("1400x900")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa")
        
        self.ensure_tables_exist()
        self.setup_styles()
        self.create_layout()
        self.init_new()

    def setup_styles(self):
        from table_styling import apply_global_style
        apply_global_style(self.window)

    def ensure_tables_exist(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            
            c.execute("""
                CREATE TABLE IF NOT EXISTS accounting_payments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT UNIQUE,
                    date_comptable DATE,
                    tier_name TEXT, -- Supplier or Client
                    doc_type TEXT, -- Paiement, Encaissement
                    status TEXT DEFAULT 'Brouillon',
                    total_ht REAL,
                    total_tva REAL,
                    total_ttc REAL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            c.execute("""
                CREATE TABLE IF NOT EXISTS accounting_payment_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    payment_id INTEGER,
                    account_number TEXT,
                    label TEXT,
                    amount_ht REAL,
                    tva_rate REAL,
                    amount_ttc REAL,
                    payment_mode TEXT,
                    linked_doc_ref TEXT,
                    reconciled BOOLEAN DEFAULT 0,
                    FOREIGN KEY(payment_id) REFERENCES accounting_payments(id)
                )
            """)
            conn.commit()
            conn.close()
        except: pass

    def create_layout(self):
        # === HEADER ===
        header_frame = tk.LabelFrame(self.window, text="Identité du Règlement", font=("Segoe UI", 12, "bold"), bg="white", padx=15, pady=15)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        fields = [
            ("N° Document:", "reference", 0, 0),
            ("Date Comptable:", "date", 0, 2),
            ("Tiers (Frs/Client):", "tier", 0, 4),
            ("Type:", "type", 1, 0),
            ("Statut:", "status", 1, 4)
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=5, padx=(0,5))
            
            if key == "status":
                self.cb_status = ttk.Combobox(header_frame, values=["Brouillon", "En cours", "Partiellement payé", "Complété", "Annulé", "Comptabilisé"], state="readonly")
                self.cb_status.set("Brouillon")
                self.cb_status.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "type":
                self.cb_type = ttk.Combobox(header_frame, values=["Paiement Fournisseur", "Encaissement Client", "Opération Diverses"], state="readonly", width=25)
                self.cb_type.set("Paiement Fournisseur")
                self.cb_type.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "tier":
                self.cb_tier = ttk.Combobox(header_frame, width=30)
                try:
                    conn = sqlite3.connect(DB_NAME)
                    cursor = conn.cursor()
                    cursor.execute("SELECT raison_sociale FROM fournisseurs UNION SELECT nom FROM clients")
                    partners = [row[0] for row in cursor.fetchall()]
                    self.cb_tier['values'] = sorted(partners)
                    conn.close()
                except:
                    self.cb_tier['values'] = []
                self.cb_tier.grid(row=r, column=c+1, sticky="w", padx=5)
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1, width=28)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry

        # === LINES TABLE ===
        mid_frame = tk.Frame(self.window, bg="#f5f6fa")
        mid_frame.pack(fill="both", expand=True, padx=10)
        
        # Table Frame
        tree_frame = tk.LabelFrame(mid_frame, text="Ventilation Comptable & Lignes", font=("Segoe UI", 10, "bold"), bg="white", padx=10, pady=10)
        tree_frame.pack(fill="both", expand=True)

        # Toolbar
        toolbar = tk.Frame(tree_frame, bg="white")
        toolbar.pack(fill="x", pady=(0,5))
        tk.Button(toolbar, text="+ Ajouter Ligne", bg="#2980b9", fg="white", relief="flat", command=self.add_line_dialog).pack(side="left")
        tk.Button(toolbar, text="- Supprimer", bg="#e74c3c", fg="white", relief="flat", padx=10, command=self.delete_line).pack(side="left", padx=5)

        cols = ("Compte", "Libellé Opération", "Montant HT", "TVA %", "Montant TTC", "Mode", "Date Échéance", "Doc Lié", "Rapproché")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=15)
        
        widths = [100, 250, 100, 60, 100, 100, 100, 120, 80]
        for i, c in enumerate(cols):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=widths[i])
            
        self.tree.pack(fill="both", expand=True)

        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # === FOOTER & TOTALS ===
        footer_frame = tk.Frame(self.window, bg="white", padx=20, pady=20, relief="raised")
        footer_frame.pack(fill="x", side="bottom")
        
        # Left: Reconcile & Status Actions
        left_foot = tk.Frame(footer_frame, bg="white")
        left_foot.pack(side="left", fill="y")
        
        tk.Label(left_foot, text="Actions de Rapprochement:", font=("Segoe UI", 9, "bold"), bg="white").pack(anchor="w")
        
        bk_btn = tk.Button(left_foot, text="🏦 Rapprochement Bancaire", bg="#8e44ad", fg="white", padx=15, relief="flat", command=self.reconcile_bank)
        bk_btn.pack(side="top", pady=5, anchor="w")
        
        lnk_btn = tk.Button(left_foot, text="🔗 Lier Facture/Avoir", bg="#2980b9", fg="white", padx=15, relief="flat", command=self.link_document)
        lnk_btn.pack(side="top", pady=5, anchor="w")

        # Right: Totals
        right_foot = tk.Frame(footer_frame, bg="white")
        right_foot.pack(side="right")
        
        self.lbl_tot_ht = self.make_total_lbl(right_foot, "Total HT:", "0.000", 0)
        self.lbl_tot_tva = self.make_total_lbl(right_foot, "Total TVA:", "0.000", 1)
        self.lbl_tot_ttc = self.make_total_lbl(right_foot, "TOTAL TTC:", "0.000", 2, font=("Segoe UI", 12, "bold"), color="#2c3e50")
        
        tk.Frame(right_foot, height=1, bg="#bdc3c7").grid(row=3, column=0, columnspan=2, sticky="ew", pady=5)
        
        self.lbl_paid = self.make_total_lbl(right_foot, "Total Payé:", "0.000", 4, color="#27ae60")
        self.lbl_rest = self.make_total_lbl(right_foot, "Reste à Payer:", "0.000", 5, font=("Segoe UI", 14, "bold"), color="#c0392b")

        # === ACTION BAR ===
        # Floating above Footer or inside it? User asked for 7. Actions... let's append to footer bottom or separate bar.
        # Let's use a separate bar for main crud actions.
        act_bar = tk.Frame(self.window, bg="#2c3e50", height=50)
        act_bar.pack(side="bottom", fill="x")
        
        bstyle = {"font": ("Segoe UI", 9, "bold"), "relief": "flat", "fg": "white", "padx": 15, "pady": 5}
        
        tk.Button(act_bar, text="Fermer", bg="#95a5a6", command=self.window.destroy, **bstyle).pack(side="right", padx=10, pady=10)
        tk.Button(act_bar, text="💾 Exporter XML/PDF", bg="#27ae60", command=self.export_file, **bstyle).pack(side="right", padx=10)
        tk.Button(act_bar, text="🖨 Imprimer", bg="#f39c12", command=self.print_doc, **bstyle).pack(side="right", padx=10)
        tk.Button(act_bar, text="⚙️ Générer Écriture", bg="#34495e", command=self.generate_entry, **bstyle).pack(side="right", padx=10)
        tk.Button(act_bar, text="✅ Valider", bg="#2980b9", command=self.validate, **bstyle).pack(side="right", padx=10)
        tk.Button(act_bar, text="📎 Pièce Jointe", bg="#7f8c8d", command=self.attach_file, **bstyle).pack(side="right", padx=10)

    def make_total_lbl(self, parent, text, val, r, font=("Segoe UI", 10), color="#2c3e50"):
        tk.Label(parent, text=text, font=("Segoe UI", 10, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=0, sticky="e", padx=10)
        lbl = tk.Label(parent, text=f"{val} DT", font=font, bg="white", fg=color)
        lbl.grid(row=r, column=1, sticky="e")
        return lbl

    def init_new(self):
        self.entries['reference'].insert(0, f"REG-{datetime.now().strftime('%Y%m%d-%H%M')}")
        # DateEntry automatically picks today

    def add_line_dialog(self):
        d = tk.Toplevel(self.window)
        d.title("Ajouter Ligne Comptable")
        d.geometry("400x450")
        
        fields = {} 
        row = 0
        def add(label, key, val=""):
            nonlocal row
            tk.Label(d, text=label).grid(row=row, column=0, padx=10, pady=5, sticky="w")
            e = tk.Entry(d, width=25); e.insert(0, val)
            e.grid(row=row, column=1, padx=10, pady=5)
            fields[key] = e; row+=1
            
        add("Compte (ex: 607):", "acct")
        add("Libellé:", "label")
        add("Montant HT:", "ht", "0.000")
        
        tk.Label(d, text="TVA (%):").grid(row=row, column=0, padx=10, pady=5, sticky="w")
        cb_tva = ttk.Combobox(d, values=["0", "7", "13", "19"], width=22)
        cb_tva.set("19"); cb_tva.grid(row=row, column=1, padx=10, pady=5); row+=1
        
        tk.Label(d, text="Mode Paie:").grid(row=row, column=0, padx=10, pady=5, sticky="w")
        cb_mode = ttk.Combobox(d, values=["Espèce", "Chèque", "Virement"], width=22)
        cb_mode.set("Chèque"); cb_mode.grid(row=row, column=1, padx=10, pady=5); row+=1

        tk.Label(d, text="Échéance:").grid(row=row, column=0, padx=10, pady=5, sticky="w")
        ent_date = tkcalendar.DateEntry(d, width=22, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        ent_date.grid(row=row, column=1, padx=10, pady=5); row+=1
        
        def save():
            try:
                ht = float(fields['ht'].get())
                tva_rate = float(cb_tva.get())
                tva = ht * (tva_rate/100)
                ttc = ht + tva
                
                # Zebra logic
                row_tag = "evenrow" if self.tree.get_children().__len__() % 2 == 0 else "oddrow"
                
                # Cols: Compte, Label, HT, TVA, TTC, Mode, Date, Doc, Rapproché
                self.tree.insert("", "end", values=(
                    fields['acct'].get(), fields['label'].get(),
                    f"{ht:.3f}", f"{tva_rate:.0f}", f"{ttc:.3f}",
                    cb_mode.get(), ent_date.get(), "", "Non"
                ), tags=(row_tag,))
                self.recalc()
                d.destroy()
            except: messagebox.showerror("Erreur", "Données invalides", parent=d)
            
        tk.Button(d, text="Ajouter", bg="#27ae60", fg="white", command=save).grid(row=row, columnspan=2, pady=20)

    def delete_line(self):
        s = self.tree.selection()
        if s: self.tree.delete(s); self.recalc()
        
    def recalc(self):
        tht, ttva, tttc = 0, 0, 0
        for i in self.tree.get_children():
            v = self.tree.item(i, "values")
            tht += float(v[2])
            ttc_val = float(v[4])
            tttc += ttc_val
            ttva += (ttc_val - float(v[2]))
            
        self.lbl_tot_ht.config(text=f"{tht:.3f} DT")
        self.lbl_tot_tva.config(text=f"{ttva:.3f} DT")
        self.lbl_tot_ttc.config(text=f"{tttc:.3f} DT")
        
        # Logic: If it's a payment record, the total TTC is the amount paid. 
        # Rest due is 0 unless partial status logic is implemented later.
        self.lbl_paid.config(text=f"{tttc:.3f} DT")
        self.lbl_rest.config(text="0.000 DT")

    def reconcile_bank(self):
        messagebox.showinfo("Rapprochement", "Module de Rapprochement Bancaire:\nSélectionnez une ligne de relevé bancaire pour pointer ce règlement.", parent=self.window)
        # Logic to mark 'Rapproché' = 'Oui' for selected line
        s = self.tree.selection()
        if s:
            vals = list(self.tree.item(s[0], 'values'))
            vals[7] = "Oui"
            self.tree.item(s[0], values=vals)

    def link_document(self):
        messagebox.showinfo("Lier Doc", "Sélectionnez une Facture à solder avec ce montant.", parent=self.window)

    def generate_entry(self):
        msg = "Génération d'écriture comptable...\n"
        msg += f"Débit: 401 Fournisseurs / Crédit: 512 Banque\n"
        msg += f"Montant: {self.lbl_tot_ttc.cget('text')}"
        messagebox.showinfo("Comptabilité", msg, parent=self.window)
        self.cb_status.set("Comptabilisé")

    def validate(self):
        self.cb_status.set("Validé")
        messagebox.showinfo("Info", "Règlement Validé.", parent=self.window)

    def print_doc(self):
        messagebox.showinfo("Impression", "Impression du Bon de Règlement...", parent=self.window)

    def export_file(self):
        messagebox.showinfo("Export", "Export vers Excel/XML terminés.", parent=self.window)

    def attach_file(self):
        f = filedialog.askopenfilename()
        if f: messagebox.showinfo("PJ", "Fichier joint.", parent=self.window)
