import tkinter as tk
from tkinter import messagebox, ttk
from dashboard import DashboardTab
from fournisseurs import FournisseursTab
from caisse import CaisseTab
from stock import StockTab
from homepage import HomePage
from notification_window import NotificationWindow 
from database import get_low_stock_notifications, get_payment_notifications

class MainApp:
    def __init__(self, master, role='owner', depot_id=None):
        self.master = master
        self.role = role
        self.depot_id = depot_id # Phase 6: User-Depot Binding
        self.master.title("DATLY SUPERMARKET - Gestion Commerciale")
        self.master.geometry("1200x700")
        self.master.configure(bg="#f5f5f5")
        
        from table_styling import apply_global_style
        apply_global_style(self.master)
        
        # Initialize tabs
        self.homepage = None
        self.dashboard_tab = None
        self.fournisseurs_tab = None
        self.caisse_tab = None
        self.stock_tab = None
        
        # Variable to track notification count
        self.notification_count = tk.IntVar(value=0)
        
        # Navigation bar (hidden initially, shown when in a module)
        self.nav_frame = None
        
        self.create_widgets()
        self.check_notifications(initial=True)
        self.bind_global_mousewheel()

    def bind_global_mousewheel(self):
        """Bind mouse wheel globally to enable scrolling on widgets under cursor."""
        def _on_mousewheel(event):
            widget = self.master.winfo_containing(event.x_root, event.y_root)
            if not widget:
                return

            # Find the nearest parent that supports scrolling
            target = widget
            while target:
                if isinstance(target, (tk.Canvas, ttk.Treeview)):
                    break
                try:
                    target = target.master
                except (AttributeError, tk.TclError):
                    target = None
            
            if target:
                try:
                    # Windows & MacOS use delta
                    if hasattr(event, 'delta') and event.delta:
                        target.yview_scroll(int(-1*(event.delta/120)), "units")
                    # Linux/X11 use num
                    elif hasattr(event, 'num'):
                        if event.num == 4:
                            target.yview_scroll(-1, "units")
                        elif event.num == 5:
                            target.yview_scroll(1, "units")
                except tk.TclError:
                    pass

        # Windows and MacOS
        self.master.bind_all("<MouseWheel>", _on_mousewheel)
        # Linux/X11
        self.master.bind_all("<Button-4>", _on_mousewheel)
        self.master.bind_all("<Button-5>", _on_mousewheel)

    def create_widgets(self):
        # --- Main Content Frame ---
        self.main_frame = tk.Frame(self.master, bg="#f0f4f8")

        # Initialize all pages
        self.homepage = HomePage(self.main_frame, self.navigate_to)
        self.dashboard_tab = DashboardTab(self.main_frame)
        self.fournisseurs_tab = FournisseursTab(self.main_frame)
        self.caisse_tab = CaisseTab(self.main_frame, self.depot_id)
        self.stock_tab = StockTab(self.main_frame)

        # Show homepage first (no navbar)
        self.show_home()
    
    def navigate_to(self, page_key):
        """Navigate to a page from homepage tiles"""
        if page_key == "dashboard":
            self.show_dashboard()
        elif page_key == "stock":
            self.show_stock()
        elif page_key == "caisse":
            self.show_caisse()
        elif page_key == "fournisseurs":
            self.show_fournisseurs()
        
    def hide_all_tabs(self):
        self.homepage.hide()
        self.dashboard_tab.hide()
        self.fournisseurs_tab.hide()
        self.caisse_tab.hide()
        self.stock_tab.hide()
        
    def check_notifications(self, initial=False):
        """Checks for new notifications and updates the badge."""
        low_stock_items = get_low_stock_notifications()
        payment_history = get_payment_notifications(limit=5)
        
        low_stock_count = len(low_stock_items)
        payment_count = len(payment_history)
        
        total_notifications = low_stock_count + payment_count
        
        self.notification_count.set(total_notifications)
            
        if initial:
            self.master.after(60000, self.check_notifications)

    def show_notifications(self):
        """Opens the dedicated notification window."""
        low_stock_items = get_low_stock_notifications()
        payment_history = get_payment_notifications(limit=10) 

        NotificationWindow(self.master, low_stock_items, payment_history)
        
        self.notification_count.set(0)

    def show_home(self):
        """Show the homepage with tile navigation"""
        self.main_frame.pack_forget()
        self.hide_all_tabs()
        self.main_frame.pack(side="left", fill="both", expand=True)
        self.homepage.show()

    def _show_with_navbar(self):
        """Helper to properly show navbar then main frame"""
        self.hide_all_tabs()
        self.main_frame.pack_forget()
        self.main_frame.pack(side="left", fill="both", expand=True)

    def show_dashboard(self):
        self._show_with_navbar()
        self.dashboard_tab.show()

    def show_fournisseurs(self):
        self._show_with_navbar()
        self.hide_all_tabs()
        self.fournisseurs_tab.show()

    def show_caisse(self):
        self._show_with_navbar()
        self.hide_all_tabs()
        self.caisse_tab.show()

    def show_stock(self):
        self._show_with_navbar()
        self.hide_all_tabs()
        self.stock_tab.show()
        self.check_notifications()
