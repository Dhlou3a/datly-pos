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
# 1. WIZARDS TRANSFERT & AJUSTEMENT (stock_documents_wizard_gui.py)
# ─────────────────────────────────────────────
class StockTransferWizardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ASISTANT DE TRANSFERT 🚚")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(40), spacing=dp(20))
        _card_bg(main, '#f5f6fa')

        # Form
        card = BoxLayout(orientation='vertical', padding=dp(30), spacing=dp(15))
        _card_bg(card)
        card.add_widget(Label(text="ARTICLE À TRANSFÉRER", color=get_color_from_hex('#7f8c8d'), bold=True, size_hint_y=None, height=dp(25)))
        card.add_widget(TextInput(hint_text="Nom de l'article...", multiline=False))
        
        dep = BoxLayout(spacing=dp(15), size_hint_y=None, height=dp(60))
        dep.add_widget(Button(text="De: Dépôt Principal ▽"))
        dep.add_widget(Button(text="Vers: Boutique ▽"))
        card.add_widget(dep)
        
        card.add_widget(Label(text="QUANTITÉ", color=get_color_from_hex('#7f8c8d'), bold=True, size_hint_y=None, height=dp(25)))
        card.add_widget(TextInput(text="1", multiline=False, font_size=dp(20), halign='center'))
        
        card.add_widget(Button(text="✅ CONFIRMER LE TRANSFERT", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, height=dp(55)))
        main.add_widget(card)

        root.add_widget(main)
        self.add_widget(root)


class StockAdjustmentWizardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("AJUSTEMENT MANUEL DE STOCK ⚖️")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(40), spacing=dp(20))
        _card_bg(main, '#f5f6fa')

        # Form
        card = BoxLayout(orientation='vertical', padding=dp(30), spacing=dp(15))
        _card_bg(card, '#fff3cd')
        card.add_widget(Label(text="ARTICLE CONCERNÉ", color=get_color_from_hex('#856404'), bold=True, size_hint_y=None, height=dp(25)))
        card.add_widget(TextInput(hint_text="Sélectionner un produit...", multiline=False))
        
        card.add_widget(Label(text="DIRECTION & QUANTITÉ", color=get_color_from_hex('#856404'), bold=True, size_hint_y=None, height=dp(25)))
        row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(45))
        row.add_widget(Button(text="Entrée (+) ▽", size_hint_x=0.4))
        row.add_widget(TextInput(text="0", multiline=False, size_hint_x=0.6))
        card.add_widget(row)
        
        card.add_widget(Label(text="MOTIF / COMMENTAIRE", color=get_color_from_hex('#856404'), size_hint_y=None, height=dp(25)))
        card.add_widget(TextInput(hint_text="Ex: Retour client, erreur saisie..."))
        
        card.add_widget(Button(text="⚖️ ENREGISTRER L'AJUSTEMENT", background_normal='', background_color=get_color_from_hex('#e67e22'), bold=True, height=dp(55)))
        main.add_widget(card)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. EXTRAIT FOURNISSEUR (supplier_statement_gui.py)
# ─────────────────────────────────────────────
class SupplierStatementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("EXTRAIT DE COMPTE FOURNISSEUR")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Filters
        fbar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        fbar.add_widget(Button(text="Fournisseur: Hedi Co ▽", size_hint_x=0.5))
        fbar.add_widget(Button(text="2024-01-01 ▽", size_hint_x=0.25))
        fbar.add_widget(Button(text="🔍", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(50)))
        main.add_widget(fbar)

        # KPI
        kpi = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        kpi.add_widget(_kpi("Total Facturé", "14.250", '#2980b9'))
        kpi.add_widget(_kpi("Total Réglé", "12.000", '#27ae60'))
        kpi.add_widget(_kpi("SOLDE À PAYER", "2.250", '#c0392b'))
        main.add_widget(kpi)

        # Table
        main.add_widget(_scroll_table(["Date", "Type", "Ref", "Libellé", "Débit", "Crédit", "Solde"]))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. ALERTES RUPTURE (stock_alerts_gui.py)
# ─────────────────────────────────────────────
class StockAlertsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ALERTES DE RUPTURE DE STOCK 🔔")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        kpi = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        _card_bg(kpi, '#c0392b')
        kpi.add_widget(_kpi("Articles en Alerte", "14", '#ffffff00'))
        kpi.add_widget(_kpi("Ruptures Totales", "5", '#ffffff00'))
        kpi.add_widget(_kpi("Déficit Estimé", "124 Units", '#ffffff00'))
        main.add_widget(kpi)

        main.add_widget(_scroll_table(["CODE", "DESIGNATION", "STOCK ACTUEL", "STOCK MINI", "STATUS"], header_color='#c0392b'))
        
        main.add_widget(Button(text="🛒 GÉNÉRER BON DE COMMANDE AUTOMATIQUE", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, height=dp(60)))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. CENTRE DES DOCUMENTS DE STOCK (stock_documents_center_gui.py)
# ─────────────────────────────────────────────
class StockDocumentsCenterScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CENTRE DES DOCUMENTS DE STOCK")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout()
        _card_bg(main, '#ecf0f1')

        # Sidebar navigation
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(250), padding=dp(10))
        _card_bg(side, '#ffffff')
        side.add_widget(Label(text="OPÉRATIONS", bold=True, color=get_color_from_hex('#3498db'), size_hint_y=None, height=dp(40)))
        ops = ["🚚 Transferts", "📥 Bons de Réception", "📤 Sortie Stock", "🗑️ Pertes / Casse", "📦 Stock par dépôt", "📊 Mouvements"]
        for o in ops:
            side.add_widget(Button(text=o, background_normal='', background_color=[1,1,1,1], color='#2c3e50', size_hint_y=None, height=dp(45), halign='left'))
        side.add_widget(BoxLayout()) # Spacer
        main.add_widget(side)

        # Content area
        content = BoxLayout(orientation='vertical', padding=dp(20))
        content.add_widget(Label(text="LISTE DES TRANSFERTS & BONS DE SORTIE", font_size=dp(16), bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(40), halign='left'))
        content.add_widget(_scroll_table(["ID", "Date", "Référence", "De", "Vers", "Qté", "Status"]))
        main.add_widget(content)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. ÉTATS DES TRANSFERTS (stock_transfer_gui.py)
# ─────────────────────────────────────────────
class StockTransferReportScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("RAPPORT DE TRANSFERT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15))
        _card_bg(main, '#f5f6fa')
        main.add_widget(_scroll_table(["Cde #", "Date", "Dépôt Origine", "Dépôt Destination", "Validé Par", "Articles"]))
        
        root.add_widget(main)
        self.add_widget(root)

