from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from theme import get_theme_color, THEME
from kivy.utils import get_color_from_hex

class TresorerieScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10),0])
        with nav.canvas.before: Color(0.12,0.12,0.12,1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(115))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back) ; nav.add_widget(Label(text="TRÉSORERIE MIRROR", bold=True))
        root.add_widget(nav)
        
        main = BoxLayout()
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(220))
        with side.canvas.before: Color(*get_theme_color('sidebar_bg')); Rectangle(pos=side.pos, size=side.size)
        
        # Fixed Background for Header
        side_head = Label(text="FINANCES", bold=True, color=[1,1,1,1], size_hint_y=None, height=dp(50))
        with side_head.canvas.before:
            Color(*get_theme_color('tresor_blue'))
            self.th_rect = Rectangle(pos=side_head.pos, size=(dp(220), dp(50)))
        side_head.bind(pos=self._up_th)
        side.add_widget(side_head)
        main.add_widget(side)
        
        work = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        with work.canvas.before: Color(*get_theme_color('bg_grey')); Rectangle(pos=work.pos, size=work.size)
        cards = BoxLayout(size_hint_y=None, height=dp(90), spacing=dp(10))
        
        for t, v, s, c in [("ACHAT", "0.000", "Total", "#16a085"), ("VENTE", "0.000", "CA", "#f39c12"), 
                          ("STOCK", "0.000", "Val", "#8e44ad"), ("DEPENSE", "0.000", "Tot", "#e74c3c")]:
            k = BoxLayout(orientation='vertical', padding=dp(10))
            with k.canvas.before:
                Color(*get_color_from_hex(c))
                k.rect = Rectangle(pos=k.pos, size=k.size)
            k.bind(pos=lambda o,v: setattr(o.rect, 'pos', o.pos), size=lambda o,v: setattr(o.rect, 'size', o.size))
            k.add_widget(Label(text=t, font_size=dp(8), bold=True))
            k.add_widget(Label(text=v, font_size=dp(18), bold=True))
            k.add_widget(Label(text=s, font_size=dp(7), color=[0.9,0.9,0.9,1]))
            cards.add_widget(k)
        
        work.add_widget(cards) ; main_bot = BoxLayout(spacing=dp(10)) ; ben = BoxLayout(orientation='vertical', padding=dp(20), size_hint_x=None, width=dp(240))
        with ben.canvas.before: Color(*get_theme_color('tresor_blue')); ben.rect = Rectangle(pos=ben.pos, size=ben.size)
        ben.bind(pos=lambda o,v: setattr(o.rect, 'pos', o.pos), size=lambda o,v: setattr(o.rect, 'size', o.size))
        ben.add_widget(Label(text="BÉNÉFICE NET", bold=True)) ; ben.add_widget(Label(text="0.000", font_size=dp(24), bold=True))
        main_bot.add_widget(ben) ; work.add_widget(main_bot) ; main.add_widget(work) ; root.add_widget(main) ; self.add_widget(root)

    def _up_th(self, i, v): self.th_rect.pos = i.pos

