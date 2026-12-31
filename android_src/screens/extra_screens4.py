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
    k = BoxLayout(orientation='vertical', padding=dp(8))
    with k.canvas.before: Color(*get_color_from_hex(color)); k.rect = Rectangle(pos=k.pos, size=k.size)
    k.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos),
           size=lambda o, v: setattr(o.rect, 'size', o.size))
    k.add_widget(Label(text=title, font_size=dp(7), bold=True, color=[1, 1, 1, 1]))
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
# 1. BON DE COMMANDE (purchase_order_gui.py)
# ─────────────────────────────────────────────
class BonCommandeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("BON DE COMMANDE")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical')

        # Header form card — mirrors header_frame in purchase_order_gui.py
        hdr = BoxLayout(size_hint_y=None, height=dp(120), padding=dp(10), spacing=dp(10))
        _card_bg(hdr)
        r1 = BoxLayout(spacing=dp(10))
        r1.add_widget(Label(text="📦 BON DE COMMANDE", bold=True, font_size=dp(16),
                             color=get_color_from_hex('#e67e22')))
        for lbl, hint, w in [("N° Commande:", "BC-AUTO", dp(160)), ("Fournisseur:", "Sélectionner...", dp(220)),
                               ("Date:", "YYYY-MM-DD", dp(130)), ("Livraison:", "YYYY-MM-DD", dp(130))]:
            r1.add_widget(Label(text=lbl, bold=True, font_size=dp(9),
                                 color=get_theme_color('text_grey'), size_hint_x=None, width=dp(90)))
            r1.add_widget(TextInput(hint_text=hint, multiline=False, size_hint_x=None, width=w))
        hdr.add_widget(r1)

        status_row = BoxLayout(size_hint_y=None, height=dp(35))
        status_row.add_widget(Label(text="STATUT:", bold=True, font_size=dp(9),
                                     color=get_theme_color('text_grey'), size_hint_x=None, width=dp(70)))
        status_lbl = Button(text="En attente", background_normal='',
                             background_color=get_color_from_hex('#95a5a6'),
                             bold=True, font_size=dp(9), size_hint_x=None, width=dp(120))
        status_row.add_widget(status_lbl)
        hdr.add_widget(status_row)
        main.add_widget(hdr)

        # Toolbar
        toolbar = BoxLayout(size_hint_y=None, height=dp(42), padding=[dp(8), dp(4)], spacing=dp(8))
        _card_bg(toolbar)
        for txt, col in [("➕ Ajouter Article", "#27ae60"), ("❌ Supprimer", "#c0392b")]:
            toolbar.add_widget(Button(text=txt, background_normal='',
                                     background_color=get_color_from_hex(col),
                                     bold=True, font_size=dp(9), size_hint_x=None, width=dp(165)))
        toolbar.add_widget(Label())  # spacer
        toolbar.add_widget(Label(text="* Stock Rouge si < 10", font_size=dp(8),
                                  color=get_color_from_hex('#c0392b'),
                                  size_hint_x=None, width=dp(200)))
        main.add_widget(toolbar)

        # Items grid
        main.add_widget(_thead(["REF", "DÉSIGNATION", "U.M", "QTÉ", "STOCK", "P.U. EST.", "TOTAL HT", "NOTES"]))
        main.add_widget(_scroll("Articles commandés live depuis datly.db"))

        # Footer totals
        footer = BoxLayout(size_hint_y=None, height=dp(55), padding=dp(10))
        _card_bg(footer, '#f5f6fa')
        footer.add_widget(Label())
        totals = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(320))
        for lbl, v in [("Total HT Estimé:", "0.000 DT"), ("Total TTC (19%):", "0.000 DT")]:
            r = BoxLayout()
            r.add_widget(Label(text=lbl, bold=True, font_size=dp(9),
                               color=get_theme_color('text_grey'), halign='right',
                               text_size=(dp(180), None)))
            r.add_widget(Label(text=v, bold=True, font_size=dp(11),
                               color=get_theme_color('text_dark')))
            totals.add_widget(r)
        footer.add_widget(totals)
        main.add_widget(footer)

        # Action bar
        abar = BoxLayout(size_hint_y=None, height=dp(55), padding=[dp(10), dp(5)], spacing=dp(8))
        _card_bg(abar, '#2c3e50')
        for txt, col in [("✅ Confirmer Commande", "#27ae60"), ("💾 Brouillon", "#3498db"),
                          ("🖨 Imprimer PDF", "#f39c12"), ("Fermer", "#95a5a6")]:
            abar.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(10)))
        main.add_widget(abar)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. BON DE RÉCEPTION (bon_reception_view.py)
# ─────────────────────────────────────────────
class BonReceptionScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("BON DE LIVRAISON / RÉCEPTION")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout()

        content = BoxLayout(orientation='vertical', spacing=dp(8), padding=dp(8))
        _card_bg(content, '#f5f6fa')

        # Header card
        hdr = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(115), padding=dp(10))
        _card_bg(hdr)
        hdr.add_widget(Label(text="BON DE LIVRAISON", bold=True, font_size=dp(16),
                              color=get_theme_color('text_dark'), size_hint_y=None, height=dp(35)))
        r1 = BoxLayout(spacing=dp(10))
        for lbl, hint, w in [("Fournisseur:", "Sélectionner...", dp(200)),
                               ("N° BL:", "BL-...", dp(140)), ("Date BL:", "YYYY-MM-DD", dp(130)),
                               ("Dépôt:", "Dépôt Principal", dp(160))]:
            r1.add_widget(Label(text=lbl, bold=True, font_size=dp(9),
                                 color=get_theme_color('text_grey'), size_hint_x=None, width=dp(90)))
            r1.add_widget(TextInput(hint_text=hint, multiline=False, size_hint_x=None, width=w))
        hdr.add_widget(r1)
        content.add_widget(hdr)

        # Smart barcode search bar
        sb = BoxLayout(size_hint_y=None, height=dp(48), padding=[dp(8), dp(4)], spacing=dp(8))
        _card_bg(sb)
        sb.add_widget(Label(text="🔍", font_size=dp(14), size_hint_x=None, width=dp(35)))
        sb.add_widget(TextInput(hint_text="Scanner code barre ou recherche article — Appuyez Entrée pour ajouter",
                                 multiline=False))
        sb.add_widget(Button(text="AJOUTER +", background_normal='',
                             background_color=get_color_from_hex('#2ecc71'),
                             bold=True, font_size=dp(10), size_hint_x=None, width=dp(120)))
        content.add_widget(sb)

        # Grid headers matching col_widths in bon_reception_view.py
        content.add_widget(_thead(["FOURNISSEUR", "REF/CB", "DÉSIGNATION",
                                    "QTÉ CMD", "QTÉ REÇUE", "P.U. ACHAT", "DATE PÉREMPTION"]))
        content.add_widget(_scroll("Lignes du bon de livraison live depuis datly.db"))
        main.add_widget(content)

        # Right action panel — mirrors right_panel in bon_reception_view.py
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(185),
                          padding=dp(8), spacing=dp(6))
        _card_bg(right, '#f1f2f6')
        right.add_widget(Label(text="ACTIONS", bold=True, font_size=dp(10),
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(35)))
        for txt, col in [("📥 Valider Réception", "#27ae60"), ("🖨️ Imprimer BL", "#34495e"),
                          ("🏷️ Étiquettes Barcodes", "#3498db"), ("🗑️ Annuler (Clear)", "#c0392b")]:
            right.add_widget(Button(text=txt, background_normal='',
                                    background_color=get_color_from_hex(col),
                                    bold=True, font_size=dp(9), size_hint_y=None, height=dp(55)))
        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. PURCHASE INVOICE (purchase_invoice_gui.py)
# ─────────────────────────────────────────────
class FactureAchatScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("FACTURE FOURNISSEUR")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        _card_bg(main, '#f5f6fa')

        hdr = BoxLayout(size_hint_y=None, height=dp(90), padding=dp(10), spacing=dp(10))
        _card_bg(hdr)
        hdr.add_widget(Label(text="🧾 FACTURE FOURNISSEUR", bold=True, font_size=dp(14),
                              color=get_theme_color('text_dark')))
        for lbl, hint in [("N° Facture:", "FAC-..."), ("Fournisseur:", "..."),
                           ("Date:", "YYYY-MM-DD"), ("Statut:", "Non réglée")]:
            hdr.add_widget(Label(text=lbl, bold=True, font_size=dp(9),
                                  color=get_theme_color('text_grey'), size_hint_x=None, width=dp(90)))
            hdr.add_widget(TextInput(hint_text=hint, multiline=False))
        main.add_widget(hdr)

        main.add_widget(_thead(["REF", "DÉSIGNATION", "QTÉ", "P.U. HT", "TVA %", "MONTANT HT", "MONTANT TTC"]))
        main.add_widget(_scroll("Lignes facture live depuis datly.db"))

        # Footer totals
        footer = BoxLayout(size_hint_y=None, height=dp(90), padding=dp(10))
        _card_bg(footer)
        footer.add_widget(Label())
        totals = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(350))
        for lbl, v, c in [("Total HT:", "0.000 DT", '#7f8c8d'),
                           ("Total TVA:", "0.000 DT", '#f39c12'),
                           ("Total TTC:", "0.000 DT", '#2c3e50')]:
            r = BoxLayout(size_hint_y=None, height=dp(28))
            r.add_widget(Label(text=lbl, bold=True, font_size=dp(10),
                               color=get_color_from_hex(c)))
            r.add_widget(Label(text=v, bold=True, font_size=dp(13),
                               color=get_color_from_hex(c)))
            totals.add_widget(r)
        footer.add_widget(totals)
        main.add_widget(footer)

        abar = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        _card_bg(abar, '#2c3e50')
        for txt, col in [("💾 Enregistrer", "#27ae60"), ("💳 Régler Facture", "#3498db"),
                          ("🖨️ Imprimer", "#f39c12"), ("Fermer", "#95a5a6")]:
            abar.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(10)))
        main.add_widget(abar)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. PURCHASE CREDIT NOTE (purchase_credit_note_gui.py)
# ─────────────────────────────────────────────
class AvoirFournisseurScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("AVOIR FOURNISSEUR")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        _card_bg(content, '#fff5f5')

        hdr = BoxLayout(size_hint_y=None, height=dp(80), padding=dp(10), spacing=dp(10))
        _card_bg(hdr)
        hdr.add_widget(Label(text="📜 AVOIR / RETOUR FOURNISSEUR", bold=True,
                              font_size=dp(13), color=get_color_from_hex('#e74c3c')))
        for lbl, hint in [("N° Avoir:", "AV-..."), ("Facture liée:", "FAC-..."),
                           ("Fournisseur:", "..."), ("Date:", "YYYY-MM-DD")]:
            hdr.add_widget(Label(text=lbl, bold=True, font_size=dp(9),
                                  color=get_theme_color('text_grey'), size_hint_x=None, width=dp(90)))
            hdr.add_widget(TextInput(hint_text=hint, multiline=False))
        content.add_widget(hdr)

        content.add_widget(_thead(["REF", "DÉSIGNATION", "QTÉ RETOUR", "P.U. HT", "MONTANT", "MOTIF"], '#e74c3c'))
        content.add_widget(_scroll("Articles retournés au fournisseur."))

        abar = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        _card_bg(abar, '#2c3e50')
        for txt, col in [("💾 Enregistrer Avoir", "#27ae60"), ("🖨️ Imprimer", "#f39c12"),
                          ("Annuler", "#95a5a6")]:
            abar.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(10)))
        content.add_widget(abar)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. STOCK MOVEMENTS (stock_movements_view.py)
# ─────────────────────────────────────────────
class MouvementsStockScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("MOUVEMENTS DE STOCK")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        _card_bg(content)

        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        kpis.add_widget(_kpi("ENTRÉES DU JOUR", "0", "#27ae60"))
        kpis.add_widget(_kpi("SORTIES DU JOUR", "0", "#e74c3c"))
        kpis.add_widget(_kpi("TRANSFERTS", "0", "#3498db"))
        kpis.add_widget(_kpi("AJUSTEMENTS", "0", "#f39c12"))
        content.add_widget(kpis)

        sf = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        sf.add_widget(TextInput(hint_text="🔍 Rechercher article ou référence...", multiline=False))
        for txt, col in [("📅 Période", "#7f8c8d"), ("🔍 Filtrer", "#3498db")]:
            sf.add_widget(Button(text=txt, background_normal='',
                                 background_color=get_color_from_hex(col),
                                 bold=True, font_size=dp(9), size_hint_x=None, width=dp(100)))
        content.add_widget(sf)

        content.add_widget(_thead(["DATE", "TYPE", "ARTICLE", "REF", "QTÉ", "AVANT", "APRÈS", "USER"]))
        content.add_widget(_scroll("Historique mouvements live depuis datly.db"))

        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        for txt, col in [("📊 Rapport Mouvements", "#3498db"), ("📤 Exporter", "#27ae60"),
                          ("➕ Ajustement Manuel", "#e67e22")]:
            abar.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(10)))
        content.add_widget(abar)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. SUPPLIER STATEMENT (supplier_statement_gui.py)
# ─────────────────────────────────────────────
class ExtraitFournisseurScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("EXTRAIT COMPTE FOURNISSEUR")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout()
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        _card_bg(content)

        # Supplier selector
        sf = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(10), padding=[0, dp(5)])
        sf.add_widget(Label(text="Fournisseur:", bold=True, font_size=dp(10),
                             color=get_theme_color('text_dark'), size_hint_x=None, width=dp(110)))
        sf.add_widget(TextInput(hint_text="Sélectionner fournisseur...", multiline=False))
        for lbl, hint, w in [("Du:", "YYYY-MM-DD", dp(130)), ("Au:", "YYYY-MM-DD", dp(130))]:
            sf.add_widget(Label(text=lbl, bold=True, font_size=dp(9),
                                 color=get_theme_color('text_grey'), size_hint_x=None, width=dp(40)))
            sf.add_widget(TextInput(hint_text=hint, multiline=False, size_hint_x=None, width=w))
        sf.add_widget(Button(text="🔍 Générer", background_normal='',
                             background_color=get_color_from_hex('#3498db'),
                             bold=True, font_size=dp(9), size_hint_x=None, width=dp(110)))
        content.add_widget(sf)

        # Solde card
        solde = BoxLayout(size_hint_y=None, height=dp(70), spacing=dp(10))
        for t, v, c in [("TOTAL ACHATS", "0.000 DT", "#3498db"),
                         ("TOTAL RÉGLÉ", "0.000 DT", "#27ae60"),
                         ("SOLDE DÛ", "0.000 DT", "#e74c3c")]:
            solde.add_widget(_kpi(t, v, c))
        content.add_widget(solde)

        content.add_widget(_thead(["DATE", "N° DOC", "TYPE", "DÉBIT", "CRÉDIT", "SOLDE"]))
        content.add_widget(_scroll("Extrait fournisseur live depuis datly.db"))
        main.add_widget(content)

        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(160),
                          padding=dp(8), spacing=dp(6))
        _card_bg(right, '#f5f6fa')
        for txt, col in [("🖨️ Imprimer\nExtrait", "#2c3e50"),
                          ("📄 Export PDF", "#e74c3c"),
                          ("📧 Envoyer\nEmail", "#3498db")]:
            right.add_widget(Button(text=txt, background_normal='',
                                    background_color=get_color_from_hex(col),
                                    bold=True, font_size=dp(9), size_hint_y=None, height=dp(65)))
        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. BULK STOCK (stock_bulk_gui.py)
# ─────────────────────────────────────────────
class StockBulkScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("SAISIE EN MASSE DU STOCK")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        _card_bg(content, '#f5f6fa')

        hdr = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(10))
        _card_bg(hdr)
        hdr.add_widget(Label(text="📊 SAISIE EN MASSE (BULK UPDATE)", bold=True,
                              font_size=dp(12), color=get_theme_color('text_dark')))
        hdr.add_widget(Button(text="📂 Importer CSV/Excel", background_normal='',
                              background_color=get_color_from_hex('#3498db'),
                              bold=True, font_size=dp(10), size_hint_x=None, width=dp(180)))
        hdr.add_widget(Button(text="📤 Exporter Modèle", background_normal='',
                              background_color=get_color_from_hex('#7f8c8d'),
                              bold=True, font_size=dp(10), size_hint_x=None, width=dp(170)))
        content.add_widget(hdr)

        sf = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        sf.add_widget(TextInput(hint_text="🔍 Filtrer articles...", multiline=False))
        content.add_widget(sf)

        content.add_widget(_thead(["CODE BARRE", "DÉSIGNATION", "QTÉ ACTUELLE",
                                    "NOUVELLE QTÉ", "PRIX HT", "PRIX TTC", "SEUIL MIN"]))
        content.add_widget(_scroll("Articles disponibles pour mise à jour en masse."))

        abar = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        _card_bg(abar, '#2c3e50')
        for txt, col in [("✅ Appliquer Modifications", "#27ae60"),
                          ("🔄 Réinitialiser", "#e67e22"), ("❌ Annuler", "#95a5a6")]:
            abar.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(10)))
        content.add_widget(abar)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 8. TRANSFER (stock_transfer_gui.py)
# ─────────────────────────────────────────────
class TransfertStockScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("TRANSFERT INTER-DÉPÔTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        _card_bg(content)

        # Transfer header
        hdr = BoxLayout(size_hint_y=None, height=dp(75), padding=dp(10), spacing=dp(10))
        _card_bg(hdr, '#eafaf1')
        hdr.add_widget(Label(text="🔄 TRANSFERT DE STOCK", bold=True,
                              font_size=dp(13), color=get_theme_color('text_dark'),
                              size_hint_x=None, width=dp(210)))
        for lbl, hint, w in [("Dépôt Source:", "Dépôt Principal", dp(160)),
                               ("Dépôt Destination:", "Magasin A", dp(160)),
                               ("Date:", "YYYY-MM-DD", dp(130))]:
            hdr.add_widget(Label(text=lbl, bold=True, font_size=dp(9),
                                  color=get_theme_color('text_grey'), size_hint_x=None, width=dp(115)))
            hdr.add_widget(TextInput(hint_text=hint, multiline=False, size_hint_x=None, width=w))
        content.add_widget(hdr)

        sb = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8))
        sb.add_widget(TextInput(hint_text="🔍 Scanner ou rechercher article à transférer...", multiline=False))
        sb.add_widget(Button(text="➕ AJOUTER", background_normal='',
                             background_color=get_color_from_hex('#2ecc71'),
                             bold=True, font_size=dp(10), size_hint_x=None, width=dp(120)))
        content.add_widget(sb)

        content.add_widget(_thead(["CODE BARRE", "DÉSIGNATION", "STOCK SOURCE", "QTÉ TRANSFÉRER", "NOTES"]))
        content.add_widget(_scroll("Articles à transférer."))

        abar = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        _card_bg(abar, '#2c3e50')
        for txt, col in [("✅ Valider Transfert", "#27ae60"), ("🖨️ Bon de Transfert", "#3498db"),
                          ("🗑️ Vider", "#e74c3c"), ("Fermer", "#95a5a6")]:
            abar.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(10)))
        content.add_widget(abar)
        root.add_widget(content)
        self.add_widget(root)

