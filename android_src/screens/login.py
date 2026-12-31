from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.anchorlayout import AnchorLayout
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from kivy.utils import get_color_from_hex
from theme import get_theme_color, THEME
import sqlite3, os, hashlib, hmac
from database import DB_NAME as DB_PATH

class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        # Dark blue background (mirrors #2c3e50)
        with root.canvas.before:
            Color(*get_color_from_hex('#2c3e50'))
            Rectangle(pos=(0,0), size=(3000,3000))

        # Blue header (mirrors #3498db)
        header = BoxLayout(size_hint_y=None, height=dp(100))
        with header.canvas.before:
            Color(*get_color_from_hex('#3498db'))
            Rectangle(pos=header.pos, size=header.size)
        header.add_widget(Label(text="🔐 Datly Supermarket", font_size=dp(24),
                                bold=True, color=[1,1,1,1]))
        root.add_widget(header)

        # Center form
        anchor = AnchorLayout(anchor_x='center', anchor_y='center')
        card = BoxLayout(orientation='vertical', size_hint=(None, None),
                         size=(dp(380), dp(320)), padding=dp(30), spacing=dp(15))
        with card.canvas.before:
            Color(*get_color_from_hex('#34495e'))
            self.card_rect = Rectangle(pos=card.pos, size=card.size)
        card.bind(pos=self._up_card, size=self._up_card)

        card.add_widget(Label(text="Connexion", font_size=dp(18), bold=True,
                              color=[1,1,1,1], size_hint_y=None, height=dp(40)))

        card.add_widget(Label(text="👤 Nom d'utilisateur", font_size=dp(10),
                              color=get_color_from_hex('#bdc3c7'),
                              halign='left', text_size=(dp(320),None),
                              size_hint_y=None, height=dp(20)))
        self.username_input = TextInput(hint_text="username", multiline=False,
                                        size_hint_y=None, height=dp(40))
        card.add_widget(self.username_input)

        card.add_widget(Label(text="🔒 Mot de passe", font_size=dp(10),
                              color=get_color_from_hex('#bdc3c7'),
                              halign='left', text_size=(dp(320),None),
                              size_hint_y=None, height=dp(20)))
        self.password_input = TextInput(hint_text="••••••", multiline=False,
                                        password=True, size_hint_y=None, height=dp(40))
        card.add_widget(self.password_input)

        login_btn = Button(text="Se connecter", font_size=dp(13), bold=True,
                           background_normal='',
                           background_color=get_color_from_hex('#27ae60'),
                           size_hint_y=None, height=dp(48))
        login_btn.bind(on_release=self._do_login)
        card.add_widget(login_btn)

        self.msg = Label(text="", font_size=dp(10), color=[1,0.3,0.3,1],
                         size_hint_y=None, height=dp(25))
        card.add_widget(self.msg)

        anchor.add_widget(card)
        root.add_widget(anchor)
        self.add_widget(root)

    def _up_card(self, o, v):
        self.card_rect.pos = o.pos
        self.card_rect.size = o.size

    def _do_login(self, *args):
        u = self.username_input.text.strip()
        p = self.password_input.text
        if not u or not p:
            self.msg.text = "Veuillez remplir tous les champs!"
            return
        conn = None
        try:
            conn = sqlite3.connect(DB_PATH, timeout=15)
            cur = conn.cursor()
            cur.execute("SELECT full_name, role, password FROM employees WHERE username=? AND is_active=1", (u,))
            row = cur.fetchone()
            if row:
                full_name, role, stored_pw = row
                verified = False
                if isinstance(stored_pw, str) and stored_pw.startswith("pbkdf2$"):
                    parts = stored_pw.split("$")
                    if len(parts) == 3:
                        dk = hashlib.pbkdf2_hmac("sha256", p.encode("utf-8"), bytes.fromhex(parts[1]), 100000).hex()
                        verified = hmac.compare_digest(dk, parts[2])
                elif stored_pw is not None:
                    verified = hmac.compare_digest(str(stored_pw), p)
                if verified:
                    self.manager.current_user = full_name or u
                    self.manager.current_role = (role or "cashier").lower()
                    self.msg.text = ""
                    self.manager.current = 'dashboard'
                else:
                    self.msg.text = "Identifiants incorrects!"
            else:
                self.msg.text = "Identifiants incorrects!"
        except Exception as e:
            self.msg.text = f"Erreur base de données: {e}"
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

