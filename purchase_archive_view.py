import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class PurchaseArchiveView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Professional Master Purchase Ledger
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Universal Control Bar
        control_bar = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=15, pady=10)
        control_bar.pack(fill="x", pady=(0, 15))

        # Search
        tk.Label(control_bar, text="🔍", bg="white", font=("Segoe UI", 12)).pack(side="left")
        self.ent_search = tk.Entry(control_bar, width=30, font=("Segoe UI", 10), relief="flat")
        self.ent_search.pack(side="left", padx=10)
        self.ent_search.bind("<Return>", lambda e: self.load_data())

        # Filters
        filter_frame = tk.Frame(control_bar, bg="white")
        filter_frame.pack(side="right")

        tk.Label(filter_frame, text="Type:", bg="white").pack(side="left", padx=5)
        self.cb_type = ttk.Combobox(filter_frame, values=["Tous", "BC (Commande)", "BR (Réception)", "Facture", "Avoir"], width=15, state="readonly")
        self.cb_type.set("Tous")
        self.cb_type.pack(side="left")

        tk.Label(filter_frame, text="Période:", bg="white").pack(side="left", padx=10)
        self.cb_period = ttk.Combobox(filter_frame, values=["Tout", "Aujourd'hui", "Ce Mois", "Année"], width=12, state="readonly")
        self.cb_period.set("Tout")
        self.cb_period.pack(side="left")

        tk.Button(control_bar, text="Actualiser 🔄", bg="#2980b9", fg="white", command=self.load_data).pack(side="right", padx=15)

        # 2. Main Data Grid
        grid_container = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(fill="both", expand=True)

        cols = ("Date", "Type", "Référence", "Fournisseur", "Total HT", "Total TVA", "Total TTC", "Statut")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", height=20)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=120, anchor="center")
        
        self.tree.column("Fournisseur", width=250, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 3. Sidebar Actions
        sidebar = tk.Frame(self.main_layout, bg="#dfe6e9", width=200, padx=10, pady=10)
        sidebar.pack(side="right", fill="y", padx=(15, 0))
        
        btns = [
            ("📄 Voir Document", "#34495e"),
            ("✏️ Modifier Document", "#2980b9"),
            ("🗑️ Annuler Document", "#c0392b"),
            ("separator", ""),
            ("🖨️ Imprimer Bon", "#7f8c8d"),
            ("🚚 Transformer en BR", "#27ae60"),
            ("💰 Enregistrer Paiement", "#f39c12")
        ]
        
        btn_actions = {
            "📄 Voir Document": self.view_document,
            "✏️ Modifier Document": self.edit_document,
            "🗑️ Annuler Document": self.delete_document,
            "🖨️ Imprimer Bon": self.print_document,
            "🚚 Transformer en BR": self.transform_to_br,
            "💰 Enregistrer Paiement": self.register_payment
        }
        
        for text, color in btns:
            if text == "separator":
                tk.Frame(sidebar, height=1, bg="#bdc3c7").pack(fill="x", pady=10)
                continue
            cmd = btn_actions.get(text)
            tk.Button(sidebar, text=text, bg=color, fg="white", font=("Segoe UI", 9, "bold"), pady=8, command=cmd).pack(fill="x", pady=2)

    def load_data(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        search = self.ent_search.get().lower()
        doc_type = self.cb_type.get()
        period = self.cb_period.get()
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Note: We use tiers_name for purchases
            query = "SELECT date, doc_type, reference, tiers_name, total_ht, total_tva, total_ttc, status FROM purchase_documents WHERE 1=1"
            params = []
            
            if search:
                query += " AND (LOWER(reference) LIKE ? OR LOWER(tiers_name) LIKE ?)"
                params.extend([f"%{search}%", f"%{search}%"])
            
            if doc_type != "Tous":
                map_type = {"BC (Commande)": "commande", "BR (Réception)": "reception", "Facture": "facture", "Avoir": "avoir"}
                query += " AND doc_type = ?"
                params.append(map_type.get(doc_type))
            
            query += " ORDER BY date DESC, id DESC LIMIT 500"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            for r in rows:
                dt_map = {"commande": "📋 Commande", "reception": "🚚 Réception", "facture": "📄 Facture", "avoir": "↩️ Avoir"}
                nice_type = dt_map.get(r[1], r[1])
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    r[0], nice_type, r[2], r[3], 
                    f"{float(r[4] or 0):.3f}", f"{float(r[5] or 0):.3f}", f"{float(r[6] or 0):.3f}", r[7]
                ), tags=(zebra_tag,))
                
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"Purchase Archive Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def view_document(self):
        messagebox.showinfo("Info", "Consultation du document...")

    def edit_document(self):
        messagebox.showinfo("Info", "Ouverture de l'éditeur...")

    def delete_document(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Attention", "Veuillez sélectionner un document à supprimer.")
            return
        
        vals = self.tree.item(sel[0])['values']
        ref = vals[2]
        
        if messagebox.askyesno("Confirmation", f"Voulez-vous vraiment supprimer le document {ref} ?"):
            conn = None
            try:
                conn = get_db_connection()
                c = conn.cursor()
                c.execute("DELETE FROM purchase_document_lines WHERE doc_id IN (SELECT id FROM purchase_documents WHERE reference=?)", (ref,))
                c.execute("DELETE FROM purchase_documents WHERE reference=?", (ref,))
                conn.commit()
                messagebox.showinfo("Succès", "Document supprimé avec succès.")
                self.load_data()
            except Exception as e:
                if conn:
                    conn.rollback()
                messagebox.showerror("Erreur", f"Erreur lors de la suppression: {e}")
            finally:
                if conn:
                    conn.close()

    def print_document(self):
        messagebox.showinfo("Info", "Impression en cours...")

    def transform_to_br(self):
        messagebox.showinfo("Info", "Transformation en BR...")

    def register_payment(self):
        messagebox.showinfo("Info", "Ouverture du module de paiement...")
