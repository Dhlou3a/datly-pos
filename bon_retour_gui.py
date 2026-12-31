import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import tkcalendar
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags

class BonRetourWindow:
    def __init__(self, parent, retour_id=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Bon de Retour (Client / Fournisseur)")
        self.window.geometry("1200x850")
        self.window.configure(bg="#f5f6fa") # Professional light gray
        self.retour_id = retour_id
        
        self.ensure_tables_exist()
        self.create_layout()
        
        if retour_id:
            self.load_data(retour_id)
        else:
            self.init_new()

    def ensure_tables_exist(self):
        pass

    def load_suppliers(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT raison_sociale FROM fournisseurs UNION SELECT nom FROM clients")
            partners = [row[0] for row in cursor.fetchall()]
            self.tiers_cb['values'] = sorted(partners)
            conn.close()
        except Exception:
             self.tiers_cb['values'] = []
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def create_layout(self):
        # 1. HEADER (Identity)
        header_frame = tk.Frame(self.window, bg="white", padx=20, pady=15, relief="raised", bd=1)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        # Left: Title & Logo placeholder
        tk.Label(header_frame, text="↩️ BON DE RETOUR", font=("Segoe UI", 16, "bold"), fg="#2c3e50", bg="white").grid(row=0, column=0, columnspan=2, sticky="w")
        
        # Grid Info
        fields = [
            ("Numéro:", "reference", 1, 0),
            ("Date:", "date", 1, 2),
            ("Type:", "type", 1, 4),
            ("Utilisateur:", "user", 2, 0),
            ("Statut:", "status", 2, 2),
        ]
        
        self.entries = {}
        for label, key, r, c in fields:
            tk.Label(header_frame, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").grid(row=r, column=c, sticky="w", pady=2, padx=(0,5))
            if key == "status":
                self.lbl_status = tk.Label(header_frame, text="Brouillon", font=("Segoe UI", 9, "bold"), bg="#f1c40f", fg="white", padx=10, pady=2)
                self.lbl_status.grid(row=r, column=c+1, sticky="w", padx=5)
            elif key == "type":
                self.cb_type = ttk.Combobox(header_frame, values=["Retour Client", "Retour Fournisseur"], state="readonly")
                self.cb_type.grid(row=r, column=c+1, sticky="w", padx=5)
                self.cb_type.set("Retour Client")
                self.cb_type.bind("<<ComboboxSelected>>", self.update_type_ui)
            elif key == "date":
                entry = tkcalendar.DateEntry(header_frame, width=18, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry
            else:
                entry = tk.Entry(header_frame, relief="solid", bd=1)
                entry.grid(row=r, column=c+1, sticky="w", padx=5)
                self.entries[key] = entry

        # Tiers Section (Row 3)
        self.lbl_tiers = tk.Label(header_frame, text="Client:", font=("Segoe UI", 9, "bold"), bg="white")
        self.lbl_tiers.grid(row=3, column=0, sticky="w", pady=10)
        
        self.entries['tiers'] = tk.Entry(header_frame, width=40, relief="solid", bd=1)
        self.entries['tiers'].grid(row=3, column=1, columnspan=2, sticky="w", padx=5)
        
        tk.Label(header_frame, text="Réf Externe:", font=("Segoe UI", 9, "bold"), bg="white").grid(row=3, column=3, sticky="e", padx=5)
        self.entries['ref_ext'] = tk.Entry(header_frame, width=25, relief="solid", bd=1)
        self.entries['ref_ext'].grid(row=3, column=4, columnspan=2, sticky="w", padx=5)

        # 2. LINES TABLE
        table_frame = tk.Frame(self.window, bg="white", padx=10, pady=10, relief="flat")
        table_frame.pack(fill="both", expand=True, padx=10)
        
        # Toolbar
        toolbar = tk.Frame(table_frame, bg="white")
        toolbar.pack(fill="x", pady=(0, 5))
        tk.Button(toolbar, text="+ Ajouter Produit", bg="#27ae60", fg="white", relief="flat", padx=10, command=self.add_product_dialog).pack(side="left")
        tk.Button(toolbar, text="- Supprimer", bg="#e74c3c", fg="white", relief="flat", padx=10, command=self.delete_line).pack(side="left", padx=5)

        cols = ("Référence", "Désignation", "Qté", "Unité", "P.U. HT", "Remise %", "TVA %", "Total HT", "Total TTC", "Centre Coût")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=10)
        
        widths = [100, 250, 60, 60, 80, 80, 60, 100, 100, 100]
        for i, col in enumerate(cols):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=widths[i])
            
        self.tree.pack(fill="both", expand=True)
        apply_zebra_tags(self.tree)

        # 3. FOOTER (Fiscal & Totals)
        footer_frame = tk.Frame(self.window, bg="#ecf0f1", padx=10, pady=10)
        footer_frame.pack(fill="x", padx=10, pady=10)
        
        # Left: Stock & Impact
        left_footer = tk.LabelFrame(footer_frame, text="Impact & Stock", bg="#ecf0f1", font=("Segoe UI", 9, "bold"))
        left_footer.pack(side="left", fill="both", expand=True, padx=(0,10))
        
        tk.Checkbutton(left_footer, text="Réintégrer au stock (Auto)", bg="#ecf0f1", variable=tk.BooleanVar(value=True)).pack(anchor="w", padx=10, pady=5)
        tk.Label(left_footer, text="Dépôt de destination:", bg="#ecf0f1").pack(anchor="w", padx=10)
        ttk.Combobox(left_footer, values=["Dépôt Principal", "Dépôt Secondaire"]).pack(anchor="w", padx=10)

        # Right: Totals
        right_footer = tk.Frame(footer_frame, bg="white", padx=20, pady=20, relief="raised")
        right_footer.pack(side="right")
        
        self.lbl_ht = self.add_total_row(right_footer, "Total HT:", "0.000", 0)
        self.lbl_remise = self.add_total_row(right_footer, "Total Remise:", "0.000", 1)
        self.lbl_tva = self.add_total_row(right_footer, "Total TVA:", "0.000", 2)
        
        tk.Frame(right_footer, height=1, bg="#bdc3c7").grid(row=3, column=0, columnspan=2, sticky="ew", pady=5)
        
        self.entry_timbre = self.add_input_row(right_footer, "Timbre Fiscal:", "0.600", 4)
        
        tk.Frame(right_footer, height=2, bg="#2c3e50").grid(row=5, column=0, columnspan=2, sticky="ew", pady=10)
        
        tk.Label(right_footer, text="NET À REMBOURSER", font=("Segoe UI", 12, "bold"), bg="white", fg="#27ae60").grid(row=6, column=0, sticky="w")
        self.lbl_net = tk.Label(right_footer, text="0.000 DT", font=("Segoe UI", 14, "bold"), bg="white", fg="#27ae60")
        self.lbl_net.grid(row=6, column=1, sticky="e")

        # 4. ACTION BAR
        action_bar = tk.Frame(self.window, bg="#2c3e50", height=60)
        action_bar.pack(side="bottom", fill="x")
        
        tk.Button(action_bar, text="Annuler", bg="#95a5a6", fg="white", font=("Segoe UI", 10), relief="flat", padx=20, command=self.window.destroy).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="💾 Enregistrer", bg="#3498db", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=self.save_draft).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="✅ Valider", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=self.validate_return).pack(side="right", padx=10, pady=10)
        
        # New Requested Buttons
        tk.Button(action_bar, text="📎 Joindre", bg="#7f8c8d", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=15, command=lambda: messagebox.showinfo("Info", "Joindre Fichier...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="🖨 Imprimer", bg="#f39c12", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=20, command=lambda: messagebox.showinfo("Info", "Impression...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="🖨 Sans Prix", bg="#d35400", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=10, command=lambda: messagebox.showinfo("Info", "Impression Sans Prix...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="📒 Compta", bg="#8e44ad", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=10, command=lambda: messagebox.showinfo("Info", "Génération Écriture Comptable...")).pack(side="right", padx=10, pady=10)
        tk.Button(action_bar, text="🔄 Facturer", bg="#2c3e50", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=10, command=lambda: messagebox.showinfo("Info", "Transformer en Facture / Avoir...")).pack(side="right", padx=10, pady=10)

    def update_type_ui(self, event=None):
        t = self.cb_type.get()
        if t == "Retour Client":
            self.lbl_tiers.config(text="Client:")
        else:
             self.lbl_tiers.config(text="Fournisseur:")

    def add_total_row(self, parent, label, value, r):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white").grid(row=r, column=0, sticky="w", pady=2)
        lbl = tk.Label(parent, text=value, font=("Segoe UI", 10, "bold"), bg="white")
        lbl.grid(row=r, column=1, sticky="e", pady=2)
        return lbl

    def add_input_row(self, parent, label, default, r):
        tk.Label(parent, text=label, font=("Segoe UI", 10), bg="white").grid(row=r, column=0, sticky="w", pady=2)
        ent = tk.Entry(parent, width=10, justify="right")
        ent.insert(0, default)
        ent.grid(row=r, column=1, sticky="e", pady=2)
        ent.bind('<KeyRelease>', lambda e: self.recalculate_totals())
        return ent

    def init_new(self):
        self.entries['reference'].insert(0, f"BR-{datetime.now().strftime('%Y%m%d-%H%M')}")
        # DateEntry automatically picks today
        self.entries['user'].insert(0, "Admin") 

    def add_product_dialog(self):
        # Dialog to search product and add line
        d = tk.Toplevel(self.window)
        d.title("Ajouter Produit")
        d.geometry("500x450")
        
        fields = {}
        row = 0
        def add_field(label, var_name, default=""):
            nonlocal row
            tk.Label(d, text=label).grid(row=row, column=0, padx=20, pady=10, sticky="w")
            e = tk.Entry(d, width=30)
            e.insert(0, default)
            e.grid(row=row, column=1, padx=20, pady=10)
            fields[var_name] = e
            row += 1
            
        tk.Label(d, text="Code Barre / Ref:").grid(row=row, column=0, padx=20, pady=10, sticky="w")
        fields['ref'] = tk.Entry(d, width=20)
        fields['ref'].grid(row=row, column=1, padx=20, pady=10, sticky="w")
        tk.Button(d, text="🔍", command=lambda: messagebox.showinfo("Simulé", "Recherche...")).grid(row=row, column=1, padx=(150,0))
        row += 1
        
        add_field("Désignation:", "name")
        add_field("Quantité:", "qty", "1")
        add_field("Prix Unitaire HT:", "pu")
        add_field("Remise (%):", "remise", "0")
        
        tk.Label(d, text="Taux TVA (%):").grid(row=row, column=0, padx=20, pady=10, sticky="w")
        cb_tva = ttk.Combobox(d, values=["0", "7", "13", "19"], width=27)
        cb_tva.set("19")
        cb_tva.grid(row=row, column=1, padx=20, pady=10)
        row += 1
        
        add_field("Centre Coût:", "center", "General")
        
        def confirm():
            try:
                qty = float((fields['qty'].get() or "0").strip().replace(",", "."))
                pu = float((fields['pu'].get() or "0").strip().replace(",", "."))
                remise = float((fields['remise'].get() or "0").strip().replace(",", "."))
                tva_rate = float((cb_tva.get() or "0").strip().replace(",", "."))
                
                ht_total = qty * pu
                ht_after_remise = ht_total * (1 - remise/100)
                tva_amt = ht_after_remise * (tva_rate / 100)
                ttc = ht_after_remise + tva_amt
                
                self.tree.insert("", "end", values=(
                    fields['ref'].get(),
                    fields['name'].get(),
                    f"{qty:.2f}",
                    "U",
                    f"{pu:.3f}",
                    f"{remise:.1f}",
                    f"{tva_rate:.0f}",
                    f"{ht_after_remise:.3f}",
                    f"{ttc:.3f}",
                    fields['center'].get()
                ), tags=('evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow',))
                self.recalculate_totals()
                d.destroy()
            except ValueError:
                messagebox.showerror("Erreur", "Valeurs numériques invalides")
                
        tk.Button(d, text="Ajouter", bg="#27ae60", fg="white", command=confirm, width=20).grid(row=row, column=1, pady=20)

    def delete_line(self):
        sel = self.tree.selection()
        if sel:
            self.tree.delete(sel)
            self.recalculate_totals()

    def recalculate_totals(self):
        total_ht = 0
        total_tva = 0
        total_remise = 0 # Not fully tracked in this simpler calc, assumed inside line HT
        
        for item in self.tree.get_children():
            # values: (Ref, Des, Qty, Unit, PU, Rem, TVA, TotHT, TotTTC)
            vals = self.tree.item(item, 'values')
            total_ht += float(str(vals[7] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            # Reverse calc TVA from line? Or store it properly. 
            # Ideally store hidden values, but for now re-calc from rate
            tva_rate = float(str(vals[6] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            tva_amt = float(str(vals[7] or 0).replace(",", ".").replace("DT", "").strip() or 0) * (tva_rate / 100)
            total_tva += tva_amt
            
        try: timbre = float((self.entry_timbre.get() or "0").strip().replace(",", "."))
        except Exception: timbre = 0
        
        ttc = total_ht + total_tva + timbre
        
        self.lbl_ht.config(text=f"{total_ht:.3f}")
        self.lbl_tva.config(text=f"{total_tva:.3f}")
        self.lbl_net.config(text=f"{ttc:.3f} DT")
        
        self.current_totals = {
            "ht": total_ht, "tva": total_tva, "ttc": ttc, 
            "timbre": timbre, "remise": 0
        }

    def save_draft(self):
        self.save_to_db("Brouillon")

    def validate_return(self):
        self.save_to_db("Validé")

    def save_to_db(self, status):
        # Validation
        if not self.tree.get_children():
            messagebox.showwarning("Attention", "Aucun produit dans le bon de retour.")
            return

        ref = self.entries['reference'].get()
        date = self.entries['date'].get_date().strftime("%Y-%m-%d")
        rtype = self.cb_type.get()
        partner_name = self.entries['tiers'].get()
        if not partner_name:
            messagebox.showwarning("Attention", "Client/Fournisseur requis.")
            return
            
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            self.recalculate_totals()
            t = self.current_totals
            
            # 1. Header
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS returns_header (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT UNIQUE,
                    date_retour DATE,
                    type_retour TEXT,
                    tier_name TEXT,
                    ref_externe TEXT,
                    total_ht REAL,
                    total_tva REAL,
                    total_ttc REAL,
                    status TEXT DEFAULT 'Brouillon'
                )
            """)
            
            cursor.execute("""
                INSERT OR REPLACE INTO returns_header 
                (reference, date_retour, type_retour, tier_name, ref_externe, total_ht, total_tva, total_ttc, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (ref, date, rtype, partner_name, self.entries['ref_ext'].get(), t['ht'], t['tva'], t['ttc'], status))
            
            rid = cursor.lastrowid
            
            # 2. Lines
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS returns_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    return_id INTEGER,
                    product_ref TEXT,
                    designation TEXT,
                    quantity REAL,
                    unit_price REAL,
                    tva_rate REAL,
                    total_ht REAL,
                    total_ttc REAL,
                    center TEXT,
                    FOREIGN KEY(return_id) REFERENCES returns_header(id)
                )
            """)
            
            cursor.execute("DELETE FROM returns_lines WHERE return_id=?", (rid,))
            
            for item in self.tree.get_children():
                v = self.tree.item(item, 'values')
                # (Ref, Des, Qty, Unit, PU, Rem, TVA, TotHT, TotTTC, Center)
                ref_p = v[0]
                des_p = v[1]
                qty = float(v[2])
                pu = float(v[4])
                tva = float(v[6])
                tht = float(v[7])
                tttc = float(v[8])
                center = v[9]
                
                cursor.execute("""
                    INSERT INTO returns_lines (return_id, product_ref, designation, quantity, unit_price, tva_rate, total_ht, total_ttc, center)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (rid, ref_p, des_p, qty, pu, tva, tht, tttc, center))
                
                # 3. Stock Impact (Only if Validated)
                if status == "Validé":
                    # Logic:
                    # Retour Client -> Stock Increases (We get product back)
                    # Retour Fournisseur -> Stock Decreases (We send product back)
                    
                    if rtype == "Retour Client":
                        cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) + ? WHERE barcode=? OR product_name=?", (qty, ref_p, des_p))
                    else:
                        cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) - ? WHERE barcode=? OR product_name=?", (qty, ref_p, des_p))

            # 4. Financial Impact on Partner Balance (Only if Validated)
            if status == "Validé" and t['ttc'] > 0:
                if rtype == "Retour Client":
                    cursor.execute("UPDATE clients SET solde = COALESCE(solde, 0) - ? WHERE nom = ?", (t['ttc'], partner_name))
                else:
                    cursor.execute("UPDATE fournisseurs SET solde = COALESCE(solde, 0) - ? WHERE raison_sociale = ?", (t['ttc'], partner_name))
            
            conn.commit()
            messagebox.showinfo("Succès", f"Bon de Retour {status} enregistré avec succès.")
            if status == "Validé": self.window.destroy()
            
        except sqlite3.IntegrityError:
            if 'conn' in locals() and conn: conn.rollback()
            messagebox.showerror("Erreur", f"La référence {ref} existe déjà.")
        except Exception as e:
            if 'conn' in locals() and conn: conn.rollback()
            messagebox.showerror("Erreur", f"Echec de l'enregistrement: {e}")
        finally:
            if 'conn' in locals() and conn: conn.close()

    def load_data(self, retour_id):
        pass
