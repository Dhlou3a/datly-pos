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
# 1. OFFRE DE PRIX / PROFORMA (offre_prix.py)
# ─────────────────────────────────────────────
class OffrePrixScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("OFFRE DE PRIX / DEVIS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ecf0f1')

        # Top: List & Form
        top = BoxLayout(size_hint_y=None, height=dp(150), spacing=dp(10))
        
        # List of offers
        olist = BoxLayout(orientation='vertical')
        _card_bg(olist)
        olist.add_widget(Label(text="LISTE DES OFFRES / DEVIS", bold=True, font_size=dp(9), color='#2980b9'))
        olist.add_widget(_scroll_table(["ID", "LIBELLÉ", "EXPIRATION", "OBS."], data_text="Offres existantes..."))
        top.add_widget(olist)

        # Form
        oform = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(250), padding=dp(10), spacing=dp(5))
        _card_bg(oform)
        oform.add_widget(Label(text="DÉTAILS OFFRE", bold=True, font_size=dp(9), color='#2980b9'))
        oform.add_widget(TextInput(hint_text="Libellé (ex: GOLD)", multiline=False))
        oform.add_widget(TextInput(hint_text="Expiration (YYYY-MM-DD)", multiline=False))
        oform.add_widget(Button(text="ENREGISTRER ✔", background_normal='', background_color=get_color_from_hex('#009432'), bold=True))
        top.add_widget(oform)
        main.add_widget(top)

        # Bottom: Articles & Clients
        bot = BoxLayout(spacing=dp(10))
        
        # Articles
        art_box = BoxLayout(orientation='vertical')
        _card_bg(art_box)
        art_box.add_widget(Label(text="ARTICLES D'OFFRE", bold=True, font_size=dp(9), color='#2980b9'))
        art_box.add_widget(_scroll_table(["REF", "DÉSIGNATION", "HT", "TVA%", "TTC"], data_text="Lignes articles de l'offre..."))
        bot.add_widget(art_box)

        # Clients
        cli_box = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(200))
        _card_bg(cli_box)
        cli_box.add_widget(Label(text="CLIENTS CACILES", bold=True, font_size=dp(9), color='#2980b9'))
        cli_box.add_widget(_scroll_table(["NUMÉRO", "CLIENT"], data_text="Clients ciblés..."))
        bot.add_widget(cli_box)
        main.add_widget(bot)

        # Footer Actions
        footer = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        for txt, col in [("🗑 Supprimer", "#EA2027"), ("➕ Ajouter Client", "#006266"), ("🖨 Imprimer / PDF", "#7f8c8d")]:
            footer.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True))
        main.add_widget(footer)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. BON DE CHARGEMENT LOGISTIQUE (bon_chargement.py)
# ─────────────────────────────────────────────
class BonChargementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("BON DE CHARGEMENT / LOGISTIQUE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ecf0f1')

        # Tabs bar (Simulated)
        tabs = BoxLayout(size_hint_y=None, height=dp(40))
        tabs.add_widget(Button(text="EN-TÊTE / ROUTE", background_normal='', background_color=get_color_from_hex('#3498db'), bold=True))
        tabs.add_widget(Button(text="REMPLISSAGE / ARTICLES", background_normal='', background_color=get_color_from_hex('#ffffff'), color=[0,0,0,1], bold=True))
        main.add_widget(tabs)

        # Header Details
        hdr = BoxLayout(size_hint_y=None, height=dp(120), spacing=dp(10))
        # Logistic info
        logi = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(5))
        _card_bg(logi)
        logi.add_widget(Label(text="CHAUFFEUR / VÉHICULE", bold=True, font_size=dp(8), color='#3498db'))
        logi.add_widget(TextInput(hint_text="Chauffeur...", multiline=False))
        logi.add_widget(TextInput(hint_text="Camion / Plaque...", multiline=False))
        hdr.add_widget(logi)
        # Route info
        route = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(5))
        _card_bg(route)
        route.add_widget(Label(text="DÉPÔT / DESTINATION", bold=True, font_size=dp(8), color='#3498db'))
        route.add_widget(TextInput(hint_text="De: Dépôt Source...", multiline=False))
        route.add_widget(TextInput(hint_text="À: Secteur / Client...", multiline=False))
        hdr.add_widget(route)
        main.add_widget(hdr)

        # Articles Area
        main.add_widget(_scroll_table(["CODE", "DÉSIGNATION", "QTÉ", "PUMP (ACHAT)", "PV HT", "TTC VENTE"], data_text="Articles à charger dans le camion..."))

        # Footer Summary
        footer = BoxLayout(size_hint_y=None, height=dp(100), spacing=dp(10))
        # Observation
        obs = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(obs)
        obs.add_widget(Label(text="OBSERVATION", bold=True, font_size=dp(8), color=get_theme_color('text_grey')))
        obs.add_widget(TextInput(hint_text="Commentaire logistique...", multiline=True))
        footer.add_widget(obs)
        # Totals
        tots = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(250), padding=dp(10))
        _card_bg(tots)
        for lbl, val in [("TTC ACHAT (VAL):", "0.000 DT"), ("TTC VENTE (EST):", "0.000 DT"), ("TOTAL LIGNES:", "0")]:
            r = BoxLayout()
            r.add_widget(Label(text=lbl, font_size=dp(9), color=get_theme_color('text_grey')))
            r.add_widget(Label(text=val, bold=True, font_size=dp(11), color='#2c3e50'))
            tots.add_widget(r)
        footer.add_widget(tots)
        main.add_widget(footer)

        # Bottom Actions
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        for txt, col in [("💾 Enregistrer", "#34495e"), ("✅ Confirmer & Déduire Stock", "#27ae60"), ("🖨 Imprimer Bon", "#f39c12")]:
            abar.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. CORRECTION MANUELLE STOCK (stock_adjustment_ui.py)
# ─────────────────────────────────────────────
class StockAdjustmentScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CORRECTION / AJUSTEMENT STOCK")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f0f2f5')

        # Left: Search & Info
        left = BoxLayout(orientation='vertical', spacing=dp(15))
        
        # Search Box
        sbox = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10), size_hint_y=None, height=dp(120))
        _card_bg(sbox)
        sbox.add_widget(Label(text="🔍 RECHERCHER L'ARTICLE À CORRIGER", bold=True, font_size=dp(10), color='#2c3e50'))
        entry_row = BoxLayout(spacing=dp(10))
        entry_row.add_widget(TextInput(hint_text="Scannez ou entrez nom...", multiline=False))
        entry_row.add_widget(Button(text="RECHERCHER", background_normal='', background_color=get_color_from_hex('#3498db'), bold=True, size_hint_x=None, width=dp(120)))
        sbox.add_widget(entry_row)
        left.add_widget(sbox)

        # Product Info Info
        info = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10), size_hint_y=None, height=dp(110))
        _card_bg(info)
        info.add_widget(Label(text="ARTICLE SÉLECTIONNÉ", font_size=dp(8), color='#95a5a6'))
        row = BoxLayout()
        row.add_widget(Label(text="Nom de l'article ici...", bold=True, font_size=dp(14), color='#2980b9'))
        row.add_widget(BoxLayout(orientation='vertical', size_hint_x=None, width=dp(100)))
        rcol = row.children[0]
        rcol.add_widget(Label(text="STOCK ACTUEL", font_size=dp(8), color='#95a5a6'))
        rcol.add_widget(Label(text="0.00", bold=True, font_size=dp(18), color='#2c3e50'))
        info.add_widget(row)
        left.add_widget(info)

        # Recent Logs
        logs = BoxLayout(orientation='vertical')
        _card_bg(logs)
        logs.add_widget(Label(text="📋 DERNIERS MOUVEMENTS / CORRECTIONS", bold=True, font_size=dp(9), color='#2c3e50', size_hint_y=None, height=dp(35)))
        logs.add_widget(_scroll_table(["DATE", "AVANT", "APRÈS", "Δ", "MOTIF"]))
        left.add_widget(logs)
        main.add_widget(left)

        # Right: Correction Form
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(280), spacing=dp(15))
        
        # Correction Card
        corr = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        _card_bg(corr)
        corr.add_widget(Label(text="✏️ NOUVELLE QTÉ RÉELLE", bold=True, font_size=dp(10), color='#e74c3c'))
        
        qwrap = BoxLayout(size_hint_y=None, height=dp(80), padding=dp(5))
        _card_bg(qwrap, '#fff5f5')
        qinp = TextInput(text="0.00", font_size=dp(30), halign='center', background_color=[0,0,0,0], foreground_color=get_color_from_hex('#c0392b'))
        qwrap.add_widget(qinp)
        corr.add_widget(qwrap)

        # Quick Adjust Buttons
        adj = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        for t, c in [("-10", "#e74c3c"), ("-1", "#e74c3c"), ("+1", "#27ae60"), ("+10", "#27ae60")]:
            adj.add_widget(Button(text=t, background_normal='', background_color=get_color_from_hex(c), bold=True))
        corr.add_widget(adj)

        corr.add_widget(Label(text="MOTIF DE CORRECTION", font_size=dp(8), color='#636e72', padding=[0, dp(10)]))
        corr.add_widget(TextInput(hint_text="Ex: Erreur inventaire...", multiline=False))
        
        corr.add_widget(BoxLayout()) # Spacer
        corr.add_widget(Button(text="✔ APPLIQUER CORRECTION", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_y=None, height=dp(60)))
        corr.add_widget(Button(text="🔄 Réinitialiser", background_normal='', background_color=get_color_from_hex('#dfe6e9'), color=[0,0,0,1], size_hint_y=None, height=dp(40)))
        right.add_widget(corr)
        main.add_widget(right)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. DÉCLARATION PERTE / AVARIE (stock_loss_gui.py)
# ─────────────────────────────────────────────
class StockLossScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("PERTE / AVARIE STOCK")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Header Info
        hdr = BoxLayout(size_hint_y=None, height=dp(80), padding=dp(10), spacing=dp(15))
        _card_bg(hdr)
        hdr.add_widget(Label(text="🗑️ PERTE STOCK", bold=True, font_size=dp(14), color='#c0392b'))
        for lbl, hint in [("N° Perte:", "PRT-..."), ("Date:", "YYYY-MM-DD"), ("Type:", "Casse/Avarie")]:
            col = BoxLayout(orientation='vertical')
            col.add_widget(Label(text=lbl, font_size=dp(8), color=get_theme_color('text_grey')))
            col.add_widget(TextInput(hint_text=hint, multiline=False))
            hdr.add_widget(col)
        main.add_widget(hdr)

        # Toolbar
        tbar = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        tbar.add_widget(TextInput(hint_text="Scanner ou chercher article...", multiline=False))
        tbar.add_widget(Button(text="＋ SAISIE MANUELLE", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(140)))
        tbar.add_widget(Button(text="🗑 SUPPRIMER", background_normal='', background_color=get_color_from_hex('#ecf0f1'), color=[1,0,0,1], size_hint_x=None, width=dp(110)))
        main.add_widget(tbar)

        # Grid
        main.add_widget(_scroll_table(["RÉF", "DÉSIGNATION", "QTÉ", "P.U. HT", "TVA%", "TOTAL HT"], header_color='#c0392b'))

        # Totals Footer
        foot = BoxLayout(size_hint_y=None, height=dp(90), spacing=dp(10))
        foot.add_widget(BoxLayout()) # Spacer
        tots = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(250), padding=dp(10))
        _card_bg(tots)
        tots.add_widget(Label(text="TOTAL HT PERTE: 0.000 DT", font_size=dp(9), color=get_theme_color('text_grey')))
        tots.add_widget(Label(text="TOTAL TVA RÉGUL: 0.000 DT", font_size=dp(9), color=get_theme_color('text_grey')))
        tots.add_widget(Label(text="VALEUR NETTE PERTE", bold=True, font_size=dp(10), color='#c0392b'))
        tots.add_widget(Label(text="0.000 DT", bold=True, font_size=dp(18), color='#c0392b'))
        foot.add_widget(tots)
        main.add_widget(foot)

        # Actions
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        for txt, col in [("💾 Brouillon", "#3498db"), ("✅ Valider Perte", "#c0392b"), ("🖨 Imprimer", "#f39c12"), ("📋 Historique", "#8e44ad")]:
            abar.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. RÉCONCILIATION D'INVENTAIRE (inventory_reconciliation_gui.py)
# ─────────────────────────────────────────────
class InventoryReconScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("RÉCONCILIATION D'INVENTAIRE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f7fa')

        # Dashboard KPIs
        kpis = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        kpis.add_widget(_kpi("TOTAL ARTICLES", "1,240", "#3498db"))
        kpis.add_widget(_kpi("COMPTÉS (30J)", "1,150", "#27ae60"))
        kpis.add_widget(_kpi("NON COMPTÉS", "90", "#e74c3c"))
        kpis.add_widget(_kpi("ÉCART %", "-7.2%", "#f39c12"))
        main.add_widget(kpis)

        # Filter Bar
        filt = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        search = BoxLayout(size_hint_x=None, width=dp(250), padding=dp(5))
        _card_bg(search)
        search.add_widget(Label(text="🔍", size_hint_x=None, width=dp(25)))
        search.add_widget(TextInput(hint_text="Rechercher...", multiline=False))
        filt.add_widget(search)
        for opt in ["Tous", "Écart Critique"]:
            filt.add_widget(Button(text=opt, size_hint_x=None, width=dp(120)))
        filt.add_widget(BoxLayout()) # Spacer
        filt.add_widget(Button(text="🔄 Actualiser", background_normal='', background_color=get_color_from_hex('#3498db'), bold=True, size_hint_x=None, width=dp(120)))
        main.add_widget(filt)

        # Table
        main.add_widget(_scroll_table(["ID", "CODE", "DÉSIGNATION", "BARCODE", "SYSTEM QTÉ", "STATUT"]))

        # Action Buttons
        abar = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(5))
        for txt, col in [("✓ Enregistrer Comptage", "#27ae60"), ("0 Marquer Zéro", "#e74c3c"), 
                          ("🔕 Ignorer", "#95a5a6"), ("📄 Exporter PDF", "#2c3e50")]:
            abar.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. GESTION DES PACKS PROMO (pack_management.py)
# ─────────────────────────────────────────────
class PackManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GESTION DES PACKS PROMO")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Left: Source Articles
        left = BoxLayout(orientation='vertical', spacing=dp(10))
        _card_bg(left)
        left.add_widget(Label(text="1. SÉLECTIONNER ARTICLES", bold=True, font_size=dp(10), color='#2c3e50', padding=[0, dp(10)]))
        lsearch = BoxLayout(size_hint_y=None, height=dp(40), padding=[dp(10), 0])
        lsearch.add_widget(Label(text="🔍", size_hint_x=None, width=dp(25)))
        lsearch.add_widget(TextInput(hint_text="Chercher article...", multiline=False))
        left.add_widget(lsearch)
        left.add_widget(_scroll_table(["CODE", "NOM", "PRIX UNIT"]))
        left.add_widget(Button(text="Ajouter au Pack  ➡️", background_normal='', background_color=get_color_from_hex('#3498db'), bold=True, size_hint_y=None, height=dp(50)))
        main.add_widget(left)

        # Right: Pack Definition
        right = BoxLayout(orientation='vertical', spacing=dp(10))
        _card_bg(right)
        right.add_widget(Label(text="2. DÉFINITION DU PACK", bold=True, font_size=dp(10), color='#2c3e50', padding=[0, dp(10)]))
        
        # Info info
        info = BoxLayout(size_hint_y=None, height=dp(100), spacing=dp(10), padding=dp(10))
        for lbl, hint in [("Nom du Pack", "Ex: Pack Ramadhan"), ("Code Pack", "P-...")]:
            c = BoxLayout(orientation='vertical')
            c.add_widget(Label(text=lbl, font_size=dp(8), color='#7f8c8d'))
            c.add_widget(TextInput(hint_text=hint, multiline=False))
            info.add_widget(c)
        right.add_widget(info)

        # Pricing Row
        prices = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10), padding=dp(10))
        # Public
        p1 = BoxLayout(orientation='vertical')
        p1.add_widget(Label(text="PRIX VENTE PUBLIC", font_size=dp(8), color='#e74c3c', bold=True))
        p1.add_widget(TextInput(text="100.000", font_size=dp(16), foreground_color=get_color_from_hex('#e74c3c')))
        prices.add_widget(p1)
        # Real
        p2 = BoxLayout(orientation='vertical')
        p2.add_widget(Label(text="PRIX TOTAL RÉEL", font_size=dp(8), color='#7f8c8d'))
        p2.add_widget(Label(text="115.450 DT", font_size=dp(16), bold=True, color='#7f8c8d'))
        prices.add_widget(p2)
        right.add_widget(prices)

        # Components
        right.add_widget(_scroll_table(["CODE", "NOM", "QTÉ", "S.TOTAL", "DEL"]))
        
        # Footer Action
        foot = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10), padding=dp(10))
        _card_bg(foot, '#f8f9fa')
        foot.add_widget(Label(text="Économie: 15.450 DT", bold=True, color='#27ae60'))
        foot.add_widget(BoxLayout()) # Spacer
        foot.add_widget(Button(text="💾 Enregistrer Pack", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(180)))
        right.add_widget(foot)
        
        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. CONSOMMATION INTERNE (internal_consumption_view.py)
# ─────────────────────────────────────────────
class InternalConsumptionScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CONSOMMATION INTERNE / FOURNITURES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ffffff')

        # Left: Grid
        left = BoxLayout(orientation='vertical', spacing=dp(10))
        # Add bar
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        _card_bg(abar, '#f8f9fa')
        abar.add_widget(Label(text="Barcode:", font_size=dp(9), bold=True))
        abar.add_widget(TextInput(hint_text="Nom ou code...", multiline=False))
        abar.add_widget(Label(text="Qté:", font_size=dp(9), bold=True, size_hint_x=None, width=dp(40)))
        abar.add_widget(TextInput(text="1", multiline=False, size_hint_x=None, width=dp(60)))
        abar.add_widget(Button(text="➕ Ajouter", background_normal='', background_color=get_color_from_hex('#5f27cd'), bold=True, size_hint_x=None, width=dp(110)))
        left.add_widget(abar)
        left.add_widget(_scroll_table(["RÉF", "DÉSIGNATION", "QTÉ", "PUMP", "S.TOTAL"], header_color='#5f27cd'))
        main.add_widget(left)

        # Right: Sidebar
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(200), padding=dp(10), spacing=dp(10))
        _card_bg(side, '#f8f9fa')
        side.add_widget(Label(text="DOCUMENT", font_size=dp(8), bold=True, color='#95a5a6'))
        side.add_widget(TextInput(text="CNS-2023001", readonly=True))
        
        for lbl, opt in [("Bénéficiaire:", "Administration"), ("Motif:", "Usage Interne")]:
            side.add_widget(Label(text=lbl, font_size=dp(9), padding=[0, dp(5)]))
            side.add_widget(Button(text=opt, font_size=dp(9)))
        
        side.add_widget(BoxLayout()) # Spacer
        side.add_widget(Button(text="✅ Valider le Bon", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_y=None, height=dp(50)))
        side.add_widget(Button(text="✏️ Modifier", background_normal='', background_color=get_color_from_hex('#3498db'), bold=True, size_hint_y=None, height=dp(45)))
        main.add_widget(side)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 8. TRANSFERT INTER-DÉPÔT (inter_depot_transfer_view.py)
# ─────────────────────────────────────────────
class InterDepotTransferScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("LOGISTIQUE / TRANSFERT INTER-DÉPÔT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ecf0f1')

        # Dashboard
        kpis = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10))
        kpis.add_widget(_kpi("TRANSFERTS (MOIS)", "12", "#3498db"))
        kpis.add_widget(_kpi("EN TRANSIT (VAL)", "14,200 DT", "#f39c12"))
        kpis.add_widget(_kpi("VALIDÉS", "8", "#27ae60"))
        main.add_widget(kpis)

        # Filters
        filt = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        _card_bg(filt)
        filt.add_widget(Button(text="+ Nouveau", background_normal='', background_color=get_color_from_hex('#e67e22'), bold=True, size_hint_x=None, width=dp(120)))
        filt.add_widget(Label(text="De:", size_hint_x=None, width=dp(30)))
        filt.add_widget(Button(text="Tous les dépôts", size_hint_x=None, width=dp(130)))
        filt.add_widget(Label(text="À:", size_hint_x=None, width=dp(30)))
        filt.add_widget(Button(text="Dépôt Principal", size_hint_x=None, width=dp(130)))
        filt.add_widget(TextInput(hint_text="Réf...", multiline=False))
        filt.add_widget(Button(text="🔍 Filtrer", background_normal='', background_color=get_color_from_hex('#34495e'), bold=True, size_hint_x=None, width=dp(100)))
        main.add_widget(filt)

        # Grid & Side
        mid = BoxLayout(spacing=dp(10))
        mid.add_widget(_scroll_table(["DATE", "REFERENCE", "ROUTE", "ARTICLES", "TOTAL TTC", "STATUT"]))
        
        # Side Actions
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(200), spacing=dp(10))
        _card_bg(side, '#f5f6fa')
        side.add_widget(Label(text="ACTIONS LOGISTIQUE", bold=True, font_size=dp(9), color='#7f8c8d', padding=[0, dp(10)]))
        for txt, col in [("👁️ Détails Bon", "#3498db"), ("🚚 Suivi Mvmt", "#f39c12"), ("🖨️ Imprimer TRF", "#34495e"), 
                          ("✅ Confirmer Réception", "#27ae60"), ("📊 Rapport", "#8e44ad")]:
            side.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True, font_size=dp(9), size_hint_y=None, height=dp(45)))
        mid.add_widget(side)
        main.add_widget(mid)

        root.add_widget(main)
        self.add_widget(root)

