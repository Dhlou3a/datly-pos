from kivy.utils import get_color_from_hex

THEME = {
    'bg_white': '#ffffff',
    'bg_grey': '#f2f2f2',
    'navy': '#1e3799',
    'purple': '#5f27cd',
    'cyan': '#54a0ff',
    'btn_green': '#27ae60',
    'btn_blue': '#3498db',
    'btn_red': '#e74c3c',
    'sidebar_bg': '#f2f2f2',
    'text_dark': '#2c3e50',
    'text_grey': '#95a5a6',
    'tresor_blue': '#0984e3',
    'depense_red': '#c0392b',
    'achat_green': '#16a085',
    'accent_blue': '#2980b9'
}

def get_theme_color(key):
    return get_color_from_hex(THEME[key])
