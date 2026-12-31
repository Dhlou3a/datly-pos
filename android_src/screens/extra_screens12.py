from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from kivy.utils import get_color_from_hex
from theme import get_theme_color


def _nav(title):
    nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
    with nav.canvas.before:
        Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
    back = Button(text="← Accueil", background_normal='',
                  background_color=[0, 0, 0, 0], bold=True,
                  size_hint_x=None, width=dp(100))
    nav.add_widget(back)
    nav.add_widget(Label(text=title, bold=True))
    return nav, back


def _thead(cols, color='#2c3e50'):
    t = BoxLayout(size_hint_y=None, height=dp(35))
    with t.canvas.before:
        Color(*get_color_from_hex(color)); Rectangle(pos=t.pos, size=t.size)
    for h in cols:
        t.add_widget(Label(text=h, bold=True, font_size=dp(9), color=[1, 1, 1, 1]))
    return t


def _card_bg(widget, color='#ffffff'):
    with widget.canvas.before:
        Color(*get_color_from_hex(color))
        r = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(pos=lambda o, v: setattr(r, 'pos', o.pos),
                size=lambda o, v: setattr(r, 'size', o.size))


def _scroll_table(cols, data_text="Données live depuis datly.db", header_color='#2c3e50'):
    box = BoxLayout(orientation='vertical')
    box.add_widget(_thead(cols, header_color))
    sv = ScrollView()
    content = BoxLayout(orientation='vertical', size_hint_y=None)
    content.bind(minimum_height=content.setter('height'))
    content.add_widget(Label(text=data_text, color=get_theme_color('text_grey'),
                             size_hint_y=None, height=dp(40)))
    sv.add_widget(content)
    box.add_widget(sv)
    return box


# ─────────────────────────────────────────────
# 1. IDENTITÉ COMMERCIALE (company_setup_view.py)
# ─────────────────────────────────────────────
class CompanySetupScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CONFIGURATION DE L'IDENTITÉ")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(20))
        _card_bg(main, '#f1f2f6')

        hdr = BoxLayout(size_hint_y=None, height=dp(60))
        _card_bg(hdr, '#2c3e50')
        hdr.add_widget(Label(text="⚙️ IDENTITÉ COMMERCIALE", bold=True, font_size=dp(14)))
        main.add_widget(hdr)

        body = BoxLayout(spacing=dp(20))
        # Left: Form
        left = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))
        _card_bg(left)
        fields = [
            "Raison Sociale", "Matricule Fiscal", "Code TVA",
            "Adresse", "Ville / CP", "Téléphone", "E-mail"
        ]
        for f in fields:
            row = BoxLayout(size_hint_y=None, height=dp(40))
            row.add_widget(Label(text=f"{f}:", color=get_color_from_hex('#2c3e50'), size_hint_x=0.4, halign='left'))
            row.add_widget(TextInput(text="", multiline=False))
            left.add_widget(row)
        body.add_widget(left)
        
        # Right: Logo
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(300), padding=dp(20), spacing=dp(15))
        _card_bg(right)
        right.add_widget(Label(text="LOGO DE L'ENTREPRISE", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30)))
        logo_box = BoxLayout(size_hint_y=None, height=dp(200))
        with logo_box.canvas.before:
            Color(0.9, 0.9, 0.9, 1); Rectangle(pos=logo_box.pos, size=logo_box.size)
        logo_box.add_widget(Label(text="📷", font_size=dp(40), color=get_color_from_hex('#7f8c8d')))
        right.add_widget(logo_box)
        right.add_widget(Button(text="CHOISIR UN LOGO", background_color=get_color_from_hex('#3498db')))
        right.add_widget(BoxLayout()) # Spacer
        body.add_widget(right)

        main.add_widget(body)
        main.add_widget(Button(text="💾 SAUVEGARDER LES PARAMÈTRES", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, height=dp(60)))
        
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. ACTIVATION LICENCE (license_manager.py)
# ─────────────────────────────────────────────
class LicenseActivationScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ACTIVATION & LICENCE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(40), spacing=dp(30))
        _card_bg(main, '#f5f6fa')

        # Status Card
        card = BoxLayout(orientation='vertical', padding=dp(30), spacing=dp(15), size_hint_y=None, height=dp(250))
        _card_bg(card)
        card.add_widget(Label(text="État de la Licence:", color=get_color_from_hex('#7f8c8d')))
        card.add_widget(Label(text="✅ VALIDE", font_size=dp(24), bold=True, color=get_color_from_hex('#27ae60')))
        card.add_widget(Label(text="Expire le: 20-11-2024 (365 jours restants)", color=get_color_from_hex('#333333')))
        card.add_widget(Label(text="Hardware ID: POS-SUNMI-49A8-29B1", font_size=dp(10), color=get_color_from_hex('#95a5a6')))
        main.add_widget(card)

        # Activation Form
        act = BoxLayout(orientation='vertical', padding=dp(30), spacing=dp(15))
        _card_bg(act)
        act.add_widget(Label(text="ACTIVER UNE NOUVELLE CLÉ", bold=True, color=get_color_from_hex('#2c3e50')))
        act.add_widget(TextInput(hint_text="XXXX-XXXX-XXXX-XXXX", font_size=dp(18), halign='center', multiline=False))
        act.add_widget(Button(text="LANCER L'ACTIVATION EN LIGNE", background_normal='', background_color=get_color_from_hex('#1e3799'), bold=True, height=dp(55)))
        main.add_widget(act)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. GESTION DES UTILISATEURS (system_utilities.py)
# ─────────────────────────────────────────────
class UserManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GESTION DES UTILISATEURS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#ecf0f1')

        hdr = BoxLayout(size_hint_y=None, height=dp(50))
        hdr.add_widget(Button(text="+ NOUVEL UTILISATEUR", background_color=get_color_from_hex('#27ae60'), size_hint_x=None, width=dp(200)))
        main.add_widget(hdr)

        main.add_widget(_scroll_table(["ID", "NOM", "EMAIL", "RÔLE", "STATUT"]))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. SAUVEGARDE & RESTAURE (system_utilities.py)
# ─────────────────────────────────────────────
class BackupRestoreScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("SAUVEGARDE ET RESTAURATION")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(30), spacing=dp(30))
        _card_bg(main, '#f5f6fa')

        # Backup
        b = BoxLayout(orientation='vertical', padding=dp(25), spacing=dp(15))
        _card_bg(b, '#d1ecf1')
        b.add_widget(Label(text="💾 SAUVEGARDE", bold=True, color=get_color_from_hex('#0c5460'), font_size=dp(14)))
        b.add_widget(Label(text="Créer une copie de sécurité de la base de données.", color=get_color_from_hex('#0c5460')))
        b.add_widget(Button(text="GÉNÉRER UN BACKUP (.zip)", background_color=get_color_from_hex('#0c5460'), height=dp(50)))
        main.add_widget(b)

        # Restore
        r = BoxLayout(orientation='vertical', padding=dp(25), spacing=dp(15))
        _card_bg(r, '#fff3cd')
        r.add_widget(Label(text="📥 RESTAURATION", bold=True, color=get_color_from_hex('#856404'), font_size=dp(14)))
        r.add_widget(Label(text="⚠️ Attention: Cette action est irréversible.", color=get_color_from_hex('#856404')))
        r.add_widget(Button(text="CHOISIR UN FICHIER", background_color=get_color_from_hex('#856404'), height=dp(50)))
        main.add_widget(r)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. JOURNAL D'AUDIT (system_utilities.py)
# ─────────────────────────────────────────────
class AuditLogScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("JOURNAL D'AUDIT SYSTÈME")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#ecf0f1')

        fbar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        fbar.add_widget(Label(text="Utilisateur:", color=get_color_from_hex('#333333'), size_hint_x=None, width=dp(100)))
        fbar.add_widget(Button(text="Tous ▽", size_hint_x=None, width=dp(150)))
        fbar.add_widget(Label(text="Action:", color=get_color_from_hex('#333333'), size_hint_x=None, width=dp(80)))
        fbar.add_widget(Button(text="Toutes ▽", size_hint_x=None, width=dp(150)))
        main.add_widget(fbar)

        main.add_widget(_scroll_table(["DATE/HEURE", "UTILISATEUR", "ACTION", "DÉTAILS", "IP"]))

        root.add_widget(main)
        self.add_widget(root)

