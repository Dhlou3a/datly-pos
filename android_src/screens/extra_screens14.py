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
# 1. RÉGLEMENTS ACHATS (purchase_document_gui.py)
# ─────────────────────────────────────────────
class PurchaseDocumentScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("DOCUMENT ACHAT & RÈGLEMENT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Split: Form & Totals
        body = BoxLayout(spacing=dp(10))
        
        # Left: Details
        left = BoxLayout(orientation='vertical', spacing=dp(10))
        # Top Form
        info = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        _card_bg(info)
        info.add_widget(Label(text="Doc #:", color=get_color_from_hex('#333333'), size_hint_x=None, width=dp(60)))
        info.add_widget(TextInput(text="DOC-2024-001"))
        info.add_widget(Label(text="Forn:", color=get_color_from_hex('#333333'), size_hint_x=None, width=dp(60)))
        info.add_widget(TextInput(hint_text="Nom Fournisseur..."))
        left.add_widget(info)
        # Table
        left.add_widget(_scroll_table(["Ref", "Désignation", "Qté", "PU HT", "TVA", "Total TTC"]))
        # Payments
        pay = BoxLayout(orientation='vertical', size_hint_y=0.4, padding=dp(5))
        _card_bg(pay)
        pay.add_widget(Label(text="HISTORIQUE PAIEMENTS", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30)))
        pay.add_widget(_scroll_table(["Date", "Mode", "Ref", "Montant"], header_color='#27ae60'))
        left.add_widget(pay)
        body.add_widget(left)
        
        # Right: Totals
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(250), padding=dp(15), spacing=dp(10))
        _card_bg(right)
        for label, val, color in [("Total HT", "1,250.000", '#7f8c8d'), ("Total TVA", "237.500", '#7f8c8d'), ("Total TTC", "1,487.500", '#2c3e50'), ("Payé", "500.000", '#27ae60')]:
            row = BoxLayout(size_hint_y=None, height=dp(35))
            row.add_widget(Label(text=label, color=get_color_from_hex('#333333'), halign='left'))
            row.add_widget(Label(text=val, bold=True, color=get_color_from_hex(color), halign='right'))
            right.add_widget(row)
        right.add_widget(BoxLayout()) # Spacer
        right.add_widget(Label(text="RESTANT DÛ", color=get_color_from_hex('#c0392b'), bold=True))
        right.add_widget(Label(text="987.500 TND", color=get_color_from_hex('#c0392b'), font_size=dp(20), bold=True))
        right.add_widget(Button(text="✅ VALIDER DOC", background_color=get_color_from_hex('#27ae60'), height=dp(50)))
        body.add_widget(right)

        main.add_widget(body)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. SUIVI DES COMMANDES (purchase_tracking_view.py)
# ─────────────────────────────────────────────
class PurchaseTrackingScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("SUIVI DES COMMANDES FOURNISSEURS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(main, '#f5f6fa')
        main.add_widget(_scroll_table(["Cde #", "Fournisseur", "Date", "Valeur", "Articles", "Statut Livraion"]))
        
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. RAPPORT RÉCONCILIATION (reconciliation_report_view.py)
# ─────────────────────────────────────────────
class ReconciliationReportScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("RAPPORT DE RÉCONCILIATION")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(20))
        _card_bg(main, '#ecf0f1')

        # KPI
        kpi = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        kpi.add_widget(_kpi("Ecart Positif", "+12 units", '#27ae60'))
        kpi.add_widget(_kpi("Ecart Négatif", "-5 units", '#c0392b'))
        kpi.add_widget(_kpi("Valeur Nette", "+125.000 TND", '#2980b9'))
        main.add_widget(kpi)

        main.add_widget(_scroll_table(["Ref Art", "Désignation", "Stock Logique", "Inventaire", "Ecart", "Valeur Ecart"]))
        
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. ARCHIVE DES VENTES (sales_archive_view.py)
# ─────────────────────────────────────────────
class SalesArchiveScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ARCHIVE CHRONOLOGIQUE VENTES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Search Bar
        sb = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        sb.add_widget(TextInput(hint_text="Chercher une vente (Ticket, Client)..."))
        sb.add_widget(Button(text="🔍", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(50)))
        main.add_widget(sb)

        main.add_widget(_scroll_table(["Ticket #", "Date/Heure", "Client", "Total TTC", "Mode Paye", "Vendeur"]))
        
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. AVOIR SUR ACHAT (purchase_credit_note_gui.py)
# ─────────────────────────────────────────────
class PurchaseCreditNoteScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("AVOIR SUR ACHAT (FOURNISSEUR)")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#fff3cd')

        hdr = BoxLayout(size_hint_y=None, height=dp(55))
        _card_bg(hdr, '#856404')
        hdr.add_widget(Label(text="NOUVEL AVOIR / RETOUR FOURNISSEUR", bold=True))
        main.add_widget(hdr)

        main.add_widget(_scroll_table(["Ref", "Désignation", "Qté Retournée", "PU HT", "TVA", "Total Avoir"]))
        
        main.add_widget(Button(text="💾 ENREGISTRER L'AVOIR", background_color=get_color_from_hex('#856404'), height=dp(60)))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. BON DE COMMANDE (purchase_order_gui.py)
# ─────────────────────────────────────────────
class PurchaseOrderScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("BON DE COMMANDE ACHAT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        info = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        _card_bg(info)
        info.add_widget(Label(text="BC #:", color=get_color_from_hex('#333333')))
        info.add_widget(TextInput(text="BC-2024-0498"))
        info.add_widget(Label(text="Hedi Co.", bold=True, color=get_color_from_hex('#2980b9')))
        main.add_widget(info)

        main.add_widget(_scroll_table(["Ref", "Désignation", "Qté Commandée", "PU Estimé", "Délai"]))
        
        foot = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10))
        foot.add_widget(Button(text="📤 ENVOYER PAR EMAIL", background_color=get_color_from_hex('#3498db')))
        foot.add_widget(Button(text="🖨 IMPRIMER BC", background_color=get_color_from_hex('#2c3e50')))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)

