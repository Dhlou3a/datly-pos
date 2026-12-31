import sys
import os
from os.path import dirname, join, abspath

# Ensures the app finds all modules when running as an APK
PROJECT_ROOT = abspath(dirname(__file__))
sys.path.append(PROJECT_ROOT)
sys.path.append(join(PROJECT_ROOT, 'screens'))

# Professional Hardware Initialization (SUNMI Printer/Scanner)
os.environ['KIVY_NO_CONSOLELOG'] = '1'

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition

# ── CORE MODULES ──────────────────────────────────────────
from login     import LoginScreen
from dashboard import DashboardScreen
from caisse    import CaisseScreen
from stock     import StockScreen
from articles  import ArticlesScreen
from tresorerie import TresorerieScreen
from depenses  import DepensesScreen
from achat     import AchatScreen

# ── EXTRA MODULES (8 additional screens) ──────────────────
from extra_screens import (
    VentesScreen, ClientsScreen, EmployesScreen, ChequesScreen,
    RapportsScreen, CaisseLedgerScreen, ClotureScreen, ProfitPerteScreen,
)
from extra_screens2 import (
    ReconciliationScreen, DepotsScreen, EncoursScreen,
    ArchiveVentesScreen, ParametresScreen, HRScreen, TaxesScreen,
)
from extra_screens3 import (
    FideliteScreen, RetenueScreen, JournalComptableScreen, AlertesStockScreen,
    EtiquettesScreen, CreditClientsScreen, PromotionsScreen, AchatStatsScreen,
)
from extra_screens4 import (
    BonCommandeScreen, BonReceptionScreen, FactureAchatScreen, AvoirFournisseurScreen,
    MouvementsStockScreen, ExtraitFournisseurScreen, TransfertStockScreen,
)
from extra_screens5 import (
    SortieCaisseScreen, RepairScreen, EtiquettesStockScreen, StatsArticlesScreen,
    SerialNumberScreen, BonRetourScreen, ExtraitCompteScreen, AuditCaisseScreen,
)
from extra_screens6 import (
    OffrePrixScreen, BonChargementScreen, StockAdjustmentScreen,
    InventoryReconScreen, PackManagementScreen, InternalConsumptionScreen, InterDepotTransferScreen,
)
from extra_screens7 import (
    DepotDashboardScreen, DepotFinancialScreen, DepotPricingScreen, DepotSalesScreen,
    DisbursementScreen, StockHistoryScreen, StockMovementsReportScreen, StockTaxReportScreen,
)
from extra_screens8 import (
    AccountingPaymentScreen, AccountsPayableScreen, ArchiveDocumentsScreen, ClientCreditStatusScreen,
    DebtRecoveryScreen, DepositContractScreen, OrdrePaiementScreen,
)
from extra_screens9 import (
    UnifiedFinancialLedgerScreen, WithholdingTaxScreen, VATReportScreen, HRManagementScreen,
    RepairManagementScreen, LoyaltyManagementScreen, PromotionsManagementScreen,
)
from extra_screens10 import (
    TradeInManagementScreen, DailyClosingScreen, DailyLegalJournalScreen,
    PendingArrivalsScreen, PendingLoadingsScreen, PackingListScreen,
)
from extra_screens11 import (
    SystemAuditScreen, PermissionsManagementScreen, StockLabelsScreen,
)
from extra_screens12 import (
    CompanySetupScreen, LicenseActivationScreen, UserManagementScreen,
    BackupRestoreScreen, AuditLogScreen,
)
from extra_screens13 import (
    PurchaseArchiveScreen, PurchaseStatsScreen, ReceptionHistoryScreen,
    StockBulkScreen, StockByInvoiceScreen, StockLossScreen,
)
from extra_screens14 import (
    PurchaseDocumentScreen, PurchaseTrackingScreen, ReconciliationReportScreen,
    SalesArchiveScreen, PurchaseCreditNoteScreen, PurchaseOrderScreen,
)
from extra_screens15 import (
    StockTransferWizardScreen, StockAdjustmentWizardScreen, SupplierStatementScreen,
    StockAlertsScreen, StockDocumentsCenterScreen, StockTransferReportScreen,
)
from extra_screens16 import (
    AccountStatementScreen, CheckDepositScreen, CreditManagementScreen,
    ProcurementPlanningScreen, ArticleOptionsScreen, ReclamationClientScreen,
)

class MasterApp(App):
    def build(self):
        sm = ScreenManager(transition=NoTransition())

        # 1. Authentication
        sm.add_widget(LoginScreen(name='login'))

        # 2. Home
        sm.add_widget(DashboardScreen(name='dashboard'))

        # 3. Core Business Modules
        sm.add_widget(CaisseScreen(name='caisse'))
        sm.add_widget(StockScreen(name='stock'))
        sm.add_widget(ArticlesScreen(name='articles'))
        sm.add_widget(TresorerieScreen(name='tresorerie'))
        sm.add_widget(DepensesScreen(name='depenses'))
        sm.add_widget(AchatScreen(name='achat'))

        # 4. Extended Modules
        sm.add_widget(VentesScreen(name='ventes'))
        sm.add_widget(ClientsScreen(name='clients'))
        sm.add_widget(EmployesScreen(name='employes'))
        sm.add_widget(ChequesScreen(name='cheques'))
        sm.add_widget(RapportsScreen(name='rapports'))
        sm.add_widget(CaisseLedgerScreen(name='caisse_ledger'))
        sm.add_widget(ClotureScreen(name='cloture'))
        sm.add_widget(ProfitPerteScreen(name='profit_perte'))

        # 5. Batch 2 — Extra Modules
        sm.add_widget(ReconciliationScreen(name='reconciliation'))
        sm.add_widget(DepotsScreen(name='depots'))
        sm.add_widget(EncoursScreen(name='encours'))
        sm.add_widget(ArchiveVentesScreen(name='archive_ventes'))
        sm.add_widget(ParametresScreen(name='parametres'))
        sm.add_widget(HRScreen(name='hr'))
        sm.add_widget(TaxesScreen(name='taxes'))

        # 6. Batch 3
        sm.add_widget(FideliteScreen(name='fidelite'))
        sm.add_widget(RetenueScreen(name='retenue'))
        sm.add_widget(JournalComptableScreen(name='journal_comptable'))
        sm.add_widget(AlertesStockScreen(name='alertes_stock'))
        sm.add_widget(EtiquettesScreen(name='etiquettes'))
        sm.add_widget(CreditClientsScreen(name='credit_clients'))
        sm.add_widget(PromotionsScreen(name='promotions'))
        sm.add_widget(AchatStatsScreen(name='achat_stats'))

        # 7. Batch 4 — Purchase & Stock Documents
        sm.add_widget(BonCommandeScreen(name='bon_commande'))
        sm.add_widget(BonReceptionScreen(name='bon_reception'))
        sm.add_widget(FactureAchatScreen(name='facture_achat'))
        sm.add_widget(AvoirFournisseurScreen(name='avoir_fournisseur'))
        sm.add_widget(MouvementsStockScreen(name='mouvements_stock'))
        sm.add_widget(ExtraitFournisseurScreen(name='extrait_fournisseur'))
        sm.add_widget(TransfertStockScreen(name='transfert_stock'))

        # 8. Batch 5 — Professional Operations
        sm.add_widget(SortieCaisseScreen(name='sortie_caisse'))
        sm.add_widget(RepairScreen(name='repair'))
        sm.add_widget(EtiquettesStockScreen(name='etiquettes_stock'))
        sm.add_widget(StatsArticlesScreen(name='stats_articles'))
        sm.add_widget(SerialNumberScreen(name='serial_number'))
        sm.add_widget(BonRetourScreen(name='bon_retour'))
        sm.add_widget(ExtraitCompteScreen(name='extrait_compte'))
        sm.add_widget(AuditCaisseScreen(name='audit_caisse'))

        # Batch 6
        sm.add_widget(OffrePrixScreen(name='offre_prix'))
        sm.add_widget(BonChargementScreen(name='bon_chargement'))
        sm.add_widget(StockAdjustmentScreen(name='stock_adjustment'))
        sm.add_widget(InventoryReconScreen(name='inventory_recon'))
        sm.add_widget(PackManagementScreen(name='pack_management'))
        sm.add_widget(InternalConsumptionScreen(name='internal_consumption'))
        sm.add_widget(InterDepotTransferScreen(name='inter_depot_transfer'))

        # Batch 7
        sm.add_widget(DepotDashboardScreen(name='depot_dashboard'))
        sm.add_widget(DepotFinancialScreen(name='depot_financial'))
        sm.add_widget(DepotPricingScreen(name='depot_pricing'))
        sm.add_widget(DepotSalesScreen(name='depot_sales'))
        sm.add_widget(DisbursementScreen(name='disbursement'))
        sm.add_widget(StockHistoryScreen(name='stock_history'))
        sm.add_widget(StockMovementsReportScreen(name='stock_movements_report'))
        sm.add_widget(StockTaxReportScreen(name='stock_tax_report'))

        # Batch 8
        sm.add_widget(AccountingPaymentScreen(name='accounting_payment'))
        sm.add_widget(AccountsPayableScreen(name='accounts_payable'))
        sm.add_widget(ArchiveDocumentsScreen(name='archive_documents'))
        sm.add_widget(ClientCreditStatusScreen(name='client_credit_status'))
        sm.add_widget(DebtRecoveryScreen(name='debt_recovery'))
        sm.add_widget(DepositContractScreen(name='deposit_contract'))
        sm.add_widget(OrdrePaiementScreen(name='ordre_paiement'))

        # Batch 9
        sm.add_widget(UnifiedFinancialLedgerScreen(name='unified_financial_ledger'))
        sm.add_widget(WithholdingTaxScreen(name='withholding_tax'))
        sm.add_widget(VATReportScreen(name='vat_report'))
        sm.add_widget(HRManagementScreen(name='hr_management'))
        sm.add_widget(RepairManagementScreen(name='repair_management'))
        sm.add_widget(LoyaltyManagementScreen(name='loyalty_management'))
        sm.add_widget(PromotionsManagementScreen(name='promotions_management'))

        # Batch 10
        sm.add_widget(TradeInManagementScreen(name='trade_in_management'))
        sm.add_widget(DailyClosingScreen(name='daily_closing'))
        sm.add_widget(DailyLegalJournalScreen(name='daily_legal_journal'))
        sm.add_widget(PendingArrivalsScreen(name='pending_arrivals'))
        sm.add_widget(PendingLoadingsScreen(name='pending_loadings'))
        sm.add_widget(PackingListScreen(name='packing_list'))

        # Batch 11
        sm.add_widget(SystemAuditScreen(name='system_audit'))
        sm.add_widget(PermissionsManagementScreen(name='permissions_management'))
        sm.add_widget(StockLabelsScreen(name='stock_labels'))

        # Batch 12
        sm.add_widget(CompanySetupScreen(name='company_setup'))
        sm.add_widget(LicenseActivationScreen(name='license_activation'))
        sm.add_widget(UserManagementScreen(name='user_management'))
        sm.add_widget(BackupRestoreScreen(name='backup_restore'))
        sm.add_widget(AuditLogScreen(name='audit_log'))

        # Batch 13
        sm.add_widget(PurchaseArchiveScreen(name='purchase_archive'))
        sm.add_widget(PurchaseStatsScreen(name='purchase_stats'))
        sm.add_widget(ReceptionHistoryScreen(name='reception_history'))
        sm.add_widget(StockBulkScreen(name='stock_bulk'))
        sm.add_widget(StockByInvoiceScreen(name='stock_by_invoice'))
        sm.add_widget(StockLossScreen(name='stock_loss'))

        # Batch 14
        sm.add_widget(PurchaseDocumentScreen(name='purchase_document'))
        sm.add_widget(PurchaseTrackingScreen(name='purchase_tracking'))
        sm.add_widget(ReconciliationReportScreen(name='reconciliation_report'))
        sm.add_widget(SalesArchiveScreen(name='sales_archive'))
        sm.add_widget(PurchaseCreditNoteScreen(name='purchase_credit_note'))
        sm.add_widget(PurchaseOrderScreen(name='purchase_order'))

        # Batch 15
        sm.add_widget(StockTransferWizardScreen(name='stock_transfer_wizard'))
        sm.add_widget(StockAdjustmentWizardScreen(name='stock_adjustment_wizard'))
        sm.add_widget(SupplierStatementScreen(name='supplier_statement'))
        sm.add_widget(StockAlertsScreen(name='stock_alerts'))
        sm.add_widget(StockDocumentsCenterScreen(name='stock_documents_center'))
        sm.add_widget(StockTransferReportScreen(name='stock_transfer_report'))

        # Batch 16 - Final Cleanup & Integrity
        sm.add_widget(AccountStatementScreen(name='account_statement'))
        sm.add_widget(CheckDepositScreen(name='check_deposit'))
        sm.add_widget(CreditManagementScreen(name='credit_management'))
        sm.add_widget(ProcurementPlanningScreen(name='procurement_planning'))
        sm.add_widget(ArticleOptionsScreen(name='article_options'))
        sm.add_widget(ReclamationClientScreen(name='reclamation_client'))
        
        # Start at login
        sm.current = 'login'
        return sm

if __name__ == '__main__':
    from kivy.config import Config
    Config.set('graphics', 'width', '1920')
    Config.set('graphics', 'height', '1080')
    MasterApp().run()
