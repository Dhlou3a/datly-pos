import os
import sys

# Add the project root to sys.path so we can import the business logic
sys.path.append(os.path.dirname(__file__))

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.core.window import Window

# Import some of your logic to prove it works
try:
    import database
    import article_management
    DB_STATUS = "Database Module Loaded ✅"
except Exception as e:
    DB_STATUS = f"Logic Load Error: {e} ❌"

class DashboardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=20, spacing=20)
        
        layout.add_widget(Label(
            text="DATLY POS - Android (Kivy Wrapper)", 
            font_size='30sp', 
            size_hint_y=0.2,
            color=(0.1, 0.5, 0.8, 1)
        ))
        
        layout.add_widget(Label(text=DB_STATUS, size_hint_y=0.1))
        
        grid = BoxLayout(orientation='vertical', spacing=10)
        
        btns = [
            ("CAISSE / POS", "#27ae60"),
            ("INVENTAIRE", "#2980b9"),
            ("FOURNISSEURS", "#8e44ad"),
            ("PARAMÈTRES", "#7f8c8d")
        ]
        
        for text, color in btns:
            btn = Button(
                text=text, 
                background_normal='',
                background_color=(0.2, 0.6, 1, 1),
                size_hint_y=None, 
                height='60dp',
                font_size='18sp'
            )
            grid.add_widget(btn)
            
        layout.add_widget(grid)
        self.add_widget(layout)

class DatlyApp(App):
    def build(self):
        # Set background color to light gray like your Windows app
        Window.clearcolor = (0.95, 0.95, 0.95, 1)
        sm = ScreenManager()
        sm.add_widget(DashboardScreen(name='dashboard'))
        return sm

if __name__ == '__main__':
    DatlyApp().run()
