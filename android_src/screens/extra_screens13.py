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
# 1. ARCHIVE DES ACHATS (purchase_archive_view.py)
# ─────────────────────────────────────────────
class PurchaseArchiveScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ARCHIVE & CONSULTATION ACHATS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Filters
        fbar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        fbar.add_widget(TextInput(hint_text="Réf, Fournisseur...", multiline=False))
        fbar.add_widget(Button(text="2024-01-01 ▽", size_hint_x=None, width=dp(120)))
        fbar.add_widget(Button(text="🔍 FILTRER", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(100)))
        main.add_widget(fbar)

        # Table
        main.add_widget(_scroll_table(["Réf", "Date", "Fournisseur", "Articles", "HT", "TTC", "Statut"]))
        
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. STATISTIQUES ACHATS (purchase_stats_view.py)
# ─────────────────────────────────────────────
class PurchaseStatsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ANALYSE DES ACHATS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#ecf0f1')

        # KPI Ribbon
        kpi = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        kpi.add_widget(_kpi("Achats (Mois)", "45.280 TND", '#2980b9'))
        kpi.add_widget(_kpi("Volume", "1,204 Units", '#27ae60'))
        kpi.add_widget(_kpi("Fournisseurs Actifs", "12", '#8e44ad'))
        kpi.add_widget(_kpi("Remboursements", "1.120 TND", '#c0392b'))
        main.add_widget(kpi)

        # Charts Area (Mock)
        charts = BoxLayout(spacing=dp(15))
        c1 = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(c1)
        c1.add_widget(Label(text="TOP 5 FOURNISSEURS", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30)))
        c1.add_widget(Label(text="[Chart: Supplier Distribution]", color=get_color_from_hex('#bdc3c7')))
        charts.add_widget(c1)
        
        c2 = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(c2)
        c2.add_widget(Label(text="ÉVOLUTION MENSUELLE", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30)))
        c2.add_widget(Label(text="[Chart: Monthly Trends]", color=get_color_from_hex('#bdc3c7')))
        charts.add_widget(c2)
        main.add_widget(charts)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. HISTORIQUE RÉCEPTIONS (reception_history_view.py)
# ─────────────────────────────────────────────
class ReceptionHistoryScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("HISTORIQUE DES RÉCEPTIONS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(main, '#f5f6fa')
        main.add_widget(_scroll_table(["Date", "Doc Ref", "Fournisseur", "Type", "Receptioniste", "Ecart Stock"]))
        
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. GESTION ARTICLES VRAC (stock_bulk_gui.py)
# ─────────────────────────────────────────────
class StockBulkScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ARTICLES VRAC / PESABLES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        hdr = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        hdr.add_widget(TextInput(hint_text="Nom du produit vrac...", multiline=False))
        hdr.add_widget(Button(text="➕ NOUVEL ARTICLE", background_color=get_color_from_hex('#27ae60'), size_hint_x=None, width=dp(200)))
        main.add_widget(hdr)

        main.add_widget(_scroll_table(["ID INTERNE", "DÉSIGNATION", "UNITÉ", "PRIX/KG", "STOCK ACTUEL"]))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. STOCK PAR FACTURE (stock_by_invoice_gui.py)
# ─────────────────────────────────────────────
class StockByInvoiceScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("STOCK PAR FACTURE D'ACHAT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # KPI
        kpi = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10))
        kpi.add_widget(_kpi("Articles Achetés", "2,401", '#3498db'))
        kpi.add_widget(_kpi("Total HT", "12.850,000", '#f1c40f'))
        kpi.add_widget(_kpi("Total TTC", "15.291,500", '#2ecc71'))
        main.add_widget(kpi)

        # Filters
        fbar = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        fbar.add_widget(Button(text="Fournisseur: Tous ▽", size_hint_x=0.4))
        fbar.add_widget(Button(text="Depuis: 2024-01-01 ▽", size_hint_x=0.3))
        fbar.add_widget(Button(text="🔍 FILTRER", background_color=get_color_from_hex('#2980b9'), size_hint_x=0.3))
        main.add_widget(fbar)

        main.add_widget(_scroll_table(["FACTURE #", "DATE", "DESIGNATION", "QTY", "PU HT", "TOTAL TTC"]))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. DÉCLARATION DE PERTE (stock_loss_gui.py)
# ─────────────────────────────────────────────
class StockLossScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("PERTE / AVARIE STOCK")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Header Info
        top = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10))
        _card_bg(top, '#c0392b')
        top.add_widget(Label(text="N° PERTE: PRT-2024-0012", bold=True))
        top.add_widget(Label(text="Statut: BROUILLON", font_size=dp(10)))
        top.add_widget(Button(text="✅ VALIDER", background_color=get_color_from_hex('#27ae60'), size_hint_x=None, width=dp(120)))
        main.add_widget(top)

        # Entry Bar
        ebar = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        ebar.add_widget(TextInput(hint_text="Scannez ou cherchez un produit à déclasser...", multiline=False))
        ebar.add_widget(Button(text="➕ AJOUTER", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(100)))
        main.add_widget(ebar)

        # Table
        main.add_widget(_scroll_table(["Référence", "Désignation", "Qté", "C.U. HT", "TVA %", "Total TTC"]))

        # Totals Footer
        foot = BoxLayout(size_hint_y=None, height=dp(50), padding=[dp(20), 0])
        _card_bg(foot, '#dfe6e9')
        foot.add_widget(Label(text="VALEUR NETTE PERTE:", bold=True, color=get_color_from_hex('#c0392b'), halign='left'))
        foot.add_widget(Label(text="125.450 TND", bold=True, color=get_color_from_hex('#c0392b'), font_size=dp(18), halign='right'))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)

