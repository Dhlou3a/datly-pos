import sys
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
    def __init__(self, master, role='owner', depot_id=None, username=None):
        self.master = master
        self.role = role
        self.depot_id = depot_id # Phase 6: User-Depot Binding
        self.username = username
        self.master.title("Datly")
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
        self._notif_after_id = None
        
        # Navigation bar (hidden initially, shown when in a module)
        self.nav_frame = None
        
        self.create_widgets()
        self.check_notifications(initial=True)
        self.bind_global_mousewheel()
        self.master.bind("<Destroy>", self._on_main_destroy, add="+")

    def _on_main_destroy(self, event=None):
        if event is not None and event.widget is not self.master:
            return
        if getattr(self, "_notif_after_id", None):
            try:
                self.master.after_cancel(self._notif_after_id)
            except Exception:
                pass
            self._notif_after_id = None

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
                        if sys.platform == "darwin":
                            units = int(-1 * event.delta)
                        else:
                            units = int(-1 * (event.delta / 120))
                        if units == 0:
                            units = -1 if event.delta > 0 else 1
                        target.yview_scroll(units, "units")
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

        def _cleanup_mousewheel(event):
            if event.widget is self.master:
                for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                    try:
                        self.master.unbind_all(seq)
                    except tk.TclError:
                        pass
        self.master.bind("<Destroy>", _cleanup_mousewheel, add="+")

    def create_widgets(self):
        # --- Global Top Navigation Bar (shown on all sub-pages for instant Return to Home) ---
        self.top_navbar = tk.Frame(self.master, bg="#1e293b", height=44)
        self.top_navbar.pack_propagate(False)

        tk.Button(
            self.top_navbar, text="← Retour Accueil", bg="#2563eb", fg="white",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=4, cursor="hand2",
            command=self.show_home,
        ).pack(side="left", padx=(10, 15), pady=6)

        for label, cmd in (
            ("📊 Tableau de Bord", self.show_dashboard),
            ("🛒 Caisse POS", self.show_caisse),
            ("📦 Stock", self.show_stock),
            ("🚚 Fournisseurs", self.show_fournisseurs),
        ):
            tk.Button(
                self.top_navbar, text=label, bg="#334155", fg="white",
                font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4, cursor="hand2",
                command=cmd,
            ).pack(side="left", padx=4, pady=6)

        tk.Button(
            self.top_navbar, text="🔔 Notifications", bg="#475569", fg="white",
            font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4, cursor="hand2",
            command=self.show_notifications,
        ).pack(side="right", padx=10, pady=6)

        # --- Main Content Frame ---
        self.main_frame = tk.Frame(self.master, bg="#f0f4f8")

        # Initialize all pages
        self.homepage = HomePage(self.main_frame, self.navigate_to, role=self.role, depot_id=self.depot_id, username=self.username)
        self.dashboard_tab = DashboardTab(self.main_frame)
        self.fournisseurs_tab = FournisseursTab(self.main_frame)
        self.caisse_tab = CaisseTab(self.main_frame, self.depot_id)
        self.stock_tab = StockTab(self.main_frame)

        # Show homepage first (no navbar)
        self.show_home()
    
    def navigate_to(self, page_key):
        """Navigate to a page from homepage tiles with RBAC enforcement"""
        try:
            from permissions import can_access_section
            section_map = {
                "dashboard": "dashboard",
                "stock": "stock",
                "caisse": "caisse",
                "fournisseurs": "achats",
            }
            req_section = section_map.get(page_key)
            if req_section and str(self.role or "").strip().lower() not in ("owner", "admin", "administrateur", "gérant", "gerant") and not can_access_section(self.role, req_section):
                messagebox.showwarning("Accès Refusé", f"Votre rôle ({self.role}) n'est pas autorisé à accéder à cette section.")
                return
        except Exception:
            pass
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
        try:
            if not self.master.winfo_exists():
                return
            low_stock_items = get_low_stock_notifications()
            payment_history = get_payment_notifications(limit=5)
            
            low_stock_count = len(low_stock_items)
            payment_count = len(payment_history)
            
            total_notifications = low_stock_count + payment_count
            
            self.notification_count.set(total_notifications)
        except Exception:
            pass
        try:
            if self.master.winfo_exists():
                self._notif_after_id = self.master.after(60000, self.check_notifications)
        except Exception:
            self._notif_after_id = None

    def show_notifications(self):
        """Opens the dedicated notification window."""
        if self.homepage is not None:
            self.homepage.open_notification_center()
            self.notification_count.set(0)
            return
        low_stock_items = get_low_stock_notifications()
        payment_history = get_payment_notifications(limit=10)
        NotificationWindow(self.master, low_stock_items, payment_history)
        self.notification_count.set(0)

    def show_home(self):
        """Show the homepage with tile navigation"""
        self.top_navbar.pack_forget()
        self.main_frame.pack_forget()
        self.hide_all_tabs()
        self.main_frame.pack(side="top", fill="both", expand=True)
        self.homepage.show()

    def _show_with_navbar(self):
        """Helper to properly show top Return navbar then main frame"""
        self.hide_all_tabs()
        self.top_navbar.pack_forget()
        self.main_frame.pack_forget()
        self.top_navbar.pack(side="top", fill="x")
        self.main_frame.pack(side="top", fill="both", expand=True)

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
