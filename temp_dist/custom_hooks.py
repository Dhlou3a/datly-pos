"""
Custom Hooks System for Datly Supermarket
This allows adding client-specific features without modifying the core files.
"""

def on_app_startup(main_app):
    """Called when the main application initializes."""
    pass

def get_custom_tiles():
    """Returns a list of custom tiles for the homepage."""
    # Format: (Title, Icon, Color, Row, Col, ColSpan, ValueText)
    return []

def get_custom_menu_items():
    """Returns a list of custom actions for the sidebar or menus."""
    return []
