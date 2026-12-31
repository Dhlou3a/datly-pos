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


def _scroll(text):
    sv = ScrollView()
    box = BoxLayout(orientation='vertical', size_hint_y=None)
    box.bind(minimum_height=box.setter('height'))
    box.add_widget(Label(text=text, color=get_theme_color('text_grey'),
                         size_hint_y=None, height=dp(40)))
    sv.add_widget(box)
    return sv


def _card_bg(widget, color='#ffffff'):
    with widget.canvas.before:
        Color(*get_color_from_hex(color))
        r = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(pos=lambda o, v: setattr(r, 'pos', o.pos),
                size=lambda o, v: setattr(r, 'size', o.size))


# ─────────────────────────────────────────────
# 1. BON DE SORTIE CAISSE (caisse_sortie_gui.py)
# ─────────────────────────────────────────────
class SortieCaisseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("BON DE SORTIE CAISSE / DÉPENSE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        _card_bg(main, '#f5f6fa')

        # Header Form
        hdr = BoxLayout(size_hint_y=None, height=dp(100), padding=dp(10), spacing=dp(10))
        _card_bg(hdr)
        hdr.add_widget(Label(text="🧾 SORTIE CAISSE", bold=True, font_size=dp(14),
                              color=get_theme_color('text_dark')))
        
        form_grid = BoxLayout(spacing=dp(10))
        for lbl, hint in [("N°:", "BS-..."), ("Tiers:", "Bénéficiaire..."), 
                           ("Nature:", "Dépense..."), ("Caisse:", "Principale")]:
            col = BoxLayout(orientation='vertical')
            col.add_widget(Label(text=lbl, bold=True, font_size=dp(8), color=get_theme_color('text_grey')))
            col.add_widget(TextInput(hint_text=hint, multiline=False))
            form_grid.add_widget(col)
        hdr.add_widget(form_grid)
        main.add_widget(hdr)

        # Lines Table
        main.add_widget(_thead(["COMPTE", "DESCRIPTION", "HT", "TVA%", "TVA", "TTC"]))
        main.add_widget(_scroll("Lignes de dépenses live depuis datly.db"))

        # Footer Actions & Totals
        footer = BoxLayout(size_hint_y=None, height=dp(140), spacing=dp(10))
        
        # Payment Info
        pay_box = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(5))
        _card_bg(pay_box, '#ecf0f1')
        pay_box.add_widget(Label(text="RÈGLEMENT & COMPTA", bold=True, font_size=dp(9), color=get_theme_color('text_dark')))
        for lbl, hint in [("Mode:", "Espèces"), ("Pièce:", "N° Chèque..."), ("Compte:", "Audit...")]:
            r = BoxLayout(spacing=dp(5))
            r.add_widget(Label(text=lbl, font_size=dp(8), color=get_theme_color('text_grey'), size_hint_x=0.4))
            r.add_widget(TextInput(hint_text=hint, multiline=False))
            pay_box.add_widget(r)
        footer.add_widget(pay_box)

        # Totals Card
        totals = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(250), padding=dp(10))
        _card_bg(totals)
        for lbl, val in [("Total HT:", "0.000 DT"), ("Total TVA:", "0.000 DT"), 
                          ("Timbre:", "1.000 DT"), ("NET À PAYER:", "1.000 DT")]:
            r = BoxLayout()
            r.add_widget(Label(text=lbl, font_size=dp(9), color=get_theme_color('text_grey')))
            r.add_widget(Label(text=val, bold=True, font_size=dp(11), color=get_color_from_hex('#e74c3c') if "NET" in lbl else '#2c3e50'))
            totals.add_widget(r)
        footer.add_widget(totals)
        main.add_widget(footer)

        # Action bar
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        for txt, col in [("💾 Brouillon", "#3498db"), ("✅ Valider & Payer", "#27ae60"), 
                          ("🖨 Imprimer", "#f39c12"), ("🗑 Supprimer", "#e74c3c")]:
            abar.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(9)))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. GESTION SAV / RÉPARATION (repair_management_gui.py)
# ─────────────────────────────────────────────
class RepairScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("SAV / RÉPARATIONS GSM")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # KPI Dashboard
        kpi_row = BoxLayout(size_hint_y=None, height=dp(65), spacing=dp(10))
        kpi_row.add_widget(_kpi("🕒 REÇU", "5", "#f1c40f"))
        kpi_row.add_widget(_kpi("🔧 EN COURS", "2", "#3498db"))
        kpi_row.add_widget(_kpi("✅ PRÊT", "8", "#2ecc71"))
        kpi_row.add_widget(_kpi("📅 TOTAL JOUR", "12", "#9b59b6"))
        main.add_widget(kpi_row)

        # Filter bar
        filter_bar = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        _card_bg(filter_bar)
        filter_bar.add_widget(Label(text="🔍", size_hint_x=None, width=dp(30)))
        filter_bar.add_widget(TextInput(hint_text="Client, IMEI, modèle...", multiline=False))
        filter_bar.add_widget(Button(text="Statut: TOUS", size_hint_x=None, width=dp(120)))
        filter_bar.add_widget(Button(text="+ NOUVELLE", background_normal='', background_color=get_color_from_hex('#e74c3c'), 
                                      bold=True, size_hint_x=None, width=dp(130)))
        main.add_widget(filter_bar)

        # Grid
        main.add_widget(_thead(["REF", "DATE", "CLIENT", "APPAREIL", "PANNE", "STATUT", "PRIX"]))
        main.add_widget(_scroll("Liste des réparations live depuis datly.db"))

        # Footer Actions
        footer = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for txt, col in [("🖨 Ticket Réception", "#34495e"), ("✏ Modifier", "#95a5a6"), 
                          ("✅ Valider & Livrer", "#27ae60")]:
            footer.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), 
                                     bold=True, font_size=dp(10)))
        main.add_widget(footer)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. ÉTIQUETTES STOCK (stock_labels_gui.py)
# ─────────────────────────────────────────────
class EtiquettesStockScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CENTRE D'IMPRESSION ÉTIQUETTES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Left: Search & Queue
        left = BoxLayout(orientation='vertical', spacing=dp(10))
        
        # Search Box
        search_box = BoxLayout(orientation='vertical', spacing=dp(5), padding=dp(10))
        _card_bg(search_box)
        search_box.add_widget(Label(text="1. RECHERCHER ARTICLES", bold=True, font_size=dp(10), color=get_color_from_hex('#1e3799')))
        inp = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        inp.add_widget(TextInput(hint_text="Nom ou code barre...", multiline=False))
        inp.add_widget(Button(text="🔍", size_hint_x=None, width=dp(45)))
        search_box.add_widget(inp)
        left.add_widget(search_box)

        # Queue
        queue_box = BoxLayout(orientation='vertical', spacing=dp(5))
        _card_bg(queue_box)
        queue_box.add_widget(Label(text="2. FILE D'ATTENTE", bold=True, font_size=dp(10), color=get_color_from_hex('#1e3799'), size_hint_y=None, height=dp(30)))
        queue_box.add_widget(_thead(["ARTICLE", "QTÉ", "PRIX"], '#1e3799'))
        queue_box.add_widget(_scroll("Articles en attente d'impression."))
        left.add_widget(queue_box)
        main.add_widget(left)

        # Right: Config & Preview
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(280), spacing=dp(10))
        
        # Config
        cfg = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(5))
        _card_bg(cfg)
        cfg.add_widget(Label(text="3. CONFIGURATION", bold=True, font_size=dp(10), color=get_color_from_hex('#1e3799')))
        cfg.add_widget(Label(text="Format:", font_size=dp(8), color=get_theme_color('text_grey')))
        cfg.add_widget(Button(text="Roll 50x30mm", font_size=dp(9)))
        for opt in ["Imprimer Prix", "Imprimer Code-barres", "Imprimer Nom"]:
            r = BoxLayout(size_hint_y=None, height=dp(30))
            r.add_widget(Label(text=opt, font_size=dp(9), color=get_theme_color('text_grey')))
            r.add_widget(Button(text="ON", size_hint_x=None, width=dp(50)))
            cfg.add_widget(r)
        right.add_widget(cfg)

        # Preview Placeholder
        preview = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(preview, '#bdc3c7')
        preview.add_widget(Label(text="APERÇU ÉTIQUETTE", bold=True, color=[1, 1, 1, 1]))
        card = BoxLayout(orientation='vertical', padding=dp(10), size_hint=(0.9, 0.6), pos_hint={'center_x': 0.5})
        _card_bg(card, '#ffffff')
        card.add_widget(Label(text="PRODUIT EXEMPLE", color=[0, 0, 0, 1], bold=True, font_size=dp(10)))
        card.add_widget(Label(text="||||||||||||||||||||||", color=[0, 0, 0, 1], font_size=dp(18)))
        card.add_widget(Label(text="12.500 TND", color=[1, 0, 0, 1], bold=True, font_size=dp(14)))
        preview.add_widget(card)
        right.add_widget(preview)

        # Master Print
        right.add_widget(Button(text="🖨️ IMPRIMER", background_normal='', background_color=get_color_from_hex('#1e3799'), 
                                 bold=True, size_hint_y=None, height=dp(60)))
        
        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. STATISTIQUES ARTICLES (article_stats.py)
# ─────────────────────────────────────────────
class StatsArticlesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ANALYSES & STATISTIQUES ARTICLES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = ScrollView()
        content = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15), size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        _card_bg(content, '#f5f6fa')

        # KPIs
        kpis = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(15))
        kpis.add_widget(_kpi("TOTAL ARTICLES", "1,240", "#3498db"))
        kpis.add_widget(_kpi("VALEUR STOCK", "45,200 DT", "#2ecc71"))
        kpis.add_widget(_kpi("STOCK FAIBLE", "24", "#e74c3c"))
        content.add_widget(kpis)

        # Charts row 1
        row1 = BoxLayout(size_hint_y=None, height=dp(250), spacing=dp(15))
        
        # Chart 1: Top Products
        c1 = BoxLayout(orientation='vertical', padding=dp(15))
        _card_bg(c1)
        c1.add_widget(Label(text="🏆 TOP 5 VENTES (VOLUME)", bold=True, color=get_theme_color('text_dark'), size_hint_y=None, height=dp(30)))
        # Barchart mock
        bars = BoxLayout(padding=[dp(10), dp(20)], spacing=dp(20))
        for h, c in [(0.9, '#3498db'), (0.7, '#e74c3c'), (0.6, '#f1c40f'), (0.5, '#2ecc71'), (0.4, '#9b59b6')]:
            b = BoxLayout(size_hint_y=h)
            with b.canvas.before: Color(*get_color_from_hex(c)); Rectangle(pos=b.pos, size=b.size)
            bars.add_widget(b)
        c1.add_widget(bars)
        row1.add_widget(c1)

        # Chart 2: Categories
        c2 = BoxLayout(orientation='vertical', padding=dp(15))
        _card_bg(c2)
        c2.add_widget(Label(text="📦 RÉPARTITION PAR CATÉGORIE", bold=True, color=get_theme_color('text_dark'), size_hint_y=None, height=dp(30)))
        # Pie mock
        pie = Label(text="⭕ [PIE CHART MOCK]", color=get_theme_color('text_grey'), font_size=dp(20))
        c2.add_widget(pie)
        row1.add_widget(c2)
        
        content.add_widget(row1)
        
        main.add_widget(content)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. GESTION DES IMEIS (serial_number_ui.py)
# ─────────────────────────────────────────────
class SerialNumberScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GESTION DES IMEIS / N° SÉRIE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ffffff')

        # Toolbar
        tb = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        tb.add_widget(Label(text="🔍", size_hint_x=None, width=dp(30)))
        tb.add_widget(TextInput(hint_text="Rechercher IMEI, produit...", multiline=False))
        tb.add_widget(Button(text="Status: TOUS", size_hint_x=None, width=dp(120)))
        tb.add_widget(Button(text="➕ AJOUTER IMEI", background_normal='', background_color=get_color_from_hex('#27ae60'), 
                             bold=True, size_hint_x=None, width=dp(150)))
        tb.add_widget(Button(text="📊 EXPORTER", background_normal='', background_color=get_color_from_hex('#95a5a6'), 
                             size_hint_x=None, width=dp(120)))
        main.add_widget(tb)

        # Table
        main.add_widget(_thead(["IMEI", "PRODUIT", "COULEUR", "STATUT", "CLIENT", "GARANTIE"]))
        main.add_widget(_scroll("Liste des IMEIs en stock/vendus live depuis datly.db"))

        # Footer Stats
        footer = BoxLayout(size_hint_y=None, height=dp(30))
        footer.add_widget(Label(text="Total: 154 IMEIs | En Stock: 42 | Vendus: 112", font_size=dp(8), color=get_theme_color('text_grey')))
        main.add_widget(footer)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. BON DE RETOUR ARTICLE (bon_retour_gui.py)
# ─────────────────────────────────────────────
class BonRetourScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("BON DE RETOUR CLIENT / AVOIR")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#fff5f5') # Light red tint for returns

        # Header Info
        hdr = BoxLayout(size_hint_y=None, height=dp(80), padding=dp(10), spacing=dp(10))
        _card_bg(hdr)
        hdr.add_widget(Label(text="♻️ RETOUR ARTICLE", bold=True, font_size=dp(14), color=get_color_from_hex('#c0392b')))
        for lbl, hint in [("N° Retour:", "RET-..."), ("Client:", "Nom..."), ("Date:", "YYYY-MM-DD")]:
            col = BoxLayout(orientation='vertical')
            col.add_widget(Label(text=lbl, font_size=dp(8), color=get_theme_color('text_grey')))
            col.add_widget(TextInput(hint_text=hint, multiline=False))
            hdr.add_widget(col)
        main.add_widget(hdr)

        # Grid
        main.add_widget(_thead(["REF", "DÉSIGNATION", "QTÉ", "P.U.", "MOTIF", "ACTION"], '#c0392b'))
        main.add_widget(_scroll("Articles retournés par le client live depuis datly.db"))

        # Footer
        footer = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        _card_bg(footer)
        footer.add_widget(BoxLayout()) # Spacer
        tot = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(200), padding=dp(5))
        tot.add_widget(Label(text="TOTAL À REMBOURSER", font_size=dp(8), color=get_theme_color('text_grey')))
        tot.add_widget(Label(text="0.000 DT", bold=True, font_size=dp(20), color=get_color_from_hex('#c0392b')))
        footer.add_widget(tot)
        main.add_widget(footer)

        # Actions
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        for txt, col in [("💾 Enregistrer", "#3498db"), ("✅ Valider & Avoir", "#27ae60"), ("🖨 Ticket Retour", "#f39c12")]:
            abar.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. EXTRAIT DE COMPTE (account_statement_view.py)
# ─────────────────────────────────────────────
class ExtraitCompteScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("EXTRAIT DE COMPTE CLIENT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main)

        # Filter
        tb = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        tb.add_widget(Label(text="Client:", size_hint_x=None, width=dp(60)))
        tb.add_widget(TextInput(hint_text="Saisir client...", multiline=False))
        tb.add_widget(Label(text="Du:", size_hint_x=None, width=dp(30)))
        tb.add_widget(TextInput(hint_text="Date debut", multiline=False, size_hint_x=None, width=dp(110)))
        tb.add_widget(Label(text="Au:", size_hint_x=None, width=dp(30)))
        tb.add_widget(TextInput(hint_text="Date fin", multiline=False, size_hint_x=None, width=dp(110)))
        tb.add_widget(Button(text="GÉNÉRER", background_normal='', background_color=get_color_from_hex('#3498db'), bold=True, size_hint_x=None, width=dp(100)))
        main.add_widget(tb)

        # KPIs
        kpis = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10))
        kpis.add_widget(_kpi("DÉBIT (ACHATS)", "0.000 DT", "#e74c3c"))
        kpis.add_widget(_kpi("CRÉDIT (PAIEMENTS)", "0.000 DT", "#27ae60"))
        kpis.add_widget(_kpi("SOLDE ACTUEL", "0.000 DT", "#2c3e50"))
        main.add_widget(kpis)

        # Table
        main.add_widget(_thead(["DATE", "LIBELLÉ", "DÉBIT", "CRÉDIT", "SOLDE"]))
        main.add_widget(_scroll("Extrait de compte détaillé live depuis datly.db"))

        # Footer
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for txt, col in [("🖨 Imprimer PDF", "#34495e"), ("📧 Envoyer par Email", "#3498db"), ("📊 Exporter Excel", "#27ae60")]:
            abar.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True, font_size=dp(9)))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 8. AUDIT CAISSE (audit_caisse.py)
# ─────────────────────────────────────────────
class AuditCaisseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("AUDIT & RÉCONCILIATION CAISSE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Top Bar
        tb = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        tb.add_widget(Label(text="Période:", size_hint_x=None, width=dp(70)))
        tb.add_widget(Button(text="AUJOURD'HUI", size_hint_x=None, width=dp(130)))
        tb.add_widget(Button(text="CHOISIR DATE", size_hint_x=None, width=dp(130)))
        tb.add_widget(BoxLayout()) # Spacer
        tb.add_widget(Button(text="🔄 ACTUALISER", background_normal='', background_color=get_color_from_hex('#3498db'), bold=True, size_hint_x=None, width=dp(130)))
        main.add_widget(tb)

        # Financial Summary
        sum_row = BoxLayout(size_hint_y=None, height=dp(120), spacing=dp(15))
        
        # Theoretical vs Physical
        theo = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(theo)
        theo.add_widget(Label(text="CAISSE THÉORIQUE (LOGICIEL)", font_size=dp(9), color=get_theme_color('text_grey')))
        theo.add_widget(Label(text="1,540.250 DT", bold=True, font_size=dp(18), color=get_color_from_hex('#2c3e50')))
        sum_row.add_widget(theo)

        phys = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(phys, '#eafaf1')
        phys.add_widget(Label(text="COMPTAGE PHYSIQUE", font_size=dp(9), color=get_theme_color('text_grey')))
        phys.add_widget(TextInput(text="1,540.250", font_size=dp(18), halign='center', multiline=False))
        sum_row.add_widget(phys)

        diff = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(diff)
        diff.add_widget(Label(text="DIFFÉRENCE (ÉCART)", font_size=dp(9), color=get_theme_color('text_grey')))
        diff.add_widget(Label(text="0.000 DT", bold=True, font_size=dp(18), color=get_color_from_hex('#27ae60')))
        sum_row.add_widget(diff)
        
        main.add_widget(sum_row)

        # Detailed Breakdown
        main.add_widget(Label(text="DÉTAIL DES MOUVEMENTS", bold=True, font_size=dp(10), color=get_theme_color('text_dark'), size_hint_y=None, height=dp(30)))
        main.add_widget(_thead(["HEURE", "UTILISATEUR", "DESCRIPTION", "ESPÈCES", "CHÉQUE", "CARTE"]))
        main.add_widget(_scroll("Journal détaillé des transactions de caisse live depuis datly.db"))

        # Actions
        abar = BoxLayout(size_hint_y=None, height=dp(55), spacing=dp(10))
        for txt, col in [("🖨 Imprimer Z-Report", "#34495e"), ("💾 Clôturer Caisse", "#c0392b"), ("📝 Ajouter Note Audit", "#95a5a6")]:
            abar.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)

