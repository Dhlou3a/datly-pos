from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, Line
from kivy.clock import Clock
import datetime
from theme import get_theme_color, THEME
from kivy.utils import get_color_from_hex

class CaisseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        
        # --- TOP NAV ---
        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10),0])
        with nav.canvas.before:
            Color(0.12, 0.12, 0.12, 1) # Dark Nav
            nav_rect = Rectangle(pos=nav.pos, size=nav.size)
        nav.bind(pos=lambda w, v: setattr(nav_rect, 'pos', w.pos), size=lambda w, v: setattr(nav_rect, 'size', w.size))
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back)
        nav.add_widget(Label(text="TERMINAL DE VENTE", bold=True))
        root.add_widget(nav)
        
        main = BoxLayout()
        
        # --- LEFT PANEL (280px) ---
        left = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(280), padding=dp(5), spacing=dp(5))
        with left.canvas.before:
            Color(1, 1, 1, 1) # White Card
            left_rect = Rectangle(pos=left.pos, size=left.size)
        left.bind(pos=lambda w, v: setattr(left_rect, 'pos', w.pos), size=lambda w, v: setattr(left_rect, 'size', w.size))
        
        # Header + Time
        head = BoxLayout(size_hint_y=None, height=dp(40))
        head.add_widget(Label(text="DATLY POS", color=get_theme_color('navy'), bold=True, font_size=dp(10)))
        self.time_l = Label(text="--:--:--", color=get_theme_color('text_dark'), bold=True, font_size=dp(14))
        self._clock_ev = None
        head.add_widget(self.time_l)
        left.add_widget(head)
        
        # Cart (180px)
        cart = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(180))
        with cart.canvas.before:
            Color(*get_theme_color('bg_grey'))
            cart_rect = Rectangle(pos=cart.pos, size=cart.size)
        cart.bind(pos=lambda w, v: setattr(cart_rect, 'pos', w.pos), size=lambda w, v: setattr(cart_rect, 'size', w.size))
        cart.add_widget(Label(text="DESIGNATION         QTE     TOTAL", font_size=dp(8), color=get_theme_color('text_grey'), size_hint_y=None, height=dp(25)))
        left.add_widget(cart)
        
        # Input row
        inp_f = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        inp_f.add_widget(TextInput(hint_text="Code barre...", multiline=False))
        inp_f.add_widget(Label(text="1.00", color=get_theme_color('navy'), bold=True, size_hint_x=None, width=dp(50)))
        left.add_widget(inp_f)
        
        # Grid Controls
        ctrl = BoxLayout(spacing=dp(5))
        # Numpad
        kp = GridLayout(cols=3, spacing=dp(2))
        for t in ['7','8','9','4','5','6','1','2','3','0','.','C']:
            bg = '#f39c12' if t=='C' else '#f0f0f0' # Orange C
            btn = Button(text=t, background_normal='', background_color=get_theme_color('bg_grey') if t!='C' else get_theme_color('btn_green'), color=[0,0,0,1] if t!='C' else [1,1,1,1], bold=True)
            if t == 'C': btn.background_color = get_color_from_hex('#f39c12')
            kp.add_widget(btn)
        ctrl.add_widget(kp)
        # Vertical Actions
        acts = BoxLayout(orientation='vertical', spacing=dp(2), size_hint_x=None, width=dp(100))
        for n, c in [("Supprimer", THEME['btn_red']), ("Espèce", "#4dbd91"), ("Payer (F12)", THEME['btn_blue']), ("Remise %", "#4dbd91")]:
            btn = Button(text=n, background_normal='', background_color=get_color_from_hex(c), bold=True, font_size=dp(10))
            acts.add_widget(btn)
        ctrl.add_widget(acts)
        left.add_widget(ctrl)
        main.add_widget(left)
        
        # --- MIDDLE BELT (55px) ---
        belt = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(55), spacing=dp(2))
        with belt.canvas.before:
            Color(*get_color_from_hex('#4834d4')) # Purple Belt
            Rectangle(pos=belt.pos, size=belt.size)
        for i, c in [("-", '#ee5253'), ("+", '#54a0ff'), ("✓", '#10ac84'), ("🖨️", '#20bf6b')]:
            btn = Button(text=i, font_size=dp(20), background_normal='', background_color=get_color_from_hex(c), bold=True)
            belt.add_widget(btn)
        main.add_widget(belt)
        
        # --- RIGHT PANEL (Workspace) ---
        right = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        with right.canvas.before:
            Color(1, 1, 1, 1) # White Background
            Rectangle(pos=right.pos, size=right.size)
            
        stats = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(5))
        for itm in [("TOTAL TRANSACTION", "0,000", THEME['navy']), ("SOMME A RENDRE", "0,000", THEME['purple'])]:
            title, val, hcol = itm
            box = BoxLayout(orientation='vertical', padding=dp(5))
            with box.canvas.before:
                Color(*get_color_from_hex(hcol))
                box.rect = Rectangle(pos=box.pos, size=box.size)
            box.bind(pos=lambda o,v: setattr(o.rect, 'pos', o.pos), size=lambda o,v: setattr(o.rect, 'size', o.size))
            box.add_widget(Label(text=title, font_size=dp(8), bold=True))
            box.add_widget(Label(text=val, font_size=dp(24), bold=True))
            stats.add_widget(box)
        right.add_widget(stats)
        
        banner = Label(text="BIENVENUE CHEZ DATLY SUPERMARKET", font_size=dp(18), bold=True, size_hint_y=None, height=dp(45))
        with banner.canvas.before:
            Color(*get_color_from_hex(THEME['cyan'])) # Cyan Banner
            banner.rect = Rectangle(pos=banner.pos, size=banner.size)
        banner.bind(pos=lambda o,v: setattr(o.rect, 'pos', o.pos), size=lambda o,v: setattr(o.rect, 'size', o.size))
        right.add_widget(banner)
        
        right.add_widget(Label(text="Système Miroir de Vente Directe", color=[0.7,0.7,0.7,1]))
        
        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)

    def on_enter(self, *args):
        if self._clock_ev is None:
            self._clock_ev = Clock.schedule_interval(
                lambda dt: setattr(self.time_l, 'text', datetime.datetime.now().strftime("%H:%M:%S")), 1
            )

    def on_leave(self, *args):
        if self._clock_ev is not None:
            self._clock_ev.cancel()
            self._clock_ev = None

