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
    k = BoxLayout(orientation='vertical', padding=[dp(10), dp(5)], spacing=dp(2))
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
# 1. TABLEAU DE BORD DÉPÔT (depot_dashboard_view.py)
# ─────────────────────────────────────────────
class DepotDashboardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("VUE D'ENSEMBLE DÉPÔTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(20))
        _card_bg(main, '#f8f9fa')

        # Welcome
        welcome = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(80))
        welcome.add_widget(Label(text="Bienvenue dans la Gestion des Dépôts", bold=True, font_size=dp(18), color='#2c3e50', halign='left'))
        welcome.add_widget(Label(text="Vue d'ensemble de votre stock et logistique", font_size=dp(12), color='#7f8c8d', halign='left'))
        main.add_widget(welcome)

        # KPIs
        kpis = BoxLayout(size_hint_y=None, height=dp(100), spacing=dp(15))
        kpis.add_widget(_kpi("VALEUR STOCK GLOBALE", "452,120 DT", "#3498db"))
        kpis.add_widget(_kpi("ARTICLES EN STOCK", "14,500", "#27ae60"))
        kpis.add_widget(_kpi("ALERTES STOCK BAS", "124", "#e74c3c"))
        kpis.add_widget(_kpi("DÉPÔTS ACTIFS", "3", "#9b59b6"))
        main.add_widget(kpis)

        # Quick Access Grid
        shortcuts = BoxLayout(orientation='vertical', spacing=dp(10))
        shortcuts.add_widget(Label(text="ACCÈS RAPIDE AUX OPÉRATIONS", bold=True, font_size=dp(10), color='#7f8c8d'))
        
        row1 = BoxLayout(spacing=dp(15))
        for txt, col, target in [("📦 STOCK PAR DÉPÔT", "#34495e", 'depots'), ("📝 BON DE SORTIE", "#34495e", 'stock_loss')]:
            b = Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True)
            b.bind(on_release=lambda x, t=target: setattr(self.manager, 'current', t))
            row1.add_widget(b)
        shortcuts.add_widget(row1)

        row2 = BoxLayout(spacing=dp(15))
        for txt, col, target in [("🚚 TRANSFERT INTER-DÉPÔT", "#e67e22", 'inter_depot_transfer'), ("📉 ANALYSE VENTES", "#2980b9", 'depot_sales')]:
            b = Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True)
            b.bind(on_release=lambda x, t=target: setattr(self.manager, 'current', t))
            row2.add_widget(b)
        shortcuts.add_widget(row2)
        
        main.add_widget(shortcuts)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. TRÉSORERIE & RÈGLEMENTS DÉPÔT (depot_financial_view.py)
# ─────────────────────────────────────────────
class DepotFinancialScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("TRÉSORERIE DÉPÔTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Filters
        filt = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        _card_bg(filt)
        filt.add_widget(Label(text="Dépôt:", size_hint_x=None, width=dp(50), color='#2c3e50', bold=True))
        filt.add_widget(Button(text="Tous les dépôts", size_hint_x=None, width=dp(150)))
        filt.add_widget(Label(text="Période:", size_hint_x=None, width=dp(60), color='#2c3e50', bold=True))
        filt.add_widget(TextInput(text="2023-11-01", size_hint_x=None, width=dp(100)))
        filt.add_widget(Label(text="au"))
        filt.add_widget(TextInput(text="2023-11-30", size_hint_x=None, width=dp(100)))
        filt.add_widget(Button(text="🔄 Actualiser", background_normal='', background_color=get_color_from_hex('#3498db'), bold=True))
        main.add_widget(filt)

        # KPIs
        kpis = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        kpis.add_widget(_kpi("TOTAL ENCAISSÉ", "125,450 DT", "#27ae60"))
        kpis.add_widget(_kpi("ESPÈCES", "42,100 DT", "#f39c12"))
        kpis.add_widget(_kpi("CHÈQUES / TRAITES", "83,350 DT", "#3498db"))
        main.add_widget(kpis)

        # Grid & Side
        mid = BoxLayout(spacing=dp(10))
        mid.add_widget(_scroll_table(["DÉPÔT / PV", "ESPÈCE", "CHÈQUE", "TPE / CARTE", "AUTRES", "TOTAL GÉNÉRAL"]))
        
        # Side Actions
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(180), spacing=dp(5))
        _card_bg(side)
        side.add_widget(Label(text="ACTIONS", bold=True, color='#7f8c8d'))
        for txt in ["💰 Collecte Fonds", "📊 Exporter État", "🖨️ Imprimer Bord.", "🔍 Détails Trans."]:
            side.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex('#ffffff'), color=[0,0,0,1], bold=True, font_size=dp(9)))
        mid.add_widget(side)
        main.add_widget(mid)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. TARIF PAR DÉPÔT (depot_pricing_view.py)
# ─────────────────────────────────────────────
class DepotPricingScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("RÈGLES DE TARIFS PAR DÉPÔT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Tool Bar
        tbar = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10), padding=dp(10))
        with tbar.canvas.before: Color(*get_color_from_hex('#2c3e50')); tbar.rect = Rectangle(pos=tbar.pos, size=tbar.size)
        tbar.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        tbar.add_widget(Label(text="🏷️ GESTION PRIX LOCAUX", bold=True, font_size=dp(12)))
        tbar.add_widget(BoxLayout()) # Spacer
        tbar.add_widget(Button(text="💾 ENREGISTRER TARIFS", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(180)))
        main.add_widget(tbar)

        # Global Adjust Bar
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(10))
        _card_bg(abar)
        abar.add_widget(Label(text="Dépôt Cible:", color=[0,0,0,1], bold=True, size_hint_x=None, width=dp(100)))
        abar.add_widget(Button(text="Sélect. Dépôt", size_hint_x=None, width=dp(150)))
        abar.add_widget(Label(text="|", color='#bdc3c7', size_hint_x=None, width=dp(10)))
        abar.add_widget(Label(text="Ajustement Global:", color=[0,0,0,1], size_hint_x=None, width=dp(130)))
        abar.add_widget(TextInput(text="5", size_hint_x=None, width=dp(60)))
        abar.add_widget(Label(text="%", color=[0,0,0,1]))
        abar.add_widget(Button(text="⚡ Appliquer", background_normal='', background_color=get_color_from_hex('#f39c12'), bold=True, size_hint_x=None, width=dp(120)))
        main.add_widget(abar)

        # Grid
        main.add_widget(_scroll_table(["RÉFÉRENCE", "DÉSIGNATION", "P.U.M.P ACHAT", "PRIX STANDARD", "PRIX DÉPÔT ✎", "MARGE %"]))
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. PERFORMANCE VENTES DÉPÔT (depot_sales_view.py)
# ─────────────────────────────────────────────
class DepotSalesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("PERFORMANCE VENTES DÉPÔTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # KPIs
        kpis = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        kpis.add_widget(_kpi("CHIFFRE AFFAIRES", "1.2M DT", "#27ae60"))
        kpis.add_widget(_kpi("MARGE GLOBALE", "380K DT (31%)", "#f1c40f"))
        kpis.add_widget(_kpi("MEILLEUR DÉPÔT", "Dépôt Nord", "#9b59b6"))
        main.add_widget(kpis)

        # Grid & Side
        mid = BoxLayout(spacing=dp(10))
        mid.add_widget(_scroll_table(["NOM DÉPÔT", "NB VENTES", "C.A HORS TAXE", "COÛT VENTES", "MARGE BRUTE", "CONTRIB %"]))
        
        # Side Actions
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(150), spacing=dp(5))
        _card_bg(side)
        for txt in ["📈 Vue Graphique", "📊 Exporter", "🏆 Top Articles"]:
            side.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex('#ffffff'), color=[0,0,0,1], bold=True, font_size=dp(9)))
        mid.add_widget(side)
        main.add_widget(mid)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. CENTRE DE DÉPENSES (disbursement_view.py)
# ─────────────────────────────────────────────
class DisbursementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CENTRE DE GESTION DES DÉPENSES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ecf0f1')

        # Left: Menu
        menu = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(200), spacing=dp(2))
        _card_bg(menu, '#ffffff')
        menu.add_widget(Label(text="💸 DÉPENSES", bold=True, background_color=get_color_from_hex('#c0392b'), size_hint_y=None, height=dp(40)))
        for item in ["📊 Dashboard", "➕ Nouvelle Dépense", "📖 Registre", "📁 Catégories", "🧾 Justificatifs"]:
            menu.add_widget(Button(text=item, background_normal='', background_color=[1,1,1,1], color=[0,0,0,1], halign='left', padding=[dp(20), 0]))
        main.add_widget(menu)

        # Right: Layout
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        # Top KPIs
        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        kpis.add_widget(_kpi("DÉPENSES TOTALES", "14,350 DT", "#e74c3c"))
        kpis.add_widget(_kpi("TOP CATÉGORIE", "Logistique", "#3498db"))
        kpis.add_widget(_kpi("RATIO / REVENUS", "12.4%", "#27ae60"))
        content.add_widget(kpis)
        
        # Split Bottom (Table + Form)
        bot = BoxLayout(spacing=dp(10))
        # Recent List
        list_box = BoxLayout(orientation='vertical')
        _card_bg(list_box)
        list_box.add_widget(Label(text="DÉPENSES RÉCENTES", bold=True, color='#2c3e50', size_hint_y=None, height=dp(30)))
        list_box.add_widget(_scroll_table(["DATE", "DESCRIPTION", "MONTANT", "CATÉGORIE", "MODE"], header_color='#c0392b'))
        bot.add_widget(list_box)
        
        # Add Card
        add_box = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(280), padding=dp(15), spacing=dp(8))
        _card_bg(add_box)
        add_box.add_widget(Label(text="➕ NOUVELLE SAISIE", bold=True, color='#2c3e50'))
        add_box.add_widget(TextInput(hint_text="Libellé Dépense", multiline=False))
        add_box.add_widget(TextInput(hint_text="Montant TND", multiline=False))
        add_box.add_widget(Button(text="Choisir Catégorie ▽"))
        add_box.add_widget(Button(text="Mode: Espèce ▽"))
        add_box.add_widget(Button(text="📎 Attacher Justif.", background_normal='', background_color=get_color_from_hex('#34495e'), bold=True))
        add_box.add_widget(BoxLayout()) # Spacer
        add_box.add_widget(Button(text="VALIDER DÉPENSE", background_normal='', background_color=get_color_from_hex('#e74c3c'), bold=True, size_hint_y=None, height=dp(50)))
        bot.add_widget(add_box)
        
        content.add_widget(bot)
        main.add_widget(content)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. ÉTAT DE STOCK HISTORIQUE (stock_history_gui.py)
# ─────────────────────────────────────────────
class StockHistoryScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("RAPPORT STOCK HISTORIQUE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Control Panel
        ctrl = BoxLayout(size_hint_y=None, height=dp(120), spacing=dp(15), padding=dp(15))
        _card_bg(ctrl)
        
        left_c = BoxLayout(orientation='vertical', spacing=dp(10))
        left_c.add_widget(Label(text="CALCULER LE STOCK AU :", bold=True, color='#2c3e50', halign='left'))
        row = BoxLayout(spacing=dp(10))
        row.add_widget(TextInput(text="2023-11-20", multiline=False))
        row.add_widget(Button(text="🚀 CALCULER", background_normal='', background_color=get_color_from_hex('#16a085'), bold=True))
        left_c.add_widget(row)
        ctrl.add_widget(left_c)
        
        right_c = BoxLayout(orientation='vertical', spacing=dp(10))
        right_c.add_widget(Label(text="FILTRER CATEGORIE:", bold=True, color='#2c3e50', halign='left'))
        right_c.add_widget(Button(text="-- Toutes --"))
        ctrl.add_widget(right_c)
        main.add_widget(ctrl)

        # KPIs
        kpis = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(15))
        kpis.add_widget(_kpi("TOTAL ARTICLES", "1,240", "#3498db"))
        kpis.add_widget(_kpi("VALORISATION", "824,300 TND", "#e67e22"))
        main.add_widget(kpis)

        # Grid
        main.add_widget(_scroll_table(["CODE", "DÉSIGNATION", "CATÉGORIE", "STOCK À LA DATE", "STOCK ACTUEL", "DIFF. MVT", "PMP", "VALORISATION"], header_color='#1e3799'))

        # Actions
        actions = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        actions.add_widget(BoxLayout()) # Spacer
        actions.add_widget(Button(text="📤 Exporter CSV / PDF", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(200)))
        main.add_widget(actions)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. HISTORIQUE MOUVEMENTS (stock_movements_report_gui.py)
# ─────────────────────────────────────────────
class StockMovementsReportScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("HISTORIQUE DES MOUVEMENTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Filter Bar
        filt = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10), padding=dp(10))
        _card_bg(filt)
        filt.add_widget(TextInput(hint_text="Article...", multiline=False, size_hint_x=None, width=dp(200)))
        filt.add_widget(Button(text="Type: -- Tous --", size_hint_x=None, width=dp(150)))
        filt.add_widget(TextInput(text="2023-11-01", size_hint_x=None, width=dp(120)))
        filt.add_widget(Button(text="🔍 Filtrer", background_normal='', background_color=get_color_from_hex('#2980b9'), bold=True, size_hint_x=None, width=dp(100)))
        filt.add_widget(BoxLayout()) # Spacer
        filt.add_widget(Button(text="📤 Exporter", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(100)))
        main.add_widget(filt)

        # Table
        main.add_widget(_scroll_table(["ID", "DATE", "HEURE", "ARTICLE", "TYPE", "QTE", "UTILISATEUR", "RÉF."], header_color='#1e3799'))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 8. ÉTAT DE STOCK PAR TAXES (stock_tax_report.py)
# ─────────────────────────────────────────────
class StockTaxReportScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ÉTAT DE STOCK PAR TAXES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ffffff')

        # Header with KPIs
        hdr = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        hdr.add_widget(_kpi("TOTAL ARTICLES", "1,245", "#3498db"))
        hdr.add_widget(_kpi("VALEUR STOCK (TTC)", "541,200 TND", "#2ecc71"))
        hdr.add_widget(_kpi("TOTAL TVA STOCK", "86,340 TND", "#e74c3c"))
        main.add_widget(hdr)

        # Filter Bar
        filt = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        filt.add_widget(Label(text="Filtrer Catégorie:", color=[0,0,0,1], bold=True))
        filt.add_widget(Button(text="-- Toutes --", size_hint_x=None, width=dp(200)))
        filt.add_widget(Button(text="Actualiser", background_normal='', background_color=get_color_from_hex('#f1f2f6'), color=[0,0,0,1]))
        filt.add_widget(BoxLayout()) # Spacer
        filt.add_widget(Button(text="📤 Exporter Excel", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(180)))
        main.add_widget(filt)

        # Table
        main.add_widget(_scroll_table(["CODE", "DÉSIGNATION", "CATÉGORIE", "STOCK", "PMP", "VAL. HT", "TVA%", "TOTAL TTC"]))

        root.add_widget(main)
        self.add_widget(root)

