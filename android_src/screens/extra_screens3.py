from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from kivy.utils import get_color_from_hex
from theme import get_theme_color, THEME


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
    k = BoxLayout(orientation='vertical', padding=dp(8))
    with k.canvas.before: Color(*get_color_from_hex(color)); k.rect = Rectangle(pos=k.pos, size=k.size)
    k.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos),
           size=lambda o, v: setattr(o.rect, 'size', o.size))
    k.add_widget(Label(text=title, font_size=dp(7), bold=True, color=[1, 1, 1, 1]))
    k.add_widget(Label(text=value, font_size=dp(16), bold=True, color=[1, 1, 1, 1]))
    return k


def _rows_scroll(placeholder_text):
    rows = ScrollView()
    r_box = BoxLayout(orientation='vertical', size_hint_y=None)
    r_box.bind(minimum_height=r_box.setter('height'))
    r_box.add_widget(Label(text=placeholder_text, color=get_theme_color('text_grey'),
                           size_hint_y=None, height=dp(40)))
    rows.add_widget(r_box)
    return rows


# ─────────────────────────────────────────────
# 1. FIDÉLITÉ (loyalty_management_view.py)
# ─────────────────────────────────────────────
class FideliteScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("PROGRAMME FIDÉLITÉ")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        # Config bar
        cfg = BoxLayout(size_hint_y=None, height=dp(55), padding=dp(10), spacing=dp(10))
        with cfg.canvas.before: Color(1, 1, 1, 1); cfg.rect = Rectangle(pos=cfg.pos, size=cfg.size)
        cfg.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos),
                 size=lambda o, v: setattr(o.rect, 'size', o.size))
        cfg.add_widget(Label(text="⚙️ CONFIGURATION FIDÉLITÉ", bold=True, font_size=dp(10),
                              color=get_theme_color('text_dark'), halign='left',
                              text_size=(dp(220), None)))
        cfg.add_widget(Label(text="1 DT =", color=get_theme_color('text_dark'), size_hint_x=None, width=dp(50)))
        cfg.add_widget(TextInput(hint_text="1", multiline=False, size_hint_x=None, width=dp(60)))
        cfg.add_widget(Label(text="Point(s) | 100 pts =", color=get_theme_color('text_dark'), size_hint_x=None, width=dp(120)))
        cfg.add_widget(TextInput(hint_text="5.000", multiline=False, size_hint_x=None, width=dp(80)))
        cfg.add_widget(Label(text="DT remise", color=get_theme_color('text_dark'), size_hint_x=None, width=dp(80)))
        cfg.add_widget(Button(text="💾 Sauvegarder", background_normal='',
                               background_color=get_color_from_hex('#3498db'),
                               bold=True, font_size=dp(9), size_hint_x=None, width=dp(120)))
        content.add_widget(cfg)

        body = BoxLayout(spacing=dp(10))

        # Left: cumul points
        left = BoxLayout(orientation='vertical')
        with left.canvas.before: Color(1, 1, 1, 1); left.rect = Rectangle(pos=left.pos, size=left.size)
        left.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        left.add_widget(Label(text="🏆 CUMUL POINTS CLIENTS", bold=True, font_size=dp(10),
                               color=get_theme_color('text_dark'), size_hint_y=None, height=dp(35)))
        sf = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        sf.add_widget(TextInput(hint_text="🔍 Rechercher client...", multiline=False))
        left.add_widget(sf)
        left.add_widget(_thead(["CLIENT", "TOTAL DÉPENSÉ", "POINTS", "VALEUR REMISE"]))
        left.add_widget(_rows_scroll("Cumul points live depuis datly.db"))
        body.add_widget(left)

        # Right: promotions
        right = BoxLayout(orientation='vertical', size_hint_x=.45)
        with right.canvas.before: Color(1, 1, 1, 1); right.rect = Rectangle(pos=right.pos, size=right.size)
        right.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        right.add_widget(Label(text="📢 PROMOTIONS & COUPONS", bold=True, font_size=dp(10),
                                color=get_theme_color('text_dark'), size_hint_y=None, height=dp(35)))
        for txt, col in [("+ Créer un Coupon de Réduction", "#27ae60"),
                          ("+ Lancer une Campagne SMS", "#f39c12")]:
            right.add_widget(Button(text=txt, background_normal='',
                                    background_color=get_color_from_hex(col),
                                    bold=True, font_size=dp(9), size_hint_y=None, height=dp(40)))
        right.add_widget(_thead(["CODE", "TYPE", "REMISE", "EXPIRE LE"]))
        right.add_widget(_rows_scroll("Promotions actives."))
        body.add_widget(right)
        content.add_widget(body)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. RETENUE À LA SOURCE (withholding_tax_view.py)
# ─────────────────────────────────────────────
class RetenueScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CERTIFICAT DE RETENUE À LA SOURCE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout()

        # Main content
        content = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        # Header form card
        hdr = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(110), padding=dp(10))
        with hdr.canvas.before: Color(1, 1, 1, 1); hdr.rect = Rectangle(pos=hdr.pos, size=hdr.size)
        hdr.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        r1 = BoxLayout(spacing=dp(10))
        r1.add_widget(Label(text="⚖️ CERTIFICAT DE RETENUE À LA SOURCE", bold=True, font_size=dp(12),
                             color=get_theme_color('text_dark')))
        r1.add_widget(Button(text="➕ Nouveau Certificat", background_normal='',
                             background_color=get_color_from_hex('#27ae60'),
                             bold=True, font_size=dp(9), size_hint_x=None, width=dp(160)))
        hdr.add_widget(r1)
        r2 = BoxLayout(spacing=dp(10))
        for lbl, hint in [("Fournisseur:", "Sélectionner..."), ("N° Certificat:", "RS-..."),
                           ("Taux RS:", "1.5%"), ("Date:", "YYYY-MM-DD")]:
            r2.add_widget(Label(text=lbl, size_hint_x=None, width=dp(100), bold=True, font_size=dp(9),
                                color=get_theme_color('text_dark')))
            r2.add_widget(TextInput(hint_text=hint, multiline=False))
        hdr.add_widget(r2)
        content.add_widget(hdr)

        content.add_widget(Label(text="Invoices à Certifier", bold=True, font_size=dp(10),
                                  color=get_theme_color('text_dark'), size_hint_y=None, height=dp(30)))
        btn_import = Button(text="🔗 Importer Factures Impayées", background_normal='',
                            background_color=get_color_from_hex('#3498db'),
                            bold=True, font_size=dp(9), size_hint_y=None, height=dp(38))
        content.add_widget(btn_import)
        content.add_widget(_thead(["FACTURE N°", "DATE", "MONTANT TTC", "ASSIETTE RS", "TAUX", "MONTANT RETENU"]))
        content.add_widget(_rows_scroll("Factures à certifier."))

        content.add_widget(Label(text="Historique Certificats Émis", bold=True, font_size=dp(10),
                                  color=get_theme_color('text_dark'), size_hint_y=None, height=dp(30)))
        content.add_widget(_thead(["N° CERT", "DATE", "FOURNISSEUR", "TAUX", "TOTAL TTC", "TOTAL RETENU", "STATUT"]))
        content.add_widget(_rows_scroll("Historique certificats live."))
        main.add_widget(content)

        # Right action sidebar
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(180),
                          padding=dp(8), spacing=dp(6))
        with right.canvas.before:
            Color(*get_theme_color('sidebar_bg')); Rectangle(pos=right.pos, size=right.size)
        right.add_widget(Label(text="VALORISATION RS", bold=True, font_size=dp(9),
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(30)))
        for txt, col in [("💾 Enregistrer RS", "#2980b9"), ("🖨️ Imprimer Cert.", "#2c3e50"),
                          ("📋 Journal Retenues", "#7f8c8d"), ("📂 Corbeille", "#e74c3c")]:
            right.add_widget(Button(text=txt, background_normal='',
                                    background_color=get_color_from_hex(col),
                                    bold=True, font_size=dp(9), size_hint_y=None, height=dp(55)))
        right.add_widget(Label(text="TOTAL RETENU", bold=True, font_size=dp(9),
                               color=get_theme_color('text_grey')))
        right.add_widget(Label(text="0.000 DT", font_size=dp(16), bold=True,
                               color=get_color_from_hex('#c0392b')))
        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. JOURNAL COMPTABLE (daily_journal_view.py)
# ─────────────────────────────────────────────
class JournalComptableScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("JOURNAL COMPTABLE QUOTIDIEN")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        # Date filter header
        hdr = BoxLayout(size_hint_y=None, height=dp(55), padding=dp(10), spacing=dp(10))
        with hdr.canvas.before: Color(1, 1, 1, 1); hdr.rect = Rectangle(pos=hdr.pos, size=hdr.size)
        hdr.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        hdr.add_widget(Label(text="📔 JOURNAL COMPTABLE QUOTIDIEN", bold=True, font_size=dp(12),
                              color=get_theme_color('text_dark')))
        hdr.add_widget(Label(text="JOURNÉE DU:", bold=True, font_size=dp(9),
                              color=get_theme_color('text_dark'), size_hint_x=None, width=dp(90)))
        hdr.add_widget(TextInput(hint_text="YYYY-MM-DD", multiline=False, size_hint_x=None, width=dp(130)))
        hdr.add_widget(Button(text="🔄 Générer Journal", background_normal='',
                              background_color=get_color_from_hex('#3498db'),
                              bold=True, font_size=dp(9), size_hint_x=None, width=dp(150)))
        content.add_widget(hdr)

        content.add_widget(_thead(["HEURE", "TYPE FLUX", "DÉTAILS / CLIENT / FOURNISSEUR",
                                    "DÉBIT (+)", "CRÉDIT (-)", "SOLDE PROGRESSIF"]))
        content.add_widget(_rows_scroll("Journal des flux quotidiens live depuis datly.db"))

        # Footer summary
        footer = BoxLayout(size_hint_y=None, height=dp(55), padding=dp(10), spacing=dp(10))
        with footer.canvas.before: Color(1, 1, 1, 1); footer.rect = Rectangle(pos=footer.pos, size=footer.size)
        footer.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        footer.add_widget(Label(text="SYNTHÈSE DU JOUR: ...", bold=True, font_size=dp(9),
                                 color=get_theme_color('text_dark')))
        for txt, col in [("🖨️ Imprimer Journal", "#2c3e50"),
                          ("📊 Clôturer (Z-Report)", "#c0392b")]:
            footer.add_widget(Button(text=txt, background_normal='',
                                     background_color=get_color_from_hex(col),
                                     bold=True, font_size=dp(9), size_hint_x=None, width=dp(175)))
        content.add_widget(footer)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. ALERTES STOCK (stock_alerts_gui.py)
# ─────────────────────────────────────────────
class AlertesStockScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ALERTES DE STOCK")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        kpis.add_widget(_kpi("STOCK CRITIQUE", "0", "#e74c3c"))
        kpis.add_widget(_kpi("STOCK FAIBLE", "0", "#e67e22"))
        kpis.add_widget(_kpi("RUPTURE TOTALE", "0", "#c0392b"))
        kpis.add_widget(_kpi("SURSTOCK", "0", "#f39c12"))
        content.add_widget(kpis)

        sf = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        sf.add_widget(TextInput(hint_text="🔍 Rechercher article...", multiline=False))
        for txt, col in [("🔴 Critique", "#e74c3c"), ("🟠 Faible", "#e67e22"), ("Tous", "#7f8c8d")]:
            sf.add_widget(Button(text=txt, background_normal='',
                                 background_color=get_color_from_hex(col),
                                 bold=True, font_size=dp(9), size_hint_x=None, width=dp(90)))
        content.add_widget(sf)

        content.add_widget(_thead(["CODE", "DÉSIGNATION", "QTÉ ACTUELLE", "SEUIL MIN", "STATUT", "ACTION"], '#e74c3c'))
        content.add_widget(_rows_scroll("Articles en alerte stock live depuis datly.db"))

        action_bar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for txt, col in [("📦 Créer Bon Commande", "#27ae60"),
                          ("🖨️ Rapport Alertes", "#2c3e50"), ("🔄 Actualiser", "#3498db")]:
            action_bar.add_widget(Button(text=txt, background_normal='',
                                         background_color=get_color_from_hex(col),
                                         bold=True, font_size=dp(10)))
        content.add_widget(action_bar)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. ÉTIQUETTES / LABELS (labels_generator.py)
# ─────────────────────────────────────────────
class EtiquettesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GÉNÉRATION D'ÉTIQUETTES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(15), spacing=dp(15))
        with main.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=main.pos, size=main.size)

        # Left config panel
        left = BoxLayout(orientation='vertical', size_hint_x=.4, spacing=dp(10))
        with left.canvas.before: Color(1, 1, 1, 1); left.rect = Rectangle(pos=left.pos, size=left.size)
        left.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        left.add_widget(Label(text="⚙️ CONFIGURATION ÉTIQUETTES", bold=True,
                               font_size=dp(10), color=get_theme_color('text_dark'),
                               size_hint_y=None, height=dp(40)))
        for lbl, hint in [("Modèle:", "58mm x 40mm"), ("Colonnes:", "3"),
                           ("Police:", "Segoe UI"), ("Taille police:", "10")]:
            row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
            row.add_widget(Label(text=lbl, bold=True, color=get_theme_color('text_dark'),
                                  font_size=dp(9), size_hint_x=None, width=dp(100)))
            row.add_widget(TextInput(hint_text=hint, multiline=False))
            left.add_widget(row)

        for txt, col in [("✅ Inclure Prix", "#27ae60"), ("✅ Inclure Code Barre", "#3498db"),
                          ("✅ Inclure Désignation", "#8e44ad")]:
            left.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(9), size_hint_y=None, height=dp(40)))
        left.add_widget(Button(text="🖨️ IMPRIMER ÉTIQUETTES", background_normal='',
                                background_color=get_color_from_hex('#e74c3c'),
                                bold=True, font_size=dp(12), size_hint_y=None, height=dp(55)))
        main.add_widget(left)

        # Right: article selector
        right = BoxLayout(orientation='vertical', spacing=dp(8))
        with right.canvas.before: Color(1, 1, 1, 1); right.rect = Rectangle(pos=right.pos, size=right.size)
        right.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        right.add_widget(Label(text="📦 SÉLECTIONNER ARTICLES", bold=True, font_size=dp(10),
                                color=get_theme_color('text_dark'), size_hint_y=None, height=dp(40)))
        sf = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        sf.add_widget(TextInput(hint_text="🔍 Chercher article...", multiline=False))
        sf.add_widget(Button(text="Tout Sélectionner", background_normal='',
                             background_color=get_color_from_hex('#3498db'),
                             bold=True, font_size=dp(9), size_hint_x=None, width=dp(140)))
        right.add_widget(sf)
        right.add_widget(_thead(["✓", "CODE", "DÉSIGNATION", "P. VENTE", "QTÉ ÉTIQ."]))
        right.add_widget(_rows_scroll("Liste des articles live depuis datly.db"))
        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. CRÉDIT CLIENTS (credit_management_view.py)
# ─────────────────────────────────────────────
class CreditClientsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GESTION CRÉDIT CLIENTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        with content.canvas.before: Color(1, 1, 1, 1); Rectangle(pos=content.pos, size=content.size)

        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        kpis.add_widget(_kpi("TOTAL CRÉANCES", "0.000 DT", "#e74c3c"))
        kpis.add_widget(_kpi("EN RETARD > 30J", "0.000 DT", "#e67e22"))
        kpis.add_widget(_kpi("CLIENTS BLOQUÉS", "0", "#c0392b"))
        kpis.add_widget(_kpi("TAUX RECOUVREMENT", "0%", "#27ae60"))
        content.add_widget(kpis)

        top = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        top.add_widget(TextInput(hint_text="🔍 Rechercher client...", multiline=False))
        for txt, col in [("📋 Statement", "#3498db"), ("💳 Encaisser", "#27ae60"),
                          ("🚫 Bloquer", "#e74c3c")]:
            top.add_widget(Button(text=txt, background_normal='',
                                  background_color=get_color_from_hex(col),
                                  bold=True, font_size=dp(9), size_hint_x=None, width=dp(100)))
        content.add_widget(top)

        content.add_widget(_thead(["CLIENT", "SOLDE DÛ", "LIMITE CRÉDIT", "JOURS RETARD", "STATUT"], '#e74c3c'))
        content.add_widget(_rows_scroll("Créances clients live depuis datly.db"))
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. PROMOTIONS (promotions_management.py)
# ─────────────────────────────────────────────
class PromotionsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GESTION DES PROMOTIONS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        top = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        top.add_widget(Label(text="📢 PROMOTIONS ACTIVES", bold=True, font_size=dp(13),
                              color=get_theme_color('text_dark')))
        top.add_widget(Button(text="+ Nouvelle Promo", background_normal='',
                              background_color=get_color_from_hex('#27ae60'),
                              bold=True, font_size=dp(10), size_hint_x=None, width=dp(150)))
        content.add_widget(top)

        content.add_widget(_thead(["CODE", "DÉSIGNATION", "TYPE REMISE", "VALEUR", "DATE DÉBUT", "DATE FIN", "STATUT"]))
        content.add_widget(_rows_scroll("Promotions live depuis datly.db"))

        footer = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for txt, col in [("📊 Rapport Impact", "#3498db"), ("🔄 Sync POS", "#27ae60"),
                          ("🗑️ Supprimer", "#e74c3c")]:
            footer.add_widget(Button(text=txt, background_normal='',
                                     background_color=get_color_from_hex(col),
                                     bold=True, font_size=dp(10)))
        content.add_widget(footer)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 8. PURCHASE STATS (purchase_stats_view.py)
# ─────────────────────────────────────────────
class AchatStatsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("STATISTIQUES ACHATS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        kpis.add_widget(_kpi("TOTAL ACHATS", "0.000 DT", "#16a085"))
        kpis.add_widget(_kpi("FOURNISSEURS", "0", "#3498db"))
        kpis.add_widget(_kpi("FACTURES IMPAYÉES", "0.000 DT", "#e74c3c"))
        kpis.add_widget(_kpi("RETOURS", "0.000 DT", "#e67e22"))
        content.add_widget(kpis)

        content.add_widget(_thead(["FOURNISSEUR", "NB FACTURES", "TOTAL HT", "TVA", "TOTAL TTC", "PAYÉ", "RESTE DÛ"],
                                   '#16a085'))
        content.add_widget(_rows_scroll("Statistiques achats live depuis datly.db"))

        footer = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for txt, col in [("📊 Rapport mensuel", "#16a085"), ("📄 Export Excel", "#27ae60"),
                          ("🖨️ Imprimer", "#2c3e50")]:
            footer.add_widget(Button(text=txt, background_normal='',
                                     background_color=get_color_from_hex(col),
                                     bold=True, font_size=dp(10)))
        content.add_widget(footer)
        root.add_widget(content)
        self.add_widget(root)

