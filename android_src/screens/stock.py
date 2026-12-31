from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from theme import get_theme_color, THEME
from kivy.utils import get_color_from_hex

class StockScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        
        # Nav
        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10),0])
        with nav.canvas.before:
            Color(0.12, 0.12, 0.12, 1) ; Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back) ; nav.add_widget(Label(text="GESTION DES STOCKS", bold=True))
        root.add_widget(nav)
        
        main = BoxLayout()
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(240))
        with side.canvas.before:
            Color(*get_theme_color('sidebar_bg')) ; Rectangle(pos=side.pos, size=side.size)
        
        # Fixed Background for Header
        side_head = Label(text="📦 STOCK", bold=True, color=[1,1,1,1], size_hint_y=None, height=dp(50))
        with side_head.canvas.before:
            Color(*get_theme_color('btn_blue'))
            self.sh_rect = Rectangle(pos=side_head.pos, size=(dp(240), dp(50)))
        side_head.bind(pos=self._up_sh)
        side.add_widget(side_head)
        
        for ico, txt in [("📦", "Principal"), ("📊", "Par TAX"), ("➕", "Saisie"), ("📋", "Liste Inventaire")]:
            btn = Button(text=f"  {ico}  {txt}", font_size=dp(11), bold=True, color=get_theme_color('text_dark'), 
                        background_normal='', background_color=[0,0,0,0], halign='left', size_hint_y=None, height=dp(40), text_size=(dp(220),None))
            side.add_widget(btn)
        main.add_widget(side)
        
        work = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(5))
        with work.canvas.before: Color(1, 1, 1, 1) ; Rectangle(pos=work.pos, size=work.size)
        work.add_widget(TextInput(hint_text="Recherche rapide (Désignation, Code)...", size_hint_y=None, height=dp(40)))
        
        thead = BoxLayout(size_hint_y=None, height=dp(35))
        with thead.canvas.before: Color(*get_color_from_hex('#223a94')) ; Rectangle(pos=thead.pos, size=thead.size)
        for h in ["CODE", "DESIGNATION", "QTE", "P.DETAIL"]: thead.add_widget(Label(text=h, bold=True, font_size=dp(10)))
        work.add_widget(thead) ; work.add_widget(Label(text="Affichage live du stock miroir.", color=get_theme_color('text_grey')))
        main.add_widget(work) ; root.add_widget(main) ; self.add_widget(root)

    def _up_sh(self, instance, value): self.sh_rect.pos = instance.pos

