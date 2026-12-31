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
# 1. GRAND LIVRE UNIFIÉ (unified_financial_view.py)
# ─────────────────────────────────────────────
class UnifiedFinancialLedgerScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GRAND LIVRE FINANCIER UNIFIÉ")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f1f2f6')

        # KPI Ribbon
        hd = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(15))
        hd.add_widget(_kpi("RECETTES (TOTAL)", "145,200 DT", "#27ae60"))
        hd.add_widget(_kpi("DÉPENSES (TOTAL)", "82,450 DT", "#e74c3c"))
        hd.add_widget(_kpi("SOLDE NET", "62,750 DT", "#2980b9"))
        main.add_widget(hd)

        # Filters
        fbar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        _card_bg(fbar)
        fbar.add_widget(Label(text="Flux:", color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(50)))
        fbar.add_widget(Button(text="Tout ▽", size_hint_x=None, width=dp(150)))
        fbar.add_widget(Label(text="Cat:", color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(50)))
        fbar.add_widget(Button(text="Tout ▽", size_hint_x=None, width=dp(150)))
        fbar.add_widget(BoxLayout()) # Spacer
        fbar.add_widget(Button(text="🖨️ PDF", background_normal='', background_color=get_color_from_hex('#34495e'), bold=True, size_hint_x=None, width=dp(100)))
        main.add_widget(fbar)

        # Table
        main.add_widget(_scroll_table(["DATE", "SOUR.", "DESCRIPTION", "TIERS / BÉNÉFICIAIRE", "RÉF", "MNT", "FLUX"]))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. RETENUE À LA SOURCE (withholding_tax_view.py)
# ─────────────────────────────────────────────
class WithholdingTaxScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CERTIFICATS DE RETENUE À LA SOURCE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Form Header
        hdr = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(140), padding=dp(15), spacing=dp(10))
        _card_bg(hdr)
        tk_row = BoxLayout(size_hint_y=None, height=dp(40))
        tk_row.add_widget(Label(text="⚙️ NOUVEAU CERTIFICAT", bold=True, color=get_color_from_hex('#2c3e50'), font_size=dp(10)))
        tk_row.add_widget(BoxLayout()) # Spacer
        tk_row.add_widget(Button(text="➕ Créer", background_color=get_color_from_hex('#27ae60'), size_hint_x=None, width=dp(120)))
        hdr.add_widget(tk_row)
        
        form = BoxLayout(spacing=dp(10))
        for l, v in [("Fournisseur", "Sélect."), ("N° Cert.", "RS-2023..."), ("Taux", "1.5%"), ("Date", "2023-11-20")]:
            col = BoxLayout(orientation='vertical', spacing=dp(5))
            col.add_widget(Label(text=l, color=get_color_from_hex('#7f8c8d'), font_size=dp(8), bold=True))
            col.add_widget(TextInput(text=v, multiline=False))
            form.add_widget(col)
        hdr.add_widget(form)
        main.add_widget(hdr)

        # Body Split
        body = BoxLayout(spacing=dp(15))
        # Left: Lines
        left = _scroll_table(["FACTURE N°", "DATE", "MNT TTC", "ASSIETTE", "%", "RS"])
        _card_bg(left)
        left.add_widget(Button(text="🔗 Importer Factures", background_color=get_color_from_hex('#3498db'), size_hint_y=None, height=dp(40)))
        body.add_widget(left)
        
        # Right: Hist
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(300), spacing=dp(10))
        r_box = _scroll_table(["N° CERT.", "DATE", "RS TOTAL"])
        r_box.add_widget(Label(text="TOTAL RETENU", color=get_color_from_hex('#7f8c8d'), bold=True, size_hint_y=None, height=dp(30)))
        r_box.add_widget(Label(text="245.120 DT", color=get_color_from_hex('#c0392b'), bold=True, font_size=dp(16), size_hint_y=None, height=dp(40)))
        right.add_widget(r_box)
        
        for t, c in [("💾 Enregistrer", "#2980b9"), ("🖨️ Imprimer", "#2c3e50"), ("📋 Journal", "#7f8c8d")]:
            right.add_widget(Button(text=t, background_normal='', background_color=get_color_from_hex(c), bold=True, size_hint_y=None, height=dp(45)))
        body.add_widget(right)
        main.add_widget(body)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. DÉCLARATION TVA (vat_report_view.py)
# ─────────────────────────────────────────────
class VATReportScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("DÉCLARATION MENSUELLE DE TVA")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f1f2f6')

        # Control
        ctrl = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        _card_bg(ctrl)
        ctrl.add_widget(Label(text="Mois:", color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(60)))
        ctrl.add_widget(TextInput(text="11", size_hint_x=None, width=dp(60)))
        ctrl.add_widget(Label(text="Année:", color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(60)))
        ctrl.add_widget(TextInput(text="2023", size_hint_x=None, width=dp(100)))
        ctrl.add_widget(BoxLayout()) # Spacer
        ctrl.add_widget(Button(text="🔄 Actualiser", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(120)))
        main.add_widget(ctrl)

        # Tables Split
        split = BoxLayout(spacing=dp(15))
        sc = _scroll_table(["TAUX", "BASE HT", "FODEC", "TVA DUE"], header_color='#27ae60')
        sc.add_widget(Label(text="TVA COLLECTÉE (VENTES)", color=get_color_from_hex('#27ae60'), bold=True, size_hint_y=None, height=dp(30)))
        split.add_widget(sc)
        
        pc = _scroll_table(["TAUX", "BASE HT", "FODEC", "TVA DUE"], header_color='#c0392b')
        pc.add_widget(Label(text="TVA DÉDUCTIBLE (ACHATS)", color=get_color_from_hex('#c0392b'), bold=True, size_hint_y=None, height=dp(30)))
        split.add_widget(pc)
        main.add_widget(split)

        # Net Position Footer
        net = BoxLayout(size_hint_y=None, height=dp(70), padding=dp(15))
        _card_bg(net, '#dfe6e9')
        net.add_widget(Label(text="TVA À PAYER (SOLDE NET): 1,245.300 DT", bold=True, color=get_color_from_hex('#c0392b'), font_size=dp(14)))
        main.add_widget(net)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. RH & GESTION PAIE (hr_management_view.py)
# ─────────────────────────────────────────────
class HRManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("PERSONNEL & GESTION DES SALAIRES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f1f2f6')

        # KPI Header
        hd = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(15))
        hd.add_widget(_kpi("SALAIRES MOIS", "14,250 DT", "#2c3e50"))
        hd.add_widget(_kpi("TOTAL AVANCES", "1,820 DT", "#e74c3c"))
        hd.add_widget(_kpi("NB EMPLOYÉS", "8", "#2980b9"))
        hd.add_widget(_kpi("PROCHAINE PAIE", "30/11", "#27ae60"))
        main.add_widget(hd)

        # Content
        body = BoxLayout(spacing=dp(15))
        # Left: List
        left = BoxLayout(orientation='vertical', spacing=dp(10))
        l_bar = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        l_bar.add_widget(Button(text="+ Engager", background_color=get_color_from_hex('#27ae60'), size_hint_x=None, width=dp(120)))
        l_bar.add_widget(Button(text="✏️ Modifier", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(120)))
        left.add_widget(l_bar)
        left.add_widget(_scroll_table(["ID", "NOM & PRÉNOM", "POSTE", "SALAIRE", "AVANCE"]))
        body.add_widget(left)
        
        # Right: Advance
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(320), spacing=dp(15))
        adv_p = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        _card_bg(adv_p)
        adv_p.add_widget(Label(text="💸 ACCORDER UNE AVANCE", bold=True, color=get_color_from_hex('#2c3e50'), font_size=dp(9)))
        adv_p.add_widget(TextInput(hint_text="Rechercher employé...", multiline=False))
        adv_p.add_widget(TextInput(hint_text="Montant (DT)", multiline=False))
        adv_p.add_widget(Button(text="✅ Valider l'Avance", background_normal='', background_color=get_color_from_hex('#e74c3c'), bold=True))
        right.add_widget(adv_p)
        
        hist = _scroll_table(["DATE", "TYPE", "MNT", "STATUT"])
        hist.add_widget(Label(text="📜 HISTORIQUE PAIE", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30)))
        right.add_widget(hist)
        body.add_widget(right)
        
        main.add_widget(body)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. SERVICE APRÈS-VENTE (repair_management_gui.py)
# ─────────────────────────────────────────────
class RepairManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CENTRE SAV & RÉPARATIONS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Dashboard Boxes
        hd = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(15))
        hd.add_widget(_kpi("EN ATTENTE", "12", "#f1c40f"))
        hd.add_widget(_kpi("EN COURS", "5", "#3498db"))
        hd.add_widget(_kpi("À LIVRER", "8", "#2ecc71"))
        hd.add_widget(_kpi("TOTAL JOUR", "4", "#9b59b6"))
        main.add_widget(hd)

        # Toolbar
        tbar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        _card_bg(tbar)
        tbar.add_widget(TextInput(hint_text="🔍 Chercher par N°, Client, IMEI...", multiline=False))
        tbar.add_widget(Button(text="Statut: Tous ▽", size_hint_x=None, width=dp(140)))
        tbar.add_widget(BoxLayout()) # Spacer
        tbar.add_widget(Button(text="+ NOUVELLE SAV", background_normal='', background_color=get_color_from_hex('#e74c3c'), bold=True, size_hint_x=None, width=dp(180)))
        main.add_widget(tbar)

        # Table
        main.add_widget(_scroll_table(["RÉF", "DATE", "CLIENT", "APPAREIL", "PANNE", "STATUT", "COÛT", "PRIX"]))

        # Action Bar
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        abar.add_widget(Button(text="🖨 IMPRIMER TICKET", background_color=get_color_from_hex('#34495e'), bold=True))
        abar.add_widget(Button(text="✏ MODIFIER", background_color=get_color_from_hex('#95a5a6'), bold=True))
        abar.add_widget(BoxLayout()) # Spacer
        abar.add_widget(Button(text="✅ VALIDER & LIVRER", background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(250)))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. FIDÉLITÉ CLIENTS (loyalty_management_view.py)
# ─────────────────────────────────────────────
class LoyaltyManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("PROGRAMME FIDÉLITÉ & MARKETING")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f1f2f6')

        # Rules Config
        cfg = BoxLayout(size_hint_y=None, height=dp(80), padding=dp(15), spacing=dp(10))
        _card_bg(cfg)
        cfg.add_widget(Label(text="Règle: 1 DT =", color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(100)))
        cfg.add_widget(TextInput(text="1", size_hint_x=None, width=dp(60)))
        cfg.add_widget(Label(text="Point(s)", color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(70)))
        cfg.add_widget(Label(text=" | 100 Pts =", color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(100)))
        cfg.add_widget(TextInput(text="5.000", size_hint_x=None, width=dp(80)))
        cfg.add_widget(Label(text="DT Remise", color=get_color_from_hex('#2c3e50')))
        cfg.add_widget(Button(text="💾 Sauver", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(100)))
        main.add_widget(cfg)

        # Tables Split
        split = BoxLayout(spacing=dp(15))
        # Points
        pts = _scroll_table(["CLIENT", "TOTAL DÉPENSÉ", "POINTS", "REMISE DISP."], header_color='#3498db')
        pts.add_widget(TextInput(hint_text="🔍 Chercher client...", multiline=False))
        split.add_widget(pts)
        
        # Promo/Coupons
        prm = BoxLayout(orientation='vertical', spacing=dp(10))
        p_act = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        p_act.add_widget(Button(text="+ Coupon", background_color=get_color_from_hex('#27ae60'), bold=True))
        p_act.add_widget(Button(text="📧 Campagne SMS", background_color=get_color_from_hex('#f39c12'), bold=True))
        prm.add_widget(p_act)
        prm.add_widget(_scroll_table(["CODE", "TYPE", "REMISE", "EXPIRATION"]))
        split.add_widget(prm)
        
        main.add_widget(split)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. GESTION DES PROMOTIONS (promotions_management.py)
# ─────────────────────────────────────────────
class PromotionsManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CENTRE DES PROMOTIONS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#ecf0f1')

        # Add Promo Form
        add = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(150), padding=dp(15), spacing=dp(10))
        _card_bg(add)
        add.add_widget(Label(text="NOUVELLE PROMOTION", bold=True, color=get_color_from_hex('#e74c3c'), font_size=dp(10), halign='left'))
        r1 = BoxLayout(spacing=dp(10))
        r1.add_widget(TextInput(hint_text="Nom de la promotion...", size_hint_x=0.4))
        r1.add_widget(TextInput(hint_text="Réduction %", size_hint_x=0.2))
        r1.add_widget(TextInput(text="2023-11-20", hint_text="Début", size_hint_x=0.2))
        r1.add_widget(TextInput(text="2023-12-31", hint_text="Fin", size_hint_x=0.2))
        add.add_widget(r1)
        add.add_widget(Button(text="+ AJOUTER PROMOTION", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True))
        main.add_widget(add)

        # List
        main.add_widget(_scroll_table(["ID", "NOM", "RÉDUCTION", "DÉBUT", "FIN", "STATUT"], header_color='#e74c3c'))

        # Actions
        foot = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for t, c in [("✏️ Modifier", "#3498db"), ("🗑️ Supprimer", "#e74c3c"), ("🔄 Actualiser", "#95a5a6")]:
            foot.add_widget(Button(text=t, background_normal='', background_color=get_color_from_hex(c), bold=True))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)

