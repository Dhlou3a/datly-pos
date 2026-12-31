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


def _kpi(title, value, color):
    k = BoxLayout(orientation='vertical', padding=[dp(10), dp(5)])
    with k.canvas.before:
        Color(*get_color_from_hex(color)); k.rect = Rectangle(pos=k.pos, size=k.size)
    k.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos),
           size=lambda o, v: setattr(o.rect, 'size', o.size))
    k.add_widget(Label(text=title, font_size=dp(8), bold=True, color=[1, 1, 1, 1]))
    k.add_widget(Label(text=value, font_size=dp(16), bold=True, color=[1, 1, 1, 1]))
    return k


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
# 1. RELEVÉ DE COMPTE (account_statement_view.py)
# ─────────────────────────────────────────────
class AccountStatementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("RELEVÉ GÉNÉRAL DE COMPTE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')
        
        main.add_widget(_scroll_table(["Date", "Libellé", "Référence", "Débit", "Crédit", "Solde"]))
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. REMISE DE CHÈQUES (check_deposit_view.py)
# ─────────────────────────────────────────────
class CheckDepositScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("REMISE DE CHÈQUES EN BANQUE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        hdr = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        hdr.add_widget(Button(text="Banque: BIAT ▽"))
        hdr.add_widget(Button(text="➕ AJOUTER CHÈQUES", background_color=get_color_from_hex('#2980b9')))
        main.add_widget(hdr)

        main.add_widget(_scroll_table(["N° Chèque", "Banque", "Emetteur", "Échéance", "Montant"], header_color='#2c3e50'))
        
        foot = BoxLayout(size_hint_y=None, height=dp(50))
        _card_bg(foot, '#dfe6e9')
        foot.add_widget(Label(text="TOTAL REMISE:", bold=True, color=get_color_from_hex('#2c3e50')))
        foot.add_widget(Label(text="0.000 TND", bold=True, color=get_color_from_hex('#27ae60'), font_size=dp(18)))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. GESTION DES CRÉDITS (credit_management_view.py)
# ─────────────────────────────────────────────
class CreditManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GESTION GLOBALE DES CRÉDITS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        kpi = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        kpi.add_widget(_kpi("Total Créances", "25.400", '#34495e'))
        kpi.add_widget(_kpi("Recouvrements", "12.000", '#27ae60'))
        kpi.add_widget(_kpi("Crédits Douteux", "1.500", '#c0392b'))
        main.add_widget(kpi)

        main.add_widget(_scroll_table(["Client", "Dernière Vente", "Ancienneté", "Plafond", "Solde Actuel"]))
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. PLANNING APPRO (procurement_planning_view.py)
# ─────────────────────────────────────────────
class ProcurementPlanningScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("PLANIFICATION DES ACHATS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(main, '#f5f6fa')
        main.add_widget(_scroll_table(["Article", "Ventes (30j)", "Stock", "Rupture Prévue", "Qte à Commander"]))
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. OPTIONS ARTICLES (article_options_gui.py)
# ─────────────────────────────────────────────
class ArticleOptionsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("VARIANTES & OPTIONS ARTICLES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        grid = BoxLayout(spacing=dp(15))
        
        # Left: Families
        left = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_x=0.4)
        _card_bg(left)
        left.add_widget(Label(text="FAMILLES / MARQUES", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30)))
        left.add_widget(_scroll_table(["Nom", "Nb Articles"], header_color='#7f8c8d'))
        grid.add_widget(left)
        
        # Right: Attributes
        right = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_x=0.6)
        _card_bg(right)
        right.add_widget(Label(text="PROPRIÉTÉS (TAILLE, COULEUR...)", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30)))
        right.add_widget(_scroll_table(["Attribut", "Valeurs par défaut"], header_color='#7f8c8d'))
        grid.add_widget(right)

        main.add_widget(grid)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. RÉCLAMATIONS CLIENTS (reclamation_client_gui.py)
# ─────────────────────────────────────────────
class ReclamationClientScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("SAV & RÉCLAMATIONS CLIENTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Form
        card = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        _card_bg(card)
        card.add_widget(TextInput(hint_text="Nom du client...", multiline=False))
        card.add_widget(TextInput(hint_text="Objet de la réclamation...", multiline=False))
        card.add_widget(TextInput(hint_text="Détails du problème..."))
        card.add_widget(Button(text="🚀 OUVRIR TICKET", background_color=get_color_from_hex('#e67e22'), height=dp(50)))
        main.add_widget(card)

        # List
        main.add_widget(_scroll_table(["Date", "Client", "Objet", "Urgence", "Statut"]))

        root.add_widget(main)
        self.add_widget(root)

