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


def _nav(text, parent_screen_name):
    nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
    with nav.canvas.before:
        Color(0.12, 0.12, 0.12, 1)
        Rectangle(pos=nav.pos, size=nav.size)
    back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0],
                  bold=True, size_hint_x=None, width=dp(100))
    back.bind(on_release=lambda x: None)  # will be bound after Screen init
    nav.back_btn = back
    nav.add_widget(back)
    nav.add_widget(Label(text=text, bold=True))
    return nav


def make_table_header(cols, col_colors=None):
    thead = BoxLayout(size_hint_y=None, height=dp(35))
    bg = col_colors or '#2c3e50'
    with thead.canvas.before:
        Color(*get_color_from_hex(bg))
        Rectangle(pos=thead.pos, size=thead.size)
    for h in cols:
        thead.add_widget(Label(text=h, bold=True, font_size=dp(9), color=[1,1,1,1]))
    return thead


# ─────────────────────────────────────────────
# 1. GESTION VENTES (gestion_ventes.py)
# ─────────────────────────────────────────────
class VentesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before: Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back); nav.add_widget(Label(text="GESTION DE VENTES", bold=True))
        root.add_widget(nav)

        main = BoxLayout()

        # Sidebar — mirrors sidebar_sections
        side_scroll = ScrollView(size_hint_x=None, width=dp(235))
        side = BoxLayout(orientation='vertical', size_hint_y=None, spacing=0, padding=[0, dp(5)])
        side.bind(minimum_height=side.setter('height'))
        with side_scroll.canvas.before:
            Color(*get_theme_color('sidebar_bg')); Rectangle(pos=side_scroll.pos, size=side_scroll.size)

        side.add_widget(Label(text="Gestion de Ventes", bold=True, font_size=dp(10),
                              color=get_theme_color('text_dark'), halign='left',
                              text_size=(dp(220), None), size_hint_y=None, height=dp(35)))

        sections = [
            ("Articles", [("🏷️", "Offre de prix"), ("📦", "Liste Articles")]),
            ("Opération Client", [("👥", "Clients"), ("🧾", "Tickets de Caisse"),
                                   ("📑", "Tous les documents"), ("📊", "Récapitulatif Ventes")]),
            ("Documents de Vente", [("📝", "Devis / Proforma"), ("📦", "Bon de Commande"),
                                     ("🚚", "Bon de Livraison"), ("🧾", "Facture"), ("🔄", "Avoir / Retour")]),
            ("Règlements & Caisse", [("💰", "Liste Règlements"), ("📔", "Journal Caisse")])
        ]
        for title, items in sections:
            side.add_widget(Label(text=title.upper(), font_size=dp(8), bold=True,
                                  color=get_color_from_hex('#7f8c8d'),
                                  halign='left', text_size=(dp(220), None),
                                  size_hint_y=None, height=dp(26), padding=[dp(10), 0]))
            for ico, txt in items:
                side.add_widget(Button(text=f"  {ico}  {txt}", font_size=dp(10), bold=True,
                                       color=get_theme_color('text_dark'), background_normal='',
                                       background_color=[0,0,0,0], halign='left',
                                       size_hint_y=None, height=dp(36), text_size=(dp(220), None)))

        side_scroll.add_widget(side)
        main.add_widget(side_scroll)

        # Content
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        with content.canvas.before: Color(1,1,1,1); Rectangle(pos=content.pos, size=content.size)

        # Header bar
        hbar = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        hbar.add_widget(Label(text="VENTES", bold=True, font_size=dp(13),
                              color=get_theme_color('text_dark'), halign='left',
                              text_size=(dp(150), None)))
        hbar.add_widget(TextInput(hint_text="🔍 Rechercher Facture, Client, Référence...", multiline=False))
        hbar.add_widget(Label(text="CA DU JOUR: 0.000 DT", font_size=dp(9), bold=True,
                              color=get_color_from_hex('#27ae60'), size_hint_x=None, width=dp(150)))
        content.add_widget(hbar)

        content.add_widget(make_table_header(["N°", "CLIENT", "DATE", "TYPE DOC", "MONTANT", "STATUT"]))

        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Journal des ventes — Données live depuis datly.db",
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)
        main.add_widget(content)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. CLIENTS (client_management.py)
# ─────────────────────────────────────────────
class ClientsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before: Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back); nav.add_widget(Label(text="GESTION DES CLIENTS", bold=True))
        root.add_widget(nav)

        # Blue header
        h = BoxLayout(size_hint_y=None, height=dp(50))
        with h.canvas.before: Color(*get_color_from_hex('#3498db')); Rectangle(pos=h.pos, size=h.size)
        h.add_widget(Label(text="👥 Gestion des Clients", bold=True, font_size=dp(14)))
        root.add_widget(h)

        content = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))
        with content.canvas.before: Color(1,1,1,1); Rectangle(pos=content.pos, size=content.size)

        # Search + buttons
        top = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        top.add_widget(Label(text="Rechercher:", size_hint_x=None, width=dp(90),
                             color=get_theme_color('text_dark'), bold=True))
        top.add_widget(TextInput(hint_text="Nom, Téléphone, Email...", multiline=False))
        for txt, col in [("+ Nouveau", "#27ae60"), ("✏️ Modifier", "#3498db"), ("🗑️ Supprimer", "#e74c3c")]:
            top.add_widget(Button(text=txt, background_normal='',
                                  background_color=get_color_from_hex(col),
                                  bold=True, font_size=dp(10), size_hint_x=None, width=dp(110)))
        content.add_widget(top)

        content.add_widget(make_table_header(["ID", "NOM", "TÉLÉPHONE", "EMAIL", "VILLE", "SOLDE"]))

        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Liste des clients — Données live depuis datly.db",
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. EMPLOYÉS (employee_management.py)
# ─────────────────────────────────────────────
class EmployesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before: Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back); nav.add_widget(Label(text="GESTION DES EMPLOYÉS", bold=True))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        with content.canvas.before: Color(1,1,1,1); Rectangle(pos=content.pos, size=content.size)

        top = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
        top.add_widget(TextInput(hint_text="🔍 Rechercher un employé...", multiline=False))
        for txt, col in [("+ Nouveau", "#27ae60"), ("✏️ Modifier", "#3498db")]:
            top.add_widget(Button(text=txt, background_normal='',
                                  background_color=get_color_from_hex(col),
                                  bold=True, font_size=dp(10), size_hint_x=None, width=dp(100)))
        content.add_widget(top)

        content.add_widget(make_table_header(["CODE", "NOM COMPLET", "RÔLE", "TÉLÉPHONE", "STATUT"]))

        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Liste du personnel — Données live depuis datly.db",
                               color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. CHÈQUES (gestion_cheques.py)
# ─────────────────────────────────────────────
class ChequesScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before: Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back); nav.add_widget(Label(text="GESTION DES CHÈQUES", bold=True))
        root.add_widget(nav)

        main = BoxLayout()

        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(220))
        with side.canvas.before: Color(*get_theme_color('sidebar_bg')); Rectangle(pos=side.pos, size=side.size)
        head = Label(text="🏦 CHÈQUES", bold=True, color=[1,1,1,1], size_hint_y=None, height=dp(50))
        with head.canvas.before:
            Color(*get_color_from_hex('#8e44ad'))
            self.h_r = Rectangle(pos=head.pos, size=(dp(220), dp(50)))
        head.bind(pos=lambda o,v: setattr(self.h_r, 'pos', o.pos))
        side.add_widget(head)
        for ico, txt in [("📥", "Chèques reçus"), ("📤", "Chèques émis"), ("🔄", "À encaisser"), ("📋", "Historique")]:
            side.add_widget(Button(text=f"  {ico}  {txt}", font_size=dp(10), bold=True,
                                   color=get_theme_color('text_dark'), background_normal='',
                                   background_color=[0,0,0,0], halign='left',
                                   size_hint_y=None, height=dp(40), text_size=(dp(215), None)))
        main.add_widget(side)

        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        with content.canvas.before: Color(1,1,1,1); Rectangle(pos=content.pos, size=content.size)
        content.add_widget(make_table_header(["N° CHÈQUE", "BANQUE", "MONTANT", "ÉCHÉANCE", "STATUT"], '#8e44ad'))
        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Gestion des chèques live.", color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)
        main.add_widget(content)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. RAPPORTS (reports_module.py)
# ─────────────────────────────────────────────
class RapportsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before: Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back); nav.add_widget(Label(text="RAPPORTS & ANALYSES", bold=True))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(20), spacing=dp(15))
        with main.canvas.before: Color(*get_theme_color('bg_grey')); Rectangle(pos=main.pos, size=main.size)

        # Report cards grid
        from kivy.uix.gridlayout import GridLayout
        grid = GridLayout(cols=3, spacing=dp(15))
        for title, color in [
            ("📊 Récap. Ventes", "#3498db"), ("💰 Profit & Perte", "#27ae60"),
            ("📦 Stock Valorisé", "#8e44ad"), ("💸 Dépenses", "#e74c3c"),
            ("🏦 Trésorerie", "#0984e3"), ("📋 TVA / Taxes", "#f39c12"),
            ("👥 Clients Actifs", "#16a085"), ("🛒 Fournisseurs", "#e67e22"),
            ("📈 Évolution CA", "#2980b9")
        ]:
            btn = Button(text=title, font_size=dp(13), bold=True,
                         background_normal='', background_color=get_color_from_hex(color))
            grid.add_widget(btn)

        main.add_widget(grid)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. CAISSE LEDGER (caisse_ledger_view.py)
# ─────────────────────────────────────────────
class CaisseLedgerScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before: Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back); nav.add_widget(Label(text="LIVRE DE CAISSE", bold=True))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))
        with content.canvas.before: Color(1,1,1,1); Rectangle(pos=content.pos, size=content.size)

        # KPI row
        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        for t, v, c in [("SOLDE CAISSE", "0.000 DT", "#1e3799"), ("RECETTES", "0.000 DT", "#27ae60"), ("SORTIES", "0.000 DT", "#e74c3c")]:
            k = BoxLayout(orientation='vertical', padding=dp(10))
            with k.canvas.before: Color(*get_color_from_hex(c)); k.rect = Rectangle(pos=k.pos, size=k.size)
            k.bind(pos=lambda o,v: setattr(o.rect, 'pos', o.pos), size=lambda o,v: setattr(o.rect, 'size', o.size))
            k.add_widget(Label(text=t, font_size=dp(8), bold=True))
            k.add_widget(Label(text=v, font_size=dp(16), bold=True))
            kpis.add_widget(k)
        content.add_widget(kpis)

        content.add_widget(make_table_header(["DATE", "LIBELLÉ", "ENTRÉE", "SORTIE", "SOLDE"], '#1e3799'))

        rows = ScrollView()
        r_box = BoxLayout(orientation='vertical', size_hint_y=None)
        r_box.bind(minimum_height=r_box.setter('height'))
        r_box.add_widget(Label(text="Journal de caisse live.", color=get_theme_color('text_grey'), size_hint_y=None, height=dp(40)))
        rows.add_widget(r_box)
        content.add_widget(rows)
        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. CLÔTURE JOURNALIÈRE (daily_closing_view.py)
# ─────────────────────────────────────────────
class ClotureScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before: Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back); nav.add_widget(Label(text="CLÔTURE JOURNALIÈRE", bold=True))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        content.add_widget(Label(text="📅 CLÔTURE DU JOUR", font_size=dp(18), bold=True,
                                  color=get_theme_color('text_dark'), size_hint_y=None, height=dp(50)))

        # Summary cards
        summary = BoxLayout(size_hint_y=None, height=dp(100), spacing=dp(10))
        for t, v, c in [("CA DU JOUR", "0.000 DT", "#27ae60"), ("TRANSACTIONS", "0", "#3498db"),
                         ("REMISES", "0.000 DT", "#e67e22"), ("RETOURS", "0.000 DT", "#e74c3c")]:
            k = BoxLayout(orientation='vertical', padding=dp(10))
            with k.canvas.before: Color(*get_color_from_hex(c)); k.rect = Rectangle(pos=k.pos, size=k.size)
            k.bind(pos=lambda o,v: setattr(o.rect, 'pos', o.pos), size=lambda o,v: setattr(o.rect, 'size', o.size))
            k.add_widget(Label(text=t, font_size=dp(8), bold=True))
            k.add_widget(Label(text=v, font_size=dp(18), bold=True))
            summary.add_widget(k)
        content.add_widget(summary)

        close_btn = Button(text="🔒 CLÔTURER LA JOURNÉE", font_size=dp(14), bold=True,
                           background_normal='', background_color=get_color_from_hex('#e74c3c'),
                           size_hint_y=None, height=dp(60))
        content.add_widget(close_btn)

        root.add_widget(content)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 8. PROFIT & PERTE (profit_loss_view.py)
# ─────────────────────────────────────────────
class ProfitPerteScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')

        nav = BoxLayout(size_hint_y=None, height=dp(45), padding=[dp(10), 0])
        with nav.canvas.before: Color(0.12, 0.12, 0.12, 1); Rectangle(pos=nav.pos, size=nav.size)
        back = Button(text="← Accueil", background_normal='', background_color=[0,0,0,0], bold=True, size_hint_x=None, width=dp(100))
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        nav.add_widget(back); nav.add_widget(Label(text="PROFIT & PERTE", bold=True))
        root.add_widget(nav)

        content = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        with content.canvas.before:
            Color(*get_theme_color('bg_grey')); Rectangle(pos=content.pos, size=content.size)

        # P&L table
        pl_table = BoxLayout(orientation='vertical', spacing=dp(2))
        rows_data = [
            ("Chiffre d'Affaires", "0.000", '#27ae60'),
            ("Coût des Achats",    "0.000", '#e74c3c'),
            ("Marge Brute",        "0.000", '#3498db'),
            ("Dépenses",           "0.000", '#e67e22'),
            ("Résultat Net",       "0.000", '#1e3799'),
        ]
        for label, val, col in rows_data:
            row = BoxLayout(size_hint_y=None, height=dp(55), padding=dp(10), spacing=dp(10))
            with row.canvas.before: Color(*get_color_from_hex(col)); row.rect = Rectangle(pos=row.pos, size=row.size)
            row.bind(pos=lambda o,v: setattr(o.rect, 'pos', o.pos), size=lambda o,v: setattr(o.rect, 'size', o.size))
            row.add_widget(Label(text=label, font_size=dp(12), bold=True, halign='left', text_size=(dp(300), None)))
            row.add_widget(Label(text=f"{val} DT", font_size=dp(16), bold=True, halign='right', text_size=(dp(200), None)))
            pl_table.add_widget(row)
        content.add_widget(pl_table)
        root.add_widget(content)
        self.add_widget(root)

