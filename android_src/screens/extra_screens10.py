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
# 1. GESTION REPRISES / TRADE-IN (trade_in_gui.py)
# ─────────────────────────────────────────────
class TradeInManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("REPRISES OCCASIONS (TRADE-IN)")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # KPI Dashboard
        hd = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(15))
        hd.add_widget(_kpi("REÇU / ATTENTE", "4", "#f1c40f"))
        hd.add_widget(_kpi("EN STOCK", "18", "#2ecc71"))
        hd.add_widget(_kpi("VENDU", "25", "#3498db"))
        hd.add_widget(_kpi("AUJOURD'HUI", "3", "#9b59b6"))
        main.add_widget(hd)

        # Filters/Search
        fbar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        _card_bg(fbar)
        fbar.add_widget(TextInput(hint_text="🔍 Chercher par N°, Client, IMEI...", multiline=False))
        fbar.add_widget(Button(text="Statut: Tous ▽", size_hint_x=None, width=dp(140)))
        fbar.add_widget(BoxLayout()) # Spacer
        fbar.add_widget(Button(text="+ NOUVELLE REPRISE", background_normal='', background_color=get_color_from_hex('#e74c3c'), bold=True, size_hint_x=None, width=dp(180)))
        main.add_widget(fbar)

        # Table
        main.add_widget(_scroll_table(["RÉFÉRENCE", "DATE", "CLIENT", "APPAREIL", "IMEI", "ETAT", "ACHAT", "V.EST.", "STATUT"]))

        # Actions
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        abar.add_widget(Button(text="🖨 IMPRIMER CONTRAT", background_color=get_color_from_hex('#34495e'), bold=True))
        abar.add_widget(Button(text="✏ MODIFIER", background_color=get_color_from_hex('#95a5a6'), bold=True))
        abar.add_widget(BoxLayout()) # Spacer
        abar.add_widget(Button(text="💸 PAYER CLIENT", background_color=get_color_from_hex('#e67e22'), bold=True, size_hint_x=None, width=dp(180)))
        abar.add_widget(Button(text="✅ TRANSFORMER EN STOCK", background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(250)))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. CLÔTURE DE CAISSE (daily_closing_view.py)
# ─────────────────────────────────────────────
class DailyClosingScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CLÔTURE DE CAISSE QUOTIDIENNE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(20))
        _card_bg(main, '#f1f2f6')

        # Header Title
        hdr = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(100), padding=dp(15))
        _card_bg(hdr, '#2c3e50')
        hdr.add_widget(Label(text="🔒 CLÔTURE DE CAISSE", bold=True, font_size=dp(16)))
        hdr.add_widget(Label(text="Mercredi 20 Novembre 2023 - 18:30", color=get_color_from_hex('#bdc3c7')))
        main.add_widget(hdr)

        # Content Split
        body = BoxLayout(spacing=dp(20))
        
        # Left: Theory
        left = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        _card_bg(left)
        left.add_widget(Label(text="CAISSE THÉORIQUE (LOGICIEL)", bold=True, color=get_color_from_hex('#7f8c8d'), font_size=dp(10), halign='left'))
        for l, v, c in [("Ouverture:", "0.000 DT", '#333'), ("(+) Recettes:", "1,450.200 DT", '#27ae60'), ("(-) Dépenses:", "120.500 DT", '#e67e22')]:
            row = BoxLayout(size_hint_y=None, height=dp(30))
            row.add_widget(Label(text=l, color=get_color_from_hex('#7f8c8d'), halign='left'))
            row.add_widget(Label(text=v, bold=True, color=get_color_from_hex(c), halign='right'))
            left.add_widget(row)
        left.add_widget(BoxLayout(size_hint_y=None, height=dp(2), canvas=nav.canvas)) # Spacer
        net_row = BoxLayout(size_hint_y=None, height=dp(40))
        net_row.add_widget(Label(text="SOLDE THÉORIQUE:", bold=True, color=get_color_from_hex('#2c3e50')))
        net_row.add_widget(Label(text="1,329.700 DT", bold=True, color=get_color_from_hex('#2c3e50'), font_size=dp(14)))
        left.add_widget(net_row)
        body.add_widget(left)
        
        # Right: Real
        right = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        _card_bg(right)
        right.add_widget(Label(text="COMPTAGE PHYSIQUE (RÉEL)", bold=True, color=get_color_from_hex('#7f8c8d'), font_size=dp(10)))
        right.add_widget(Label(text="MONTANT EN CAISSE (DT):", color=get_color_from_hex('#333')))
        right.add_widget(TextInput(text="1330.000", font_size=dp(20), multiline=False, halign='center'))
        
        gap = BoxLayout(size_hint_y=None, height=dp(60))
        with gap.canvas.before:
            Color(*get_color_from_hex('#e8f5e8')); Rectangle(pos=gap.pos, size=gap.size)
        gap.add_widget(Label(text="ÉCART: +0.300 DT", bold=True, color=get_color_from_hex('#27ae60'), font_size=dp(14)))
        right.add_widget(gap)
        
        right.add_widget(Button(text="💾 VALIDER LA CLÔTURE", background_normal='', background_color=get_color_from_hex('#c0392b'), bold=True, height=dp(60)))
        body.add_widget(right)
        
        main.add_widget(body)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. JOURNAL COMPTABLE (daily_journal_view.py)
# ─────────────────────────────────────────────
class DailyLegalJournalScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("JOURNAL COMPTABLE QUOTIDIEN")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f1f2f6')

        # Filter
        hdr = BoxLayout(size_hint_y=None, height=dp(55), padding=dp(10), spacing=dp(10))
        _card_bg(hdr)
        hdr.add_widget(Label(text="JOURNÉE DU:", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(100)))
        hdr.add_widget(TextInput(text="2023-11-20", size_hint_x=None, width=dp(150)))
        hdr.add_widget(Button(text="🔄 Générer Journal", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(180)))
        main.add_widget(hdr)

        # Table
        main.add_widget(_scroll_table(["HEURE", "TYPE FLUX", "DÉTAILS / TIERS", "DÉBIT (+)", "CRÉDIT (-)", "SOLDE PROG."]))

        # Footer
        foot = BoxLayout(size_hint_y=None, height=dp(65), padding=dp(10))
        _card_bg(foot)
        foot.add_widget(Label(text="SYMTHÈSE:  ENTRÉES: 1,840.500 DT  |  SORTIES: 450.200 DT  |  NET: 1,390.300 DT", bold=True, color=get_color_from_hex('#2c3e50'), font_size=dp(10)))
        foot.add_widget(BoxLayout()) # Spacer
        foot.add_widget(Button(text="🖨️ IMPRIMER", background_color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(120)))
        foot.add_widget(Button(text="📊 Z-REPORT", background_color=get_color_from_hex('#c0392b'), size_hint_x=None, width=dp(120)))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. ARRIVAGES LOGISTIQUES (pending_arrivals_view.py)
# ─────────────────────────────────────────────
class PendingArrivalsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("LOGISTIQUE: ARRIVAGES EN ATTENTE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # KPI Radar
        hd = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(15))
        hd.add_widget(_kpi("COMMANDES RETARD", "3", "#c0392b"))
        hd.add_widget(_kpi("ARRIVÉES AUJOURD.", "5", "#2980b9"))
        hd.add_widget(_kpi("VALEUR TRANSIT", "45.2k TND", "#27ae60"))
        hd.add_widget(_kpi("COLIS ATTENDUS", "85", "#f39c12"))
        main.add_widget(hd)

        # Filters
        fbar = BoxLayout(size_hint_y=None, height=dp(50), padding=dp(5))
        _card_bg(fbar)
        fbar.add_widget(TextInput(hint_text="🔍 Radar: Fournisseur, PO#, Dépôt...", multiline=False))
        main.add_widget(fbar)

        # Body
        body = BoxLayout(spacing=dp(15))
        body.add_widget(_scroll_table(["PO#", "FOURNISSEUR", "DATE PRÉVUE", "PROG.", "DÉPÔT", "VALEUR HT"]))
        
        # Sidebar
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(220), spacing=dp(5))
        _card_bg(side, '#ecf0f1')
        side.add_widget(Label(text="LOGISTICS WALL", bold=True, color=get_color_from_hex('#7f8c8d'), font_size=dp(9), size_hint_y=None, height=dp(40)))
        side.add_widget(Button(text="🚚 Vers Réception", background_color=get_color_from_hex('#27ae60'), bold=True, height=dp(50)))
        side.add_widget(Button(text="📞 Relancer", background_color=get_color_from_hex('#2980b9'), height=dp(40)))
        side.add_widget(Button(text="📅 Modif. Date", background_color=get_color_from_hex('#34495e'), height=dp(40)))
        side.add_widget(Button(text="📑 Checklist", background_color=get_color_from_hex('#8e44ad'), height=dp(40)))
        side.add_widget(Button(text="❌ Annuler Reste", background_color=get_color_from_hex('#c0392b'), height=dp(40)))
        side.add_widget(BoxLayout()) # Spacer
        body.add_widget(side)
        
        main.add_widget(body)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. EXPÉDITIONS / DISPATCH (pending_loadings_view.py)
# ─────────────────────────────────────────────
class PendingLoadingsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CENTRE D'EXPÉDITION & DISPATCH")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Header
        hdr = BoxLayout(size_hint_y=None, height=dp(55), padding=dp(10), spacing=dp(10))
        _card_bg(hdr)
        hdr.add_widget(Label(text="Transporteur:", color=get_color_from_hex('#2c3e50'), size_hint_x=None, width=dp(100)))
        hdr.add_widget(Button(text="Tous ▽", size_hint_x=None, width=dp(150)))
        hdr.add_widget(BoxLayout()) # Spacer
        hdr.add_widget(Button(text="🔄 Actualiser", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(120)))
        main.add_widget(hdr)

        # KPI
        hd = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(15))
        hd.add_widget(_kpi("COMMANDES ATTENTE", "18", "#e67e22"))
        hd.add_widget(_kpi("POIDS TOTAL (kg)", "845.200", "#95a5a6"))
        hd.add_widget(_kpi("VOLUME TOTAL (m³)", "2.450", "#34495e"))
        main.add_widget(hd)

        # Body
        body = BoxLayout(spacing=dp(15))
        body.add_widget(_scroll_table(["N° COMM.", "CLIENT", "DESTINATION", "COLIS", "POIDS (kg)", "VOL (m³)", "ÉTAT"]))
        
        # Sidebar
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(200), spacing=dp(8))
        side.add_widget(Button(text="🚚 Valider Chargement", background_color=get_color_from_hex('#27ae60'), bold=True, height=dp(60)))
        side.add_widget(Button(text="📋 Liste de Colisage", background_color=get_color_from_hex('#ffffff'), color=[0,0,0,1], height=dp(45)))
        side.add_widget(Button(text="⚖️ Vérifier Capacité", background_color=get_color_from_hex('#ffffff'), color=[0,0,0,1], height=dp(45)))
        side.add_widget(BoxLayout()) # Spacer
        body.add_widget(side)

        main.add_widget(body)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. CERTIFICAT DE CONTENU (packing_list_view.py)
# ─────────────────────────────────────────────
class PackingListScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CERTIFICAT DE CONTENU / PACKING LIST")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#ecf0f1')

        # Header Form
        hdr = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(110), padding=dp(12), spacing=dp(8))
        _card_bg(hdr)
        tk_row = BoxLayout(size_hint_y=None, height=dp(35))
        tk_row.add_widget(Label(text="📜 NOUVEAU PACKING LIST", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_x=0.7))
        tk_row.add_widget(Button(text="+ Nouveau", background_color=get_color_from_hex('#27ae60'), size_hint_x=0.3))
        hdr.add_widget(tk_row)
        
        form = BoxLayout(spacing=dp(5))
        for l, v in [("N° Cert.", "PKL-2023..."), ("Scellé", "SCR-123"), ("Origine", "Dépôt Princ."), ("Destin.", "Tunis, TN")]:
            col = BoxLayout(orientation='vertical', spacing=dp(2))
            col.add_widget(Label(text=l, color=get_color_from_hex('#7f8c8d'), font_size=dp(8), bold=True))
            col.add_widget(TextInput(text=v, multiline=False))
            form.add_widget(col)
        hdr.add_widget(form)
        main.add_widget(hdr)

        # Body
        body = BoxLayout(spacing=dp(15))
        # Grid
        grid = _scroll_table(["TYPE", "DIM.", "P.BRUT", "P.NET", "REF", "LOT", "HS CODE", "QTÉ"])
        tb = BoxLayout(size_hint_y=None, height=dp(35), spacing=dp(10))
        tb.add_widget(Button(text="+ Ligne", background_color=get_color_from_hex('#3498db')))
        tb.add_widget(Button(text="- Supprimer", background_color=get_color_from_hex('#e74c3c')))
        grid.add_widget(tb)
        body.add_widget(grid)
        
        # side
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(200), spacing=dp(6))
        side.add_widget(Label(text="CERTIFICATION", bold=True, color=get_color_from_hex('#7f8c8d'), font_size=dp(9), size_hint_y=None, height=dp(40)))
        for t, c in [("⚖️ Calculer Poids", "#34495e"), ("💾 Enregistrer", "#2980b9"), ("🖨️ Imprimer Cert.", "#2c3e50"), ("🏷️ Étiquettes", "#7f8c8d"), ("🌍 Traduire", "#8e44ad")]:
            side.add_widget(Button(text=t, background_normal='', background_color=get_color_from_hex(c), bold=True, height=dp(45)))
        
        side.add_widget(BoxLayout()) # Spacer
        w_box = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(60))
        _card_bg(w_box, '#dfe6e9')
        w_box.add_widget(Label(text="POIDS TOTAL CERTIFIÉ", font_size=dp(8), color=get_color_from_hex('#2c3e50')))
        w_box.add_widget(Label(text="1,240.500 kg", bold=True, color=get_color_from_hex('#2980b9')))
        side.add_widget(w_box)
        body.add_widget(side)

        main.add_widget(body)
        root.add_widget(main)
        self.add_widget(root)

