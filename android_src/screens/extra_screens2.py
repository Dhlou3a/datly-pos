from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from kivy.utils import get_color_from_hex
from theme import get_theme_color, THEME


def _mk_nav(title, ref_screen):
    nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
    with nav.canvas.before:
        Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
    back = Button(text="← Accueil", background_normal='',
                  background_color=[0, 0, 0, 0], bold=True,
                  size_hint_x=None, width=dp(100))
    back._ref = ref_screen
    nav.add_widget(back)
    nav.add_widget(Label(text=title, bold=True))
    return nav, back


def _mk_thead(cols, color='#2c3e50'):
    thead = BoxLayout(size_hint_y=None, height=dp(35))
    with thead.canvas.before:
        Color(*get_color_from_hex(color)); Rectangle(pos=thead.pos, size=thead.size)
    for h in cols:
        thead.add_widget(Label(text=h, bold=True, font_size=dp(9), color=[1,1,1,1]))
    return thead


def _section_lbl(text):
    return Label(text=text.upper(), font_size=dp(8), bold=True,
                 color=get_color_from_hex('#7f8c8d'), halign='left',
                 text_size=(dp(200), None), size_hint_y=None, height=dp(26),
                 padding=[dp(10), 0])


def _side_btn(text):
    return Button(text=text, font_size=dp(10), bold=True,
                  color=get_theme_color('text_dark'), background_normal='',
                  background_color=[0, 0, 0, 0], halign='left',
                  size_hint_y=None, height=dp(36), text_size=(dp(200), None),
                  padding=[dp(12), 0])


# ─────────────────────────────────────────────
# 1. RÉCONCILIATION INVENTAIRE
# ─────────────────────────────────────────────
class ReconciliationScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav, back = _mk_nav("RÉCONCILIATION D'INVENTAIRE", 'dashboard')
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        # 4-card KPI Dashboard
        cards = BoxLayout(size_hint_y=None, height=dp(90), spacing=dp(10))
        for t, v, c in [("Total Articles", "0", "#3498db"),
                         ("Articles Comptés (30j)", "0", "#27ae60"),
                         ("Non Comptés", "0", "#e74c3c"),
                         ("Écart %", "0%", "#f39c12")]:
            k = BoxLayout(orientation='vertical', padding=dp(8))
            with k.canvas.before: Color(*get_color_from_hex(c)); k.rect = Rectangle(pos=k.pos, size=k.size)
            k.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos),
                   size=lambda o, v: setattr(o.rect, 'size', o.size))
            k.add_widget(Label(text=t, font_size=dp(7), bold=True, color=[1, 1, 1, 1]))
            k.add_widget(Label(text=v, font_size=dp(20), bold=True, color=[1, 1, 1, 1]))
            cards.add_widget(k)
        content.add_widget(cards)

        # Search bar
        sf = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        sf.add_widget(TextInput(hint_text="🔍 Rechercher article...", multiline=False))
        sf.add_widget(Button(text="🔄 Actualiser", background_normal='',
                             background_color=get_color_from_hex('#3498db'),
                             bold=True, font_size=dp(10), size_hint_x=None, width=dp(120)))
        content.add_widget(sf)

        content.add_widget(_mk_thead(["CODE", "DÉSIGNATION", "CODE BARRE", "QTÉ SYS", "STATUT"]))

        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Articles non comptés — Données live depuis datly.db",
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)

        # Action bar
        abar = BoxLayout(size_hint_y=None, height=dp(55), spacing=dp(8), padding=[0, dp(5)])
        with abar.canvas.before:
            Color(*get_color_from_hex('#ecf0f1')); Rectangle(pos=abar.pos, size=abar.size)
        for txt, col in [("✓ Enregistrer Comptage", "#27ae60"),
                          ("0  Marquer Zéro", "#e74c3c"),
                          ("Ignorer", "#95a5a6"),
                          ("📄 Exporter PDF", "#2c3e50")]:
            abar.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(9)))
        content.add_widget(abar)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. GESTION DES DÉPÔTS
# ─────────────────────────────────────────────
class DepotsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav, back = _mk_nav("GESTION DES DÉPÔTS", 'dashboard')
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout()

        # Left sidebar — mirrors both sections (Opérations + États + Tictaac Pro)
        side_scroll = ScrollView(size_hint_x=None, width=dp(220))
        side = BoxLayout(orientation='vertical', size_hint_y=None, spacing=0)
        side.bind(minimum_height=side.setter('height'))
        with side_scroll.canvas.before:
            Color(*get_theme_color('sidebar_bg')); Rectangle(pos=side_scroll.pos, size=side_scroll.size)

        side.add_widget(_section_lbl("Opérations"))
        for ico, txt in [("🏠", "Accueil"), ("📋", "Liste BS / Transferts"),
                          ("📦", "Stock par dépôt"), ("📊", "Mouvements"),
                          ("✏️", "Gestion des dépôts"), ("📐", "Tarif pour dépôt")]:
            side.add_widget(_side_btn(f"  {ico}  {txt}"))

        side.add_widget(_section_lbl("États"))
        for ico, txt in [("📄", "Dépôts / Transfert"), ("📊", "Récapitulatif BS / BT"),
                          ("📦", "Dépôts / Ventes"), ("📋", "Dépôts BS / BR"),
                          ("💰", "Dépôts Règlements"), ("🏷️", "Jeton de prix")]:
            side.add_widget(_side_btn(f"  {ico}  {txt}"))

        side.add_widget(_section_lbl("Tictaac Pro"))
        for ico, txt in [("📦", "Bons chargements en attente"), ("📋", "Liste Bon commandes")]:
            side.add_widget(_side_btn(f"  {ico}  {txt}"))

        side_scroll.add_widget(side)
        main.add_widget(side_scroll)

        # Content
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        with content.canvas.before: Color(1, 1, 1, 1); Rectangle(pos=content.pos, size=content.size)
        content.add_widget(Label(text="📦 Tableau de Bord — Dépôts", bold=True, font_size=dp(14),
                                  color=get_theme_color('text_dark'), size_hint_y=None, height=dp(40)))
        content.add_widget(_mk_thead(["DÉPÔT", "ARTICLES", "VALEUR STOCK", "DERNIÈRE ACTIVITÉ"]))
        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Liste des dépôts live.", color=get_theme_color('text_grey'),
                               size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)

        # Right action sidebar
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(120),
                          padding=dp(5), spacing=dp(5))
        with right.canvas.before:
            Color(*get_theme_color('sidebar_bg')); Rectangle(pos=right.pos, size=right.size)
        right.add_widget(Label(text="ACTIONS", bold=True, font_size=dp(9),
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(35)))
        for txt, col in [("+ Nouveau\nDépôt", "#27ae60"), ("📋 BS/BT", "#3498db"),
                          ("📊 Rapport", "#8e44ad")]:
            right.add_widget(Button(text=txt, background_normal='',
                                    background_color=get_color_from_hex(col),
                                    bold=True, font_size=dp(9), size_hint_y=None, height=dp(70)))
        main.add_widget(content)
        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. GESTION ENCOURS (gestion_encours.py)
# ─────────────────────────────────────────────
class EncoursScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav, back = _mk_nav("GESTION DES ENCOURS", 'dashboard')
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        with content.canvas.before: Color(1, 1, 1, 1); Rectangle(pos=content.pos, size=content.size)

        # KPI row
        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        for t, v, c in [("ENCOURS CLIENTS", "0.000 DT", "#e74c3c"),
                         ("ENCOURS FOURNISSEURS", "0.000 DT", "#e67e22"),
                         ("TOTAL ENCOURS", "0.000 DT", "#8e44ad")]:
            k = BoxLayout(orientation='vertical', padding=dp(8))
            with k.canvas.before: Color(*get_color_from_hex(c)); k.rect = Rectangle(pos=k.pos, size=k.size)
            k.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos),
                   size=lambda o, v: setattr(o.rect, 'size', o.size))
            k.add_widget(Label(text=t, font_size=dp(7), bold=True))
            k.add_widget(Label(text=v, font_size=dp(16), bold=True))
            kpis.add_widget(k)
        content.add_widget(kpis)

        content.add_widget(_mk_thead(["CLIENT/FOURNISSEUR", "TYPE", "DATE", "MONTANT", "STATUT"], '#8e44ad'))
        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Encours live depuis datly.db",
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. SALES ARCHIVE (sales_archive_view.py)
# ─────────────────────────────────────────────
class ArchiveVentesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav, back = _mk_nav("ARCHIVE DES VENTES", 'dashboard')
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        with content.canvas.before: Color(1, 1, 1, 1); Rectangle(pos=content.pos, size=content.size)

        sf = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        sf.add_widget(TextInput(hint_text="🔍 Facture, Client, Référence...", multiline=False))
        for txt, col in [("📅 Période", "#7f8c8d"), ("🔍 Chercher", "#3498db"), ("📄 Export", "#2c3e50")]:
            sf.add_widget(Button(text=txt, background_normal='',
                                 background_color=get_color_from_hex(col),
                                 bold=True, font_size=dp(10), size_hint_x=None, width=dp(100)))
        content.add_widget(sf)

        content.add_widget(_mk_thead(["N° DOC", "CLIENT", "DATE", "TYPE", "HT", "TVA", "TTC", "STATUT"]))
        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Journal complet des ventes live.",
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. SETTINGS / PARAMÈTRES (business_settings.py)
# ─────────────────────────────────────────────
class ParametresScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav, back = _mk_nav("PARAMÈTRES DE LA SOCIÉTÉ", 'dashboard')
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout()

        # Settings sidebar
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(220))
        with side.canvas.before:
            Color(*get_theme_color('sidebar_bg')); Rectangle(pos=side.pos, size=side.size)
        head_lbl = Label(text="⚙️ PARAMÈTRES", bold=True, color=[1,1,1,1],
                          size_hint_y=None, height=dp(50))
        with head_lbl.canvas.before:
            Color(*get_color_from_hex('#2c3e50'))
            self.hr = Rectangle(pos=head_lbl.pos, size=(dp(220), dp(50)))
        head_lbl.bind(pos=lambda o, v: setattr(self.hr, 'pos', o.pos))
        side.add_widget(head_lbl)

        for ico, txt in [("🏢", "Informations société"), ("🖨️", "Imprimante thermique"),
                          ("💰", "Taxes & TVA"), ("👤", "Utilisateurs"),
                          ("🔒", "Sécurité"), ("🗄️", "Sauvegarde DB"),
                          ("📡", "Synchronisation"), ("🎨", "Apparence")]:
            side.add_widget(_side_btn(f"  {ico}  {txt}"))
        main.add_widget(side)

        content = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)
        content.add_widget(Label(text="🏢 Informations de la Société", bold=True,
                                  font_size=dp(14), color=get_theme_color('text_dark'),
                                  size_hint_y=None, height=dp(40)))
        for label in ["Raison Sociale", "Adresse", "Téléphone", "MF (Matricule Fiscal)", "Code TVA"]:
            row = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
            row.add_widget(Label(text=label, color=get_theme_color('text_dark'), bold=True,
                                  size_hint_x=None, width=dp(200)))
            row.add_widget(TextInput(hint_text=f"Saisir {label.lower()}...", multiline=False))
            content.add_widget(row)

        save_btn = Button(text="💾 Enregistrer", font_size=dp(13), bold=True,
                          background_normal='', background_color=get_color_from_hex('#27ae60'),
                          size_hint_y=None, height=dp(50))
        content.add_widget(save_btn)
        main.add_widget(content)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. HR MANAGEMENT (hr_management_view.py)
# ─────────────────────────────────────────────
class HRScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav, back = _mk_nav("RESSOURCES HUMAINES", 'dashboard')
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout()

        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(220))
        with side.canvas.before:
            Color(*get_theme_color('sidebar_bg')); Rectangle(pos=side.pos, size=side.size)
        head_lbl = Label(text="👤 RH", bold=True, color=[1,1,1,1], size_hint_y=None, height=dp(50))
        with head_lbl.canvas.before:
            Color(*get_color_from_hex('#16a085'))
            self.hr2 = Rectangle(pos=head_lbl.pos, size=(dp(220), dp(50)))
        head_lbl.bind(pos=lambda o, v: setattr(self.hr2, 'pos', o.pos))
        side.add_widget(head_lbl)

        for ico, txt in [("👥", "Liste Employés"), ("💰", "Gestion Salaires"),
                          ("📋", "Congés & Absences"), ("📊", "Performances"),
                          ("➕", "Nouveau Employé")]:
            side.add_widget(_side_btn(f"  {ico}  {txt}"))
        main.add_widget(side)

        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        with content.canvas.before: Color(1, 1, 1, 1); Rectangle(pos=content.pos, size=content.size)

        topbar = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        topbar.add_widget(TextInput(hint_text="🔍 Rechercher un employé...", multiline=False))
        topbar.add_widget(Button(text="+ Nouveau", background_normal='',
                                  background_color=get_color_from_hex('#27ae60'),
                                  bold=True, font_size=dp(10), size_hint_x=None, width=dp(100)))
        content.add_widget(topbar)

        content.add_widget(_mk_thead(["CODE", "NOM", "RÔLE", "SALAIRE", "DEPOT", "STATUT"], '#16a085'))
        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Personnel live depuis datly.db",
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)
        main.add_widget(content)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. TAXES / VAT (vat_report_view.py)
# ─────────────────────────────────────────────
class TaxesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav, back = _mk_nav("RAPPORT TVA & TAXES", 'dashboard')
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        # TVA summary cards
        cards = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        for t, v, c in [("TVA COLLECTÉE", "0.000 DT", "#27ae60"),
                         ("TVA DÉDUCTIBLE", "0.000 DT", "#3498db"),
                         ("TVA NETTE DUE", "0.000 DT", "#e74c3c"),
                         ("RETENUE SOURCE", "0.000 DT", "#f39c12")]:
            k = BoxLayout(orientation='vertical', padding=dp(8))
            with k.canvas.before: Color(*get_color_from_hex(c)); k.rect = Rectangle(pos=k.pos, size=k.size)
            k.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos),
                   size=lambda o, v: setattr(o.rect, 'size', o.size))
            k.add_widget(Label(text=t, font_size=dp(7), bold=True))
            k.add_widget(Label(text=v, font_size=dp(16), bold=True))
            cards.add_widget(k)
        content.add_widget(cards)

        content.add_widget(_mk_thead(["PÉRIODE", "TAUX TVA", "BASE HT", "TVA", "TYPE"], '#f39c12'))
        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Rapport TVA live depuis datly.db",
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)

        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for txt, col in [("📄 Déclaration TVA", "#2c3e50"), ("📊 Export Excel", "#27ae60")]:
            abar.add_widget(Button(text=txt, background_normal='',
                                   background_color=get_color_from_hex(col),
                                   bold=True, font_size=dp(10)))
        content.add_widget(abar)
        root.add_widget(content)
        self.add_widget(root)

