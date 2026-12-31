
import tkinter as tk
from tkinter import ttk, messagebox
import inventory_reconciliation_db as db
from table_styling import apply_zebra_tags, add_placeholder_rows, clear_and_fill_placeholders

class InventoryReconciliationWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Réconciliation d'Inventaire")
        self.window.geometry("1100x700")
        self.window.state('zoomed')
        self.window.configure(bg="#f5f7fa")
        
        # Header
        self.create_header()
        
        # Statistics Dashboard
        self.create_dashboard()
        
        # Filters and Search
        self.create_filters()
        
        # Missing Articles Table
        self.create_table()
        
        # Action Buttons
        self.create_actions()
        
        # Load Data
        self.load_data()

    def create_header(self):
        header = tk.Frame(self.window, bg="white", padx=20, pady=15)
        header.pack(fill="x")
        
        title = tk.Label(header, text="Réconciliation d'Inventaire", font=("Segoe UI", 18, "bold"), bg="white", fg="#2c3e50")
        title.pack(side="left")
        
        subtitle = tk.Label(header, text="| Articles non saisis dans l'inventaire récent", font=("Segoe UI", 10), bg="white", fg="#7f8c8d")
        subtitle.pack(side="left", padx=10, pady=(5,0))
        
        # Close button
        btn_close = tk.Button(header, text="Fermer", font=("Segoe UI", 9), bg="#e74c3c", fg="white", 
                            relief="flat", padx=15, pady=5, command=self.window.destroy)
        btn_close.pack(side="right")

    def create_dashboard(self):
        dashboard = tk.Frame(self.window, bg="#f5f7fa", padx=20, pady=20)
        dashboard.pack(fill="x")
        
        # Total Articles Card
        self.card_total = self.create_stat_card(dashboard, "Total Articles", "0", "#3498db")
        self.card_total.pack(side="left", padx=(0, 20), fill="x", expand=True)
        
        # Counted Articles Card
        self.card_counted = self.create_stat_card(dashboard, "Articles Comptés (30j)", "0", "#27ae60")
        self.card_counted.pack(side="left", padx=20, fill="x", expand=True)
        
        # Missing Articles Card
        self.card_missing = self.create_stat_card(dashboard, "Non Comptés (Manquants)", "0", "#e74c3c")
        self.card_missing.pack(side="left", padx=20, fill="x", expand=True)
        
        # Variance Card
        self.card_variance = self.create_stat_card(dashboard, "Écart %", "0%", "#f39c12")
        self.card_variance.pack(side="left", padx=(20, 0), fill="x", expand=True)

    def create_stat_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", bd=1, relief="solid", highlightbackground="#ecf0f1", highlightthickness=1)
        
        left_strip = tk.Frame(card, bg=color, width=5)
        left_strip.pack(side="left", fill="y")
        
        content = tk.Frame(card, bg="white", padx=15, pady=15)
        content.pack(side="left", fill="both", expand=True)
        
        lbl_title = tk.Label(content, text=title, font=("Segoe UI", 9, "bold"), bg="white", fg="#7f8c8d")
        lbl_title.pack(anchor="w")
        
        lbl_value = tk.Label(content, text=value, font=("Segoe UI", 24, "bold"), bg="white", fg="#2c3e50")
        lbl_value.pack(anchor="w")
        
        # Store reference to update later
        if title == "Total Articles": self.lbl_total = lbl_value
        elif "Comptés" in title: self.lbl_counted = lbl_value
        elif "Non Comptés" in title: self.lbl_missing = lbl_value
        elif "Écart" in title: self.lbl_variance = lbl_value
            
        return card

    def create_filters(self):
        bar = tk.Frame(self.window, bg="#f5f7fa", padx=20, pady=10)
        bar.pack(fill="x")
        
        # Search
        search_frame = tk.Frame(bar, bg="white", bd=1, relief="solid", padx=5, pady=5)
        search_frame.pack(side="left")
        
        tk.Label(search_frame, text="🔍", bg="white").pack(side="left", padx=5)
        self.entry_search = tk.Entry(search_frame, font=("Segoe UI", 10), width=30, bd=0, bg="white")
        self.entry_search.pack(side="left", fill="x")
        self.entry_search.insert(0, "Rechercher...")
        self.entry_search.bind("<FocusIn>", lambda e: e.widget.delete(0, 'end') if e.widget.get() == "Rechercher..." else None)
        self.entry_search.bind("<KeyRelease>", self.filter_table)
        
        # Quick Filters
        tk.Label(bar, text="Filtres:", bg="#f5f7fa", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(20, 10))
        
        self.var_filter = tk.StringVar(value="all")
        
        rb_all = tk.Radiobutton(bar, text="Tous", variable=self.var_filter, value="all", 
                              bg="#f5f7fa", command=self.filter_table, font=("Segoe UI", 9))
        rb_all.pack(side="left", padx=5)
        
        rb_high = tk.Radiobutton(bar, text="Écart Critique", variable=self.var_filter, value="critical", 
                               bg="#f5f7fa", command=self.filter_table, font=("Segoe UI", 9))
        rb_high.pack(side="left", padx=5)
        
        # Refresh Button
        btn_refresh = tk.Button(bar, text="🔄 Actualiser", bg="#3498db", fg="white", font=("Segoe UI", 9),
                              relief="flat", padx=10, command=self.load_data)
        btn_refresh.pack(side="right")

    def create_table(self):
        container = tk.Frame(self.window, bg="white", padx=20, pady=10)
        container.pack(fill="both", expand=True)
        
        # Columns
        columns = ("id", "code", "designation", "barcode", "system_qty", "category", "last_inv", "status")
        self.tree = ttk.Treeview(container, columns=columns, show="headings", selectmode="browse")
        
        self.tree.heading("id", text="ID")
        self.tree.heading("code", text="Code Article")
        self.tree.heading("designation", text="Désignation")
        self.tree.heading("barcode", text="Code Barre")
        self.tree.heading("system_qty", text="Qté Système")
        self.tree.heading("category", text="Catégorie")
        self.tree.heading("last_inv", text="Dernier Inventaire")
        self.tree.heading("status", text="Statut")
        
        self.tree.column("id", width=0, stretch=False)
        self.tree.column("code", width=100)
        self.tree.column("designation", width=300)
        self.tree.column("barcode", width=120)
        self.tree.column("system_qty", width=80, anchor="center")
        self.tree.column("category", width=120)
        self.tree.column("last_inv", width=120)
        self.tree.column("status", width=80, anchor="center")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Style (Now handled globally in MainApp, but we ensure tags are here)
        apply_zebra_tags(self.tree)
        self.tree.tag_configure("missing", background="#fff0f0")
        
        # Initial placeholders
        add_placeholder_rows(self.tree, 20)

    def create_actions(self):
        bar = tk.Frame(self.window, bg="#ecf0f1", padx=20, pady=15)
        bar.pack(fill="x", side="bottom")
        
        lbl_info = tk.Label(bar, text="Actions pour l'article sélectionné:", bg="#ecf0f1", font=("Segoe UI", 9, "bold"))
        lbl_info.pack(side="left", padx=(0, 10))
        
        # Mark as Counted
        btn_count = tk.Button(bar, text="✓ Enregistrer Comptage", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"),
                            relief="flat", padx=15, pady=8, command=self.action_mark_counted)
        btn_count.pack(side="left", padx=5)
        
        # Mark as Zero
        btn_zero = tk.Button(bar, text="0  Marquer Zéro (Vide)", bg="#e74c3c", fg="white", font=("Segoe UI", 9, "bold"),
                           relief="flat", padx=15, pady=8, command=self.action_mark_zero)
        btn_zero.pack(side="left", padx=5)
        
        # Ignore
        btn_ignore = tk.Button(bar, text="Ignorer", bg="#95a5a6", fg="white", font=("Segoe UI", 9),
                             relief="flat", padx=15, pady=8, command=self.action_ignore)
        btn_ignore.pack(side="left", padx=5)
        
        # Export
        btn_export = tk.Button(bar, text="📄 Exporter PDF", bg="#2c3e50", fg="white", font=("Segoe UI", 9),
                             relief="flat", padx=15, pady=8, command=self.action_export)
        btn_export.pack(side="right", padx=5)

    def load_data(self):
        # Update Dashboard
        stats = db.get_inventory_statistics()
        self.lbl_total.config(text=str(stats['total']))
        self.lbl_counted.config(text=str(stats['counted']))
        self.lbl_missing.config(text=str(stats['missing']))
        self.lbl_variance.config(text=f"{stats['variance']}%")
        
        # Load Table
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        articles = db.get_missing_inventory_articles()
        self.all_articles = articles # Cache for filtering
        
        if not articles:
            # Add placeholders
            add_placeholder_rows(self.tree, 20)
        else:
            # Clear placeholders
            for item in self.tree.get_children():
                self.tree.delete(item)
                
            for idx, art in enumerate(articles):
                # Format: id, code, name, barcode, qty, cat, last_inv, status
                values = list(art)
                # Ensure None values are handled
                values = [v if v is not None else "" for v in values]
                
                tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                self.tree.insert("", "end", values=values, tags=(tag, "missing"))
            
            # Pad if needed
            current_count = len(self.tree.get_children())
            if current_count < 20:
                add_placeholder_rows(self.tree, 20 - current_count)

    def filter_table(self, event=None):
        search_term = self.entry_search.get().lower()
        if search_term == "rechercher...": search_term = ""
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for art in self.all_articles:
            # art format: id, code, name, barcode, qty, cat, last_inv, status
            code, name, barcode = str(art[1]).lower(), str(art[2]).lower(), str(art[3]).lower()
            
            if search_term in range(0,0): # dummy check
                pass
            
            if search_term in code or search_term in name or search_term in barcode:
                values = [v if v is not None else "" for v in art]
                self.tree.insert("", "end", values=values, tags=("missing",))

    def action_mark_counted(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un article.")
            return
            
        item = self.tree.item(selected[0])
        article_id = item['values'][0]
        article_name = item['values'][2]
        
        # Simple input dialog for now (can be enhanced)
        input_window = tk.Toplevel(self.window)
        input_window.title("Saisir quantité")
        input_window.geometry("300x150")
        
        tk.Label(input_window, text=f"Article: {article_name}", font=("Segoe UI", 10)).pack(pady=10)
        tk.Label(input_window, text="Quantité réelle:", font=("Segoe UI", 9)).pack()
        
        entry_qty = tk.Entry(input_window, font=("Segoe UI", 10))
        entry_qty.pack(pady=5)
        entry_qty.focus()
        
        def confirm():
            try:
                qty = float(entry_qty.get())
                if db.reconcile_article(article_id, 'counted', actual_quantity=qty):
                    messagebox.showinfo("Succès", "Quantité mise à jour!")
                    input_window.destroy()
                    self.load_data()
                else:
                    messagebox.showerror("Erreur", "Erreur lors de la mise à jour.")
            except ValueError:
                messagebox.showerror("Erreur", "Veuillez entrer un nombre valide.")
                
        tk.Button(input_window, text="Valider", command=confirm, bg="#27ae60", fg="white", padx=10).pack(pady=10)

    def action_mark_zero(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un article.")
            return
            
        item = self.tree.item(selected[0])
        article_id = item['values'][0]
        article_name = item['values'][2]
        
        if messagebox.askyesno("Confirmer", f"Marquer '{article_name}' comme quantité 0 (Vide) ?"):
            if db.reconcile_article(article_id, 'zero'):
                self.load_data()
                # messagebox.showinfo("Succès", "Article marqué comme vide.")

    def action_ignore(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un article.")
            return
        
        # Implementation for ignore list (database part needed)
        messagebox.showinfo("Info", "Fonctionnalité 'Ignorer' à venir dans la prochaine mise à jour.")

    def action_export(self):
        messagebox.showinfo("Info", "L'export PDF sera disponible prochainement.")

if __name__ == "__main__":
    # Test
    root = tk.Tk()
    app = InventoryReconciliationWindow(root)
    root.mainloop()
