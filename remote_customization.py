"""
Remote Customization System
Allows you to customize client apps remotely via configuration file
"""
import json
import os
import platform

def get_config_path():
    """Get the configuration file path"""
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        config_dir = os.path.join(appdata, 'Datly')
    else:
        home = os.path.expanduser('~')
        config_dir = os.path.join(home, '.datly')
    
    os.makedirs(config_dir, exist_ok=True)
    return os.path.join(config_dir, 'custom_config.json')

def load_custom_config():
    """Load custom configuration for this installation"""
    config_path = get_config_path()
    
    # Default configuration
    default_config = {
        "theme": {
            "primary_color": "#2E7D32",  # Green
            "secondary_color": "#1976D2",  # Blue
            "accent_color": "#F57C00",  # Orange
            "button_bg": "#4CAF50",
            "button_fg": "white",
            "button_hover": "#45a049"
        },
        "ui": {
            "show_logo": True,
            "company_name": "Datly",
            "window_title": "Datly - Gestion Commerciale"
        },
        "features": {
            "enable_cloud_sync": False,
            "enable_reports": True,
            "enable_inventory": True
        }
    }
    
    # Load custom config if exists
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                custom_config = json.load(f)
                # Merge with defaults
                default_config.update(custom_config)
        except Exception:
            pass
    
    return default_config

def save_custom_config(config):
    """Save custom configuration"""
    config_path = get_config_path()
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)

def apply_custom_theme(widget, config=None):
    """Apply custom theme to a widget"""
    if config is None:
        config = load_custom_config()
    
    theme = config.get('theme', {})
    
    try:
        # Apply custom colors if widget supports it
        if hasattr(widget, 'configure'):
            widget.configure(
                bg=theme.get('button_bg', '#4CAF50'),
                fg=theme.get('button_fg', 'white')
            )
    except Exception:
        pass

# Example: How you can customize remotely
# 1. Create a custom_config.json file
# 2. Send it to client via WhatsApp/Email
# 3. Client places it in C:\Users\[Username]\AppData\Roaming\Datly\
# 4. App automatically loads the custom settings

if __name__ == "__main__":
    # Example: Create a custom config for Ghazi
    ghazi_config = {
        "theme": {
            "primary_color": "#D32F2F",  # Red (as requested)
            "button_bg": "#F44336",  # Red buttons
            "button_fg": "white",
            "button_hover": "#E53935"
        },
        "ui": {
            "company_name": "Ghazi Supermarket",
            "window_title": "Ghazi Supermarket - Gestion"
        }
    }
    
    # Save it
    save_custom_config(ghazi_config)
    print(f"Custom config saved to: {get_config_path()}")
    print("Send this file to Ghazi to customize his app!")
