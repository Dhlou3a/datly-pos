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
    def __init__(self, master, navigate_callback):
        self.master = master
        self.navigate_callback = navigate_callback
        self.frame = tk.Frame(master, bg="#ecf0f1")
        
        self.create_layout()
    
    def create_layout(self):
        # Clear frame just in case
        for widget in self.frame.winfo_children():
            widget.destroy()

        # === MAIN CONTENT AREA ===
        self.main_container = tk.Frame(self.frame, bg="#f8f9fa")
        self.main_container.pack(fill="both", expand=True)

        # === RIGHT NOTIFICATION PANEL ===
        self.right_panel = tk.Frame(self.main_container, bg="#fff5f5", width=180)
        self.right_panel.pack(side="right", fill="y")
        self.right_panel.pack_propagate(False)
        
        notif_header = tk.Frame(self.right_panel, bg="#f5f6fa", height=40, cursor="hand2")
        notif_header.pack(fill="x")
        notif_header.pack_propagate(False)
        
        notif_lbl = tk.Label(notif_header, text="🔔 Notifications", font=("Segoe UI", 10, "bold"),
                 bg="#f5f6fa", fg="#2c3e50", cursor="hand2")
        notif_lbl.pack(side="left", padx=10, pady=8)
        
        # Link header to notification center
        notif_header.bind("<Button-1>", lambda e: self.open_notification_center())
        notif_lbl.bind("<Button-1>", lambda e: self.open_notification_center())
        
        self.notif_list = tk.Frame(self.right_panel, bg="#fff5f5")
        self.notif_list.pack(fill="both", expand=True, padx=8, pady=10)
        
        self.refresh_notifications()

        # Main Workspace Area
        main_area = tk.Frame(self.main_container, bg="#f8f9fa")
        main_area.pack(side="left", fill="both", expand=True)

        # === TOP BAR ===
        top_bar = tk.Frame(main_area, bg="white", height=60)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)
        
        # Center Logo/Title in top bar
        tk.Label(top_bar, text="DATLY SUPERMARKET", font=("Segoe UI", 16, "bold"), 
                 bg="white", fg="#2c3e50").place(relx=0.5, rely=0.5, anchor="center")
        
        self.time_label = tk.Label(top_bar, text="", font=("Segoe UI", 11),
                                   bg="white", fg="#7f8c8d")
        self.time_label.pack(side="right", padx=25)
        self.update_time()
        
        # === CONTENT AREA ===
        content_frame = tk.Frame(main_area, bg="#ecf0f1")
        content_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # === NAVIGATION TILES ===
        tiles_container = tk.Frame(content_frame, bg="#ecf0f1")
        tiles_container.place(relx=0.5, rely=0.5, anchor="center")
        
        # Fetch Dashboard Numbers
        from treasury_stats import get_treasury_stats
        stats = get_treasury_stats()
        with open("debug_stats.txt", "w") as f:
            f.write(str(stats))

        tiles_data = [
            ("ACHAT", "🛒", "#ffffff", 0, 1, 1, f"{stats['achat_total']:,.0f}"),
            ("ARTICLES", "📦", "#ffffff", 1, 0, 1, None),
            ("STOCK", "📉", "#ffffff", 1, 2, 1, f"{stats['stock_value']:,.0f}"),
            ("CAISSE / VENDRE", "💳", "#ffffff", 2, 0, 1, f"{stats['vente_total']:,.0f}"),
            ("DÉPENSES", "💸", "#ffffff", 2, 2, 1, f"{stats['depense_total']:,.0f}"),
            ("TRÉSORERIE", "🏦", "#ffffff", 3, 1, 1, f"{stats['caisse_balance']:,.0f}"),
        ]
        
        # Add Custom Tiles from Hooks
        try:
            custom_tiles = custom_hooks.get_custom_tiles()
            tiles_data.extend(custom_tiles)
        except:
            pass
        
        for text, icon, color, row, col, colspan, val in tiles_data:
            command = None
            if "CAISSE" in text: command = self.open_caisse
            elif "STOCK" in text: command = self.open_stock
            elif "ARTICLES" in text: command = self.open_articles
            elif "DÉPENSES" in text: command = self.open_depenses
            elif "TRÉSORERIE" in text: command = self.open_tresorerie
            elif "ACHAT" in text: command = self.open_gestion_achats
            
            self.create_tile(tiles_container, text, icon, color, row, col, 220, 130, command, value=val)
        
        logo_frame = tk.Frame(tiles_container, bg="white", width=220, height=130, bd=0)
        logo_frame.grid(row=1, column=1, rowspan=2, padx=12, pady=12)
        logo_frame.grid_propagate(False)
        
        logo_inner = tk.Frame(logo_frame, bg="#3498db", width=70, height=70)
        logo_inner.place(relx=0.5, rely=0.4, anchor="center")
        tk.Label(logo_inner, text="D", font=("Segoe UI", 28, "bold"), bg="#3498db", fg="white").place(relx=0.5, rely=0.5, anchor="center")
        
        tk.Label(logo_frame, text="DATLY SUPERMARKET", font=("Segoe UI", 12, "bold"), bg="white", fg="#101820").place(relx=0.5, rely=0.75, anchor="center")
        tk.Label(logo_frame, text="Système de Gestion", font=("Segoe UI", 7), bg="white", fg="#95a5a6").place(relx=0.5, rely=0.88, anchor="center")
        
        # === BOTTOM STATUS BAR ===
        bottom_bar = tk.Frame(self.frame, bg="white", height=35)
        bottom_bar.pack(side="bottom", fill="x")
        bottom_bar.pack_propagate(False)
        
        tk.Label(bottom_bar, text="DATLY SUPERMARKET", font=("Segoe UI", 10, "bold"), bg="white", fg="#7f8c8d").pack(side="right", padx=20, pady=8)
        
        # Calculate real total revenue
        total_revenue = stats.get('vente_total', 0)
        tk.Label(bottom_bar, text=f"💰 {total_revenue:,.3f}", font=("Segoe UI", 11, "bold"), bg="white", fg="#27ae60").pack(side="right", padx=20, pady=8)


    def create_tile(self, parent, text, icon, color, row, col, width, height, command, value=None):
        # Modern White Tiles with Border
        tile = tk.Frame(parent, bg="white", width=width, height=height, cursor="hand2",
                        highlightbackground="#ecf0f1", highlightthickness=1)
        tile.grid(row=row, column=col, padx=12, pady=12)
        tile.grid_propagate(False)
        
        content = tk.Frame(tile, bg="white")
        content.place(relx=0.5, rely=0.5, anchor="center")
        
        icon_lbl = tk.Label(content, text=icon, font=("Segoe UI", 28), bg="white", fg="#2980b9")
        icon_lbl.pack()
        
        val_lbl = None
        if value:
            val_lbl = tk.Label(content, text=value, font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50")
            val_lbl.pack()

        text_lbl = tk.Label(content, text=text, font=("Segoe UI", 9, "bold"), bg="white", fg="#95a5a6")
        text_lbl.pack(pady=(5, 0))
        
        for widget in [tile, content, icon_lbl, text_lbl] + ([val_lbl] if val_lbl else []):
            if callable(command):
                widget.bind("<Button-1>", lambda e, c=command: c())
            else:
                widget.bind("<Button-1>", lambda e, c=command: self.navigate_callback(c))
            
            widget.bind("<Enter>", lambda e, t=tile, cn=content, i=icon_lbl, tx=text_lbl, vl=val_lbl, c=color: 
                        self.hover_effect(t, cn, i, tx, vl, c, True))
            widget.bind("<Leave>", lambda e, t=tile, cn=content, i=icon_lbl, tx=text_lbl, vl=val_lbl, c=color: 
                        self.hover_effect(t, cn, i, tx, vl, c, False))
    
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
        
    def open_journal_ventes(self):
        GestionVentesWindow(self.master)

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
        top.state("zoomed")
        log_activity("Ouverture Fenêtre", "Ouverture de la Gestion de Stock")
        StockTab(top).show()
        
    def open_caisse(self):
        from caisse import CaisseTab
        top = tk.Toplevel(self.master)
        top.title("Caisse / Vente")
        
        # Always open maximized for best screen usage
        top.state("zoomed")
        log_activity("Ouverture Fenêtre", "Ouverture de la Caisse / Vente")
        CaisseTab(top).show()
        
    def open_articles(self):
        from articles_page import ArticlesTab
        top = tk.Toplevel(self.master)
        top.title("Gestion des Articles")
        top.state("zoomed")
        log_activity("Ouverture Fenêtre", "Ouverture de la Gestion des Articles")
        ArticlesTab(top)

    def open_depenses(self):
        from disbursement_view import DisbursementWindow
        log_activity("Ouverture Fenêtre", "Ouverture de la Gestion des Dépenses")
        DisbursementWindow(self.master)

    def update_time(self):
        now = datetime.now()
        time_str = now.strftime("%H:%M:%S")
        self.time_label.config(text=time_str)
        self.frame.after(1000, self.update_time)
    
    def refresh_notifications(self):
        """Fetch and display real notifications in the sidebar"""
        import sqlite3
        from database import DB_NAME
        
        # Clear existing
        for w in self.notif_list.winfo_children(): w.destroy()
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # 1. Low Stock Alerts
            cursor.execute("SELECT product_name, quantity, seuil FROM stock WHERE quantity <= seuil LIMIT 3")
            low_stock = cursor.fetchall()
            
            for name, qty, seuil in low_stock:
                self.create_notif_item(self.notif_list, "⚠️ Stock Bas", f"{name}: {int(qty)} (Seuil {int(seuil)})", "#e74c3c")
                
            # 2. Recent Expenses
            cursor.execute("SELECT description, amount FROM caisse WHERE type='expense' ORDER BY date DESC LIMIT 2")
            expenses = cursor.fetchall()
            
            for desc, amt in expenses:
                self.create_notif_item(self.notif_list, "💸 Dépense", f"{desc[:20]}: {abs(amt):.2f}", "#3498db")
                
            # 3. Expiry Alerts (Configurable)
            from database import get_setting
            try:
                alert_days = int(get_setting("expiry_alert_days", "30"))
            except:
                alert_days = 30
                
            cursor.execute(f"SELECT product_name, expiry_date FROM stock WHERE expiry_date IS NOT NULL AND expiry_date != '' AND date(expiry_date) BETWEEN date('now') AND date('now', '+{alert_days} days') ORDER BY expiry_date ASC LIMIT 5")
            expiring = cursor.fetchall()
            
            for name, date_str in expiring:
                try:
                    # Calculate days left
                    exp_date = datetime.strptime(date_str, "%Y-%m-%d").date()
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
                
            if not low_stock and not expenses:
                tk.Label(self.notif_list, text="✅ Tout est en ordre", font=("Segoe UI", 9),
                         bg="#fff5f5", fg="#27ae60").pack(pady=20)
                
            conn.close()
        except Exception as e:
            print(f"Error refreshing notifications: {e}")

    def create_notif_item(self, parent, title, text, color):
        frame = tk.Frame(parent, bg="white", highlightbackground="#eee", highlightthickness=1)
        frame.pack(fill="x", pady=3)
        
        tk.Label(frame, text=title, font=("Segoe UI", 8, "bold"), bg="white", fg=color, anchor="w").pack(fill="x", padx=5, pady=(5,0))
        tk.Label(frame, text=text, font=("Segoe UI", 8), bg="white", fg="#7f8c8d", anchor="w").pack(fill="x", padx=5, pady=(0,5))
        
        # Link to notification center
        for w in [frame]:
             w.bind("<Button-1>", lambda e: self.open_notification_center())

    def open_notification_center(self):
        """Open the full NotificationWindow"""
        import sqlite3
        from database import DB_NAME
        from notification_window import NotificationWindow
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Fetch all low stock
            cursor.execute("SELECT product_name, quantity, seuil FROM stock WHERE quantity <= seuil")
            low_stock = cursor.fetchall()
            
            # Fetch recent payments (expenses)
            cursor.execute("SELECT date, description, amount FROM caisse WHERE type='expense' ORDER BY date DESC LIMIT 10")
            payments = cursor.fetchall()
            
            conn.close()
            NotificationWindow(self.master, low_stock, payments)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Impossible d'ouvrir le centre de notifications: {e}", parent=self.master)
    
    def show(self):
        self.frame.pack(fill="both", expand=True)
    
    
    def get_total_revenue(self):
        """Calculate total revenue from sales transactions"""
        try:
            import sqlite3
            from database import DB_NAME
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            # Sum all sales from caisse transactions
            cursor.execute("SELECT IFNULL(SUM(amount), 0) FROM caisse WHERE type='IN'")
            total = cursor.fetchone()[0]
            conn.close()
            return total
        except Exception as e:
            print(f"Error calculating revenue: {e}")
            return 0
    
    def hide(self):
        self.frame.pack_forget()
    
    def ouvrir_tiroir(self):
        """Open cash drawer"""
        from tkinter import messagebox
        import sqlite3
        from database import DB_NAME
        from datetime import datetime
        
        if messagebox.askyesno("Ouvrir Tiroir", "Ouvrir le tiroir-caisse?", parent=self.master):
            try:
                # Log drawer opening
                conn = sqlite3.connect(DB_NAME)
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
                """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "ADMIN", "Manual open"))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", "Tiroir ouvert!\n\nOuverture enregistrée dans le journal.", parent=self.master)
                # TODO: Send hardware command to actually open drawer
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'ouverture: {e}", parent=self.master)
    

    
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
        UserProfileWindow(self.master)
    
    def open_tax_certificates(self):
        """Open tax certificates"""
        from navigation_fixes import TaxCertificateWindow
        TaxCertificateWindow(self.master)
    
    def open_offre_prix(self):
        """Open price offers"""
        from navigation_fixes import PriceOffersWindow
        PriceOffersWindow(self.master)
    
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
        """This method contains all placeholder imports"""
        from feature_placeholders import (
            PurchaseCommandesWindow, BonReceptionWindow, BonRetourFournisseurWindow,
            FactureFournisseurWindow, AvoirFournisseurWindow, StatistiquesPurchaseWindow,
            ReglementsFournisseursWindow, ReglementClientsWindow, StatistiquesVentesWindow,
            RapportVentesWindow, RapportStockWindow, RapportAchatsWindow, RapportTresorerieWindow,
            GrilleTaillesWindow, CouleursWindow, ImpressionsWindow, ProfileWindow,
            CertificatRetenue, ChequesClientsWindow, AlertesChequesWindow,
            DocRemiseChequesWindow, FraisBancairesWindow, ArchiveChequesWindow,
            EncoursFournisseursWindow, ChequesGarantieWindow, BalanceWindow,
            FichesCompensationWindow, ArchiveEncours, ArticleACommanderWindow,
            RecapitulatifAchatWindow, TaxeReportsWindow, TransfertStockWindow,
            AjustementStockWindow, ValorisationStockWindow
        )

