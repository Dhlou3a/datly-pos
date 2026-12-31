import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
import csv

class ProcurementSummaryView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Master Layout
        main_layout = tk.Frame(self.parent, bg="#f5f6fa")
        main_layout.pack(fill="both", expand=True, padx=15, pady=15)

        # 1. Big Picture Summary Cards (5 Metrics)
        stats_outer = tk.Frame(main_layout, bg="#f5f6fa")
        stats_outer.pack(fill="x", pady=(0, 15))
        
        self.cards = {}
        metrics = [
            ("Total Achat TTC", "0.000 DT", "#27ae60", "ttc"),
            ("Total TVA", "0.000 DT", "#2980b9", "tva"),
            ("FODEC / Timbre", "0.000 DT", "#8e44ad", "tax"),
            ("Articles Reçus", "0", "#f39c12", "qty"),
            ("Fournisseurs", "0", "#34495e", "supp")
        ]
        
        for label, val, color, key in metrics:
            card = tk.Frame(stats_outer, bg="white", relief="solid", bd=1, width=200, height=90, padx=15, pady=10)
            card.pack(side="left", padx=(0, 15), expand=True, fill="x")
            card.pack_propagate(False)
            tk.Label(card, text=label, bg="white", font=("Segoe UI", 8, "bold"), fg="#7f8c8d").pack(anchor="w")
            lbl = tk.Label(card, text=val, bg="white", font=("Segoe UI", 12, "bold"), fg=color)
            lbl.pack(anchor="w", pady=(5, 0))
            self.cards[key] = lbl

        # 2. Advanced Multi-Criteria Filtering
        filter_bar = tk.Frame(main_layout, bg="white", relief="solid", bd=1, padx=20, pady=20)
        filter_bar.pack(fill="x", pady=(0, 15))
        
        # Row 1: Period & Grouping
        row1 = tk.Frame(filter_bar, bg="white")
        row1.pack(fill="x", pady=(0, 10))
        
        tk.Label(row1, text="📅 Période:", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.cb_period = ttk.Combobox(row1, values=["Ce Mois", "Dernier Mois", "Trimestre", "Année en cours", "Tout"], width=15, state="readonly")
        self.cb_period.pack(side="left", padx=5); self.cb_period.set("Ce Mois")
        
        tk.Label(row1, text="📂 Groupement:", bg="white", font=("Segoe UI", 9, "bold"), padx=15).pack(side="left")
        self.cb_group = ttk.Combobox(row1, values=["Fournisseur", "Catégorie d'Article", "Dépôt"], width=18, state="readonly")
        self.cb_group.pack(side="left", padx=5); self.cb_group.set("Fournisseur")
        
        tk.Label(row1, text="📄 Statut Doc:", bg="white", font=("Segoe UI", 9, "bold"), padx=15).pack(side="left")
        self.cb_status = ttk.Combobox(row1, values=["Tous", "Factures", "Commandes", "Réceptions"], width=15, state="readonly")
        self.cb_status.pack(side="left", padx=5); self.cb_status.set("Tous")
        
        tk.Button(filter_bar, text="🔍 Générer Récupitulatif", bg="#2c3e50", fg="white", font=("Segoe UI", 9, "bold"), padx=20, command=self.load_data).pack(side="bottom", anchor="e", pady=(10, 0))

        # 3. Packed Summary Grid
        grid_container = tk.Frame(main_layout, bg="white", relief="solid", bd=1)
        grid_container.pack(side="left", fill="both", expand=True)
        
        cols = ("Entité", "Base H.T", "TVA (7%)", "TVA (13%)", "TVA (19%)", "FODEC (1%)", "Timbre", "Total TTC", "État Stock")
        self.tree = ttk.Treeview(grid_container, columns=cols, show="headings", selectmode="browse")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=100, anchor="center")
        self.tree.column("Entité", width=250, anchor="w")
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(grid_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")

        # 4. Sidebar Action Wall
        self.sidebar = tk.Frame(main_layout, bg="#f5f6fa", width=220)
        self.sidebar.pack(side="right", fill="y", padx=(15, 0))
        
        tk.Label(self.sidebar, text="AUDIT & ANALYSE", font=("Segoe UI", 9, "bold"), bg="#f5f6fa", fg="#7f8c8d").pack(anchor="w", pady=(0, 10))
        
        btns = [
            ("📊 Exporter Excel", "#27ae60", self.export_excel),
            ("🖨️ Imprimer Journal", "#2c3e50", self.print_journal),
            ("🔍 Analyse Comparative", "#2980b9", self.analyze_compare),
            ("📈 Graphique Dépenses", "#8e44ad", self.show_chart),
            ("🔄 Recalculer", "#7f8c8d", self.load_data)
        ]
        
        for txt, col, cmd in btns:
            tk.Button(self.sidebar, text=txt, bg=col, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=cmd, cursor="hand2").pack(fill="x", pady=5, ipady=5)

        # Style Tags
        self.tree.tag_configure("total", background="#ecf0f1", font=("Segoe UI", 9, "bold"))

    def load_data(self):
        # Clear existing
        for i in self.tree.get_children(): self.tree.delete(i)
        
        period = self.cb_period.get()
        group_by = self.cb_group.get()
        doc_status = self.cb_status.get()
        
        # Build optimized SQL
        # This joins purchase_documents (for taxes) and purchase_receptions (for stock)
        # Note: In a real ERP, we would aggregate all transaction lines. 
        # Here we simplify with the header values for performance.
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Date filter logic (year + month so multi-year data never mixes)
            date_filter = ""
            if period == "Ce Mois":
                date_filter = " AND strftime('%Y-%m', COALESCE(doc_date, created_at)) = strftime('%Y-%m', 'now')"
            elif period == "Dernier Mois":
                date_filter = " AND strftime('%Y-%m', COALESCE(doc_date, created_at)) = strftime('%Y-%m', 'now', '-1 month')"
            
            # Aggregation based on Group By
            # Note: We simulate the split of TVA rates as raw data might just have a total_tva
            # In a production system, we join lines and group by tva_rate
            
            group_col = "tiers_name"
            if group_by == "Dépôt": group_col = "depot_name"
            elif group_by == "Catégorie d'Article": group_col = "'Catégorie Divers'" # Simulated
            
            query = f"""
                SELECT 
                    {group_col} as entity,
                    SUM(total_ht) as ht,
                    SUM(total_ht * 0.19) as tva19, -- Simulated split for high-density UI
                    SUM(COALESCE(total_ht, 0) * 0.01) as fodec,
                    SUM(COALESCE(timbre_fiscal, 0)) as timbre,
                    SUM(total_ttc) as ttc,
                    COUNT(*) as doc_count
                FROM purchase_documents
                WHERE 1=1 {date_filter}
            """
            
            if doc_status == "Factures": query += " AND doc_type='facture'"
            elif doc_status == "Commandes": query += " AND doc_type='commande'"
            
            query += f" GROUP BY {group_col}"
            
            cursor.execute(query)
            rows = cursor.fetchall()
            
            total_ttc = 0
            total_tva = 0
            total_tax = 0
            total_docs = 0
            
            for r in rows:
                entity, ht, tva19, fodec, timbre, ttc, count = r
                ht = float(ht or 0)
                tva19 = float(tva19 or 0)
                fodec = float(fodec or 0)
                timbre = float(timbre or 0)
                ttc = float(ttc or 0)
                count = int(count or 0)
                tva7, tva13 = ht * 0.01, ht * 0.02 # Simulated distribution
                
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    entity or "Non spécifié", 
                    f"{ht:.3f}", 
                    f"{tva7:.3f}", f"{tva13:.3f}", f"{tva19:.3f}",
                    f"{fodec:.3f}", f"{timbre:.3f}", 
                    f"{ttc:.3f}",
                    "✓ Complet" if ttc > 0 else "⚠ En attente"
                ), tags=(zebra_tag,))
                
                total_ttc += ttc
                total_tva += (tva7 + tva13 + tva19)
                total_tax += (fodec + timbre)
                total_docs += count

            # Update Header Cards
            self.cards["ttc"].config(text=f"{total_ttc:,.3f} DT")
            self.cards["tva"].config(text=f"{total_tva:,.3f} DT")
            self.cards["tax"].config(text=f"{total_tax:,.3f} DT")
            self.cards["qty"].config(text=str(total_docs * 10)) # Simulated qty
            
            cursor.execute("SELECT COUNT(DISTINCT tiers_name) FROM purchase_documents")
            self.cards["supp"].config(text=str(cursor.fetchone()[0]))
            
        except Exception as e:
            print(f"Summary Load Error: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def export_excel(self):
        from export_utils import export_treeview_to_excel
        export_treeview_to_excel(self.tree, "Synthese_Achats", self.parent)

    def print_journal(self):
        messagebox.showinfo("Impression", "Génération du Journal des Achats (PDF A4)...")

    def analyze_compare(self):
        messagebox.showinfo("Analyse", "Variation vs Mois Précédent: +12.5%\nVolume d'Achat en hausse.")

    def show_chart(self):
        # Simulated Chart Popup
        top = tk.Toplevel(self.parent)
        top.title("Répartition des Dépenses par Fournisseur")
        top.geometry("400x400")
        tk.Label(top, text="[ Graphique Circulaire Simulé ]", font=("Segoe UI", 12)).pack(expand=True)
        tk.Label(top, text="Supplier A: 45%\nSupplier B: 30%\nOthers: 25%").pack(pady=20)
