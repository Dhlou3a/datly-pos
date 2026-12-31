"""
Business Settings Window
Lets the admin configure the software mode (simple shop vs pro agency)
and toggle individual features like TVA, Timbre, FODEC, etc.
"""
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
from database import get_setting, set_setting


# ── Global config cache (loaded at startup) ──────────────────────────────────

class AppConfig:
    """Singleton-style config cache. Call AppConfig.reload() after saving settings."""
    _cache: dict = {}

    @classmethod
    def reload(cls):
        keys = [
            "mode_pro", "tva_enabled", "fodec_enabled", "timbre_enabled",
            "withholding_enabled", "multi_depot", "credit_client",
            "show_purchase_docs", "business_name", "business_address",
            "business_phone", "business_mf", "business_email", "store_logo_path",
            "ticket_footer", "expiry_alert_days",
        ]
        for k in keys:
            cls._cache[k] = get_setting(k, "0")

    @classmethod
    def get(cls, key: str, default: str = "0") -> str:
        if not cls._cache:
            cls.reload()
        return cls._cache.get(key, default)

    @classmethod
    def is_enabled(cls, key: str) -> bool:
        return cls.get(key, "0") == "1"

    @classmethod
    def is_pro(cls) -> bool:
        return cls.is_enabled("mode_pro")

    @classmethod
    def tva(cls) -> bool:
        return cls.is_enabled("tva_enabled")

    @classmethod
    def timbre(cls) -> bool:
        return cls.is_enabled("timbre_enabled")

    @classmethod
    def fodec(cls) -> bool:
        return cls.is_enabled("fodec_enabled")


# Initialise cache at import time
AppConfig.reload()


# ── Settings Window ───────────────────────────────────────────────────────────

class BusinessSettingsWindow:
    """
    Full settings panel accessible from the main menu.
    Two tabs:
      1. Mode & Modules  — choose Boutique/Agence and toggle features
      2. Informations    — business name, address, MF, ticket footer
    """

    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("⚙️ Paramètres du Logiciel")
        self.window.geometry("720x580")
        self.window.resizable(False, False)
        self.window.configure(bg="#f0f2f5")
        self.window.grab_set()

        # Centre window
        self.window.update_idletasks()
        w, h = 720, 580
        x = (self.window.winfo_screenwidth() - w) // 2
        y = (self.window.winfo_screenheight() - h) // 2
        self.window.geometry(f"{w}x{h}+{x}+{y}")

        self._build_ui()
        self._load_values()

    # ── UI Builder ────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        header = tk.Frame(self.window, bg="#1e3799", height=70)
        header.pack(fill="x")
        tk.Label(header, text="⚙️  Paramètres du Logiciel",
                 font=("Segoe UI", 16, "bold"), bg="#1e3799", fg="white"
                 ).pack(side="left", padx=25, pady=15)

        # Notebook (tabs)
        style = ttk.Style(self.window)
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=[15, 6])
        nb = ttk.Notebook(self.window)
        nb.pack(fill="both", expand=True, padx=15, pady=12)

        # Tab 1 – Mode & Modules
        t1 = tk.Frame(nb, bg="white")
        nb.add(t1, text="  🏷  Mode & Modules  ")
        self._build_mode_tab(t1)

        # Tab 2 – Business Info
        t2 = tk.Frame(nb, bg="white")
        nb.add(t2, text="  🏢  Informations  ")
        self._build_info_tab(t2)

        # Footer
        footer = tk.Frame(self.window, bg="#f0f2f5", pady=10)
        footer.pack(fill="x", side="bottom")
        tk.Button(footer, text="✕  Annuler", font=("Segoe UI", 10),
                  bg="#ecf0f1", relief="flat", padx=20, pady=6,
                  command=self.window.destroy).pack(side="right", padx=10)
        tk.Button(footer, text="💾  Enregistrer", font=("Segoe UI", 10, "bold"),
                  bg="#27ae60", fg="white", relief="flat", padx=25, pady=6,
                  command=self._save).pack(side="right", padx=5)

    def _section(self, parent, title):
        """Draw a section label."""
        tk.Label(parent, text=title, font=("Segoe UI", 10, "bold"),
                 bg="white", fg="#2c3e50").pack(anchor="w", padx=20, pady=(18, 4))
        tk.Frame(parent, bg="#dfe6e9", height=1).pack(fill="x", padx=20)

    def _toggle_row(self, parent, var, label, sub=""):
        """Draw a toggle row (checkbutton + label + sub-label)."""
        row = tk.Frame(parent, bg="white")
        row.pack(fill="x", padx=30, pady=3)
        cb = tk.Checkbutton(row, variable=var, bg="white",
                            activebackground="white", relief="flat")
        cb.pack(side="left")
        lbl_frame = tk.Frame(row, bg="white")
        lbl_frame.pack(side="left", padx=6)
        tk.Label(lbl_frame, text=label, font=("Segoe UI", 10),
                 bg="white", fg="#2c3e50").pack(anchor="w")
        if sub:
            tk.Label(lbl_frame, text=sub, font=("Segoe UI", 8),
                     bg="white", fg="#95a5a6").pack(anchor="w")

    def _build_mode_tab(self, parent):
        # ── Mode selector ─────────────────────────────────────────
        self._section(parent, "Mode d'utilisation")

        mode_frame = tk.Frame(parent, bg="white")
        mode_frame.pack(fill="x", padx=30, pady=8)

        self.mode_var = tk.StringVar(value="simple")

        # Card: Boutique Simple
        card_s = tk.Frame(mode_frame, bg="#eaf4fb", relief="solid", bd=1)
        card_s.pack(side="left", fill="both", expand=True, padx=(0, 8), ipady=10)
        tk.Radiobutton(card_s, text="🛒  Boutique Simple",
                       variable=self.mode_var, value="simple",
                       font=("Segoe UI", 11, "bold"), bg="#eaf4fb",
                       activebackground="#eaf4fb",
                       command=self._on_mode_change).pack(anchor="w", padx=12, pady=6)
        tk.Label(card_s, text="• Sans TVA ni Timbre\n• Caisse simple\n• Stock de base",
                 bg="#eaf4fb", fg="#636e72", font=("Segoe UI", 9),
                 justify="left").pack(anchor="w", padx=20)

        # Card: Agence Pro
        card_p = tk.Frame(mode_frame, bg="#eafaf1", relief="solid", bd=1)
        card_p.pack(side="left", fill="both", expand=True, padx=(8, 0), ipady=10)
        tk.Radiobutton(card_p, text="🏢  Agence / Pro",
                       variable=self.mode_var, value="pro",
                       font=("Segoe UI", 11, "bold"), bg="#eafaf1",
                       activebackground="#eafaf1",
                       command=self._on_mode_change).pack(anchor="w", padx=12, pady=6)
        tk.Label(card_p, text="• TVA, FODEC, Timbre\n• Retenue à la source\n• Comptabilité complète",
                 bg="#eafaf1", fg="#636e72", font=("Segoe UI", 9),
                 justify="left").pack(anchor="w", padx=20)

        # ── Feature toggles ────────────────────────────────────────
        self._section(parent, "Modules actifs")

        self.v_tva       = tk.BooleanVar()
        self.v_fodec     = tk.BooleanVar()
        self.v_timbre    = tk.BooleanVar()
        self.v_retenue   = tk.BooleanVar()
        self.v_multidep  = tk.BooleanVar()
        self.v_credit    = tk.BooleanVar()

        # Keep references for enable/disable on mode change
        self._pro_toggles = []

        def ptoggle(var, label, sub=""):
            row = tk.Frame(parent, bg="white")
            row.pack(fill="x", padx=30, pady=2)
            cb = tk.Checkbutton(row, variable=var, bg="white",
                                activebackground="white", relief="flat")
            cb.pack(side="left")
            lbl_f = tk.Frame(row, bg="white")
            lbl_f.pack(side="left", padx=6)
            tk.Label(lbl_f, text=label, font=("Segoe UI", 10),
                     bg="white", fg="#2c3e50").pack(anchor="w")
            if sub:
                tk.Label(lbl_f, text=sub, font=("Segoe UI", 8),
                         bg="white", fg="#95a5a6").pack(anchor="w")
            self._pro_toggles.append(cb)

        ptoggle(self.v_tva,     "TVA (Taxe sur la Valeur Ajoutée)",
                                "Afficher colonnes TVA sur factures et BLs")
        ptoggle(self.v_fodec,   "FODEC",
                                "Fonds de Développement de la Compétitivité")
        ptoggle(self.v_timbre,  "Timbre Fiscal",
                                "Ajouter timbre automatiquement sur les documents")
        ptoggle(self.v_retenue, "Retenue à la Source",
                                "Certificats de retenue pour les fournisseurs")
        ptoggle(self.v_multidep,"Multi-Dépôts",
                                "Gestion de plusieurs dépôts/entrepôts")

        self._section(parent, "Ventes")
        self._toggle_row(parent, self.v_credit, "Vente à Crédit Client",
                         "Permettre les ventes à terme / crédit")

    def _build_info_tab(self, parent):
        self._section(parent, "Identité de l'entreprise")

        fields = [
            ("Nom commercial:",    "ent_name"),
            ("Adresse:",           "ent_addr"),
            ("Téléphone:",         "ent_phone"),
            ("Matricule Fiscal:",  "ent_mf"),
            ("Email:",             "ent_email"),
            ("Pied de ticket:",    "ent_footer"),
        ]
        self._info_entries = {}
        for label, key in fields:
            row = tk.Frame(parent, bg="white")
            row.pack(fill="x", padx=30, pady=6)
            tk.Label(row, text=label, width=20, anchor="w",
                     font=("Segoe UI", 10), bg="white", fg="#2c3e50").pack(side="left")
            ent = tk.Entry(row, font=("Segoe UI", 10), relief="solid", bd=1)
            ent.pack(side="left", fill="x", expand=True, ipady=4)
            self._info_entries[key] = ent

        # Logo Special Row
        row_logo = tk.Frame(parent, bg="white")
        row_logo.pack(fill="x", padx=30, pady=6)
        tk.Label(row_logo, text="Logo du ticket:", width=20, anchor="w",
                 font=("Segoe UI", 10), bg="white", fg="#2c3e50").pack(side="left")
        self.ent_logo = tk.Entry(row_logo, font=("Segoe UI", 10), relief="solid", bd=1)
        self.ent_logo.pack(side="left", fill="x", expand=True, ipady=4)
        tk.Button(row_logo, text="Parcourir...", command=self._browse_logo,
                  font=("Segoe UI", 9), bg="#dfe6e9", relief="flat").pack(side="left", padx=5)

    def _browse_logo(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            title="Sélectionner le logo",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.gif"), ("Tous les fichiers", "*.*")]
        )
        if path:
            self.ent_logo.delete(0, tk.END)
            self.ent_logo.insert(0, path)

    # ── Logic ─────────────────────────────────────────────────────────────────

    def _on_mode_change(self):
        """Enable/disable pro feature toggles based on mode."""
        is_pro = self.mode_var.get() == "pro"
        state = "normal" if is_pro else "disabled"
        for cb in self._pro_toggles:
            cb.configure(state=state)
        if not is_pro:
            # Reset pro toggles off when switching to simple
            for v in [self.v_tva, self.v_fodec, self.v_timbre, self.v_retenue, self.v_multidep]:
                v.set(False)

    def _load_values(self):
        """Load current settings from DB into the UI."""
        is_pro = get_setting("mode_pro", "0") == "1"
        self.mode_var.set("pro" if is_pro else "simple")
        self.v_tva.set(get_setting("tva_enabled",       "0") == "1")
        self.v_fodec.set(get_setting("fodec_enabled",   "0") == "1")
        self.v_timbre.set(get_setting("timbre_enabled", "0") == "1")
        self.v_retenue.set(get_setting("withholding_enabled", "0") == "1")
        self.v_multidep.set(get_setting("multi_depot",  "0") == "1")
        self.v_credit.set(get_setting("credit_client",  "1") == "1")

        self._info_entries["ent_name"].insert(0,   get_setting("business_name",    "Mon Commerce"))
        self._info_entries["ent_addr"].insert(0,   get_setting("business_address", ""))
        self._info_entries["ent_phone"].insert(0,  get_setting("business_phone",   ""))
        self._info_entries["ent_mf"].insert(0,     get_setting("business_mf",      ""))
        self._info_entries["ent_email"].insert(0,  get_setting("business_email",   ""))
        self._info_entries["ent_footer"].insert(0, get_setting("ticket_footer",    "Merci de votre visite!"))
        self.ent_logo.insert(0, get_setting("store_logo_path", ""))

        self._on_mode_change()

    def _save(self):
        """Persist all settings and refresh AppConfig cache."""
        is_pro = self.mode_var.get() == "pro"
        set_setting("mode_pro",             "1" if is_pro else "0")
        set_setting("tva_enabled",          "1" if self.v_tva.get()      else "0")
        set_setting("fodec_enabled",        "1" if self.v_fodec.get()    else "0")
        set_setting("timbre_enabled",       "1" if self.v_timbre.get()   else "0")
        set_setting("withholding_enabled",  "1" if self.v_retenue.get()  else "0")
        set_setting("multi_depot",          "1" if self.v_multidep.get() else "0")
        set_setting("credit_client",        "1" if self.v_credit.get()   else "0")

        set_setting("business_name",    self._info_entries["ent_name"].get())
        set_setting("business_address", self._info_entries["ent_addr"].get())
        set_setting("business_phone",   self._info_entries["ent_phone"].get())
        set_setting("business_mf",      self._info_entries["ent_mf"].get())
        set_setting("business_email",   self._info_entries["ent_email"].get())
        set_setting("ticket_footer",    self._info_entries["ent_footer"].get())
        set_setting("store_logo_path",  self.ent_logo.get())

        # Refresh global cache
        AppConfig.reload()

        messagebox.showinfo("Succès",
                            "✅ Paramètres enregistrés!\n\n"
                            "Certains changements seront visibles\n"
                            "au prochain démarrage.",
                            parent=self.window)
        self.window.destroy()
