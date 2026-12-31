"""
Feature Configuration for Datly
Enable/disable features based on business needs
"""

# ============================================
# FEATURE FLAGS
# Set to True to enable, False to hide
# ============================================

FEATURES = {
    # Stock Management Features
    "article_vrac": False,  # Bulk items (sold by weight/volume)
    "stock_par_depots": False,  # Stock by multiple warehouses (disabled - single store)
    "stock_tous_depots": False,  # View all warehouses stock (disabled - single store)
    "stock_par_ns": True,  # Stock by serial number
    "stock_par_facture": True,  # Stock by invoice
    "stock_a_date": True,  # Stock at specific date
    
    # Inventory Features
    "saisie_inventaire": True,  # Inventory entry
    "liste_inventaires": True,  # Inventory list
    "reconciliation": True,  # Inventory reconciliation
    
    # Documents Features
    "bon_sortie": True,  # Exit voucher
    "bon_retour": True,  # Return voucher
    "bon_chargement": True,  # Loading voucher
    "pertes": True,  # Losses
    "correction_manuelle": True,  # Manual correction
    
    # Operations Features
    "etiquettes": True,  # Labels/Tags
    "stock_alerte": True,  # Stock alerts
    "rapport_mouvements": True,  # Stock movements report
    
    # Reports
    "etat_stock_tax": True,  # Stock by tax rate
    
    # UI Customization
    "simplified_ui": True,  # Focus on essential tools for small business
    
    # Future Features (placeholder for expansion)
    "multi_depot_advanced": False,  # Advanced multi-warehouse
    "lot_tracking": False,  # Lot/Batch tracking
    "expiry_management": False,  # Expiry date management
}

def is_feature_enabled(feature_name):
    """Check if a feature is enabled"""
    return FEATURES.get(feature_name, False)

def get_enabled_features():
    """Get list of all enabled features"""
    return [name for name, enabled in FEATURES.items() if enabled]

def get_disabled_features():
    """Get list of all disabled features"""
    return [name for name, enabled in FEATURES.items() if not enabled]
