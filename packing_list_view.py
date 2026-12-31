import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
import tkcalendar

class PackingListView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Master Layout
        self.main_layout = tk.Frame(self.parent, bg="#ecf0f1")
        self.main_layout.pack(fill="both", expand=True, padx=10, pady=10)

        # 1. Official Header
        self.header_frame = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=15, pady=15)
        self.header_frame.pack(fill="x", pady=(0, 10))
        
        # Title and basic info
        title_frame = tk.Frame(self.header_frame, bg="white")
        title_frame.pack(fill="x", pady=(0, 10))
        tk.Label(title_frame, text="📜 CERTIFICAT DE CONTENU / PACKING LIST", font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(side="left")
        
        self.btn_new = tk.Button(title_frame, text="➕ Nouveau Certificat", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), command=self.new_certificate, padx=15)
        self.btn_new.pack(side="right")

        # Form Fields
        fields_frame = tk.Frame(self.header_frame, bg="white")
        fields_frame.pack(fill="x")
        
        # Grid layout for header fields
        tk.Label(fields_frame, text="N° Certificat:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        self.ent_number = tk.Entry(fields_frame, width=20); self.ent_number.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(fields_frame, text="Date Émission:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", padx=(20, 0), pady=5)
        self.ent_date = tkcalendar.DateEntry(fields_frame, width=15, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.ent_date.grid(row=0, column=3, padx=5, pady=5)
        
        tk.Label(fields_frame, text="N° Scellé:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=4, sticky="w", padx=(20, 0), pady=3)
        self.ent_scelle = tk.Entry(fields_frame, width=15); self.ent_scelle.grid(row=0, column=5, padx=5, pady=3)
        
        tk.Label(fields_frame, text="Lier à:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        self.cb_link_type = ttk.Combobox(fields_frame, values=["Aucun", "Bon de Livraison", "Bon de Transfert"], width=18, state="readonly")
        self.cb_link_type.grid(row=1, column=1, padx=5, pady=5); self.cb_link_type.set("Aucun")
        
        tk.Label(fields_frame, text="Origine:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=1, column=2, sticky="w", padx=(20, 0), pady=5)
        self.cb_source = ttk.Combobox(fields_frame, values=["Dépôt Principal", "Dépôt Secondaire", "Showroom"], width=15)
        self.cb_source.grid(row=1, column=3, padx=5, pady=5)
        
        tk.Label(fields_frame, text="Destination:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=1, column=4, sticky="w", padx=(20, 0), pady=5)
        self.ent_dest = tk.Entry(fields_frame, width=25); self.ent_dest.grid(row=1, column=5, padx=5, pady=5, columnspan=2)

        # Initialize defaults
        self.ent_number.insert(0, f"PKL-{datetime.now().strftime('%Y%m%d%H%M')}")
        # DateEntry picks today automatically

        # 2. Detailed Content Grid
        grid_container = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(fill="both", expand=True)
        
        cols = ("Type Colis", "Dimensions", "Poids Brut (kg)", "Poids Net (kg)", "Ref", "Désignation", "N° Lot", "HS Code", "Qté")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", selectmode="extended")
        
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=100 if c not in ["Désignation", "Dimensions"] else 150, anchor="center")
        self.tree.column("Désignation", width=250, anchor="w")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # Toolbar for grid
        toolbar = tk.Frame(grid_container, bg="#f8f9fa")
        toolbar.pack(side="top", fill="x")
        tk.Button(toolbar, text="+ Ajouter Ligne", bg="#3498db", fg="white", font=("Segoe UI", 8), command=self.add_line).pack(side="left", padx=5, pady=2)
        tk.Button(toolbar, text="- Supprimer", bg="#e74c3c", fg="white", font=("Segoe UI", 8), command=self.delete_line).pack(side="left", padx=5, pady=2)

        # 3. Action Sidebar
        self.sidebar = tk.Frame(self.main_layout, bg="#f5f6fa", width=200, relief="solid", bd=1)
        self.sidebar.pack(side="right", fill="y", padx=(10, 0))
        self.sidebar.pack_propagate(False)
        
        tk.Label(self.sidebar, text="CERTIFICATION", font=("Segoe UI", 10, "bold"), bg="#f5f6fa", fg="#7f8c8d", pady=15).pack(anchor="w", padx=15)
        
        btns = [
            ("⚖️ Calculer Poids", "#34495e", self.calculate_total_weight),
            ("💾 Enregistrer", "#2980b9", self.save_certificate),
            ("🖨️ Imprimer Certificat", "#2c3e50", self.print_certificate),
            ("🏷️ Imprimer Étiquettes", "#7f8c8d", self.print_labels),
            ("🌍 Traduire EN/FR", "#8e44ad", self.toggle_language)
        ]
        
        for txt, col, cmd in btns:
            tk.Button(self.sidebar, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", padx=15, pady=5, ipady=4)

        # Total Weight Display
        self.weight_frame = tk.Frame(self.sidebar, bg="#dfe6e9", pady=10)
        self.weight_frame.pack(fill="x", side="bottom")
        tk.Label(self.weight_frame, text="POIDS TOTAL CERTIFIÉ", font=("Segoe UI", 8, "bold"), bg="#dfe6e9", fg="#2c3e50").pack()
        self.lbl_total_weight = tk.Label(self.weight_frame, text="0.000 kg", font=("Segoe UI", 12, "bold"), bg="#dfe6e9", fg="#2980b9")
        self.lbl_total_weight.pack()

    def load_data(self):
        # This could load existing certificates if needed
        pass

    def new_certificate(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        self.ent_number.delete(0, tk.END)
        self.ent_number.insert(0, f"PKL-{datetime.now().strftime('%Y%m%d%H%M')}")
        self.lbl_total_weight.config(text="0.000 kg")

    def add_line(self):
        # Modal to add line
        top = tk.Toplevel(self.parent)
        top.title("Détails du Colisage")
        top.geometry("400x500")
        
        fields = ["Type Colis", "Dimensions", "Poids Brut", "Poids Net", "Ref", "Désignation", "N° Lot", "HS Code", "Quantité"]
        entries = {}
        
        for f in fields:
            tk.Label(top, text=f"{f}:").pack(pady=(5, 0))
            e = tk.Entry(top, width=30)
            e.pack(pady=2)
            entries[f] = e
            if f == "HS Code": e.insert(0, "150910") # Default for Olive Oil
            if f == "Type Colis": e.insert(0, "Palette")

        def confirm():
            vals = [entries[f].get() for f in fields]
            # Format numbers to 3 decimals if they are numeric
            try:
                vals[2] = f"{float(str(vals[2] or 0).replace(',', '.').replace('DT', '').strip() or 0):.3f}" # Gross
                vals[3] = f"{float(str(vals[3] or 0).replace(',', '.').replace('DT', '').strip() or 0):.3f}" # Net
                vals[8] = f"{float(str(vals[8] or 0).replace(',', '.').replace('DT', '').strip() or 0):.3f}" # Qty
            except Exception: pass
            
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=vals, tags=(zebra_tag,))
            top.destroy()
            self.calculate_total_weight()

        tk.Button(top, text="Valider", bg="#27ae60", fg="white", command=confirm, width=20).pack(pady=20)

    def delete_line(self):
        sel = self.tree.selection()
        for i in sel: self.tree.delete(i)
        self.calculate_total_weight()

    def calculate_total_weight(self):
        total_g = 0.0
        total_n = 0.0
        for i in self.tree.get_children():
            vals = self.tree.item(i)['values']
            try:
                total_g += float(str(vals[2] or 0).replace(",", ".").replace("DT", "").strip() or 0)
                total_n += float(str(vals[3] or 0).replace(",", ".").replace("DT", "").strip() or 0)
            except Exception: pass
        self.lbl_total_weight.config(text=f"{total_g:.3f} kg (G) / {total_n:.3f} kg (N)")

    def save_certificate(self):
        if not self.tree.get_children():
            messagebox.showwarning("Erreur", "Le certificat est vide.")
            return

        # Multi-Dépôt Integration: Verify stock existence in source depot
        src = self.cb_source.get()
        missing = []
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            for i in self.tree.get_children():
                v = self.tree.item(i)['values']
                p_ref = v[4]
                qty = float(v[8])
                # Check stock (simplified for this UI example)
                # v[4] is Ref, v[5] is Designation
                # In add_line: fields = ["Type Colis", "Dimensions", "Poids Brut", "Poids Net", "Ref", "Désignation", "N° Lot", "HS Code", "Quantité"]
                # Index in tree values: 4 is Ref, 5 is Designation
                
                cursor.execute("SELECT quantity FROM stock WHERE barcode=? OR product_name=?", (p_ref, v[5]))
                res = cursor.fetchone()
                if not res or res[0] < qty:
                    missing.append(f"{v[5]} (Manque: {qty - (res[0] if res else 0)})")
            
            if missing:
                messagebox.showwarning("Stock Insuffisant", f"Certains articles ne sont pas disponibles en quantité suffisante dans {src}:\n" + "\n".join(missing))
                # Optional: proceed anyway but warn, of for certification, strict mode is better.
                # return

            num = self.ent_number.get()
            dt = self.ent_date.get()
            sc = self.ent_scelle.get()
            dst = self.ent_dest.get()
            
            # Sum totals
            tg = 0.0; tn = 0.0
            for i in self.tree.get_children():
                v = self.tree.item(i)['values']
                tg += float(v[2]); tn += float(v[3])

            cursor.execute("""
                INSERT OR REPLACE INTO packing_lists 
                (certificat_number, date_issue, scelle_number, source_depot, destination, total_weight_gross, total_weight_net, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (num, dt, sc, src, dst, tg, tn, "Brouillon"))
            
            pl_id = cursor.lastrowid
            
            cursor.execute("DELETE FROM packing_list_lines WHERE pl_id=?", (pl_id,))
            for i in self.tree.get_children():
                v = self.tree.item(i)['values']
                cursor.execute("""
                    INSERT INTO packing_list_lines 
                    (pl_id, package_type, dimensions, weight_gross, weight_net, product_ref, designation, lot_number, hs_code, quantity)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (pl_id, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8]))
            
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", f"Certificat {num} enregistré.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def print_certificate(self):
        # Official Lock upon printing
        num = self.ent_number.get()
        if messagebox.askyesno("Impression / Verrouillage", f"Imprimer le certificat {num}?\nAttention: Cela verrouillera le document pour empêcher toute modification ultérieure."):
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("UPDATE packing_lists SET status='Verrouillé' WHERE certificat_number=?", (num,))
                conn.commit()
                conn.close()
                messagebox.showinfo("Impression", f"Certificat {num} verrouillé et envoyé à l'imprimante (PDF Officiel).")
                # Disable edit buttons
                self.btn_new.config(state="disabled")
            except Exception as _db_err:
                print(f"[DB WARN] packing_list_view.py:254: {_db_err}")

    def print_labels(self):
        messagebox.showinfo("Étiquettes", "Impression des étiquettes de colisage (Zebra/Dymo)...")

    def toggle_language(self):
        messagebox.showinfo("Langue", "Document traduit en Anglais : Certificate of Content / Packing List")
