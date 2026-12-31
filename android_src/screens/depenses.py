from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from theme import get_theme_color, THEME
from kivy.utils import get_color_from_hex

class DepensesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        
        # Nav
        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10),0])
        with nav.canvas.before:
            Color(0.12, 0.12, 0.12, 1) # Dark Nav
            Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back)
        nav.add_widget(Label(text="GESTION DES DÉPENSES", bold=True))
        root.add_widget(nav)
        
        main = BoxLayout()
        
        # Red Sidebar (Mirroring HTML Sidebar #c0392b)
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(240))
        with side.canvas.before:
            Color(*get_theme_color('sidebar_bg'))
            Rectangle(pos=side.pos, size=side.size)
        
        side_head = Label(text="💸 DÉPENSES", bold=True, color=[1,1,1,1], size_hint_y=None, height=dp(50))
        with side_head.canvas.before:
            Color(*get_theme_color('depense_red'))
            self.sh_rect = Rectangle(pos=side_head.pos, size=(dp(240), dp(50)))
        side_head.bind(pos=self._up_sh)
        side.add_widget(side_head)
        
        menu = [
            ("📊", "Tableau de Bord"),
            ("💸", "Nouvelle Dépense"),
            ("📖", "Registre"),
            ("📁", "Catégories"),
            ("🧾", "Documents")
        ]
        for ico, txt in menu:
            btn = Button(text=f"  {ico}  {txt}", font_size=dp(11), bold=True, color=get_theme_color('text_dark'), 
                        background_normal='', background_color=[0,0,0,0], halign='left', size_hint_y=None, height=dp(40), text_size=(dp(220),None))
            side.add_widget(btn)
        main.add_widget(side)
        
        # Work Area (Mirroring HTML Dashboard)
        work = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        with work.canvas.before:
            Color(*get_theme_color('bg_grey'))
            Rectangle(pos=work.pos, size=work.size)
            
        # 3 KPI Cards Row
        kpis = BoxLayout(size_hint_y=None, height=dp(90), spacing=dp(10))
        for t, v, c in [("Mensuel", "0.000", "#e74c3c"), ("Journalier", "0.000", "#e67e22"), ("Annuel", "0.000", "#c0392b")]:
            k = BoxLayout(orientation='vertical', padding=dp(10))
            with k.canvas.before:
                Color(*get_color_from_hex(c))
                k.rect = Rectangle(pos=k.pos, size=k.size)
            k.bind(pos=lambda o,v: setattr(o.rect, 'pos', o.pos), size=lambda o,v: setattr(o.rect, 'size', o.size))
            k.add_widget(Label(text=t, font_size=dp(8), bold=True))
            k.add_widget(Label(text=v, font_size=dp(20), bold=True))
            kpis.add_widget(k)
        work.add_widget(kpis)
        
        # Recent List (Zebra Striped Placeholder)
        list_f = BoxLayout(orientation='vertical', padding=dp(10))
        with list_f.canvas.before: Color(1,1,1,1); Rectangle(pos=list_f.pos, size=list_f.size)
        thead = BoxLayout(size_hint_y=None, height=dp(35))
        with thead.canvas.before: Color(*get_theme_color('depense_red')); Rectangle(pos=thead.pos, size=thead.size)
        for h in ["ID", "CATEGORIE", "DATE", "MONTANT"]: thead.add_widget(Label(text=h, bold=True, font_size=dp(10)))
        list_f.add_widget(thead)
        list_f.add_widget(Label(text="Miroir des décaissements live.", color=get_theme_color('text_grey')))
        work.add_widget(list_f)
        
        main.add_widget(work)
        root.add_widget(main)
        self.add_widget(root)

    def _up_sh(self, instance, value): self.sh_rect.pos = instance.pos

