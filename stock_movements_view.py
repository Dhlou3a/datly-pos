import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
import tkcalendar

class StockMovementsView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        from table_styling import apply_global_style
        apply_global_style(self)
        
        self.create_header()
        self.create_filters()
        self.create_tree()
        self.load_data()

    def create_header(self):
        header = tk.Frame(self, bg="#2f3640", height=60)
        header.pack(fill="x")
        
        tk.Label(header, text="📦 Gestion des Mouvements de Stock", 
                 font=("Segoe UI", 16, "bold"), fg="white", bg="#2f3640").pack(side="left", padx=20, pady=10)
        
        actions = tk.Frame(header, bg="#2f3640")
        actions.pack(side="right", padx=20)
        
        tk.Button(actions, text="➕ Nouvelle Sortie (BS)", bg="#e74c3c", fg="white", 
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=10,
                  command=self.open_new_sortie).pack(side="left", padx=5)
        
        tk.Button(actions, text="➕ Nouveau Transfert (TR)", bg="#3498db", fg="white", 
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=10,
                  command=self.open_new_transfert).pack(side="left", padx=5)

    def create_filters(self):
        filter_frame = tk.Frame(self, bg="white", pady=10)
        filter_frame.pack(fill="x", padx=10, pady=10)
        
        # Type
        tk.Label(filter_frame, text="Type:", bg="white").pack(side="left", padx=5)
        self.cb_type = ttk.Combobox(filter_frame, values=["Tous", "SORTIE", "TRANSFERT"], state="readonly", width=10)
        self.cb_type.set("Tous")
        self.cb_type.pack(side="left", padx=5)
        self.cb_type.bind("<<ComboboxSelected>>", self.load_data)
        
        # Source Depot (Dynamic)
        tk.Label(filter_frame, text="Source:", bg="white").pack(side="left", padx=5)
        self.cb_source = ttk.Combobox(filter_frame, state="readonly", width=15)
        self.cb_source.pack(side="left", padx=5)
        self.cb_source.bind("<<ComboboxSelected>>", self.load_data)
        
        # Status
        tk.Label(filter_frame, text="Statut:", bg="white").pack(side="left", padx=5)
        self.cb_status = ttk.Combobox(filter_frame, values=["Tous", "Validé", "En transit", "Annulé"], state="readonly", width=12)
        self.cb_status.set("Tous")
        self.cb_status.pack(side="left", padx=5)
        self.cb_status.bind("<<ComboboxSelected>>", self.load_data)

        # Refresh
        tk.Button(filter_frame, text="🔄 Actualiser", command=self.load_data).pack(side="left", padx=20)
        
        # Right Actions
        tk.Button(filter_frame, text="👁️ Détail", command=self.show_detail).pack(side="right", padx=5)
        tk.Button(filter_frame, text="🖨️ Imprimer", command=self.print_document).pack(side="right", padx=5)
        self.btn_confirm = tk.Button(filter_frame, text="🚚 Confirmer Arrivée", bg="#f1c40f", command=self.confirm_arrival, state="disabled")
        self.btn_confirm.pack(side="right", padx=5)

    def create_tree(self):
        columns = ("ref", "date", "type", "source", "dest_motif", "items", "valeur", "user", "status")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=15)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("ref", text="N° Document")
        self.tree.heading("date", text="Date & Heure")
        self.tree.heading("type", text="Type")
        self.tree.heading("source", text="Dépôt Source")
        self.tree.heading("dest_motif", text="Dest / Motif")
        self.tree.heading("items", text="Articles")
        self.tree.heading("valeur", text="Valeur (DT)")
        self.tree.heading("user", text="Responsable")
        self.tree.heading("status", text="Statut")
        
        self.tree.column("ref", width=100, anchor="center")
        self.tree.column("date", width=120, anchor="center")
        self.tree.column("type", width=80, anchor="center")
        self.tree.column("source", width=100)
        self.tree.column("dest_motif", width=150)
        self.tree.column("items", width=60, anchor="e")
        self.tree.column("valeur", width=80, anchor="e")
        self.tree.column("user", width=80)
        self.tree.column("status", width=90, anchor="center")
        
        # Tags for colors
        self.tree.tag_configure("En transit", foreground="#e67e22")
        self.tree.tag_configure("Validé", foreground="#27ae60")
        self.tree.tag_configure("Annulé", foreground="#c0392b")
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def load_depots(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM depots")
        depots = ["Tous"] + [row[0] for row in cursor.fetchall()]
        self.cb_source['values'] = depots
        self.cb_source.set("Tous")
        conn.close()

    def load_data(self, event=None):
        # Update depots list if needed
        if not self.cb_source['values']:
             self.load_depots()

        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            SELECT m.id, m.reference, m.date_created, m.type, 
                   d1.name as source, 
                   COALESCE(d2.name, m.motif) as dest_motif,
                   m.total_items, m.total_value, m.created_by, m.status
            FROM stock_movements m
            LEFT JOIN depots d1 ON m.source_depot_id = d1.id
            LEFT JOIN depots d2 ON m.dest_depot_id = d2.id
            WHERE 1=1
        """
        params = []
        
        if self.cb_type.get() != "Tous":
            query += " AND m.type = ?"
            params.append(self.cb_type.get())
            
        if self.cb_source.get() != "Tous":
            query += " AND d1.name = ?"
            params.append(self.cb_source.get())
            
        if self.cb_status.get() != "Tous":
            query += " AND m.status = ?"
            params.append(self.cb_status.get())
            
        query += " ORDER BY m.date_created DESC"
        
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        cursor.execute(query, params)
        for i, row in enumerate(cursor.fetchall()):
            zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(
                row[1], # Ref
                row[2], # Date
                row[3], # Type
                row[4], # Source
                row[5], # Dest/Motif
                f"{float(row[6] or 0):.3f}", # Items
                f"{float(row[7] or 0):.3f}", # Value
                row[8], # User
                row[9]  # Status
            ), tags=(row[9], zebra_tag))
            
        conn.close()

    def on_select(self, event):
        selection = self.tree.selection()
        if not selection:
            self.btn_confirm.config(state="disabled")
            return
            
        item = self.tree.item(selection[0])
        status = item['values'][8]
        m_type = item['values'][2]
        
        # Only transfers "En transit" can be confirmed
        if m_type == "TRANSFERT" and status == "En transit":
            self.btn_confirm.config(state="normal")
        else:
            self.btn_confirm.config(state="disabled")

    def open_new_sortie(self):
        from stock_adjustment_ui import StockAdjustmentView
        StockAdjustmentView(self.winfo_toplevel())

    def open_new_transfert(self):
        from inter_depot_transfer_view import InterDepotTransferView
        InterDepotTransferView(self.winfo_toplevel())

    def show_detail(self):
        selection = self.tree.selection()
        if not selection: return
        ref = self.tree.item(selection[0])['values'][0]
        
        # Fetch ID logic would be safer but relying on unique REF
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM stock_movements WHERE reference=?", (ref,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            conn = get_db_connection()
            try:
                cur = conn.cursor()
                cur.execute(
                    "SELECT product_ref, designation, quantity, unit_price, total_line FROM stock_movement_lines WHERE movement_id = ?",
                    (row[0],),
                )
                lines = cur.fetchall()
            except Exception:
                lines = []
            finally:
                conn.close()
            summary = "\n".join(
                f"- {ln[1] or ln[0]} : {float(ln[2] or 0):.2f} × {float(ln[3] or 0):.3f} DT"
                for ln in lines
            ) or "Aucune ligne enregistrée."
            messagebox.showinfo(f"Détail Mouvement {ref}", summary)

    def print_document(self):
        messagebox.showinfo("TODO", "Impression non implémentée")

    def confirm_arrival(self):
        selection = self.tree.selection()
        if not selection: return
        
        ref = self.tree.item(selection[0])['values'][0]
        
        if not messagebox.askyesno("Confirmation", f"Confirmer la réception physique du transfert {ref} ?\nLe stock sera ajouté au dépôt de destination."):
            return
            
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get Transfer Details
            cursor.execute("SELECT id, dest_depot_id, status FROM stock_movements WHERE reference=?", (ref,))
            row = cursor.fetchone()
            if not row:
                messagebox.showerror("Erreur", "Transfert introuvable.")
                return
            m_id, dest_id, cur_status = row
            if cur_status == 'Validé':
                messagebox.showwarning("Déjà Validé", "Ce transfert a déjà été réceptionné.")
                return
            
            # Get Items
            cursor.execute("SELECT product_barcode, quantity FROM stock_movement_lines WHERE movement_id=?", (m_id,))
            items = cursor.fetchall()
            
            # 1. Update Status atomically
            cursor.execute("UPDATE stock_movements SET status='Validé' WHERE id=? AND status != 'Validé'", (m_id,))
            if cursor.rowcount != 1:
                conn.rollback()
                messagebox.showwarning("Déjà Validé", "Ce transfert a déjà été réceptionné.")
                return
            
            # 2. Add Stock to Destination
            for barcode, qty in items:
                cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) + ? WHERE barcode=?", (qty, barcode))
                cursor.execute("""
                    INSERT OR IGNORE INTO stock_depots (product_barcode, depot_id, quantity)
                    VALUES (?, ?, 0)
                """, (barcode, dest_id))
                cursor.execute("""
                    UPDATE stock_depots 
                    SET quantity = COALESCE(quantity, 0) + ?
                    WHERE product_barcode = ? AND depot_id = ?
                """, (qty, barcode, dest_id))
            
            conn.commit()
            messagebox.showinfo("Succès", "Réception confirmée.\nLe stock a été mis à jour.")
            self.load_data()
            
        except Exception as e:
            if conn:
                conn.rollback()
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                conn.close()
