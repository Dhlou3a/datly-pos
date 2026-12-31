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
# 1. AUDIT SYSTÉME (system_audit.py)
# ─────────────────────────────────────────────
class SystemAuditScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("AUDIT & SANTÉ DU SYSTÈME")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Run Scan Header
        hdr = BoxLayout(size_hint_y=None, height=dp(60), padding=dp(10), spacing=dp(15))
        _card_bg(hdr, '#2c3e50')
        hdr.add_widget(Label(text="COMPREHENSIVE RADIOLOGY SCAN", bold=True, font_size=dp(12)))
        hdr.add_widget(BoxLayout()) # Spacer
        hdr.add_widget(Button(text="⚡ LANCER L'AUDIT", background_color=get_color_from_hex('#e67e22'), bold=True, size_hint_x=None, width=dp(200)))
        main.add_widget(hdr)

        # Audit Results
        results = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(10))
        _card_bg(results)
        
        sv = ScrollView()
        log = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(5))
        log.bind(minimum_height=log.setter('height'))
        
        for section, items in [
            ("[1] INTÉGRITÉ BASE DE DONNÉES", [("Table 'stock'", "OK"), ("Table 'sales'", "OK"), ("Colonnes GSM", "OK")]),
            ("[2] SYNTAXE PYTHON / COMPILATION", [("main_app.py", "OK"), ("database.py", "OK"), ("vat_report.py", "OK")]),
            ("[3] DÉPENDANCES & MODULES", [("kivy", "OK"), ("sqlite3", "OK"), ("openpyxl", "Missing (Optional)")]),
            ("[4] ANALYSE DES CHEMINS & PATHS", [("Hardcoded Paths", "None Detected")]),
        ]:
            log.add_widget(Label(text=section, bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30), halign='left'))
            for l, s in items:
                row = BoxLayout(size_hint_y=None, height=dp(25))
                row.add_widget(Label(text=f"  ▸ {l}", color=get_color_from_hex('#7f8c8d'), halign='left'))
                row.add_widget(Label(text=s, bold=True, color=(get_color_from_hex('#27ae60') if s=="OK" else [1,0,0,1]), halign='right'))
                log.add_widget(row)
        
        sv.add_widget(log)
        results.add_widget(sv)
        main.add_widget(results)

        # Status Footer
        foot = BoxLayout(size_hint_y=None, height=dp(50), padding=[dp(15), 0])
        _card_bg(foot, '#dfe6e9')
        foot.add_widget(Label(text="*** STATUT SYSTÈME: SAIN (OPERATIONAL) ***", bold=True, color=get_color_from_hex('#27ae60')))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. GESTION DES PERMISSIONS (permissions_manager.py)
# ─────────────────────────────────────────────
class PermissionsManagementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("HÉRARCHIE DES ACCÈS & SÉCURITÉ")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#ecf0f1')

        # Split: Employee | Permissions
        body = BoxLayout(spacing=dp(15))
        
        # Left: list
        left = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(250), padding=dp(10))
        _card_bg(left)
        left.add_widget(Label(text="EMPLOYÉS", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(40)))
        sv_e = ScrollView()
        enames = ["Amine (Vendeur)", "Sami (Gérant)", "Rim (Caisse)", "Hedi (Stock)"]
        ebuttons = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(2))
        ebuttons.bind(minimum_height=ebuttons.setter('height'))
        for n in enames:
            ebuttons.add_widget(Button(text=n, background_normal='', background_color=[1,1,1,1] if n!=enames[0] else get_theme_color('accent_blue'), 
                                      color=[0,0,0,1] if n!=enames[0] else [1,1,1,1], size_hint_y=None, height=dp(45)))
        sv_e.add_widget(ebuttons)
        left.add_widget(sv_e)
        body.add_widget(left)
        
        # Right: perms
        right = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(right)
        right.add_widget(Label(text="DROITS D'ACCÈS (PAGES ACCESSIBLES)", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(40)))
        
        sv_p = ScrollView()
        plist = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(1))
        plist.bind(minimum_height=plist.setter('height'))
        for section, sub in [
            ("CAISSE / VENTE", ["Accès POS", "Ouvrir Tiroir", "Supprimer Vente", "Modifier Vente"]),
            ("STOCK & INVENTAIRE", ["Voir Stock", "Ajouter Prod.", "Modifier Prod.", "Supprimer Prod.", "Ajustement"]),
            ("LOGISTIQUE DÉPÔT", ["Arrivages", "Chargements", "Transferts"]),
            ("FINANCE", ["Caisse / Dépenses", "TVA / Fiscalité", "RH / Salaires", "États de Crédit"]),
        ]:
            plist.add_widget(Label(text=f"▼ {section}", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(30), halign='left'))
            for s in sub:
                r = BoxLayout(size_hint_y=None, height=dp(35), padding=[dp(30), 0])
                r.add_widget(Label(text=f"• {s}", color=get_color_from_hex('#7f8c8d'), halign='left'))
                r.add_widget(Button(text="ACTIF", background_color=[0.11, 0.91, 0.56, 1], size_hint_x=None, width=dp(80)))
                plist.add_widget(r)
        sv_p.add_widget(plist)
        right.add_widget(sv_p)
        body.add_widget(right)
        
        main.add_widget(body)

        # Footer Actions
        foot = BoxLayout(size_hint_y=None, height=dp(60), spacing=dp(10))
        foot.add_widget(Button(text="✓ SAUVEGARDER PERMISSIONS", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True))
        foot.add_widget(Button(text="☑ TOUT COCHER", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(160)))
        foot.add_widget(Button(text="☐ TOUT DÉCOCHER", background_color=get_color_from_hex('#95a5a6'), size_hint_x=None, width=dp(160)))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. IMPRESSION ÉTIQUETTES (stock_labels_gui.py)
# ─────────────────────────────────────────────
class StockLabelsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("STUDIO ÉTIQUETTES & PRIX")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # Split: Search | Queue | Config
        body = BoxLayout(spacing=dp(15))
        
        # 1. Search
        p1 = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(p1)
        p1.add_widget(Label(text="1. RECHERCHER", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(35)))
        sb = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        sb.add_widget(TextInput(hint_text="Nom, Code-barres...", multiline=False))
        sb.add_widget(Button(text="🔍", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(40)))
        p1.add_widget(sb)
        p1.add_widget(_scroll_table(["ID", "ARTICLE", "PRIX"]))
        p1.add_widget(Button(text="➕ Ajouter à la file", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_y=None, height=dp(45)))
        body.add_widget(p1)
        
        # 2. Queue
        p2 = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(p2)
        p2.add_widget(Label(text="2. FILE D'ATTENTE", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(35)))
        p2.add_widget(_scroll_table(["ARTICLE", "QTÉ", "FORMAT"]))
        f2 = BoxLayout(size_hint_y=None, height=dp(35))
        f2.add_widget(Button(text="Vider", background_color=get_color_from_hex('#ff7675'), size_hint_x=None, width=dp(80)))
        f2.add_widget(Label(text="Total: 12", bold=True, color=get_color_from_hex('#2c3e50'), halign='right'))
        p2.add_widget(f2)
        body.add_widget(p2)
        
        # 3. Config & Preview
        p3 = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_x=None, width=dp(300))
        # Config
        cfg = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(5))
        _card_bg(cfg)
        cfg.add_widget(Label(text="3. CONFIGURATION", bold=True, color=get_color_from_hex('#2c3e50'), size_hint_y=None, height=dp(25)))
        cfg.add_widget(Label(text="Format Papier:", color=get_color_from_hex('#7f8c8d'), font_size=dp(8)))
        cfg.add_widget(Button(text="Shelf 70x35mm ▽", size_hint_y=None, height=dp(35)))
        for opt in ["Imprimer Prix", "Imprimer BC", "Imprimer Nom"]:
            row = BoxLayout(size_hint_y=None, height=dp(30))
            row.add_widget(Label(text=opt, color=get_color_from_hex('#333333'), halign='left'))
            row.add_widget(Button(text="ON", background_color=get_color_from_hex('#3498db'), size_hint_x=None, width=dp(50)))
            cfg.add_widget(row)
        p3.add_widget(cfg)
        # Preview
        prev = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(prev, '#bdc3c7')
        prev.add_widget(Label(text="APERÇU", bold=True, color=get_color_from_hex('#ffffff')))
        # Fake label
        label = BoxLayout(orientation='vertical', padding=dp(10))
        _card_bg(label, '#ffffff')
        label.add_widget(Label(text="Produit Exemple", color=get_color_from_hex('#000000'), bold=True))
        label.add_widget(Label(text="|||| || ||||", color=get_color_from_hex('#000000'), font_size=dp(20)))
        label.add_widget(Label(text="125.000 TND", color=get_color_from_hex('#c0392b'), bold=True, font_size=dp(14)))
        prev.add_widget(label)
        p3.add_widget(prev)
        # Print
        p3.add_widget(Button(text="🖨️ IMPRIMER", background_normal='', background_color=get_color_from_hex('#1e3799'), bold=True, font_size=dp(12), height=dp(60)))
        body.add_widget(p3)
        
        main.add_widget(body)
        root.add_widget(main)
        self.add_widget(root)
