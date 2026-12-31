"""
Role-Based Permissions System
Define what each role can access in the application
"""

# Permission definitions for each role
ROLE_PERMISSIONS = {
    "Admin": {
        "can_access": "ALL",  # Admin can access everything
        "menu_sections": [
            "Raccourci",
            "Opérations Caisse", 
            "Articles",
            "Clients",
            "Ventes",
            "Paramètre"
        ],
        "can_manage_employees": True,
        "can_view_reports": True,
        "can_manage_settings": True,
        "can_delete_sales": True,
        "can_view_treasury": True
    },
    
    "Manager": {
        "can_access": "MOST",
        "menu_sections": [
            "Raccourci",
            "Opérations Caisse",
            "Articles",
            "Clients",
            "Ventes"
        ],
        "can_manage_employees": False,
        "can_view_reports": True,
        "can_manage_settings": False,
        "can_delete_sales": True,
        "can_view_treasury": True
    },
    
    "Cashier": {
        "can_access": "LIMITED",
        "menu_sections": [
            "Raccourci"  # Only shortcuts: Caisse, Stock view
        ],
        "allowed_shortcuts": [
            "Caisse / Vente",
            "Stock",
            "Clients"
        ],
        "can_manage_employees": False,
        "can_view_reports": False,
        "can_manage_settings": False,
        "can_delete_sales": False,
        "can_view_treasury": False
    },
    
    "Stock Manager": {
        "can_access": "STOCK_ONLY",
        "menu_sections": [
            "Raccourci",
            "Articles"
        ],
        "allowed_shortcuts": [
            "Stock",
            "Gestion d'achats"
        ],
        "can_manage_employees": False,
        "can_view_reports": False,
        "can_manage_settings": False,
        "can_delete_sales": False,
        "can_view_treasury": False
    }
}


def get_permissions(role):
    """Get permissions for a specific role"""
    return ROLE_PERMISSIONS.get(role, ROLE_PERMISSIONS["Cashier"])


def can_access_section(role, section_name):
    """Check if role can access a menu section"""
    perms = get_permissions(role)
    return section_name in perms.get("menu_sections", [])


def can_access_shortcut(role, shortcut_name):
    """Check if role can access a specific shortcut"""
    perms = get_permissions(role)
    
    # Admin and Manager can access all shortcuts
    if role in ["Admin", "Manager"]:
        return True
    
    # Others check allowed list
    allowed = perms.get("allowed_shortcuts", [])
    return shortcut_name in allowed


def can_perform_action(role, action):
    """Check if role can perform specific action"""
    perms = get_permissions(role)
    return perms.get(action, False)


def get_role_description(role):
    """Get human-readable description of role permissions"""
    perms = get_permissions(role)
    
    descriptions = {
        "Admin": "Accès complet à toutes les fonctionnalités",
        "Manager": "Accès à la plupart des fonctionnalités sauf gestion des employés",
        "Cashier": "Accès limité: Ventes, Stock (lecture seule), Clients",
        "Stock Manager": "Accès: Stock et Achats uniquement"
    }
    
    return descriptions.get(role, "Rôle inconnu")
