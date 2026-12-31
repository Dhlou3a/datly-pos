from database import get_db_connection
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
from datetime import datetime
import custom_hooks
from tresorerie import TresorerieWindow
from gestion_achats import GestionAchatsWindow
from gestion_ventes import GestionVentesWindow
from activity_logger import log_activity

class HomePage:
    def __init__(self, master, navigate_callback, role='owner', depot_id=None, username=None):
        self.master = master
        self.navigate_callback = navigate_callback
        self.role = role
        self.depot_id = depot_id
        self.username = username
        self.frame = tk.Frame(master, bg="#f1f5f9")
        self._clock_after_id = None
        self._kpi_labels = {}
        
        self.create_layout()
    
    def create_layout(self):
        # Clear frame just in case
        for widget in self.frame.winfo_children():
            widget.destroy()

        # === TOP HEADER BAR ===
        top_bar = tk.Frame(self.frame, bg="#0f172a", height=58)
        top_bar.pack(side="top", fill="x")
        top_bar.pack_propagate(False)

        brand_wrap = tk.Frame(top_bar, bg="#0f172a")
        brand_wrap.pack(side="left", padx=20, pady=10)

        logo_box = tk.Frame(brand_wrap, bg="#2563eb", width=34, height=34)
        logo_box.pack(side="left", padx=(0, 10))
        logo_box.pack_propagate(False)
        tk.Label(logo_box, text="D", font=("Segoe UI", 15, "bold"), bg="#2563eb", fg="white").place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(brand_wrap, text="DATLY", font=("Segoe UI", 14, "bold"), bg="#0f172a", fg="#f8fafc").pack(side="left")

        right_hdr = tk.Frame(top_bar, bg="#0f172a")
        right_hdr.pack(side="right", padx=20)

        self.time_label = tk.Label(right_hdr, text="", font=("Segoe UI", 10, "bold"),
                                   bg="#0f172a", fg="#cbd5e1")
        self.time_label.pack(side="right", padx=(14, 0))

        tk.Button(
            right_hdr,
            text="🔑 Profil / MDP",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg="#f8fafc",
            activebackground="#334155",
            activeforeground="white",
            relief="flat",
            padx=16,
            pady=9,
            cursor="hand2",
            command=self.open_profile,
        ).pack(side="right", padx=(10, 0))

        def _toggle_vk():
            try:
                from virtual_keyboard import toggle_virtual_keyboard
                toggle_virtual_keyboard()
            except Exception:
                pass

        def _open_hardware():
            try:
                from hardware_settings_view import HardwareSettingsWindow
                HardwareSettingsWindow(self.master)
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible d'ouvrir Matériel : {e}", parent=self.master)

        tk.Button(
            right_hdr,
            text="🖨️ Matériel",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg="#f8fafc",
            activebackground="#334155",
            activeforeground="white",
            relief="flat",
            padx=16,
            pady=9,
            cursor="hand2",
            command=_open_hardware,
        ).pack(side="right", padx=(10, 0))

        tk.Button(
            right_hdr,
            text="⌨️ Clavier",
            font=("Segoe UI", 10, "bold"),
            bg="#1e293b",
            fg="#f8fafc",
            activebackground="#334155",
            activeforeground="white",
            relief="flat",
            padx=16,
            pady=9,
            cursor="hand2",
            command=_toggle_vk,
        ).pack(side="right", padx=(10, 0))

        tk.Button(
            right_hdr,
            text="🔄",
            font=("Segoe UI", 11, "bold"),
            bg="#1e293b",
            fg="#93c5fd",
            activebackground="#334155",
            activeforeground="white",
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            command=self.refresh_dashboard,
        ).pack(side="right")

        self.frame.bind("<Destroy>", self._on_destroy, add="+")
        self.update_time()

        # === MAIN BODY (6 Boxes + Right Alerts Panel) ===
        self.main_container = tk.Frame(self.frame, bg="#f1f5f9")
        self.main_container.pack(fill="both", expand=True)

        # === RIGHT ALERTS PANEL ===
        self.right_panel = tk.Frame(self.main_container, bg="#ffffff", width=240,
                                    highlightbackground="#e2e8f0", highlightthickness=1)
        self.right_panel.pack(side="right", fill="y")
        self.right_panel.pack_propagate(False)

        notif_header = tk.Frame(self.right_panel, bg="#f8fafc", height=46, cursor="hand2")
        notif_header.pack(fill="x")
        notif_header.pack_propagate(False)

        notif_lbl = tk.Label(notif_header, text="🔔 Alertes", font=("Segoe UI", 10, "bold"),
                             bg="#f8fafc", fg="#0f172a", cursor="hand2")
        notif_lbl.pack(side="left", padx=12, pady=10)

        refresh_lbl = tk.Label(notif_header, text="🔄", font=("Segoe UI", 10),
                               bg="#f8fafc", fg="#64748b", cursor="hand2")
        refresh_lbl.pack(side="right", padx=10, pady=10)
        refresh_lbl.bind("<Button-1>", lambda e: self.refresh_dashboard())

        notif_header.bind("<Button-1>", lambda e: self.open_notification_center())
        notif_lbl.bind("<Button-1>", lambda e: self.open_notification_center())

        tk.Frame(self.right_panel, bg="#e2e8f0", height=1).pack(fill="x")

        self.notif_list = tk.Frame(self.right_panel, bg="#ffffff")
        self.notif_list.pack(fill="both", expand=True, padx=10, pady=10)

        view_all_btn = tk.Button(
            self.right_panel,
            text="Voir tout →",
            font=("Segoe UI", 9, "bold"),
            bg="#f1f5f9",
            fg="#2563eb",
            relief="flat",
            pady=8,
            cursor="hand2",
            command=self.open_notification_center,
        )
        view_all_btn.pack(side="bottom", fill="x", padx=10, pady=10)

        # === MAIN WORKSPACE (ONLY THE 6 BOXES) ===
        main_area = tk.Frame(self.main_container, bg="#f1f5f9")
        main_area.pack(side="left", fill="both", expand=True, padx=36, pady=36)

        self._kpi_labels = {}

        grid_wrap = tk.Frame(main_area, bg="#f1f5f9")
        grid_wrap.pack(fill="both", expand=True)
        for c in range(3):
            grid_wrap.grid_columnconfigure(c, weight=1, uniform="mod")
        for r in range(2):
            grid_wrap.grid_rowconfigure(r, weight=1, uniform="modr")

        modules = [
            ("CAISSE / VENDRE", "💳", "#10b981", "#ecfdf5", 0, 0, self.open_caisse),
            ("ARTICLES", "📦", "#2563eb", "#eff6ff", 0, 1, self.open_articles),
            ("STOCK", "📊", "#7c3aed", "#f5f3ff", 0, 2, self.open_stock),
            ("ACHATS", "🛒", "#f59e0b", "#fffbeb", 1, 0, self.open_gestion_achats),
            ("DÉPENSES", "💸", "#ef4444", "#fef2f2", 1, 1, self.open_depenses),
            ("TRÉSORERIE", "🏦", "#0ea5e9", "#f0f9ff", 1, 2, self.open_tresorerie),
        ]

        for title, icon, accent, tint, row, col, cmd in modules:
            self.create_modern_card(grid_wrap, title, "", icon, accent, tint, row, col, cmd)

        # Custom hook tiles (if any)
        try:
            custom_tiles = custom_hooks.get_custom_tiles()
            for idx, ct in enumerate(custom_tiles):
                self.create_modern_card(grid_wrap, ct[0], "", ct[1], "#6366f1", "#eef2ff", 2, idx % 3, None)
        except Exception:
            pass

        self.refresh_dashboard()

    def _build_kpi_card(self, parent, col, key, title, initial_val, accent, command):
        card = tk.Frame(parent, bg="#ffffff", highlightbackground="#e2e8f0", highlightthickness=1, cursor="hand2")
        card.grid(row=0, column=col, padx=(0 if col == 0 else 8, 0 if col == 2 else 8), sticky="nsew")

        strip = tk.Frame(card, bg=accent, width=4)
        strip.pack(side="left", fill="y")

        body = tk.Frame(card, bg="#ffffff", padx=14, pady=10)
        body.pack(side="left", fill="both", expand=True)

        lbl_t = tk.Label(body, text=title, font=("Segoe UI", 8, "bold"), bg="#ffffff", fg="#64748b", anchor="w", cursor="hand2")
        lbl_t.pack(fill="x")
        lbl_v = tk.Label(body, text=initial_val, font=("Segoe UI", 14, "bold"), bg="#ffffff", fg="#0f172a", anchor="w", cursor="hand2")
        lbl_v.pack(fill="x", pady=(2, 0))
        self._kpi_labels[key] = lbl_v

        for w in (card, strip, body, lbl_t, lbl_v):
            w.bind("<Button-1>", lambda e, c=command: c())

    def create_modern_card(self, parent, title, subtitle, icon, accent, tint, row, col, command):
        pad_l = 0 if col == 0 else 12
        pad_r = 0 if col == 2 else 12
        pad_t = 0 if row == 0 else 12
        pad_b = 12 if row == 0 else 0

        card = tk.Frame(parent, bg="#ffffff", cursor="hand2",
                        highlightbackground="#e2e8f0", highlightthickness=1)
        card.grid(row=row, column=col, padx=(pad_l, pad_r), pady=(pad_t, pad_b), sticky="nsew")

        top_accent = tk.Frame(card, bg=accent, height=5)
        top_accent.pack(fill="x")

        inner = tk.Frame(card, bg="#ffffff")
        inner.pack(fill="both", expand=True)

        center = tk.Frame(inner, bg="#ffffff")
        center.place(relx=0.5, rely=0.5, anchor="center")

        icon_badge = tk.Frame(center, bg=tint, width=64, height=64)
        icon_badge.pack(pady=(0, 14))
        icon_badge.pack_propagate(False)
        icon_lbl = tk.Label(icon_badge, text=icon, font=("Segoe UI", 28), bg=tint, fg=accent, cursor="hand2")
        icon_lbl.place(relx=0.5, rely=0.5, anchor="center")

        title_lbl = tk.Label(center, text=title, font=("Segoe UI", 13, "bold"), bg="#ffffff", fg="#0f172a", cursor="hand2")
        title_lbl.pack()

        bg_widgets = (card, inner, center, title_lbl)
        all_widgets = bg_widgets + (top_accent, icon_badge, icon_lbl)

        def on_enter(_e):
            card.config(highlightbackground=accent, highlightthickness=2)
            for w in bg_widgets:
                w.config(bg="#f8fafc")

        def on_leave(_e):
            card.config(highlightbackground="#e2e8f0", highlightthickness=1)
            for w in bg_widgets:
                w.config(bg="#ffffff")

        for w in all_widgets:
            if callable(command):
                w.bind("<Button-1>", lambda e, c=command: c())
            else:
                w.bind("<Button-1>", lambda e, c=command: self.navigate_callback(c))
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

    def refresh_dashboard(self):
        """Refresh lightweight KPI cards + right notification panel."""
        self._refresh_kpis()
        self.refresh_notifications()

    def _refresh_kpis(self):
        if not self._kpi_labels:
            return
        conn = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            today = datetime.now().strftime("%Y-%m-%d")

            cur.execute(
                "SELECT IFNULL(SUM(amount), 0) FROM caisse "
                "WHERE type IN ('income', 'IN', 'in', 'entrée', 'recette') AND date LIKE ?",
                (f"{today}%",),
            )
            sales_today = float((cur.fetchone() or [0])[0] or 0)

            cur.execute("SELECT COUNT(*), IFNULL(SUM(CASE WHEN seuil IS NOT NULL AND seuil > 0 AND quantity <= seuil THEN 1 ELSE 0 END), 0) FROM stock")
            srow = cur.fetchone() or (0, 0)
            prod_count, low_cnt = int(srow[0] or 0), int(srow[1] or 0)

            imei_cnt = 0
            try:
                cur.execute("SELECT COUNT(*) FROM serial_numbers WHERE status = 'in_stock'")
                imei_cnt = int((cur.fetchone() or [0])[0] or 0)
            except Exception:
                imei_cnt = 0

            if "sales_today" in self._kpi_labels and self._kpi_labels["sales_today"].winfo_exists():
                self._kpi_labels["sales_today"].config(text=f"{sales_today:,.3f} TND")
            if "stock_count" in self._kpi_labels and self._kpi_labels["stock_count"].winfo_exists():
                low_txt = f"  •  {low_cnt} bas" if low_cnt else ""
                self._kpi_labels["stock_count"].config(text=f"{prod_count} articles{low_txt}")
            if "imei_count" in self._kpi_labels and self._kpi_labels["imei_count"].winfo_exists():
                self._kpi_labels["imei_count"].config(text=f"{imei_cnt} en stock")
        except Exception as e:
            print(f"[KPI WARN] {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def open_gsm_imei(self):
        from serial_number_ui import SerialNumberTrackingWindow
        SerialNumberTrackingWindow(self.master)

    def open_gsm_tradein(self):
        from trade_in_gui import TradeInManagementWindow
        TradeInManagementWindow(self.master)

    def open_gsm_repairs(self):
        from repair_management_gui import RepairManagementWindow
        RepairManagementWindow(self.master)

    def create_tile(self, parent, text, icon, color, row, col, width, height, command, value=None):
        self.create_modern_card(parent, text, value or "", icon, "#2563eb", "#eff6ff", row, col, command)

    def hover_effect(self, tile, content, icon_lbl, text_lbl, val_lbl, color, entering):
        new_color = self.darken_color(color) if entering else color
        tile.config(bg=new_color)
        content.config(bg=new_color)
        icon_lbl.config(bg=new_color)
        text_lbl.config(bg=new_color)
        if val_lbl: val_lbl.config(bg=new_color)
    
    def darken_color(self, hex_color):
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r = max(0, int(r * 0.85))
        g = max(0, int(g * 0.85))
        b = max(0, int(b * 0.85))
        return f'#{r:02x}{g:02x}{b:02x}'
    
    def open_tresorerie(self):
        log_activity("Ouverture Fenêtre", "Ouverture de la Trésorerie")
        TresorerieWindow(self.master)

    def open_gestion_achats(self):
        log_activity("Ouverture Fenêtre", "Ouverture de la Gestion d'Achats")
        try:
            GestionAchatsWindow(self.master)
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(error_details)
            messagebox.showerror("Erreur Ouverture Achat", f"Erreur:\n{e}\n\nCheck console for full trace.", parent=self.master)

    def open_gestion_ventes(self):
        GestionVentesWindow(self.master)
        
    def open_clients(self):
        win = GestionVentesWindow(self.master)
        
    def open_cheques(self):
        from gestion_cheques import GestionChequesWindow
        GestionChequesWindow(self.master)
        
    def _maximize_window(self, top):
        sw, sh = top.winfo_screenwidth(), top.winfo_screenheight()
        top.geometry(f"{sw}x{max(sh - 60, 700)}+0+0")
        try:
            top.state("zoomed")
        except tk.TclError:
            try:
                top.attributes("-zoomed", True)
            except tk.TclError:
                pass

    def open_ventes_factures(self):
        GestionVentesWindow(self.master)

    def open_credit_client(self):
        from client_credit_status import ClientCreditStatusWindow
        ClientCreditStatusWindow(self.master)
    
    def open_offre_prix(self):
        from offre_prix import OffrePrixWindow
        OffrePrixWindow(self.master)
        
    # --- New Window Openers ---
    def open_stock(self):
        from stock import StockTab
        top = tk.Toplevel(self.master)
        top.title("Gestion de Stock")
        self._maximize_window(top)
        log_activity("Ouverture Fenêtre", "Ouverture de la Gestion de Stock")
        StockTab(top).show()
        
    def open_caisse(self):
        from caisse import CaisseTab
        top = tk.Toplevel(self.master)
        top.title("Caisse / Vente")
        
        # Always open maximized for best screen usage
        self._maximize_window(top)
        log_activity("Ouverture Fenêtre", "Ouverture de la Caisse / Vente")
        CaisseTab(top, self.depot_id).show()
        
    def open_articles(self):
        from articles_page import ArticlesTab
        top = tk.Toplevel(self.master)
        top.title("Gestion des Articles")
        self._maximize_window(top)
        log_activity("Ouverture Fenêtre", "Ouverture de la Gestion des Articles")
        ArticlesTab(top)

    def open_depenses(self):
        from disbursement_view import DisbursementWindow
        log_activity("Ouverture Fenêtre", "Ouverture de la Gestion des Dépenses")
        DisbursementWindow(self.master)

    def _on_destroy(self, event=None):
        if event is not None and event.widget is not self.frame:
            return
        if getattr(self, "_clock_after_id", None):
            try:
                self.frame.after_cancel(self._clock_after_id)
            except Exception:
                pass
            self._clock_after_id = None

    def update_time(self):
        try:
            if not self.frame.winfo_exists() or not self.time_label.winfo_exists():
                return
            now = datetime.now()
            time_str = now.strftime("%d/%m/%Y  •  %H:%M:%S")
            self.time_label.config(text=time_str)
            self._clock_after_id = self.frame.after(1000, self.update_time)
        except tk.TclError:
            self._clock_after_id = None
    
    def refresh_notifications(self):
        """Fetch and display real notifications in the sidebar"""
        import sqlite3
        from database import DB_NAME
        
        # Clear existing
        for w in self.notif_list.winfo_children(): w.destroy()
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Low Stock Alerts (only items with a configured positive threshold)
            cursor.execute("SELECT product_name, quantity, seuil FROM stock WHERE seuil IS NOT NULL AND seuil > 0 AND quantity <= seuil LIMIT 3")
            low_stock = cursor.fetchall()
            
            for name, qty, seuil in low_stock:
                self.create_notif_item(self.notif_list, "⚠️ Stock Bas", f"{name or 'Article'}: {int(qty or 0)} (Seuil {int(seuil or 0)})", "#e74c3c")
                
            # 2. Recent Expenses
            cursor.execute("SELECT description, amount FROM caisse WHERE type IN ('expense', 'OUT') ORDER BY date DESC LIMIT 2")
            expenses = cursor.fetchall()
            
            for desc, amt in expenses:
                safe_desc = (desc or "Dépense")[:20]
                safe_amt = abs(float(amt or 0))
                self.create_notif_item(self.notif_list, "💸 Dépense", f"{safe_desc}: {safe_amt:.2f}", "#3498db")
                
            # 3. Expiry Alerts (includes already-expired AND expiring within alert_days)
            from database import get_setting
            try:
                alert_days = max(1, int(get_setting("expiry_alert_days", "30")))
            except Exception:
                alert_days = 30
                
            cursor.execute(
                "SELECT product_name, expiry_date FROM stock WHERE expiry_date IS NOT NULL AND expiry_date != '' "
                "AND date(expiry_date) <= date('now', ?) ORDER BY expiry_date ASC LIMIT 5",
                (f"+{alert_days} days",)
            )
            expiring = cursor.fetchall()
            
            for name, date_str in expiring:
                try:
                    # Calculate days left
                    exp_date = datetime.strptime(date_str[:10], "%Y-%m-%d").date()
                    days_left = (exp_date - datetime.now().date()).days
                    if days_left < 0:
                        msg = f"Expiré depuis {abs(days_left)} jours"
                        color = "#c0392b"
                    elif days_left == 0:
                        msg = "Expire aujourd'hui !"
                        color = "#e74c3c"
                    else:
                        msg = f"Il reste {days_left} jours"
                        color = "#f39c12"
                        
                    self.create_notif_item(self.notif_list, "⏳ Expiration Proche", f"{name}: {msg}", color)
                except ValueError:
                    pass # Invalid date format
                
            if not low_stock and not expenses and not expiring:
                tk.Label(self.notif_list, text="✅ Tout est en ordre", font=("Segoe UI", 9, "bold"),
                         bg="#ffffff", fg="#10b981").pack(pady=24)
        except Exception as e:
            print(f"Error refreshing notifications: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def create_notif_item(self, parent, title, text, color):
        frame = tk.Frame(parent, bg="#f8fafc", highlightbackground="#e2e8f0", highlightthickness=1, cursor="hand2")
        frame.pack(fill="x", pady=4)

        bar = tk.Frame(frame, bg=color, width=3)
        bar.pack(side="left", fill="y")

        body = tk.Frame(frame, bg="#f8fafc")
        body.pack(side="left", fill="both", expand=True, padx=7, pady=5)
        
        title_lbl = tk.Label(body, text=title, font=("Segoe UI", 8, "bold"), bg="#f8fafc", fg=color, anchor="w", cursor="hand2")
        title_lbl.pack(fill="x")
        text_lbl = tk.Label(body, text=text, font=("Segoe UI", 8), bg="#f8fafc", fg="#475569",
                            anchor="w", justify="left", wraplength=198, cursor="hand2")
        text_lbl.pack(fill="x", pady=(1, 0))
        
        # Link entire notification card (frame + labels) to notification center
        for w in (frame, bar, body, title_lbl, text_lbl):
             w.bind("<Button-1>", lambda e: self.open_notification_center())

    def open_notification_center(self):
        """Open the full NotificationWindow"""
        from notification_window import NotificationWindow
        from database import get_setting
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Fetch all low stock (only items with a configured positive threshold)
            cursor.execute("SELECT product_name, quantity, seuil FROM stock WHERE seuil IS NOT NULL AND seuil > 0 AND quantity <= seuil")
            low_stock = cursor.fetchall()
            
            # Fetch recent payments (expenses, both 'expense' and legacy 'OUT')
            cursor.execute("SELECT date, description, amount FROM caisse WHERE type IN ('expense', 'OUT') ORDER BY date DESC LIMIT 15")
            payments = cursor.fetchall()

            # Fetch expiring products
            try:
                alert_days = max(1, int(get_setting("expiry_alert_days", "30")))
            except Exception:
                alert_days = 30
            cursor.execute(
                "SELECT product_name, expiry_date FROM stock WHERE expiry_date IS NOT NULL AND expiry_date != '' "
                "AND date(expiry_date) <= date('now', ?) ORDER BY expiry_date ASC LIMIT 20",
                (f"+{alert_days} days",),
            )
            expiring = cursor.fetchall()
            
            NotificationWindow(self.master, low_stock, payments, expiring_items=expiring)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Impossible d'ouvrir le centre de notifications: {e}", parent=self.master)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def show(self):
        self.frame.pack(fill="both", expand=True)
        self.refresh_dashboard()
    
    
    def get_total_revenue(self):
        """Calculate total revenue from sales transactions"""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Sum all sales from caisse transactions
            cursor.execute("SELECT IFNULL(SUM(amount), 0) FROM caisse WHERE type IN ('income', 'IN', 'in', 'entrée', 'recette')")
            total = cursor.fetchone()[0]
            return total
        except Exception as e:
            print(f"Error calculating revenue: {e}")
            return 0
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def hide(self):
        self.frame.pack_forget()
    
    def ouvrir_tiroir(self):
        """Open cash drawer"""
        from tkinter import messagebox
        from datetime import datetime
        
        if messagebox.askyesno("Ouvrir Tiroir", "Ouvrir le tiroir-caisse?", parent=self.master):
            conn = None
            try:
                # Log drawer opening
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Create drawer_log table if not exists
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS drawer_log (
                        id INTEGER PRIMARY KEY,
                        timestamp TEXT,
                        user TEXT,
                        reason TEXT
                    )
                """)
                
                cursor.execute("""
                    INSERT INTO drawer_log (timestamp, user, reason)
                    VALUES (?, ?, ?)
                """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), self.username or "ADMIN", "Manual open"))
                
                conn.commit()
                
                messagebox.showinfo("Succès", "Tiroir ouvert!\n\nOuverture enregistrée dans le journal.", parent=self.master)
                # TODO: Send hardware command to actually open drawer
                
            except Exception as e:
                if conn is not None:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                messagebox.showerror("Erreur", f"Erreur lors de l'ouverture: {e}", parent=self.master)
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
    

    
    def modifier_vente(self):
        """Open sales edit dialog"""
        from gestion_ventes_operations import ModifierVenteWindow
        ModifierVenteWindow(self.master)
    
    def supprimer_vente(self):
        """Open sales delete dialog"""
        from gestion_ventes_operations import SupprimerVenteWindow
        SupprimerVenteWindow(self.master)
    
    def manage_marques(self):
        """Manage brands"""
        from article_management import ManageMarquesWindow
        ManageMarquesWindow(self.master)
    
    def manage_familles(self):
        """Manage product families/categories"""
        from article_management import ManageFamillesWindow
        ManageFamillesWindow(self.master)
    
    def manage_rayons(self):
        """Manage departments/sections"""
        from article_management import ManageRayonsWindow
        ManageRayonsWindow(self.master)
    
    def manage_promotions(self):
        """Manage promotions and discounts"""
        from promotions_management import ManagePromotionsWindow
        ManagePromotionsWindow(self.master)
    
    def manage_clients(self):
        """Manage client list"""
        from client_management import ManageClientsWindow
        ManageClientsWindow(self.master)
    
    def add_client(self):
        """Add new client"""
        from client_management import AddClientWindow
        AddClientWindow(self.master)
    
    def clients_ventes_report(self):
        """Sales by client report"""
        from client_management import ClientsVentesReport
        ClientsVentesReport(self.master)
    
    def manage_referrals(self):
        """Manage referral system"""
        from client_management import ManageReferralsWindow
        ManageReferralsWindow(self.master)
    
    def manage_loyalty(self):
        """Manage loyalty cards"""
        from client_management import ManageLoyaltyWindow
        ManageLoyaltyWindow(self.master)
    
    def loyalty_settings(self):
        """Loyalty card settings"""
        from client_management import LoyaltySettingsWindow
        LoyaltySettingsWindow(self.master)
    
    def manage_traites(self):
        """Manage payment terms"""
        from client_management import ManageTraitesWindow
        ManageTraitesWindow(self.master)
    
    def overdue_credits(self):
        """Show overdue credits"""
        from client_management import OverdueCreditsWindow
        OverdueCreditsWindow(self.master)
    
    def print_price_tags(self):
        """Print price tags"""
        from settings_features import PrintPriceTagsWindow
        PrintPriceTagsWindow(self.master)
    
    def manage_packs(self):
        """Manage product packs"""
        from settings_features import ManagePacksWindow
        ManagePacksWindow(self.master)
    
    def ticket_settings(self):
        """Receipt settings"""
        from settings_features import TicketSettingsWindow
        TicketSettingsWindow(self.master)
    
    def day_end_closing(self):
        """Day-end closing"""
        from settings_features import DayEndClosingWindow
        DayEndClosingWindow(self.master)
    
    def system_settings(self):
        """System settings"""
        from settings_features import SystemSettingsWindow
        SystemSettingsWindow(self.master)
    
    def print_settings(self):
        """Print settings"""
        from settings_features import PrintSettingsWindow
        PrintSettingsWindow(self.master)
    
    def email_journal(self):
        """Email journal"""
        from settings_features import EmailJournalWindow
        EmailJournalWindow(self.master)
    
    # Employee management removed - Omar works alone
    
    def data_deletion(self):
        """Data deletion tools"""
        from settings_features import DataDeletionWindow
        DataDeletionWindow(self.master)
    
    # Sales Documents
    def manage_devis(self):
        """Manage quotes"""
        from sales_documents import DevisWindow
        DevisWindow(self.master)
    
    def manage_sales_orders(self):
        """Manage sales orders"""
        from sales_documents import SalesOrdersWindow
        SalesOrdersWindow(self.master)
    
    def manage_delivery_notes(self):
        """Manage delivery notes"""
        from sales_documents import DeliveryNotesWindow
        DeliveryNotesWindow(self.master)
    
    def manage_invoices(self):
        """Manage invoices"""
        from sales_documents import InvoicesWindow
        InvoicesWindow(self.master)
    

    
    # Navigation fixes - Real implementations
    def open_profile(self):
        """Open user profile"""
        from navigation_fixes import UserProfileWindow
        UserProfileWindow(self.master, username=self.username)
    
    def open_tax_certificates(self):
        """Open tax certificates"""
        from navigation_fixes import TaxCertificateWindow
        TaxCertificateWindow(self.master)
    
    # Size grids and colors removed - not relevant for supermarket
    
    def open_print_utilities(self):
        """Open print utilities"""
        from navigation_fixes import PrintUtilitiesWindow
        PrintUtilitiesWindow(self.master)
    
    def open_vat_report(self):
        """Monthly VAT Declaration Report"""
        from vat_report_view import VATReportView
        top = tk.Toplevel(self.master)
        top.title("Déclaration Mensuelle de TVA")
        top.geometry("1200x800")
        VATReportView(top)

    def open_daily_journal(self):
        """Daily General Ledger"""
        from daily_journal_view import DailyLegalJournalView
        top = tk.Toplevel(self.master)
        top.title("Journal Comptable Quotidien")
        top.geometry("1100x750")
        DailyLegalJournalView(top)

    def open_journal_ventes(self):
        """Standard Sales Journal Ledger"""
        from sales_archive_view import SalesArchiveView
        top = tk.Toplevel(self.master)
        top.title("Journal des Ventes")
        top.geometry("1300x800")
        SalesArchiveView(top)

    # HR and Loyalty/CRM removed - Omar works alone, no loyalty program needed

    def open_profit_loss(self):
        """Profit and Loss Statement"""
        from profit_loss_view import ProfitLossView
        top = tk.Toplevel(self.master)
        top.title("Analyse de Rentabilité")
        top.geometry("1100x800")
        ProfitLossView(top)

    def open_purchase_archive(self):
        """Master Purchase Ledger"""
        from purchase_archive_view import PurchaseArchiveView
        top = tk.Toplevel(self.master)
        top.title("Grand Livre des Achats")
        top.geometry("1300x800")
        PurchaseArchiveView(top)

    # Check deposit slips removed - cash-based small business

    def open_debt_recovery(self):
        """Debt Recovery/Collection Management"""
        from debt_recovery_view import DebtRecoveryView
        top = tk.Toplevel(self.master)
        top.title("Suivi du Recouvrement Clients")
        top.geometry("1100x800")
        DebtRecoveryView(top)

    def open_company_setup(self):
        """Company Identity Setup"""
        from company_setup_view import CompanyIdentityView
        top = tk.Toplevel(self.master)
        top.title("Configuration Identité Entreprise")
        top.geometry("1000x850")
        CompanyIdentityView(top)

    def open_unified_ledger(self):
        """Unified Money Flow Ledger"""
        from unified_financial_view import UnifiedFinancialLedger
        top = tk.Toplevel(self.master)
        top.title("Journal Lumineux des Flux Financiers")
        top.geometry("1400x850")
        UnifiedFinancialLedger(top)

    def open_account_statement(self):
        """Account Statement (Extrait de Compte)"""
        from account_statement_view import AccountStatementView
        top = tk.Toplevel(self.master)
        top.title("Extraits de Compte & Règlements")
        top.geometry("1200x850")
        AccountStatementView(top)



    def open_button_families(self):
        """Open button families"""
        from navigation_fixes import ButtonFamiliesWindow
        ButtonFamiliesWindow(self.master)
    
    # All remaining placeholder features
    def add_all_placeholder_methods(self):
        """Returns available placeholder window classes without broken imports."""
        import feature_placeholders
        return feature_placeholders

