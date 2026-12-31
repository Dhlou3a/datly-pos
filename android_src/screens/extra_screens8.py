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
# 1. RÈGLEMENT COMPTABLE (accounting_payment_gui.py)
# ─────────────────────────────────────────────
class AccountingPaymentScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("RÈGLEMENTS & RAPPROCHEMENT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # Form Card
        fcard = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(130), padding=dp(15), spacing=dp(10))
        _card_bg(fcard)
        r1 = BoxLayout(spacing=dp(15))
        for lbl, hint in [("N° Doc:", "REG-2023..."), ("Date:", "2023-11-20"), ("Tiers:", "Sélect. Fournis/Client")]:
            r1.add_widget(Label(text=lbl, color=[0,0,0,1], size_hint_x=None, width=dp(70), font_size=dp(9), bold=True))
            r1.add_widget(TextInput(text=hint, multiline=False))
        fcard.add_widget(r1)
        r2 = BoxLayout(spacing=dp(15))
        r2.add_widget(Label(text="Type:", color=[0,0,0,1], size_hint_x=None, width=dp(70), font_size=dp(9), bold=True))
        r2.add_widget(Button(text="Paiement Fournisseur ▽", size_hint_x=None, width=dp(200)))
        r2.add_widget(Label(text="Statut:", color=[0,0,0,1], size_hint_x=None, width=dp(70), font_size=dp(9), bold=True))
        r2.add_widget(Button(text="Brouillon ▽", size_hint_x=None, width=dp(150)))
        fcard.add_widget(r2)
        main.add_widget(fcard)

        # Table & Totals
        mid = BoxLayout(spacing=dp(10))
        mid.add_widget(_scroll_table(["Compte", "Libellé", "Mnt HT", "TVA%", "Mnt TTC", "Mode", "Échéance", "Doc Lié"]))
        
        totals = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(200), padding=dp(10), spacing=dp(5))
        _card_bg(totals)
        totals.add_widget(Label(text="RÉSUMÉ FINAL", bold=True, color='#7f8c8d', font_size=dp(9)))
        for t, v, c in [("TOTAL HT", "0.000", '#2c3e50'), ("TOTAL TVA", "0.000", '#2c3e50'), ("TOTAL TTC", "0.000", '#c0392b')]:
            totals.add_widget(Label(text=t, font_size=dp(8), color='#7f8c8d', halign='right'))
            totals.add_widget(Label(text=f"{v} DT", bold=True, font_size=dp(14), color=get_color_from_hex(c)))
        totals.add_widget(BoxLayout()) # Spacer
        totals.add_widget(Button(text="🏦 Rapprochement", background_normal='', background_color=get_color_from_hex('#8e44ad'), bold=True, font_size=dp(9)))
        totals.add_widget(Button(text="🔗 Lier Facture", background_normal='', background_color=get_color_from_hex('#2980b9'), bold=True, font_size=dp(9)))
        mid.add_widget(totals)
        main.add_widget(mid)

        # Footer Actions
        foot = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        with foot.canvas.before: Color(*get_color_from_hex('#2c3e50')); foot.rect = Rectangle(pos=foot.pos, size=foot.size)
        foot.bind(pos=lambda o, v: setattr(o.rect, 'pos', o.pos), size=lambda o, v: setattr(o.rect, 'size', o.size))
        for txt, col in [("📎 Pièce Jointe", "#7f8c8d"), ("✅ Valider", "#2980b9"), ("⚙️ Générer Écriture", "#34495e"), ("🖨 Imprimer", "#f39c12")]:
            foot.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True, font_size=dp(9)))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 2. DETTES FOURNISSEURS (accounts_payable_view.py)
# ─────────────────────────────────────────────
class AccountsPayableScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ÉCHÉANCIER DETTES FOURNISSEURS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#f5f6fa')

        # KPI Header
        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        kpis.add_widget(_kpi("TOTAL DÛ", "425,120 DT", "#34495e"))
        kpis.add_widget(_kpi("ÉCHÉANCES DU JOUR", "12,450 DT", "#2980b9"))
        kpis.add_widget(_kpi("RETARDS PAIEMENT", "85,600 DT", "#c0392b"))
        kpis.add_widget(_kpi("FACTURES EN ATTENTE", "42", "#27ae60"))
        main.add_widget(kpis)

        # Content
        mid = BoxLayout(spacing=dp(10))
        # Table
        mid.add_widget(_scroll_table(["REF", "FOURNISSEUR", "DATE", "ÉCHÉANCE", "RESTE DÛ", "STATUT"]))
        
        # Actions
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(180), spacing=dp(8), padding=dp(5))
        _card_bg(side)
        side.add_widget(Label(text="OPÉRATIONS AP", bold=True, color='#7f8c8d', font_size=dp(9)))
        for txt, col in [("💰 RÉGLER FACTURE", "#27ae60"), ("📅 REPORTER DÉLAI", "#2980b9"), ("📊 EXPORTER ÉTAT", "#8e44ad"), ("📜 DÉTAILS TIMBRE", "#34495e")]:
            side.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True, font_size=dp(9)))
        mid.add_widget(side)
        main.add_widget(mid)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 3. ARCHIVE UNIVERSELLE (archive_documents_view.py)
# ─────────────────────────────────────────────
class ArchiveDocumentsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ARCHIVE UNIVERSELLE DES DOCUMENTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ecf0f1')

        # Advanced Filter Header
        hdr = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(100), padding=dp(15), spacing=dp(10))
        _card_bg(hdr)
        r1 = BoxLayout(spacing=dp(10))
        r1.add_widget(TextInput(hint_text="🔍 Rechercher par N°, Tiers, Montant...", multiline=False))
        r1.add_widget(Label(text="Période:", color=[0,0,0,1], size_hint_x=None, width=dp(60)))
        r1.add_widget(TextInput(text="2023-11-01", multiline=False, size_hint_x=None, width=dp(100)))
        r1.add_widget(Label(text="au", color=[0,0,0,1], size_hint_x=None, width=dp(20)))
        r1.add_widget(TextInput(text="2023-11-20", multiline=False, size_hint_x=None, width=dp(100)))
        hdr.add_widget(r1)
        r2 = BoxLayout(spacing=dp(10))
        for t in ["COMMANDE", "RÉCEPTION", "FACTURE", "AVOIR", "RETOUR"]:
            r2.add_widget(Button(text=t, font_size=dp(8), background_color=get_color_from_hex('#bdc3c7')))
        r2.add_widget(BoxLayout()) # Spacer
        r2.add_widget(Button(text="🔄 Appliquer filtres", background_normal='', background_color=get_color_from_hex('#2980b9'), bold=True, size_hint_x=None, width=dp(150)))
        hdr.add_widget(r2)
        main.add_widget(hdr)

        # Result Grid
        main.add_widget(_scroll_table(["DATE", "TYPE", "REF", "TIERS / MF", "MNT HT", "MNT TTC", "ÉTAT", "CRÉATEUR"]))

        # Action Bar
        abar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for txt, col in [("👁️ Consulter", "#34495e"), ("🖨️ Impression", "#2980b9"), ("📊 Export Excel", "#27ae60"), ("🗑️ Corbeille", "#c0392b")]:
            abar.add_widget(Button(text=txt, background_normal='', background_color=get_color_from_hex(col), bold=True))
        main.add_widget(abar)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 4. ÉTAT CRÉDIT CLIENTS (client_credit_status.py)
# ─────────────────────────────────────────────
class ClientCreditStatusScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ÉTAT DE CRÉDIT CLIENTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(15))
        _card_bg(main, '#f5f6fa')

        # KPI Header
        kpis = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(10))
        kpis.add_widget(_kpi("TOTAL ENCOURS", "125,450 DT", "#3498db"))
        kpis.add_widget(_kpi("EN RETARD", "34,200 DT", "#e74c3c"))
        kpis.add_widget(_kpi("CLIENTS ACTIFS", "142", "#27ae60"))
        kpis.add_widget(_kpi("MOYENNE DETTE", "882 DT", "#f39c12"))
        main.add_widget(kpis)

        # Filter Bar
        fbar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        _card_bg(fbar)
        fbar.add_widget(TextInput(hint_text="🔍 Rechercher client...", multiline=False))
        fbar.add_widget(Button(text="Filtre: Tous ▽", size_hint_x=None, width=dp(150)))
        fbar.add_widget(Button(text="📥 Exporter Excel", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(150)))
        main.add_widget(fbar)

        # Table
        main.add_widget(_scroll_table(["CLIENT", "TÉLÉPHONE", "ENCOURS", "EN RETARD", "LIMITE", "DERN. VENTE", "STATUT"]))

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 5. IDENTITÉ COMMERCIALE (company_setup_view.py)
# ─────────────────────────────────────────────
class CompanySetupScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CONFIGURATION ÉTABLISSEMENT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(20), spacing=dp(20))
        _card_bg(main, '#f1f2f6')

        # Main Form Container
        content = BoxLayout(padding=dp(20), spacing=dp(30))
        _card_bg(content)
        
        # Left: Info
        left = BoxLayout(orientation='vertical', spacing=dp(10))
        left.add_widget(Label(text="📋 INFORMATIONS LÉGALES", bold=True, color='#2c3e50', size_hint_y=None, height=dp(40), halign='left'))
        for lbl, val in [("Raison Sociale:", "Superette Hamdoullah"), ("Matricule Fiscal:", "1234567/A/B/M/000"), ("Code TVA:", "00A"), ("Adresse:", "Rue de la Liberté, Tunis"), ("Téléphone:", "+216 71 222 333"), ("Email:", "contact@superette.tn")]:
            row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(15))
            row.add_widget(Label(text=lbl, color='#7f8c8d', bold=True, size_hint_x=None, width=dp(150), font_size=dp(9)))
            row.add_widget(TextInput(text=val, multiline=False))
            left.add_widget(row)
        content.add_widget(left)
        
        # Right: Logo & Save
        right = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(300), spacing=dp(20))
        logo_box = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(10))
        _card_bg(logo_box, '#f8f9fa')
        logo_box.add_widget(Label(text="LOGO ENTREPRISE", bold=True, color='#2c3e50', font_size=dp(9)))
        logo_placeholder = Button(text="[ LOGO ]\n\nCliquez pour changer", background_normal='', background_color=[1,1,1,1], color='#7f8c8d', halign='center')
        logo_box.add_widget(logo_placeholder)
        right.add_widget(logo_box)
        
        right.add_widget(BoxLayout()) # Spacer
        
        save_btn = Button(text="💾 SAUVEGARDER\nLES RÉGLAGES", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, font_size=dp(12), size_hint_y=None, height=dp(80))
        right.add_widget(save_btn)
        content.add_widget(right)
        
        main.add_widget(content)
        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 6. RECOUVREMENT CRÉANCES (debt_recovery_view.py)
# ─────────────────────────────────────────────
class DebtRecoveryScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("CENTRE DE RECOUVREMENT")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f1f2f6')

        # Summary Boxes
        hdr = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(15))
        hdr.add_widget(_kpi("TOTAL CRÉDITS", "154,300 DT", "#e74c3c"))
        hdr.add_widget(_kpi("EN RETARD (>30j)", "42,150 DT", "#c0392b"))
        hdr.add_widget(_kpi("NB DÉBITEURS", "34", "#2980b9"))
        main.add_widget(hdr)

        # Table
        main.add_widget(_scroll_table(["CLIENT", "TÉLÉPHONE", "DERN. VENTE", "SOLDE DÛ", "ÂGE (JOURS)", "ALERTE"]))

        # Action Footer
        foot = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        foot.add_widget(BoxLayout()) # Spacer
        foot.add_widget(Button(text="📥 Exporter Liste Noire", background_normal='', background_color=get_color_from_hex('#7f8c8d'), bold=True, size_hint_x=None, width=dp(200)))
        foot.add_widget(Button(text="📧 Envoyer Rappels SMS / Mail", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(250)))
        main.add_widget(foot)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 7. CONTRATS DÉPOSITAIRES (deposit_contract_view.py)
# ─────────────────────────────────────────────
class DepositContractScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("GESTION DES CONTRATS DÉPOSITAIRES")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(15))
        _card_bg(main, '#f1f2f6')

        # Header
        hdr = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10), padding=dp(5))
        _card_bg(hdr)
        hdr.add_widget(Label(text="📂 CONTRATS ACTIFS", bold=True, color='#2c3e50', size_hint_x=None, width=dp(200)))
        hdr.add_widget(BoxLayout()) # Spacer
        hdr.add_widget(Button(text="➕ Nouveau Contrat", background_normal='', background_color=get_color_from_hex('#27ae60'), bold=True, size_hint_x=None, width=dp(180)))
        main.add_widget(hdr)

        # Body - Split view simulation
        body = BoxLayout(spacing=dp(15))
        # Master list
        left = _scroll_table(["REF", "DÉPOSITAIRE", "STATUT"])
        left.size_hint_x = 0.4
        _card_bg(left)
        body.add_widget(left)
        
        # Details
        right = BoxLayout(orientation='vertical', spacing=dp(10))
        r_head = BoxLayout(size_hint_y=None, height=dp(40), padding=[dp(15), 0])
        _card_bg(r_head, '#34495e')
        r_head.add_widget(Label(text="DÉTAILS ARTICLES DÉPOSÉS", bold=True, color=[1,1,1,1]))
        right.add_widget(r_head)
        
        right.add_widget(_scroll_table(["ARTICLE", "INIT.", "VENDU", "STOCK", "P.U HT", "VALEUR"]))
        
        btns = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8))
        for t, c in [("➕ Ajout Stock", "#3498db"), ("📉 Déclarer Vente", "#f39c12"), ("↩️ Retour", "#7f8c8d"), ("🧾 Facturer", "#2ecc71")]:
            btns.add_widget(Button(text=t, background_normal='', background_color=get_color_from_hex(c), bold=True, font_size=dp(8)))
        right.add_widget(btns)
        
        body.add_widget(right)
        main.add_widget(body)

        root.add_widget(main)
        self.add_widget(root)


# ─────────────────────────────────────────────
# 8. ORDRE DE PAIEMENT (ordre_paiement_view.py)
# ─────────────────────────────────────────────
class OrdrePaiementScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation='vertical')
        nav, back = _nav("ORDRES DE PAIEMENT & VIREMENTS")
        back.bind(on_release=lambda x: setattr(self.manager, 'current', 'dashboard'))
        root.add_widget(nav)

        main = BoxLayout(padding=dp(10), spacing=dp(10))
        _card_bg(main, '#ecf0f1')

        # Left Menu Hist
        side = BoxLayout(orientation='vertical', size_hint_x=None, width=dp(250), spacing=dp(1))
        _card_bg(side)
        side.add_widget(Label(text="🗂 HISTORIQUE O.P", bold=True, background_color=get_color_from_hex('#34495e'), size_hint_y=None, height=dp(40)))
        side.add_widget(TextInput(hint_text="🔍 Chercher O.P...", multiline=False, size_hint_y=None, height=dp(40)))
        side.add_widget(_scroll_table(["N°", "DATE", "MONTANT", "ETAT"]))
        main.add_widget(side)

        # Center Form
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        
        # Header Area
        h_area = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(180), padding=dp(15), spacing=dp(10))
        _card_bg(h_area)
        top_r = BoxLayout(size_hint_y=None, height=dp(50))
        top_r.add_widget(Label(text="ORDRE DE PAIEMENT", bold=True, font_size=dp(18), color='#2c3e50', halign='left'))
        top_r.add_widget(Label(text="BROUILLON", bold=True, color=[1,1,1,1], background_color=get_color_from_hex('#95a5a6'), size_hint_x=None, width=dp(120)))
        h_area.add_widget(top_r)
        
        fields = BoxLayout(spacing=dp(15))
        for l, v in [("N° Dossier", "OP-2023..."), ("Émission", "2023-11-20"), ("Exécution", "2023-11-21")]:
            col = BoxLayout(orientation='vertical', spacing=dp(5))
            col.add_widget(Label(text=l, color='#7f8c8d', font_size=dp(8), bold=True))
            col.add_widget(TextInput(text=v, multiline=False))
            fields.add_widget(col)
        h_area.add_widget(fields)
        content.add_widget(h_area)

        # Beneficiary & Financials
        mid = BoxLayout(orientation='vertical', padding=dp(15), spacing=dp(12))
        _card_bg(mid)
        mid.add_widget(Label(text="👤 BÉNÉFICIAIRE & DÉTAILS BANQUE", bold=True, color='#2c3e50', font_size=dp(9)))
        r1 = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        r1.add_widget(Button(text="Type: Fournisseur", size_hint_x=None, width=dp(150)))
        r1.add_widget(TextInput(hint_text="Sélectionner bénéficiaire...", multiline=False))
        mid.add_widget(r1)
        r2 = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        r2.add_widget(TextInput(hint_text="Banque", multiline=False))
        r2.add_widget(TextInput(hint_text="RIB (24 chiffres)", multiline=False))
        mid.add_widget(r2)
        
        mid.add_widget(Label(text="💳 MONTANT & MOTIF", bold=True, color='#2c3e50', font_size=dp(9)))
        r3 = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        r3.add_widget(TextInput(text="0.000", font_size=dp(18), size_hint_x=None, width=dp(200)))
        r3.add_widget(Label(text="TND", bold=True, color='#c0392b', size_hint_x=None, width=dp(50)))
        r3.add_widget(TextInput(hint_text="Motif du paiement...", multiline=False))
        mid.add_widget(r3)
        content.add_widget(mid)
        
        # Action Center
        btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        for t, c in [("➕ Nouveau", "#2ecc71"), ("💾 Sauvegarder", "#3498db"), ("✅ Valider", "#27ae60"), ("🖨️ Imprimer", "#34495e"), ("📂 Pièces", "#f39c12")]:
            btns.add_widget(Button(text=t, background_normal='', background_color=get_color_from_hex(c), bold=True, font_size=dp(9)))
        content.add_widget(btns)
        
        main.add_widget(content)
        root.add_widget(main)
        self.add_widget(root)

