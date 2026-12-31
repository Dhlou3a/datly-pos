"""
Hardware & Peripherals Settings Window (Matériel & Périphériques)
Configure USB/Windows or Network thermal printers, Cash Drawer,
USB/RS232 Electronic Weight Scale, and live-test USB Barcode/IMEI Scanners.
"""
import platform
import subprocess
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
from database import get_setting, set_setting, get_db_connection


DEFAULT_PRINTER_LABEL = "Par défaut (Système)"


def detect_installed_printers():
    """Return list of installed USB/local printers on Windows, macOS, or Linux."""
    found = []
    # 1. Windows via win32print
    try:
        import win32print
        flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
        for p in win32print.EnumPrinters(flags):
            name = p[2]
            if name and name not in found:
                found.append(name)
        return found
    except Exception:
        pass

    # 2. macOS / Linux via lpstat -p
    try:
        out = subprocess.check_output(
            ["lpstat", "-p"], text=True, stderr=subprocess.DEVNULL, timeout=3
        )
        for line in out.splitlines():
            parts = line.strip().split()
            if len(parts) >= 2 and parts[0].lower() in ("printer", "imprimante"):
                if parts[1] not in found:
                    found.append(parts[1])
    except Exception:
        pass
    return found


def detect_serial_ports():
    """Return list of (port_device, label) for connected USB/RS232 serial ports."""
    ports = []
    try:
        from serial.tools import list_ports
        for p in list_ports.comports():
            desc = (p.description or "").strip()
            label = f"{p.device} — {desc}" if desc and desc.lower() != "n/a" else p.device
            ports.append((p.device, label))
    except Exception:
        pass
    return ports


class HardwareSettingsWindow:
    """Clean Datly Matériel & Périphériques configuration dialog."""

    def __init__(self, parent):
        self.parent = parent
        self.window = tk.Toplevel(parent)
        self.window.title("Matériel & Périphériques — Datly")
        self.window.configure(bg="#f1f5f9")
        self.window.transient(parent)
        self.window.grab_set()

        sw = self.window.winfo_screenwidth()
        sh = self.window.winfo_screenheight()
        w = min(780, max(640, sw - 80))
        h = min(680, max(540, sh - 100))
        x = max(20, (sw - w) // 2)
        y = max(20, (sh - h) // 2)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        self.window.minsize(620, 500)

        self._port_map = {}  # display_label -> device (e.g. "COM3")
        self._build_ui()
        self._load_settings()

    # ── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.window, bg="#0f172a", height=58)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(
            hdr, text="🖨️  Matériel & Périphériques",
            font=("Segoe UI", 14, "bold"), bg="#0f172a", fg="#ffffff"
        ).pack(side="left", padx=20)
        tk.Label(
            hdr, text="Imprimante • Tiroir-Caisse • Balance • Scanner USB",
            font=("Segoe UI", 9), bg="#0f172a", fg="#94a3b8"
        ).pack(side="right", padx=20)

        # Scrollable Body
        body_wrap = tk.Frame(self.window, bg="#f1f5f9")
        body_wrap.pack(fill="both", expand=True)

        canvas = tk.Canvas(body_wrap, bg="#f1f5f9", highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(body_wrap, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg="#f1f5f9", padx=18, pady=14)
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        def _on_wheel(e):
            if not canvas.winfo_exists():
                return
            delta = -1 * int(e.delta / 120) if abs(e.delta) >= 120 else (-1 if e.delta > 0 else 1)
            canvas.yview_scroll(delta, "units")
        canvas.bind("<Enter>", lambda _e: canvas.bind_all("<MouseWheel>", _on_wheel))
        canvas.bind("<Leave>", lambda _e: canvas.unbind_all("<MouseWheel>"))

        # Helper to create clean white cards
        def make_card(title, subtitle=""):
            card = tk.Frame(
                inner, bg="#ffffff", padx=16, pady=14,
                highlightthickness=1, highlightbackground="#cbd5e1"
            )
            card.pack(fill="x", pady=(0, 12))
            top = tk.Frame(card, bg="#ffffff")
            top.pack(fill="x", pady=(0, 10))
            tk.Label(top, text=title, font=("Segoe UI", 11, "bold"), bg="#ffffff", fg="#0f172a").pack(side="left")
            if subtitle:
                tk.Label(top, text=subtitle, font=("Segoe UI", 9), bg="#ffffff", fg="#64748b").pack(side="right")
            return card

        def white_btn(parent, text, cmd):
            return tk.Button(
                parent, text=text, command=cmd,
                bg="#ffffff", fg="#0f172a", activebackground="#f1f5f9", activeforeground="#0f172a",
                font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
                highlightthickness=1, highlightbackground="#cbd5e1",
                padx=14, pady=8, cursor="hand2"
            )

        # ── 1. Imprimante Thermique ───────────────────────────────────────────
        c_prn = make_card("🖨️ Imprimante Thermique (Tickets)", "USB / Windows ou Réseau IP")

        row_mode = tk.Frame(c_prn, bg="#ffffff")
        row_mode.pack(fill="x", pady=(0, 8))
        tk.Label(row_mode, text="Connexion :", font=("Segoe UI", 10), bg="#ffffff", fg="#334155", width=16, anchor="w").pack(side="left")
        self.var_printer_mode = tk.StringVar(value="usb")
        tk.Radiobutton(
            row_mode, text="USB / Imprimante Windows", variable=self.var_printer_mode, value="usb",
            bg="#ffffff", fg="#0f172a", selectcolor="#ffffff", font=("Segoe UI", 10),
            command=self._toggle_printer_mode
        ).pack(side="left", padx=(0, 18))
        tk.Radiobutton(
            row_mode, text="Réseau (IP / Port 9100)", variable=self.var_printer_mode, value="network",
            bg="#ffffff", fg="#0f172a", selectcolor="#ffffff", font=("Segoe UI", 10),
            command=self._toggle_printer_mode
        ).pack(side="left")

        # USB Printer row
        self.row_usb = tk.Frame(c_prn, bg="#ffffff")
        self.row_usb.pack(fill="x", pady=(0, 8))
        tk.Label(self.row_usb, text="Imprimante USB :", font=("Segoe UI", 10), bg="#ffffff", fg="#334155", width=16, anchor="w").pack(side="left")
        self.var_printer_name = tk.StringVar(value=DEFAULT_PRINTER_LABEL)
        self.cb_printer = ttk.Combobox(self.row_usb, textvariable=self.var_printer_name, state="readonly", width=36)
        self.cb_printer.pack(side="left", fill="x", expand=True, padx=(0, 8))
        white_btn(self.row_usb, "🔍 Détecter USB", self._refresh_printers).pack(side="left")

        # Network IP row
        self.row_net = tk.Frame(c_prn, bg="#ffffff")
        self.row_net.pack(fill="x", pady=(0, 8))
        tk.Label(self.row_net, text="Adresse IP :", font=("Segoe UI", 10), bg="#ffffff", fg="#334155", width=16, anchor="w").pack(side="left")
        self.var_printer_ip = tk.StringVar(value="192.168.1.100")
        tk.Entry(
            self.row_net, textvariable=self.var_printer_ip, width=20, font=("Segoe UI", 10),
            bg="#f8fafc", fg="#0f172a", relief="flat", highlightthickness=1, highlightbackground="#cbd5e1"
        ).pack(side="left", ipady=5, padx=(0, 14))
        tk.Label(self.row_net, text="Port :", font=("Segoe UI", 10), bg="#ffffff", fg="#334155").pack(side="left", padx=(0, 6))
        self.var_printer_port = tk.StringVar(value="9100")
        tk.Entry(
            self.row_net, textvariable=self.var_printer_port, width=8, font=("Segoe UI", 10),
            bg="#f8fafc", fg="#0f172a", relief="flat", highlightthickness=1, highlightbackground="#cbd5e1"
        ).pack(side="left", ipady=5)

        # Paper width + Test Printer row
        row_prn_act = tk.Frame(c_prn, bg="#ffffff")
        row_prn_act.pack(fill="x", pady=(2, 0))
        tk.Label(row_prn_act, text="Largeur papier :", font=("Segoe UI", 10), bg="#ffffff", fg="#334155", width=16, anchor="w").pack(side="left")
        self.var_printer_width = tk.StringVar(value="80")
        ttk.Combobox(row_prn_act, textvariable=self.var_printer_width, values=["80", "58"], state="readonly", width=10).pack(side="left", padx=(0, 6))
        tk.Label(row_prn_act, text="mm", font=("Segoe UI", 10), bg="#ffffff", fg="#64748b").pack(side="left")
        white_btn(row_prn_act, "🖨️ Tester Imprimante", self._test_printer).pack(side="right")

        self.lbl_printer_status = tk.Label(c_prn, text="", font=("Segoe UI", 9), bg="#ffffff", fg="#475569", anchor="w")
        self.lbl_printer_status.pack(fill="x", pady=(6, 0))

        # ── 2. Tiroir-Caisse ──────────────────────────────────────────────────
        c_drw = make_card("💵 Tiroir-Caisse (Cash Drawer)", "Branché en RJ11 sur l'imprimante")
        row_drw = tk.Frame(c_drw, bg="#ffffff")
        row_drw.pack(fill="x")
        self.var_drawer_auto = tk.BooleanVar(value=True)
        tk.Checkbutton(
            row_drw, text="Ouvrir automatiquement le tiroir lors d'une vente Espèces",
            variable=self.var_drawer_auto, bg="#ffffff", fg="#0f172a", selectcolor="#ffffff",
            font=("Segoe UI", 10)
        ).pack(side="left")
        white_btn(row_drw, "💵 Tester Tiroir", self._test_drawer).pack(side="right")

        # ── 3. Balance Électronique ───────────────────────────────────────────
        c_scl = make_card("⚖️ Balance Électronique (USB / RS232)", "Port série COM")
        row_scl = tk.Frame(c_scl, bg="#ffffff")
        row_scl.pack(fill="x", pady=(0, 8))
        tk.Label(row_scl, text="Port USB / COM :", font=("Segoe UI", 10), bg="#ffffff", fg="#334155", width=16, anchor="w").pack(side="left")
        self.var_scale_port = tk.StringVar(value="COM3")
        self.cb_scale = ttk.Combobox(self.row_scl if hasattr(self, "row_scl") else row_scl, textvariable=self.var_scale_port, width=32)
        self.cb_scale.pack(side="left", fill="x", expand=True, padx=(0, 8))
        white_btn(row_scl, "🔍 Détecter Ports", self._refresh_ports).pack(side="left")

        row_scl2 = tk.Frame(c_scl, bg="#ffffff")
        row_scl2.pack(fill="x")
        tk.Label(row_scl2, text="Vitesse (Baud) :", font=("Segoe UI", 10), bg="#ffffff", fg="#334155", width=16, anchor="w").pack(side="left")
        self.var_scale_baud = tk.StringVar(value="9600")
        ttk.Combobox(row_scl2, textvariable=self.var_scale_baud, values=["4800", "9600", "19200", "38400", "115200"], state="readonly", width=12).pack(side="left")
        white_btn(row_scl2, "⚖️ Tester Balance", self._test_scale).pack(side="right")

        self.lbl_scale_status = tk.Label(c_scl, text="", font=("Segoe UI", 9), bg="#ffffff", fg="#475569", anchor="w")
        self.lbl_scale_status.pack(fill="x", pady=(6, 0))

        # ── 4. Scanner Code-Barres / IMEI (USB / Bluetooth) ───────────────────
        c_scn = make_card("🔫 Scanner Code-Barres / IMEI (USB)", "Plug & Play automatique")
        tk.Label(
            c_scn,
            text="Branchez le scanner USB (ou Bluetooth) puis scannez un article ci-dessous pour vérifier immédiatement :",
            font=("Segoe UI", 9), bg="#ffffff", fg="#475569", anchor="w"
        ).pack(fill="x", pady=(0, 8))

        row_scn = tk.Frame(c_scn, bg="#ffffff")
        row_scn.pack(fill="x")
        self.var_scan_test = tk.StringVar()
        ent_scan = tk.Entry(
            row_scn, textvariable=self.var_scan_test, font=("Segoe UI", 11),
            bg="#f8fafc", fg="#0f172a", relief="flat",
            highlightthickness=1, highlightbackground="#cbd5e1", highlightcolor="#2563eb"
        )
        ent_scan.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        ent_scan.bind("<Return>", lambda _e: self._on_test_scan())
        white_btn(row_scn, "Vérifier", self._on_test_scan).pack(side="left")

        self.lbl_scan_status = tk.Label(c_scn, text="", font=("Segoe UI", 9, "bold"), bg="#ffffff", fg="#0f766e", anchor="w")
        self.lbl_scan_status.pack(fill="x", pady=(6, 0))

        # ── Footer Bar ────────────────────────────────────────────────────────
        ftr = tk.Frame(self.window, bg="#ffffff", padx=18, pady=12, highlightthickness=1, highlightbackground="#e2e8f0")
        ftr.pack(fill="x")
        white_btn(ftr, "Fermer", self.window.destroy).pack(side="right", padx=(8, 0))
        tk.Button(
            ftr, text="💾 Enregistrer", command=self._save_settings,
            bg="#0f172a", fg="#ffffff", activebackground="#1e293b", activeforeground="#ffffff",
            font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
            padx=22, pady=9, cursor="hand2"
        ).pack(side="right")

    # ── Load / Refresh / Test / Save ──────────────────────────────────────────

    def _toggle_printer_mode(self):
        if self.var_printer_mode.get() == "network":
            self.row_usb.pack_forget()
            self.row_net.pack(fill="x", pady=(0, 8), before=self.lbl_printer_status)
        else:
            self.row_net.pack_forget()
            self.row_usb.pack(fill="x", pady=(0, 8), before=self.lbl_printer_status)

    def _refresh_printers(self, silent=False):
        printers = detect_installed_printers()
        values = [DEFAULT_PRINTER_LABEL] + printers
        self.cb_printer["values"] = values
        if self.var_printer_name.get() not in values:
            self.var_printer_name.set(DEFAULT_PRINTER_LABEL)
        if not silent:
            if printers:
                self.lbl_printer_status.config(
                    text=f"✅ {len(printers)} imprimante(s) détectée(s) : {', '.join(printers[:3])}",
                    fg="#0f766e"
                )
            else:
                self.lbl_printer_status.config(
                    text="ℹ️ Aucune imprimante locale détectée. Branchez l'imprimante USB puis cliquez Détecter.",
                    fg="#b45309"
                )

    def _refresh_ports(self, silent=False):
        ports = detect_serial_ports()
        self._port_map = {}
        labels = []
        for dev, lbl in ports:
            self._port_map[lbl] = dev
            labels.append(lbl)
        if not labels:
            labels = ["COM1", "COM2", "COM3", "COM4", "COM5"]
            for p in labels:
                self._port_map[p] = p
        self.cb_scale["values"] = labels
        if not silent:
            if ports:
                self.lbl_scale_status.config(
                    text=f"✅ {len(ports)} port(s) USB/COM détecté(s).",
                    fg="#0f766e"
                )
            else:
                self.lbl_scale_status.config(
                    text="ℹ️ Aucun port série USB détecté. Vous pouvez saisir COM1..COM9 manuellement.",
                    fg="#b45309"
                )

    def _load_settings(self):
        self._refresh_printers(silent=True)
        self._refresh_ports(silent=True)

        self.var_printer_mode.set(get_setting("printer_mode", "usb") or "usb")
        saved_prn = get_setting("printer_name", "") or DEFAULT_PRINTER_LABEL
        if saved_prn not in list(self.cb_printer["values"]):
            self.cb_printer["values"] = list(self.cb_printer["values"]) + [saved_prn]
        self.var_printer_name.set(saved_prn)
        self.var_printer_ip.set(get_setting("printer_ip", "192.168.1.100") or "192.168.1.100")
        self.var_printer_port.set(get_setting("printer_port", "9100") or "9100")
        self.var_printer_width.set(get_setting("printer_width", "80") or "80")
        self.var_drawer_auto.set(get_setting("drawer_auto_open", "1") != "0")

        saved_port = get_setting("scale_port", "COM3") or "COM3"
        # Match saved device to friendly label if detected
        matched_lbl = next((lbl for lbl, dev in self._port_map.items() if dev == saved_port), saved_port)
        self.var_scale_port.set(matched_lbl)
        self.var_scale_baud.set(get_setting("scale_baudrate", "9600") or "9600")

        self._toggle_printer_mode()

    def _resolve_scale_port(self):
        raw = (self.var_scale_port.get() or "COM3").strip()
        if raw in self._port_map:
            return self._port_map[raw]
        return raw.split("—")[0].strip() or "COM3"

    def _save_settings(self, show_toast=True):
        prn_mode = self.var_printer_mode.get() or "usb"
        prn_name = self.var_printer_name.get()
        if prn_name == DEFAULT_PRINTER_LABEL:
            prn_name = ""
        prn_ip = (self.var_printer_ip.get() or "").strip()
        try:
            prn_port = str(int((self.var_printer_port.get() or "9100").strip()))
        except ValueError:
            messagebox.showerror("Erreur", "Port réseau invalide (ex: 9100).", parent=self.window)
            return False

        scale_port = self._resolve_scale_port()
        scale_baud = (self.var_scale_baud.get() or "9600").strip()

        set_setting("printer_mode", prn_mode)
        set_setting("printer_name", prn_name)
        set_setting("printer_ip", prn_ip)
        set_setting("printer_port", prn_port)
        set_setting("printer_width", self.var_printer_width.get() or "80")
        set_setting("drawer_auto_open", "1" if self.var_drawer_auto.get() else "0")
        set_setting("scale_port", scale_port)
        set_setting("scale_baudrate", scale_baud)

        # Reload scale driver with new port/baud
        try:
            from scale_driver import reset_scale_driver
            reset_scale_driver()
        except Exception:
            pass

        if show_toast:
            messagebox.showinfo(
                "Matériel Enregistré",
                "Configuration matériel enregistrée avec succès !",
                parent=self.window
            )
        return True

    def _test_printer(self):
        if not self._save_settings(show_toast=False):
            return
        from print_fiscal import direct_thermal_print
        biz = get_setting("business_name", "DATLY POS")
        test_ticket = (
            "\x1b@\x1ba\x01\x1bE\x01"
            f"{biz}\n"
            "\x1bE\x00"
            "--------------------------------\n"
            "TEST IMPRIMANTE DATLY OK\n"
            f"Mode: {self.var_printer_mode.get().upper()}\n"
            "--------------------------------\n\n\n\n\x1bm"
        )
        ok = direct_thermal_print(test_ticket)
        if ok:
            self.lbl_printer_status.config(text="✅ Ticket de test envoyé à l'imprimante !", fg="#0f766e")
        else:
            self.lbl_printer_status.config(
                text="⚠️ Impossible d'imprimer directement (vérifiez que l'imprimante est branchée et allumée).",
                fg="#b91c1c"
            )

    def _test_drawer(self):
        if not self._save_settings(show_toast=False):
            return
        from print_fiscal import open_cash_drawer
        ok = open_cash_drawer()
        if ok:
            messagebox.showinfo("Tiroir-Caisse", "✅ Commande d'ouverture envoyée au tiroir-caisse.", parent=self.window)

    def _test_scale(self):
        if not self._save_settings(show_toast=False):
            return
        from scale_driver import get_scale_driver
        drv = get_scale_driver()
        w = drv.get_weight()
        if drv.conn and drv.conn.is_open:
            self.lbl_scale_status.config(text=f"✅ Balance connectée sur {drv.port} — Poids lu : {w:.3f} kg", fg="#0f766e")
        else:
            self.lbl_scale_status.config(
                text=f"⚠️ Aucune balance détectée sur {drv.port} ({drv.baudrate} baud).",
                fg="#b91c1c"
            )

    def _on_test_scan(self):
        code = (self.var_scan_test.get() or "").strip()
        if not code:
            return
        info = f"✅ Scanner OK — Code reçu : {code}"
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            row = cur.execute(
                "SELECT product_name, price FROM stock WHERE barcode = ? LIMIT 1", (code,)
            ).fetchone()
            if row:
                info = f"✅ Article trouvé : {row[0]} ({float(row[1] or 0):.3f} DT)"
            else:
                sn = cur.execute(
                    "SELECT product_name, status FROM serial_numbers WHERE imei = ? OR imei2 = ? LIMIT 1",
                    (code, code)
                ).fetchone()
                if sn:
                    info = f"✅ IMEI trouvé : {sn[0]} (Statut: {sn[1]})"
            conn.close()
        except Exception:
            pass
        self.lbl_scan_status.config(text=info, fg="#0f766e")
        self.var_scan_test.set("")
