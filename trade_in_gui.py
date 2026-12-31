import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from datetime import datetime
from database import DB_NAME, get_db_connection
import tkcalendar

class TradeInManagementWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("♻️ Gestion Reprise / Trade-In")
        self.window.geometry("1300x850")
        self.window.configure(bg="#f5f6fa") # Professional light gray
        
        from table_styling import apply_global_style, apply_zebra_tags
        apply_global_style(self.window)
        
        self._ensure_tradeins_schema()
        self.create_layout()
        self.load_tradeins()

    def _ensure_tradeins_schema(self):
        """Ensure trade_ins table has all columns required by TradeInManagementWindow."""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trade_ins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT,
                    client_name TEXT,
                    client_cin TEXT,
                    client_phone TEXT,
                    device_model TEXT,
                    imei_serial TEXT,
                    condition_grade TEXT DEFAULT 'B (Bon)',
                    accessories TEXT,
                    purchase_price REAL DEFAULT 0,
                    estimated_sale_price REAL DEFAULT 0,
                    status TEXT DEFAULT 'Reçu',
                    date_received TEXT DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT,
                    created_by TEXT DEFAULT 'Admin'
                )
            """)
            existing = {r[1] for r in cursor.execute("PRAGMA table_info(trade_ins)").fetchall()}
            for col_name, col_def in [
                ("reference", "TEXT"), ("client_name", "TEXT"), ("client_cin", "TEXT"),
                ("client_phone", "TEXT"), ("device_model", "TEXT"), ("imei_serial", "TEXT"),
                ("condition_grade", "TEXT DEFAULT 'B (Bon)'"), ("accessories", "TEXT"),
                ("purchase_price", "REAL DEFAULT 0"), ("estimated_sale_price", "REAL DEFAULT 0"),
                ("status", "TEXT DEFAULT 'Reçu'"), ("date_received", "TEXT"),
                ("notes", "TEXT"), ("created_by", "TEXT DEFAULT 'Admin'"),
            ]:
                if col_name not in existing:
                    cursor.execute(f"ALTER TABLE trade_ins ADD COLUMN {col_name} {col_def}")
            conn.commit()
        except Exception as e:
            print(f"[WARN] trade_ins schema migration: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def create_dashboard_card(self, parent, title, subtitle, value, color, icon, col_index):
        card = tk.Canvas(parent, width=280, height=100, bg="white", highlightthickness=0)
        card.grid(row=0, column=col_index, padx=10, sticky="ew")
        card.create_text(20, 30, text=title, font=("Segoe UI", 11, "bold"), fill="#7f8c8d", anchor="w")
        card.create_text(20, 50, text=subtitle, font=("Segoe UI", 9), fill="#95a5a6", anchor="w")
        val_id = card.create_text(260, 50, text=value, font=("Segoe UI", 24, "bold"), fill="#2c3e50", anchor="e")
        card.create_rectangle(0, 0, 6, 100, fill=color, outline="")
        self.cards[title] = (card, val_id)
        parent.grid_columnconfigure(col_index, weight=1)
        
    def create_layout(self):
        # === 1. TOP STATS DASHBOARD ===
        stats_container = tk.Frame(self.window, bg="#f5f6fa", pady=15, padx=20)
        stats_container.pack(fill="x")
        
        self.cards = {}
        
        # Professional Cards using Canvas
        self.create_dashboard_card(stats_container, "Reçu", "En attente", "0", "#f1c40f", "🕒", 0)
        self.create_dashboard_card(stats_container, "En Stock", "Transformé", "0", "#2ecc71", "📦", 1)
        self.create_dashboard_card(stats_container, "Vendu", "Terminé", "0", "#3498db", "💰", 2)
        self.create_dashboard_card(stats_container, "Aujourd'hui", "Reprises", "0", "#9b59b6", "📅", 3)

        # === 2. FILTER & SEARCH ===
        filter_frame = tk.Frame(self.window, bg="white", padx=20, pady=15)
        filter_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        # Modern Search Bar
        tk.Label(filter_frame, text="🔍", font=("Segoe UI", 12), bg="white", fg="#7f8c8d").pack(side="left")
        self.search_entry = tk.Entry(filter_frame, width=35, font=("Segoe UI", 11), relief="flat", bg="#f5f6fa")
        self.search_entry.pack(side="left", padx=10, ipady=5)
        self.search_entry.bind("<Return>", lambda e: self.load_tradeins())
        
        # Add visual underline for search
        tk.Frame(filter_frame, bg="#3498db", height=2).place(x=40, y=38, width=280)

        # Filter Combo
        tk.Label(filter_frame, text="Statut:", font=("Segoe UI", 10, "bold"), bg="white", fg="#7f8c8d").pack(side="left", padx=(30, 10))
        self.cb_status_filter = ttk.Combobox(filter_frame, values=["Tous", "Reçu", "En Stock", "Vendu", "Annulé"], state="readonly", font=("Segoe UI", 10))
        self.cb_status_filter.set("Tous")
        self.cb_status_filter.pack(side="left")
        self.cb_status_filter.bind("<<ComboboxSelected>>", lambda e: self.load_tradeins())

        # New Button (Datly Primary)
        btn_new = tk.Button(filter_frame, text="  + Nouvelle Reprise  ", bg="#2563eb", fg="white", 
                           font=("Segoe UI", 10, "bold"), relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=self.open_add_dialog)
        btn_new.pack(side="right")


        # === 3. TRADE-IN LIST (Treeview) ===
        tree_container = tk.Frame(self.window, bg="white", padx=20, pady=20)
        tree_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        style = ttk.Style()
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=10)
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=30)
        
        cols = ("Référence", "Date", "Client", "Tél", "Modèle", "IMEI", "Etat", "Prix Achat", "Prix Vente Est.", "Statut")
        self.tree = ttk.Treeview(tree_container, columns=cols, show="headings")
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        widths = [140, 100, 150, 100, 150, 150, 80, 100, 100, 100]
        for i, col in enumerate(cols):
            self.tree.heading(col, text=col.upper())
            self.tree.column(col, width=widths[i])
            
        scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Color tags
        self.tree.tag_configure("status_recu", foreground="#d35400", background="#fff3cd") # Orange
        self.tree.tag_configure("status_stock", foreground="#27ae60", background="#e8f5e9", font=("Segoe UI", 10, "bold")) # Green bold
        self.tree.tag_configure("status_vendu", foreground="#2980b9", background="#e3f2fd") # Blue
        self.tree.tag_configure("status_annule", foreground="#7f8c8d")

        # === 4. ACTION BAR ===
        action_bar = tk.Frame(self.window, bg="white", height=70, padx=20)
        action_bar.pack(side="bottom", fill="x")
        
        # Separator
        tk.Frame(self.window, bg="#ecf0f1", height=1).pack(side="bottom", fill="x")

        def create_action_btn(txt, cmd, bg, fg="#1e293b"):
            return tk.Button(action_bar, text=txt, command=cmd, bg=bg, fg=fg, 
                            font=("Segoe UI", 10, "bold"), relief="flat", bd=0, padx=18, pady=8, cursor="hand2")

        create_action_btn("Imprimer Contrat", self.print_contract, "#f1f5f9", "#1e293b").pack(side="left", pady=15)
        create_action_btn("Modifier", self.open_edit_dialog, "#f1f5f9", "#1e293b").pack(side="left", padx=12, pady=15)
        
        create_action_btn("Transformer en Stock", self.convert_to_stock_dialog, "#2563eb", "white").pack(side="right", pady=15)
        create_action_btn("Payer Client", self.pay_client_dialog, "#f1f5f9", "#1e293b").pack(side="right", padx=12, pady=15)


    def update_dashboard_stats(self, stats):
        if "Reçu" in self.cards: self.cards["Reçu"][0].itemconfigure(self.cards["Reçu"][1], text=str(stats["Reçu"]))
        if "En Stock" in self.cards: self.cards["En Stock"][0].itemconfigure(self.cards["En Stock"][1], text=str(stats["En Stock"]))
        if "Vendu" in self.cards: self.cards["Vendu"][0].itemconfigure(self.cards["Vendu"][1], text=str(stats["Vendu"]))
        if "Aujourd'hui" in self.cards: self.cards["Aujourd'hui"][0].itemconfigure(self.cards["Aujourd'hui"][1], text=str(stats["Today"]))

    def load_tradeins(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT id, reference, client_name, client_cin, client_phone, device_model,
                       imei_serial, condition_grade, accessories, purchase_price,
                       estimated_sale_price, status, date_received, notes, created_by
                FROM trade_ins WHERE 1=1
            """
            params = []
            
            search = self.search_entry.get().strip()
            if search:
                query += " AND (client_name LIKE ? OR client_phone LIKE ? OR imei_serial LIKE ? OR reference LIKE ?)"
                params.extend([f"%{search}%"]*4)
                
            status = self.cb_status_filter.get()
            if status != "Tous":
                query += " AND status = ?"
                params.append(status)
                
            query += " ORDER BY COALESCE(date_received, '') DESC, id DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            from gui_utils import clear_treeview
            clear_treeview(self.tree)
            
            stats = {"Reçu": 0, "En Stock": 0, "Vendu": 0, "Today": 0}
            today_str = datetime.now().strftime("%Y-%m-%d")
            
            for row in rows:
                rid, ref, client, cin, phone, model, imei, grade, acc, p_price, s_price, status, d_rec, notes, author = row
                
                tag = "status_annule"
                if status == "Reçu": tag = "status_recu"; stats["Reçu"] += 1
                elif status == "En Stock": tag = "status_stock"; stats["En Stock"] += 1
                elif status == "Vendu": tag = "status_vendu"; stats["Vendu"] += 1
                
                if d_rec and str(d_rec).startswith(today_str):
                    stats["Today"] += 1
                
                self.tree.insert("", "end", iid=rid, values=(
                    ref or "", str(d_rec or "")[:16], client or "", phone or "", model or "", imei or "",
                    grade or "", f"{float(p_price or 0):.2f}", f"{float(s_price or 0):.2f}", status or ""
                ), tags=(tag,))
                
            self.update_dashboard_stats(stats)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur chargement: {e}", parent=self.window)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def on_double_click(self, event):
        self.open_edit_dialog()

    def open_add_dialog(self):
        d = tk.Toplevel(self.window)
        d.title("Nouvelle Reprise")
        d.geometry("600x600")
        self.build_form(d)

    def open_edit_dialog(self):
        selected = self.tree.selection()
        if not selected: return
        rid = selected[0]
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, reference, client_name, client_cin, client_phone, device_model,
                       imei_serial, condition_grade, accessories, purchase_price,
                       estimated_sale_price, status, date_received, notes, created_by
                FROM trade_ins WHERE id=?
            """, (rid,))
            row = cursor.fetchone()
        finally:
            if conn is not None:
                try: conn.close()
                except Exception: pass
        
        if not row:
            return
        
        d = tk.Toplevel(self.window)
        d.title(f"Modifier Reprise {row[1]}")
        d.geometry("600x600")
        self.build_form(d, row, rid)

    def build_form(self, d, row=None, rid=None):
        d.configure(bg="#f5f6fa")
        lbl_font = ("Segoe UI", 10, "bold")
        entry_font = ("Segoe UI", 10)
        
        # --- CLIENT ---
        lf_client = tk.LabelFrame(d, text="👤 Client (Vendeur)", font=lbl_font, bg="white", padx=10, pady=10)
        lf_client.pack(fill="x", padx=10, pady=5)
        
        tk.Label(lf_client, text="Nom Complet:", bg="white").grid(row=0, column=0, sticky="w")
        e_client = tk.Entry(lf_client, width=40, font=entry_font)
        e_client.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(lf_client, text="C.I.N / ID:", bg="white").grid(row=1, column=0, sticky="w")
        e_cin = tk.Entry(lf_client, width=40, font=entry_font)
        e_cin.grid(row=1, column=1, padx=10, pady=5)
        
        tk.Label(lf_client, text="Téléphone:", bg="white").grid(row=2, column=0, sticky="w")
        e_phone = tk.Entry(lf_client, width=40, font=entry_font)
        e_phone.grid(row=2, column=1, padx=10, pady=5)
        
        # --- DEVICE ---
        lf_device = tk.LabelFrame(d, text="📱 Appareil", font=lbl_font, bg="white", padx=10, pady=10)
        lf_device.pack(fill="x", padx=10, pady=5)
        
        tk.Label(lf_device, text="Modèle:", bg="white").grid(row=0, column=0, sticky="w")
        e_model = tk.Entry(lf_device, width=40, font=entry_font)
        e_model.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(lf_device, text="IMEI:", bg="white").grid(row=1, column=0, sticky="w")
        e_imei = tk.Entry(lf_device, width=40, font=entry_font)
        e_imei.grid(row=1, column=1, padx=10, pady=5)
        
        tk.Label(lf_device, text="Etat (Grade):", bg="white").grid(row=2, column=0, sticky="w")
        cb_grade = ttk.Combobox(lf_device, values=["A+ (Comme Neuf)", "A (Très Bon)", "B (Bon)", "C (Correct)", "D (Abimé)"], width=37)
        cb_grade.set("B (Bon)")
        cb_grade.grid(row=2, column=1, padx=10, pady=5)
        
        tk.Label(lf_device, text="Accessoires:", bg="white").grid(row=3, column=0, sticky="w")
        e_acc = tk.Entry(lf_device, width=40, font=entry_font)
        e_acc.insert(0, "Chargeur, Boite")
        e_acc.grid(row=3, column=1, padx=10, pady=5)
        
        # --- FINANCIAL ---
        lf_fin = tk.LabelFrame(d, text="💰 Prix", font=lbl_font, bg="white", padx=10, pady=10)
        lf_fin.pack(fill="x", padx=10, pady=5)
        
        tk.Label(lf_fin, text="Prix d'Achat (Dépense):", bg="white").grid(row=0, column=0, sticky="w")
        e_purchase = tk.Entry(lf_fin, width=20, font=entry_font)
        e_purchase.insert(0, "0.000")
        e_purchase.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(lf_fin, text="Prix Vente Estimé:", bg="white").grid(row=1, column=0, sticky="w")
        e_sale = tk.Entry(lf_fin, width=20, font=entry_font)
        e_sale.insert(0, "0.000")
        e_sale.grid(row=1, column=1, padx=10, pady=5)

        # Pre-fill
        if row:
            e_client.insert(0, row[2] or "")
            e_cin.insert(0, row[3] or "")
            e_phone.insert(0, row[4] or "")
            e_model.insert(0, row[5] or "")
            e_imei.insert(0, row[6] or "")
            cb_grade.set(row[7] or "")
            e_acc.delete(0, 'end'); e_acc.insert(0, row[8] or "")
            e_purchase.delete(0, 'end'); e_purchase.insert(0, str(row[9]))
            e_sale.delete(0, 'end'); e_sale.insert(0, str(row[10]))
            
        def save():
            try:
                # Validation
                if not e_client.get() or not e_model.get() or not e_imei.get():
                    return messagebox.showwarning("Erreur", "Champs obligatoires: Nom, Modèle, IMEI")
                
                conn = get_db_connection()
                cursor = conn.cursor()
                
                if rid: # Update
                    cursor.execute("""
                        UPDATE trade_ins SET client_name=?, client_cin=?, client_phone=?, 
                        device_model=?, imei_serial=?, condition_grade=?, accessories=?, 
                        purchase_price=?, estimated_sale_price=?
                        WHERE id=?
                    """, (e_client.get(), e_cin.get(), e_phone.get(), e_model.get(), e_imei.get(),
                          cb_grade.get(), e_acc.get(), float((e_purchase.get() or "0").strip().replace(",", ".")), float((e_sale.get() or "0").strip().replace(",", ".")), rid))
                else: # Insert
                    ref = f"REP-{datetime.now().strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    cursor.execute("""
                        INSERT INTO trade_ins (reference, client_name, client_cin, client_phone, 
                        device_model, imei_serial, condition_grade, accessories, purchase_price, estimated_sale_price, status, date_received, created_by)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Reçu', ?, ?)
                    """, (
                        ref, e_client.get(), e_cin.get(), e_phone.get(), e_model.get(), e_imei.get(), 
                        cb_grade.get(), e_acc.get(), float((e_purchase.get() or "0").strip().replace(",", ".")), float((e_sale.get() or "0").strip().replace(",", ".")), now_str, "Admin"
                    ))
                
                conn.commit()
                conn.close()
                d.destroy()
                self.load_tradeins()
                messagebox.showinfo("Succès", "Sauvegardé!")
                
            except ValueError:
                messagebox.showerror("Erreur", "Montant invalide")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        tk.Button(d, text="💾 Enregistrer", bg="#27ae60", fg="white", font=("Segoe UI", 12, "bold"), 
                  command=save, relief="flat", pady=10).pack(fill="x", padx=20, pady=20)

    def pay_client_dialog(self):
        selected = self.tree.selection()
        if not selected: return messagebox.showwarning("Info", "Sélectionnez une reprise", parent=self.window)
        rid = selected[0]
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, reference, device_model, purchase_price FROM trade_ins WHERE id=?",
                (rid,),
            )
            row = cursor.fetchone()
            if not row:
                return
            _, ref, model, p_price = row
            p_price = float(p_price or 0)
            
            if messagebox.askyesno("Payer Client", f"Confirmer paiement de {p_price:.3f} TND au client ?\nCela enregistrera une dépense dans la Caisse.", parent=self.window):
                cursor.execute("""
                    INSERT INTO caisse (date, description, amount, type, category, payment_method, status)
                    VALUES (?, ?, ?, 'expense', 'Achat Reprise', 'Espèce', 'Validé')
                """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), f"Achat Reprise {ref} ({model})", p_price))
                conn.commit()
                messagebox.showinfo("Succès", "Paiement enregistré dans la Caisse.", parent=self.window)
        except Exception as e:
            if conn is not None:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e), parent=self.window)
        finally:
            if conn is not None:
                try: conn.close()
                except Exception: pass

    def convert_to_stock_dialog(self):
        selected = self.tree.selection()
        if not selected: return messagebox.showwarning("Info", "Sélectionnez une reprise", parent=self.window)
        rid = selected[0]
        
        from serial_number_manager import SerialNumberManager
        SerialNumberManager.initialize_table()

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, reference, device_model, imei_serial, condition_grade,
                       purchase_price, estimated_sale_price, status, client_name
                FROM trade_ins WHERE id=?
            """, (rid,))
            row = cursor.fetchone()
            if not row:
                return
            _, ref, model, imei, grade, p_price, s_price, status, client_name = row
            
            if status == "En Stock":
                messagebox.showwarning("Info", "Cet article est déjà en stock.", parent=self.window)
                return
                
            if not messagebox.askyesno("Stock", f"Ajouter {model} (IMEI: {imei}) au stock ?", parent=self.window):
                return
                
            imei_clean = str(imei or "").strip()
            suffix = imei_clean[-6:] if len(imei_clean) >= 6 else str(rid)
            product_name = f"OCCASION - {model or 'Téléphone'} ({grade or 'Occasion'})"
            new_barcode = f"OCC-{suffix}"
            p_val = float(p_price or 0)
            s_val = float(s_price or 0)
            
            cursor.execute("SELECT id, quantity FROM stock WHERE barcode=?", (new_barcode,))
            exists = cursor.fetchone()
            
            if exists:
                prod_id = exists[0]
                cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) + 1 WHERE id=?", (prod_id,))
            else:
                cursor.execute("""
                    INSERT INTO stock (barcode, product_name, category, price, quantity, 
                                     purchase_price, seuil, unit, model, is_imei_product)
                    VALUES (?, ?, 'Occasion', ?, 1, ?, 0, 'U', ?, 1)
                """, (new_barcode, product_name, s_val, p_val, model or ""))
                prod_id = cursor.lastrowid
            
            # Register IMEI in live serial_numbers table (so POS & IMEI Tracking see it immediately!)
            if imei_clean:
                cursor.execute(
                    "SELECT id FROM serial_numbers WHERE imei = ? OR serial_number = ? LIMIT 1",
                    (imei_clean, imei_clean),
                )
                if not cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO serial_numbers (
                            product_id, serial_number, imei, status, condition,
                            purchase_price, purchase_date, notes
                        ) VALUES (?, ?, ?, 'in_stock', ?, ?, ?, ?)
                    """, (
                        prod_id, imei_clean, imei_clean, f"Occasion {grade or ''}".strip(),
                        p_val, datetime.now().strftime("%Y-%m-%d"),
                        f"Reprise {ref} - Client: {client_name or ''}".strip(),
                    ))
            
            cursor.execute("UPDATE trade_ins SET status='En Stock' WHERE id=?", (rid,))
            conn.commit()
            messagebox.showinfo("Succès", f"Produit ajouté au stock!\nCode Barre: {new_barcode}\nIMEI: {imei_clean}", parent=self.window)
            self.load_tradeins()
            
        except Exception as e:
            if conn is not None:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e), parent=self.window)
        finally:
            if conn is not None:
                try: conn.close()
                except Exception: pass

    def print_contract(self):
        messagebox.showinfo("Info", "Impression contrat standard (À implémenter)")
