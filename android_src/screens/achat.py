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


def sidebar_btn(text):
    return Button(
        text=text,
        font_size=dp(10), bold=True,
        color=get_theme_color('text_dark'),
        background_normal='', background_color=[0, 0, 0, 0],
        halign='left', size_hint_y=None, height=dp(38),
        text_size=(dp(235), None), padding=[dp(15), 0]
    )


def section_header(text):
    lbl = Label(
        text=text.upper(),
        font_size=dp(8), bold=True,
        color=get_color_from_hex('#7f8c8d'),
        halign='left', size_hint_y=None, height=dp(28),
        text_size=(dp(235), None), padding=[dp(10), 0]
    )
    return lbl


def right_action_btn(text, color):
    return Button(
        text=text,
        font_size=dp(9), bold=True,
        background_normal='', background_color=get_color_from_hex(color),
        size_hint_y=None, height=dp(60)
    )


class AchatScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        # ── TOP NAV ──────────────────────────────────────────────
        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before:
            Color(0.12, 0.12, 0.12, 1)
            Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='',
                      background_color=[0, 0, 0, 0], bold=True,
                      size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back)
        nav.add_widget(Label(text="GESTION D'ACHATS", bold=True))
        root.add_widget(nav)

        main = BoxLayout()

        # ── LEFT SIDEBAR (240px) ──────────────────────────────────
        # Mirrors gestion_achats.py sidebar_sections exactly
        side_scroll = ScrollView(size_hint_x=None, width=dp(240))
        side = BoxLayout(orientation='vertical', size_hint_y=None, spacing=0)
        side.bind(minimum_height=side.setter('height'))

        with side_scroll.canvas.before:
            Color(*get_theme_color('sidebar_bg'))
            Rectangle(pos=side_scroll.pos, size=side_scroll.size)

        # Sidebar header
        head = Label(
            text="Gestion d'achats", bold=True,
            color=get_color_from_hex('#2c3e50'),
            font_size=dp(10), size_hint_y=None, height=dp(40),
            halign='left', text_size=(dp(235), None), padding=[dp(10), 0]
        )
        side.add_widget(head)

        # Section: Opération
        side.add_widget(section_header("Opération"))
        for ico, txt in [("👥", "Liste Fournisseurs"), ("📊", "État de crédit")]:
            side.add_widget(sidebar_btn(f"  {ico}  {txt}"))

        # Section: Règlements Fournisseur
        side.add_widget(section_header("Règlements Fournisseur"))
        for ico, txt in [("📋", "Listes des règlements"), ("➕", "Ajouter règlement"),
                         ("☰", "Règlement / Documents"), ("👤", "Extrait Fournisseur")]:
            side.add_widget(sidebar_btn(f"  {ico}  {txt}"))

        # Section: Documents d'achat
        side.add_widget(section_header("Documents d'achat"))
        for ico, txt in [("📥", "En attente de réception"), ("⏳", "En attente de règlement"),
                         ("📦", "Commandes"), ("📄", "Bon de livraison"),
                         ("🗄️", "Historique B.L"), ("↩️", "Bon de retour"),
                         ("🧾", "Facture"), ("📜", "Avoir (Création)"),
                         ("🗂️", "Historique Avoirs"), ("📑", "Tous les documents")]:
            side.add_widget(sidebar_btn(f"  {ico}  {txt}"))

        # Section: Impression & Rapports
        side.add_widget(section_header("Impression & Rapports"))
        for ico, txt in [("⚖️", "Certificat de retenue"), ("📊", "TAXE / Achats")]:
            side.add_widget(sidebar_btn(f"  {ico}  {txt}"))

        side_scroll.add_widget(side)
        main.add_widget(side_scroll)

        # ── MAIN CONTENT (Centre) ─────────────────────────────────
        content = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        with content.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(pos=content.pos, size=content.size)

        # Top bar: Title + Search + New button
        topbar = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        topbar.add_widget(Label(
            text="👥 Mes Fournisseurs", bold=True, font_size=dp(14),
            color=get_theme_color('text_dark'), halign='left',
            text_size=(dp(250), None)
        ))
        topbar.add_widget(TextInput(hint_text="🔍 Rechercher...", multiline=False))
        topbar.add_widget(Button(
            text="Nouveau +", size_hint_x=None, width=dp(100),
            background_normal='', background_color=get_color_from_hex('#27ae60'),
            bold=True, font_size=dp(10)
        ))
        content.add_widget(topbar)

        # Table header
        thead = BoxLayout(size_hint_y=None, height=dp(35))
        with thead.canvas.before:
            Color(*get_color_from_hex('#2c3e50'))
            Rectangle(pos=thead.pos, size=thead.size)
        for h in ["RAISON SOCIALE", "CONTACT", "TÉLÉPHONE", "SOLDE"]:
            thead.add_widget(Label(text=h, bold=True, font_size=dp(9), color=[1, 1, 1, 1]))
        content.add_widget(thead)

        # Scrollable rows area
        rows_scroll = ScrollView()
        rows = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(1))
        rows.bind(minimum_height=rows.setter('height'))
        rows.add_widget(Label(
            text="Liste des fournisseurs — Données live depuis datly.db",
            color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)
        ))
        rows_scroll.add_widget(rows)
        content.add_widget(rows_scroll)

        # Status bar
        status = Label(
            text="", size_hint_y=None, height=dp(25),
            font_size=dp(8), halign='left',
            color=get_theme_color('text_grey'), text_size=(dp(600), None)
        )
        content.add_widget(status)
        main.add_widget(content)

        # ── RIGHT ACTION SIDEBAR (120px) ──────────────────────────
        # Mirrors setup_right_sidebar() exactly
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(110),
                          padding=dp(5), spacing=dp(4))
        with right.canvas.before:
            Color(*get_theme_color('sidebar_bg'))
            Rectangle(pos=right.pos, size=right.size)

        for txt, col in [
            ("➕\nAjouter\nRèglement", "#27ae60"),
            ("📋\nListe\nRèglements", "#3498db"),
            ("👤\nExtrait\nFournisseur", "#8e44ad"),
            ("🖨\nImprimer\nRelevé", "#f39c12"),
            ("⏳\nEn Attente", "#e67e22"),
            ("📑\nTous les\nDocuments", "#e74c3c"),
        ]:
            right.add_widget(right_action_btn(txt, col))

        main.add_widget(right)
        root.add_widget(main)
        self.add_widget(root)

