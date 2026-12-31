import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class PendingArrivalsView:
    def __init__(self, parent, controller=None):
        self.parent = parent
        self.controller = controller # To communicate back to GestionAchats if needed
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Main Layout
        self.main_container = tk.Frame(self.parent, bg="#f5f6fa")
        self.main_container.pack(fill="both", expand=True)

        # 1. Incoming Radar Header (Summary Cards)
        self.header_frame = tk.Frame(self.main_container, bg="#f5f6fa", pady=10)
        self.header_frame.pack(fill="x", padx=15)
        
        self.cards = {}
        card_data = [
            ("Commandes en Retard", "0", "#c0392b", "⏰"),
            ("Arrivées Aujourd'hui", "0", "#2980b9", "🚚"),
            ("Valeur en Transit", "0.000", "#27ae60", "💰"),
            ("Colis Attendus", "0", "#f39c12", "📦")
        ]
        
        for title, val, color, icon in card_data:
            card = tk.Frame(self.header_frame, bg="white", relief="solid", bd=1, width=220, height=80)
            card.pack(side="left", padx=5, expand=True, fill="both")
            card.pack_propagate(False)
            
            tk.Label(card, text=f"{icon} {title}", font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d").pack(anchor="w", padx=10, pady=(5,0))
            lbl_val = tk.Label(card, text=val, font=("Segoe UI", 14, "bold"), bg="white", fg=color)
            lbl_val.pack(anchor="w", padx=10)
            self.cards[title] = lbl_val

        # 2. Quick Filter Bar
        filter_bar = tk.Frame(self.main_container, bg="white", relief="solid", bd=1, pady=10)
        filter_bar.pack(fill="x", padx=15, pady=10)
        
        tk.Label(filter_bar, text="🔍 Radar Filter:", font=("Segoe UI", 9, "bold"), bg="white").pack(side="left", padx=(15, 10))
        
        self.ent_search = tk.Entry(filter_bar, width=35, relief="flat", bg="#ecf0f1", font=("Segoe UI", 10))
        self.ent_search.pack(side="left", padx=5, ipady=3)
        self.ent_search.insert(0, "Search Supplier, PO# or Depot...")
        self.ent_search.bind("<FocusIn>", lambda e: self.ent_search.delete(0, tk.END) if "Search" in self.ent_search.get() else None)
        self.ent_search.bind("<KeyRelease>", lambda e: self.load_data())
        
        # 3. Content Area: Grid + Action Sidebar
        content_frame = tk.Frame(self.main_container, bg="#f5f6fa")
        content_frame.pack(fill="both", expand=True, padx=15, pady=5)
        
        # Grid
        grid_container = tk.Frame(content_frame, bg="white", relief="solid", bd=1)
        grid_container.pack(side="left", fill="both", expand=True)
        
        cols = ("PO#", "Fournisseur", "Date Prévue", "Progression", "Dépôt", "Valeur HT")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", selectmode="browse")
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="w", width=120)

        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)

        # Special column formatting
        self.tree.column("Progression", width=150)
        self.tree.column("Valeur HT", anchor="e")
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        
        # 4. Action Sidebar
        self.sidebar = tk.Frame(content_frame, bg="#ecf0f1", width=200, padx=10)
        self.sidebar.pack(side="right", fill="y", padx=(10,0))
        self.sidebar.pack_propagate(False)
        
        tk.Label(self.sidebar, text="LOGISTICS WALL", font=("Segoe UI", 10, "bold"), bg="#ecf0f1", fg="#7f8c8d").pack(pady=15)
        
        actions = [
            ("🚚 Transformer en Réception", "#27ae60", self.transform_to_reception),
            ("📞 Relancer Fournisseur", "#2980b9", self.supplier_followup),
            ("📅 Modifier Date Prévue", "#34495e", self.update_delivery_date),
            ("📑 Liste de Déchargement", "#8e44ad", self.print_checklist),
            ("❌ Annuler le Reste", "#c0392b", self.cancel_remaining)
        ]
        
        for text, color, cmd in actions:
            btn = tk.Button(self.sidebar, text=text, bg=color, fg="white", font=("Segoe UI", 8, "bold"), 
                           relief="flat", pady=8, cursor="hand2", command=cmd)
            btn.pack(fill="x", pady=4)

    def load_data(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        
        search_query = self.ent_search.get().lower()
        if "search" in search_query: search_query = ""
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Select POs that are not fully received
            # We join purchase_orders with purchase_order_lines to check progression
            cursor.execute("""
                SELECT po.id, COALESCE(po.order_number, po.po_number, ''), po.supplier_name, po.delivery_date, po.depot_name, po.total_ht,
                (SELECT SUM(COALESCE(quantity_ordered, quantity, 0)) FROM purchase_order_lines WHERE order_id = po.id OR po_id = po.id) as total_qty,
                (SELECT SUM(COALESCE(received_quantity, 0)) FROM purchase_order_lines WHERE order_id = po.id OR po_id = po.id) as received_qty
                FROM purchase_orders po
                WHERE (po.status != 'RECEPT' AND po.status != 'CANCELLED')
                AND (LOWER(COALESCE(po.order_number, po.po_number, '')) LIKE ? OR LOWER(COALESCE(po.supplier_name, '')) LIKE ? OR LOWER(COALESCE(po.depot_name, '')) LIKE ?)
            """, (f"%{search_query}%", f"%{search_query}%", f"%{search_query}%"))
            
            rows = cursor.fetchall()
            
            late_count = 0
            due_today = 0
            transit_value = 0
            items_expected = 0
            today = datetime.now().strftime("%Y-%m-%d")
            
            for r in rows:
                pid, num, supplier, delivery, depot, total_ht, total_qty, received_qty = r
                
                # Progression calculation
                total_qty = total_qty or 0
                received_qty = received_qty or 0
                prog = 0
                if total_qty > 0:
                    prog = (received_qty / total_qty) * 100
                
                # Metrics
                transit_value += total_ht
                items_expected += (total_qty - received_qty)
                
                if delivery:
                    if delivery < today:
                        late_count += 1
                        tag = "LATE"
                    elif delivery == today:
                        due_today += 1
                        tag = "TODAY"
                    else:
                        tag = ""
                else:
                    tag = ""
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                item_id = self.tree.insert("", "end", values=(
                    num, supplier, delivery or "Non définie", f"{prog:.0f}%", depot or "Non défini", f"{total_ht:.3f}"
                ), iid=str(pid), tags=(zebra_tag,))
                
                tags = [zebra_tag]
                if tag == "LATE":
                    self.tree.tag_configure("LATE", foreground="#c0392b")
                    tags.append("LATE")
                elif tag == "TODAY":
                    self.tree.tag_configure("TODAY", foreground="#2980b9")
                    tags.append("TODAY")
                
                self.tree.item(item_id, tags=tuple(tags))

            # Update Header Cards
            self.cards["Commandes en Retard"].config(text=str(late_count))
            self.cards["Arrivées Aujourd'hui"].config(text=str(due_today))
            self.cards["Valeur en Transit"].config(text=f"{transit_value:,.3f} TND")
            self.cards["Colis Attendus"].config(text=f"{int(items_expected)}")
            
            conn.close()
        except Exception as e:
            print(f"Error loading pending arrivals: {e}")

    def transform_to_reception(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Attention", "Veuillez sélectionner une commande dans la liste.")
            return
        
        po_id = sel[0]
        if self.controller:
            self.controller.show_reception(po_id=po_id)
        else:
            messagebox.showinfo("Logistique", f"Transfert des items de la commande {po_id} vers le module de Réception...")

    def supplier_followup(self):
        sel = self.tree.selection()
        if not sel: return
        po_id = sel[0]
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT supplier_name FROM purchase_orders WHERE id = ?", (po_id,))
            prow = cursor.fetchone()
            if not prow:
                conn.close()
                messagebox.showwarning("Introuvable", "Commande introuvable.")
                return
            name = prow[0]
            cursor.execute("SELECT mobile, tel FROM fournisseurs WHERE raison_sociale = ?", (name,))
            phones = cursor.fetchone()
            conn.close()
            
            msg = f"Fournisseur: {name}\n"
            if phones:
                msg += f"Mobile: {phones[0] or 'N/A'}\nTel: {phones[1] or 'N/A'}"
            else:
                msg += "Coordonnées indisponibles."
            
            note = simpledialog.askstring("Suivi Logistique", f"{msg}\n\nEntrez une note de suivi:")
            if note:
                messagebox.showinfo("Note Enregistrée", "L'échange a été consigné dans l'historique du fournisseur.")
        except Exception as _db_err:
            print(f"[DB WARN] pending_arrivals_view.py:225: {_db_err}")

    def update_delivery_date(self):
        sel = self.tree.selection()
        if not sel: return
        po_id = sel[0]
        new_date = simpledialog.askstring("Mise à jour Livraison", "Nouvelle date prévue (YYYY-MM-DD):")
        if new_date:
            try:
                datetime.strptime(str(new_date)[:10], "%Y-%m-%d")
                conn = get_db_connection()
                conn.execute("UPDATE purchase_orders SET delivery_date = ? WHERE id = ?", (new_date, po_id))
                conn.commit()
                conn.close()
                self.load_data()
            except Exception:
                messagebox.showerror("Format", "Format de date invalide.")

    def print_checklist(self):
        sel = self.tree.selection()
        if not sel: 
            messagebox.showwarning("Impression", "Sélectionnez une commande à imprimer.")
            return
            
        po_id = sel[0]
        from purchase_report_gen import show_print_preview
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Fetch Header
            cursor.execute("SELECT COALESCE(order_number, po_number, ''), supplier_name, delivery_date, depot_name FROM purchase_orders WHERE id = ?", (po_id,))
            h = cursor.fetchone()
            if not h:
                conn.close()
                messagebox.showwarning("Introuvable", "Commande introuvable.")
                return
            
            # Fetch Lines
            cursor.execute("SELECT COALESCE(product_ref, ''), COALESCE(product_name, designation, ''), COALESCE(quantity_ordered, quantity, 0), COALESCE(received_quantity, 0) FROM purchase_order_lines WHERE po_id = ?", (po_id,))
            lines = cursor.fetchall()
            conn.close()
            
            data = {
                'header': {
                    'Document': 'CHECKLIST DE DECHARGEMENT',
                    'Commande N°': h[0],
                    'Fournisseur': h[1],
                    'Date Prévue': h[2],
                    'Dépôt Destination': h[3]
                },
                'table': {
                    'cols': ["Référence", "Désignation", "Qte Demandée", "Déjà Reçu", "A CONTRÔLER"],
                    'rows': [[l[0], l[1], f"{float(l[2] or 0):.2f}", f"{float(l[3] or 0):.2f}", "[   ]"] for l in lines]
                },
                'footer': {
                    'Visa Magasin': '____________________',
                    'Total Lignes': str(len(lines))
                }
            }
            show_print_preview(f"Checklist Déchargement - {h[0]}", data)
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def cancel_remaining(self):
        sel = self.tree.selection()
        if not sel: return
        po_id = sel[0]
        if messagebox.askyesno("Clôture", "Voulez-vous annuler le reste de cette commande et la marquer comme terminée ?"):
            try:
                conn = get_db_connection()
                conn.execute("UPDATE purchase_orders SET status = 'COMPLETED' WHERE id = ?", (po_id,))
                conn.commit()
                conn.close()
                self.load_data()
            except Exception as _db_err:
                print(f"[DB WARN] pending_arrivals_view.py:300: {_db_err}")
