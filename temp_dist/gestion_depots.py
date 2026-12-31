import tkinter as tk
from tkinter import ttk
from datetime import datetime
from bon_chargement import BonChargementWindow

class GestionDepotsWindow:
    """Gestion des dépôts module window"""
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des dépôts")
        self.window.geometry("1200x700")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        
        # Center the window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.views = {} # Cache for views
        self.create_layout()
    
    def create_layout(self):
        # === LEFT SIDEBAR ===
        sidebar = tk.Frame(self.window, bg="#f5f6fa", width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        
        # Opérations Section
        tk.Label(sidebar, text="Opérations", font=("Segoe UI", 9, "bold"),
                 bg="#f5f6fa", fg="#7f8c8d", anchor="w", padx=10, pady=5).pack(fill="x", pady=(10, 0))
        
        operations_items = [
            ("🏠", "Accueil"),
            ("📋", "Liste des bon sorties / Transferts"),
            ("📦", "Stock par dépôt"),
            ("📊", "Mouvements"),
            ("✏️", "Gestion des dépôts"),
            ("📐", "Règle de tarif pour dépôt"),
        ]
        
        for icon, text in operations_items:
            frame = tk.Frame(sidebar, bg="#f5f6fa", cursor="hand2")
            frame.pack(fill="x")
            tk.Label(frame, text=f"  {icon} {text}", font=("Segoe UI", 8),
                    bg="#f5f6fa", fg="#2c3e50", anchor="w", pady=3).pack(fill="x", padx=5)
            
            # Click Handler
            if text == "Accueil":
                frame.bind("<Button-1>", lambda e: self.show_view("HOME"))
                frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("HOME"))
            elif text == "Liste des bon sorties / Transferts":
                frame.bind("<Button-1>", lambda e: self.show_view("MOVEMENTS"))
                frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("MOVEMENTS"))
            elif text == "Stock par dépôt":
                frame.bind("<Button-1>", lambda e: self.show_view("STOCK_DEPOT"))
                frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("STOCK_DEPOT"))
            elif text == "Mouvements":
                frame.bind("<Button-1>", lambda e: self.show_view("HISTORY"))
                frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("HISTORY"))
            elif text == "Gestion des dépôts":
                frame.bind("<Button-1>", lambda e: self.show_view("SETTINGS"))
                frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("SETTINGS"))
            elif text == "Règle de tarif pour dépôt":
                frame.bind("<Button-1>", lambda e: self.show_view("PRICING"))
                frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("PRICING"))
            
            frame.bind("<Enter>", lambda e, f=frame: f.config(bg="#dfe6e9"))
            frame.bind("<Leave>", lambda e, f=frame: f.config(bg="#f5f6fa"))
            
        # États Section
        tk.Label(sidebar, text="États", font=("Segoe UI", 9, "bold"),
                 bg="#f5f6fa", fg="#7f8c8d", anchor="w", padx=10, pady=5).pack(fill="x", pady=(15, 0))
        
        etats_items = [
            ("📄", "Dépôts / Transfert"),
            ("📊", "Récapitulatif BS / BT"),
            ("📦", "Dépôts / Ventes"),
            ("📋", "Dépôts BS / BR"),
            ("💰", "Dépôts Règlements"),
            ("🏷️", "Jeton de prix"),
        ]
        
        for icon, text in etats_items:
            frame = tk.Frame(sidebar, bg="#f5f6fa", cursor="hand2")
            frame.pack(fill="x")
            tk.Label(frame, text=f"  {icon} {text}", font=("Segoe UI", 8),
                    bg="#f5f6fa", fg="#2c3e50", anchor="w", pady=3).pack(fill="x", padx=5)

            if text == "Dépôts / Transfert":
                 frame.bind("<Button-1>", lambda e: self.show_view("REPORT_TRANSFER"))
                 frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("REPORT_TRANSFER"))
            elif text == "Récapitulatif BS / BT":
                 frame.bind("<Button-1>", lambda e: self.show_view("REPORT_SUMMARY"))
                 frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("REPORT_SUMMARY"))
            elif text == "Dépôts / Ventes":
                 frame.bind("<Button-1>", lambda e: self.show_view("REPORT_SALES"))
                 frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("REPORT_SALES"))
            elif text == "Dépôts BS / BR":
                 frame.bind("<Button-1>", lambda e: self.show_view("REPORT_RECON"))
                 frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("REPORT_RECON"))
            elif text == "Dépôts Règlements":
                 frame.bind("<Button-1>", lambda e: self.show_view("REPORT_FINANCE"))
                 frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("REPORT_FINANCE"))
            elif text == "Jeton de prix":
                 frame.bind("<Button-1>", lambda e: self.show_view("LABELS"))
                 frame.winfo_children()[0].bind("<Button-1>", lambda e: self.show_view("LABELS"))
        
        # Tictaac Pro Section
        tk.Label(sidebar, text="Tictaac Pro", font=("Segoe UI", 9, "bold"),
                 bg="#f5f6fa", fg="#7f8c8d", anchor="w", padx=10, pady=5).pack(fill="x", pady=(15, 0))
        
        pro_items = [
            ("📦", "Bon des chargements en attentes"),
            ("📋", "Liste Bon commandes"),
        ]
        
        for icon, text in pro_items:
            frame = tk.Frame(sidebar, bg="#f5f6fa", cursor="hand2")
            frame.pack(fill="x")
            lbl = tk.Label(frame, text=f"  {icon} {text}", font=("Segoe UI", 8),
                    bg="#f5f6fa", fg="#2c3e50", anchor="w", pady=3)
            lbl.pack(fill="x", padx=5)
            
            # Highlight
            lbl.bind("<Enter>", lambda e, f=frame: f.config(bg="#ecf0f1"))
            lbl.bind("<Leave>", lambda e, f=frame: f.config(bg="#f5f6fa"))
            
            if text == "Bon des chargements en attentes":
                 frame.bind("<Button-1>", lambda e: self.show_view("DISPATCH"))
                 lbl.bind("<Button-1>", lambda e: self.show_view("DISPATCH"))
            elif text == "Liste Bon commandes":
                 frame.bind("<Button-1>", lambda e: self.show_view("PO_TRACKING"))
                 lbl.bind("<Button-1>", lambda e: self.show_view("PO_TRACKING"))
        
        # === RIGHT SIDEBAR (Actions) ===
        self.right_sidebar = tk.Frame(self.window, bg="#f5f6fa", width=220)
        self.right_sidebar.pack(side="right", fill="y")
        self.right_sidebar.pack_propagate(False)
        
        tk.Label(self.right_sidebar, text="ACTIONS", font=("Segoe UI", 10, "bold"),
                bg="#f5f6fa", fg="#7f8c8d", pady=15).pack(fill="x")

        # === MAIN CONTENT ===
        self.main_content = tk.Frame(self.window, bg="white")
        self.main_content.pack(side="left", fill="both", expand=True)
        
        # Default View (Placeholder or existing)
        self.container = tk.Frame(self.main_content, bg="white")
        self.container.pack(fill="both", expand=True)
        
        # Load default view
        self.show_view("HOME")
        
        # We'll skip existing legacy layout setup if we are in view mode
        # OR we can keep it as the "Accueil" view?
        # For simplicity, let's keep the legacy code as "DEFAULT" view.
        
    
    def show_view(self, view_name):
        # Clear container
        for widget in self.container.winfo_children():
            widget.destroy()
            
        # Clear sidebar actions (keep Header)
        for widget in self.right_sidebar.winfo_children():
            if isinstance(widget, tk.Label) and widget.cget("text") == "ACTIONS":
                continue
            widget.destroy()
            
        if view_name == "HOME":
            from legacy_dashboard_view import LegacyDashboardView
            LegacyDashboardView(self.container, self.right_sidebar, self)
        elif view_name == "MOVEMENTS":
            from stock_movements_view import StockMovementsView
            StockMovementsView(self.container)
        elif view_name == "STOCK_DEPOT":
            from stock_depot_view import StockDepotView
            StockDepotView(self.container)
        elif view_name == "HISTORY":
            from stock_history_view import StockHistoryView
            StockHistoryView(self.container)
        elif view_name == "SETTINGS":
            from depot_management_view import DepotManagementView
            DepotManagementView(self.container)
        elif view_name == "PRICING":
            from depot_pricing_view import DepotPricingView
            DepotPricingView(self.container)
        elif view_name == "REPORT_TRANSFER":
            from transfer_report_view import TransferReportView
            TransferReportView(self.container)
        elif view_name == "REPORT_SUMMARY":
            from transfer_summary_view import TransferSummaryView
            TransferSummaryView(self.container)
        elif view_name == "REPORT_SALES":
            from depot_sales_view import DepotSalesView
            DepotSalesView(self.container)
        elif view_name == "REPORT_RECON":
            from reconciliation_report_view import ReconciliationReportView
            ReconciliationReportView(self.container)
        elif view_name == "REPORT_FINANCE":
            from depot_financial_view import DepotFinancialView
            DepotFinancialView(self.container)
        elif view_name == "LABELS":
            from price_label_view import PriceLabelView
            PriceLabelView(self.container)
        elif view_name == "DISPATCH":
            from pending_loadings_view import PendingLoadingsView
            PendingLoadingsView(self.container)
        elif view_name == "PO_TRACKING":
            from purchase_tracking_view import PurchaseTrackingView
            PurchaseTrackingView(self.container)
            
    def open_bon_chargement(self):
        BonChargementWindow(self.window)

    def show(self):
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()
