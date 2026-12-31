from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, Line
from theme import get_theme_color, THEME

class NavTile(ButtonBehavior, BoxLayout):
    def __init__(self, text, icon, **kwargs):
        super().__init__(orientation='vertical', padding=dp(15), spacing=dp(5), **kwargs)
        self.size_hint = (None, None)
        self.size = (dp(220), dp(130))
        
        with self.canvas.before:
            Color(1, 1, 1, 1) # White Card
            self.rect = Rectangle(pos=self.pos, size=self.size)
            Color(0.85, 0.85, 0.85, 1) # Soft Border
            self.line = Line(width=1)
            self._update_line()
            
        self.bind(pos=self._update_graphics, size=self._update_graphics)
        
        # Icon (Large, Sapphire Blue)
        self.icon_lbl = Label(text=icon, font_size=dp(38), color=get_theme_color('accent_blue'))
        # Text (Small, Grey Metadata)
        self.text_lbl = Label(text=text.upper(), font_size=dp(9), bold=True, color=get_theme_color('text_grey'))
        
        self.add_widget(self.icon_lbl)
        self.add_widget(self.text_lbl)

    def _update_graphics(self, instance, value):
        self.rect.pos = instance.pos
        self.rect.size = instance.size
        self._update_line()

    def _update_line(self):
        self.line.rectangle = (self.x, self.y, self.width, self.height)

class DashboardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(20))
        with root.canvas.before:
            Color(*get_theme_color('bg_grey'))
            Rectangle(pos=(0, 0), size=(3000, 3000))
            
        # Top Header (Desktop Style)
        header = BoxLayout(size_hint_y=None, height=dp(65), padding=[dp(40), 0])
        header.add_widget(Label(text="DATLY SUPERMARKET", font_size=dp(22), bold=True, color=get_theme_color('text_dark')))
        root.add_widget(header)
        
        # Central Grid
        anchor = AnchorLayout(anchor_x='center', anchor_y='center', padding=dp(20))
        grid = GridLayout(cols=3, spacing=dp(25), size_hint=(None, None))
        grid.bind(minimum_width=grid.setter('width'), minimum_height=grid.setter('height'))
        
        tiles_data = [
            ("Achat", "🛒", 'achat'),
            ("Articles", "📦", 'articles'),
            ("Stock", "📉", 'stock'),
            ("Caisse / Vendre", "💳", 'caisse'),
            ("Dépenses", "💸", 'depenses'),
            ("Trésorerie", "🏦", 'tresorerie')
        ]
        
        for name, icon, screen_name in tiles_data:
            tile = NavTile(text=name, icon=icon)
            # Navigation Injection
            tile.bind(on_release=lambda x, sn=screen_name: self._go(sn))
            grid.add_widget(tile)
            
        anchor.add_widget(grid)
        root.add_widget(anchor)
        
        # Footer
        footer = Label(text="Système de Gestion Miroir | DATLY v3.0.0 (MODULAR) | SUNMI D3 PRO", font_size=dp(8), color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40))
        root.add_widget(footer)
        
        self.add_widget(root)

    def _go(self, screen_name):
        self.manager.current = screen_name

