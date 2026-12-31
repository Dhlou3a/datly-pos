import tkinter as tk
from tkinter import ttk
import tkcalendar
from bon_chargement import BonChargementWindow

class LegacyDashboardView:
    def __init__(self, parent_frame, sidebar_frame, controller):
        self.parent = parent_frame
        self.sidebar = sidebar_frame
        self.controller = controller
        
        self.build_main_content()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.build_sidebar_actions()

    def build_main_content(self):
        # Tab bar
        tab_bar = tk.Frame(self.parent, bg="#f5f6fa", height=30)
        tab_bar.pack(fill="x")
        tab_bar.pack_propagate(False)
        
        tk.Label(tab_bar, text="Liste Documents ✕", font=("Segoe UI", 9),
                bg="white", fg="#2c3e50", padx=15, pady=5, relief="solid", bd=1).pack(side="left")
        
        # Date selector row
        date_row = tk.Frame(self.parent, bg="white", height=35)
        date_row.pack(fill="x", pady=5)
        
        tkcalendar.DateEntry(date_row, font=("Segoe UI", 9), width=12).pack(side="left", padx=(10, 2))
        tk.Label(date_row, text="🔄", font=("Segoe UI", 10), bg="white").pack(side="left")
        tkcalendar.DateEntry(date_row, font=("Segoe UI", 9), width=12).pack(side="left", padx=2)
        tk.Label(date_row, text="📅", font=("Segoe UI", 10), bg="white").pack(side="left", padx=5)
        tk.Button(date_row, text="Période", font=("Segoe UI", 8), bg="#f5f6fa", bd=1, relief="solid").pack(side="left", padx=5)
        tk.Button(date_row, text="Rechercher", font=("Segoe UI", 8), bg="#f5f6fa", bd=1, relief="solid").pack(side="left", padx=5)
        tk.Button(date_row, text="🔍", font=("Segoe UI", 8), bg="#f5f6fa", bd=1, relief="solid").pack(side="left", padx=2)
        tk.Button(date_row, text="Vérifier réception ⓘ", font=("Segoe UI", 8), bg="#27ae60", fg="white", bd=0).pack(side="left", padx=10)
        
        # Table
        table_frame = tk.Frame(self.parent, bg="white")
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Create Treeview
        columns = ("", "Date", "Numéro", "TYPE", "DEPDISTRIBUTION", "DIRECEPTION", "TOTAL TTC", 
                   "Transporteur", "Véhicule", "Destination", "Caissier", "HEURE")
        
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        # Configure columns
        self.tree.column("", width=30, anchor="center")
        self.tree.column("Date", width=80)
        self.tree.column("Numéro", width=50)
        self.tree.column("TYPE", width=80)
        self.tree.column("DEPDISTRIBUTION", width=100)
        self.tree.column("DIRECEPTION", width=100)
        self.tree.column("TOTAL TTC", width=80)
        self.tree.column("Transporteur", width=100)
        self.tree.column("Véhicule", width=80)
        self.tree.column("Destination", width=80)
        self.tree.column("Caissier", width=80)
        self.tree.column("HEURE", width=60)
        
        for col in columns:
            self.tree.heading(col, text=col)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Sample data removed for clean production/developer view
        pass
        
        # Custom tag for row removed to use zebra tagging

    def build_sidebar_actions(self):
        # Clear sidebar first (except Header maybe? Handler will do it)
        from feature_placeholders import (
            TransfertStockWindow, ImpressionsWindow, create_placeholder
        )
        Placeholder = create_placeholder("Fonctionnalité", "Cette fonctionnalité est en cours de développement.")
        
        action_buttons = [
            ("Nouveau Transfert", "#e74c3c", "➕", lambda: TransfertStockWindow(self.controller.window)),
            ("Bon Chargement", "#3498db", "📦", self.open_bon_chargement),
            ("Sortie Barème", "#95a5a6", "⚖️", lambda: Placeholder(self.controller.window)),
            ("Sortie Avancée", "#95a5a6", "🚀", lambda: Placeholder(self.controller.window)),
            ("Imprimer Sortie", "#95a5a6", "🖨️", lambda: Placeholder(self.controller.window)),
            ("Sortie Colonne", "#95a5a6", "📋", lambda: Placeholder(self.controller.window)),
            ("Imprimer Code-barre", "#95a5a6", "🏷️", lambda: ImpressionsWindow(self.controller.window)),
        ]
        
        for text, color, icon, cmd in action_buttons:
            btn_frame = tk.Frame(self.sidebar, bg=color, relief="flat", bd=0, cursor="hand2")
            btn_frame.pack(fill="x", pady=2, padx=10)
            
            # Simple hover effect
            def on_enter(e, f=btn_frame, c=color):
                f.config(bg="#c0392b" if c == "#e74c3c" else 
                         "#2980b9" if c == "#3498db" else "#7f8c8d")
            def on_leave(e, f=btn_frame, c=color):
                f.config(bg=c)
            
            btn_frame.bind("<Enter>", on_enter)
            btn_frame.bind("<Leave>", on_leave)
            if cmd:
                btn_frame.bind("<Button-1>", lambda e, c=cmd: c())
                
            # Icon and text
            lbl_icon = tk.Label(btn_frame, text=icon, font=("Segoe UI", 12), 
                                bg=btn_frame["bg"], fg="white")
            lbl_icon.pack(side="left", padx=(8, 4), pady=12)
            
            lbl_text = tk.Label(btn_frame, text=text, font=("Segoe UI", 10, "bold"), 
                                bg=btn_frame["bg"], fg="white", anchor="w")
            lbl_text.pack(side="left", padx=(4, 8), pady=12)
            # Propagate events
            for w in [lbl_icon, lbl_text]:
                w.bind("<Enter>", on_enter)
                w.bind("<Leave>", on_leave)
                if cmd:
                    w.bind("<Button-1>", lambda e, c=cmd: c())

    def open_bon_chargement(self):
        # Using controller to open window if needed, or direct
        BonChargementWindow(self.controller.window)
