import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from datetime import datetime
from database import DB_NAME, get_db_connection
import tkcalendar

class RepairManagementWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("🛠️ Gestion SAV / Réparation GSM")
        self.window.geometry("1300x850")
        self.window.configure(bg="#f5f6fa") # Professional light gray
        
        from table_styling import apply_global_style, apply_zebra_tags
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_repairs()
        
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
        self.create_dashboard_card(stats_container, "En Cours", "Réparation", "0", "#3498db", "🔧", 1)
        self.create_dashboard_card(stats_container, "Prêt", "À Livrer", "0", "#2ecc71", "✅", 2)
        self.create_dashboard_card(stats_container, "Total", "Aujourd'hui", "0", "#9b59b6", "📅", 3)

        # === 2. FILTER & SEARCH ===
        filter_frame = tk.Frame(self.window, bg="white", padx=20, pady=15)
        filter_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        # Modern Search Bar
        tk.Label(filter_frame, text="🔍", font=("Segoe UI", 12), bg="white", fg="#7f8c8d").pack(side="left")
        self.search_entry = tk.Entry(filter_frame, width=35, font=("Segoe UI", 11), relief="flat", bg="#f5f6fa")
        self.search_entry.pack(side="left", padx=10, ipady=5)
        self.search_entry.bind("<Return>", lambda e: self.load_repairs())
        
        # Add visual underline for search
        tk.Frame(filter_frame, bg="#3498db", height=2).place(x=40, y=38, width=280)

        # Filter Combo
        tk.Label(filter_frame, text="Statut:", font=("Segoe UI", 10, "bold"), bg="white", fg="#7f8c8d").pack(side="left", padx=(30, 10))
        self.cb_status_filter = ttk.Combobox(filter_frame, values=["Tous", "Reçu", "En cours", "Prêt", "Livré", "Annulé"], state="readonly", font=("Segoe UI", 10))
        self.cb_status_filter.set("Tous")
        self.cb_status_filter.pack(side="left")
        self.cb_status_filter.bind("<<ComboboxSelected>>", lambda e: self.load_repairs())

        # New Button (Datly Primary)
        btn_new = tk.Button(filter_frame, text="  + Nouvelle Réparation  ", bg="#2563eb", fg="white", 
                           font=("Segoe UI", 10, "bold"), relief="flat", bd=0, padx=14, pady=6, cursor="hand2", command=self.open_add_dialog)
        btn_new.pack(side="right")


        # === 3. REPAIRS LIST (Treeview) ===
        tree_container = tk.Frame(self.window, bg="white", padx=20, pady=20)
        tree_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        style = ttk.Style()
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=10)
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=30)
        
        cols = ("Référence", "Date", "Client", "Tél", "Appareil", "Modèle", "Panne / Problème", "Statut", "Coût Est.", "Prix Final")
        self.tree = ttk.Treeview(tree_container, columns=cols, show="headings")
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        widths = [140, 100, 180, 100, 100, 120, 250, 100, 100, 100]
        for i, col in enumerate(cols):
            self.tree.heading(col, text=col.upper())
            self.tree.column(col, width=widths[i])
            
        scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Color tags
        self.tree.tag_configure("status_recu", foreground="#d35400", background="#fff3cd") # Orange with light bg
        self.tree.tag_configure("status_encours", foreground="#2980b9", background="#e3f2fd") # Blue with light bg
        self.tree.tag_configure("status_pret", foreground="#27ae60", background="#e8f5e9", font=("Segoe UI", 10, "bold")) # Green bold
        self.tree.tag_configure("status_livre", foreground="#7f8c8d") # Gray

        # === 4. ACTION BAR ===
        action_bar = tk.Frame(self.window, bg="white", height=70, padx=20)
        action_bar.pack(side="bottom", fill="x")
        
        # Separator
        tk.Frame(self.window, bg="#ecf0f1", height=1).pack(side="bottom", fill="x")

        def create_action_btn(txt, cmd, bg, fg="#1e293b"):
            return tk.Button(action_bar, text=txt, command=cmd, bg=bg, fg=fg, 
                            font=("Segoe UI", 10, "bold"), relief="flat", bd=0, padx=18, pady=8, cursor="hand2")

        create_action_btn("Imprimer Ticket", self.print_ticket, "#f1f5f9", "#1e293b").pack(side="left", pady=15)
        create_action_btn("Modifier", self.open_edit_dialog, "#f1f5f9", "#1e293b").pack(side="left", padx=12, pady=15)
        
        create_action_btn("Valider & Livrer", self.deliver_repair, "#2563eb", "white").pack(side="right", pady=15)


    def update_dashboard_stats(self, stats):
        # Update Canvas texts
        if "Reçu" in self.cards:
            self.cards["Reçu"][0].itemconfigure(self.cards["Reçu"][1], text=str(stats["Reçu"]))
        if "En Cours" in self.cards:
            self.cards["En Cours"][0].itemconfigure(self.cards["En Cours"][1], text=str(stats["En cours"]))
        if "Prêt" in self.cards:
            self.cards["Prêt"][0].itemconfigure(self.cards["Prêt"][1], text=str(stats["Prêt"]))
        if "Total" in self.cards:
            self.cards["Total"][0].itemconfigure(self.cards["Total"][1], text=str(stats["Today"]))

    def load_repairs(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = "SELECT * FROM repairs WHERE 1=1"
            params = []
            
            # Search
            search = self.search_entry.get().strip()
            if search:
                query += " AND (client_name LIKE ? OR client_phone LIKE ? OR imei_serial LIKE ? OR reference LIKE ?)"
                params.extend([f"%{search}%"]*4)
                
            # Filter
            status = self.cb_status_filter.get()
            if status != "Tous":
                query += " AND status = ?"
                params.append(status)
                
            query += " ORDER BY date_received DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            from gui_utils import clear_treeview
            clear_treeview(self.tree)
            
            stats = {"Reçu": 0, "En cours": 0, "Prêt": 0, "Today": 0}
            today_str = datetime.now().strftime("%Y-%m-%d")
            
            for row in rows:
                # row indexes based on table schema: 
                # 0:id, 1:ref, 2:client, 3:phone, 4:dev_type, 5:model, 6:imei, 7:pattern, 8:prob, 9:status, 10:notes, 11:cost, 12:price
                rid, ref, client, phone, dtype, model, imei, pattern, prob, status, notes, cost, price, deposit, d_rec, d_comp, d_del, author = row
                
                tag = "status_livre"
                if status == "Reçu": tag = "status_recu"; stats["Reçu"] += 1
                elif status == "En cours": tag = "status_encours"; stats["En cours"] += 1
                elif status == "Prêt": tag = "status_pret"; stats["Prêt"] += 1
                
                if d_rec and d_rec.startswith(today_str):
                    stats["Today"] += 1
                
                self.tree.insert("", "end", iid=rid, values=(
                    ref, d_rec[:16] if d_rec else "", client, phone, dtype, model, prob, status, f"{cost:.2f}", f"{price:.2f}"
                ), tags=(tag,))
                
            conn.close()
            
            # Update Stats
            self.update_dashboard_stats(stats)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur chargement: {e}")

    def open_add_dialog(self):
        d = tk.Toplevel(self.window)
        d.title("Nouvelle Réparation")
        d.geometry("600x650")
        d.configure(bg="#f5f6fa") # Light gray background
        
        # Style
        lbl_font = ("Segoe UI", 10, "bold")
        entry_font = ("Segoe UI", 10)
        
        # --- CLIENT INFO ---
        lf_client = tk.LabelFrame(d, text="👤 Client", font=lbl_font, bg="white", padx=10, pady=10)
        lf_client.pack(fill="x", padx=10, pady=10)
        
        tk.Label(lf_client, text="Nom & Prénom:", bg="white").grid(row=0, column=0, sticky="w")
        e_client = tk.Entry(lf_client, width=40, font=entry_font)
        e_client.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(lf_client, text="Téléphone:", bg="white").grid(row=1, column=0, sticky="w")
        e_phone = tk.Entry(lf_client, width=40, font=entry_font)
        e_phone.grid(row=1, column=1, padx=10, pady=5)
        
        # --- DEVICE INFO ---
        lf_device = tk.LabelFrame(d, text="📱 Appareil", font=lbl_font, bg="white", padx=10, pady=10)
        lf_device.pack(fill="x", padx=10, pady=5)
        
        tk.Label(lf_device, text="Type:", bg="white").grid(row=0, column=0, sticky="w")
        cb_type = ttk.Combobox(lf_device, values=["Smartphone", "Tablette", "Laptop", "Autre"], width=37)
        cb_type.set("Smartphone")
        cb_type.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(lf_device, text="Modèle:", bg="white").grid(row=1, column=0, sticky="w")
        e_model = tk.Entry(lf_device, width=40, font=entry_font)
        e_model.grid(row=1, column=1, padx=10, pady=5)
        
        tk.Label(lf_device, text="IMEI / Série:", bg="white").grid(row=2, column=0, sticky="w")
        e_imei = tk.Entry(lf_device, width=40, font=entry_font)
        e_imei.grid(row=2, column=1, padx=10, pady=5)
        
        tk.Label(lf_device, text="Schéma / Code:", bg="white").grid(row=3, column=0, sticky="w")
        e_pattern = tk.Entry(lf_device, width=40, bg="#fffde7", font=entry_font) # Yellow tint for security code
        e_pattern.grid(row=3, column=1, padx=10, pady=5)
        
        # --- PROBLEM ---
        lf_prob = tk.LabelFrame(d, text="🔧 Panne & Devis", font=lbl_font, bg="white", padx=10, pady=10)
        lf_prob.pack(fill="x", padx=10, pady=5)
        
        tk.Label(lf_prob, text="Description Panne:", bg="white").grid(row=0, column=0, sticky="nw")
        t_desc = tk.Text(lf_prob, height=3, width=30, font=entry_font)
        t_desc.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(lf_prob, text="Coût Estimé:", bg="white").grid(row=1, column=0, sticky="w")
        e_cost = tk.Entry(lf_prob, width=15, font=entry_font)
        e_cost.insert(0, "0")
        e_cost.grid(row=1, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(lf_prob, text="Avance (Acompte):", bg="white").grid(row=2, column=0, sticky="w")
        e_deposit = tk.Entry(lf_prob, width=15, font=entry_font)
        e_deposit.insert(0, "0")
        e_deposit.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        def save():
            try:
                # Validation
                if not e_client.get(): return messagebox.showwarning("Erreur", "Nom client obligatoire")
                if not e_model.get(): return messagebox.showwarning("Erreur", "Modèle appareil obligatoire")
                
                # Generate Ref
                ref = f"SAV-{datetime.now().strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"
                
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO repairs (reference, client_name, client_phone, device_type, device_model, 
                                       imei_serial, pattern_security, problem_description, estimated_cost, deposit_amount, created_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ref, e_client.get(), e_phone.get(), cb_type.get(), e_model.get(),
                    e_imei.get(), e_pattern.get(), t_desc.get("1.0", "end-1c"), float((e_cost.get() or "0").strip().replace(",", ".")), float((e_deposit.get() or "0").strip().replace(",", ".")), "Admin"
                ))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", f"Réparation {ref} créée!")
                d.destroy()
                self.load_repairs()
                
            except ValueError:
                messagebox.showerror("Erreur", "Montant invalide")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
                
        tk.Button(d, text="💾 Enregistrer Réparation", bg="#27ae60", fg="white", font=("Segoe UI", 12, "bold"), 
                  command=save, relief="flat", pady=10).pack(fill="x", padx=20, pady=20)


    def on_double_click(self, event):
        self.open_edit_dialog()

    def open_edit_dialog(self):
        selected = self.tree.selection()
        if not selected: return
        rid = selected[0]
        
        # Load Data
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM repairs WHERE id=?", (rid,))
        row = cursor.fetchone()
        conn.close()
        
        if not row: return
        
        # Unpack (0:id, 1:ref, 2:client, 3:phone, 4:dev_type, 5:model, 6:imei, 7:pattern, 8:prob, 9:status, 10:notes, 11:cost, 12:price, 13:deposit)
        
        d = tk.Toplevel(self.window)
        d.title(f"Modifier Réparation {row[1]}")
        d.geometry("500x500")
        
        tk.Label(d, text=f"Réparation: {row[1]}", font=("Segoe UI", 12, "bold")).pack(pady=10)
        
        # Status Change
        f_status = tk.Frame(d)
        f_status.pack(pady=10)
        tk.Label(f_status, text="Statut Actuel:").pack(side="left")
        cb_status = ttk.Combobox(f_status, values=["Reçu", "En cours", "Prêt", "Livré", "Annulé"], state="readonly")
        cb_status.set(row[9])
        cb_status.pack(side="left", padx=10)
        
        # Notes Technician
        tk.Label(d, text="Notes Technicien:").pack(anchor="w", padx=20)
        t_notes = tk.Text(d, height=5, width=50)
        if row[10]: t_notes.insert("1.0", row[10])
        t_notes.pack(padx=20, pady=5)
        
        # Final Price
        f_price = tk.Frame(d)
        f_price.pack(pady=10)
        tk.Label(f_price, text="Prix Final Réparation:").pack(side="left")
        e_price = tk.Entry(f_price)
        e_price.insert(0, str(row[12]))
        e_price.pack(side="left", padx=10)
        
        def save():
            new_status = cb_status.get()
            notes = t_notes.get("1.0", "end-1c")
            try:
                price = float((e_price.get() or "0").strip().replace(",", "."))
                
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE repairs SET status=?, technician_notes=?, final_price=? WHERE id=?
                """, (new_status, notes, price, rid))
                conn.commit()
                conn.close()
                
                d.destroy()
                self.load_repairs()
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
                
        tk.Button(d, text="Mettre à jour", command=save, bg="#3498db", fg="white", font=("Segoe UI", 10, "bold")).pack(pady=20)

    def print_ticket(self):
        selected = self.tree.selection()
        if not selected: return messagebox.showwarning("Info", "Sélectionnez une réparation")
        rid = selected[0]
        
        # Fetch details
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM repairs WHERE id=?", (rid,))
        row = cursor.fetchone()
        conn.close()
        
        if not row: return

        # 0:id, 1:ref, 2:client, 3:phone, 4:dev_type, 5:model, 6:imei, 7:pattern, 8:prob, 9:status, 10:notes, 11:cost, 12:price, 13:deposit, 14:d_rec
        
        import os
        import tempfile
        import webbrowser
        
        logo_path = os.path.join(os.path.dirname(__file__), "datly_logo.png")
        
        html = f"""
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: 'Courier New', monospace; width: 300px; margin: 0; padding: 10px; font-size: 12px; }}
                .header {{ text-align: center; margin-bottom: 10px; border-bottom: 1px dashed black; padding-bottom: 5px; }}
                .title {{ font-size: 16px; font-weight: bold; margin: 5px 0; }}
                .info-row {{ display: flex; justify-content: space-between; margin: 3px 0; }}
                .label {{ font-weight: bold; }}
                .section {{ border-top: 1px dashed black; margin-top: 10px; padding-top: 5px; }}
                .total {{ font-size: 14px; font-weight: bold; text-align: right; margin-top: 5px; }}
                .footer {{ text-align: center; margin-top: 20px; font-size: 10px; }}
                .barcode {{ text-align: center; margin: 10px 0; }}
            </style>
        </head>
        <body>
            <div class="header">
                <div class="title">DATLY REPAIR SHOP</div>
                <div>Tél: 55 123 456</div>
                <div>Adresse: Tunis, Tunisie</div>
            </div>
            
            <div style="text-align: center; margin: 10px 0;">
                <div style="font-size: 14px; font-weight: bold;">TICKET DE RÉCEPTION</div>
                <div>{row[1]}</div>
                <div>{row[14]}</div>
            </div>
            
            <div class="section">
                <div class="info-row"><span class="label">Client:</span> <span>{row[2]}</span></div>
                <div class="info-row"><span class="label">Tél:</span> <span>{row[3]}</span></div>
            </div>
            
            <div class="section">
                <div class="info-row"><span class="label">Appareil:</span> <span>{row[5]}</span></div>
                <div class="info-row"><span class="label">Type:</span> <span>{row[4]}</span></div>
                <div class="info-row"><span class="label">IMEI/Série:</span> <span>{row[6]}</span></div>
                <div class="info-row"><span class="label">Code/Schéma:</span> <span>{row[7]}</span></div>
            </div>
            
            <div class="section">
                <div class="label">Panne Signalée:</div>
                <div>{row[8]}</div>
            </div>
            
            <div class="section">
                <div class="info-row"><span class="label">Estimation:</span> <span>{row[11]:.2f} DT</span></div>
                <div class="info-row"><span class="label">Avance:</span> <span>{row[13]:.2f} DT</span></div>
            </div>
            
            <div class="footer">
                <p>MERCI DE VOTRE CONFIANCE</p>
                <p>Veuillez conserver ce ticket pour récupérer votre appareil.</p>
                <p>Une fois réparé, l'appareil doit être récupéré sous 30 jours.</p>
            </div>
            
            <script>
                window.onload = function() {{ window.print(); }}
            </script>
        </body>
        </html>
        """
        
        filename = f"ticket_sav_{row[1]}.html"
        filepath = os.path.join(tempfile.gettempdir(), filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)
            
        webbrowser.open(f"file:///{filepath}")

    def deliver_repair(self):
        selected = self.tree.selection()
        if not selected: return messagebox.showwarning("Info", "Sélectionnez une réparation")
        rid = selected[0]
        
        # Check if already delivered
        item = self.tree.item(rid)
        if item['values'][7] == "Livré":
            return messagebox.showwarning("Info", "Cette réparation est déjà livrée.")

        # Payment Dialog
        d = tk.Toplevel(self.window)
        d.title("Validation Paiement & Livraison")
        d.geometry("400x300")
        
        # Fetch price
        price = float(item['values'][9]) # Price column
        
        tk.Label(d, text=f"Total à payer: {price} DT", font=("Segoe UI", 14, "bold"), fg="#c0392b").pack(pady=20)
        
        def confirm():
            # 1. Update Repair Status -> Livré
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE repairs SET status='Livré', date_delivered=CURRENT_TIMESTAMP WHERE id=?", (rid,))
            
            # 2. Add to Caisse (Income)
            # Find repair ref
            cursor.execute("SELECT reference FROM repairs WHERE id=?", (rid,))
            rrow = cursor.fetchone()
            ref = rrow[0] if rrow else f"REP-{rid}"
            
            cursor.execute("""
                INSERT INTO caisse (date, description, amount, type, category, payment_method)
                VALUES (?, ?, ?, 'income', 'SAV', 'Espèce')
            """, (datetime.now().strftime("%Y-%m-%d"), f"Paiement SAV {ref}", price))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", "Réparation Livrée et Paiement Encaissé!")
            d.destroy()
            self.load_repairs()
            
        tk.Button(d, text="Valider Encaissement", bg="#27ae60", fg="white", font=("Segoe UI", 12, "bold"), command=confirm).pack(pady=20)

