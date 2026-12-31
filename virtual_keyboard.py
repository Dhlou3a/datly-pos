"""
Datly Global Touch Virtual Keyboard (AZERTY / 123 Numpad)
Designed for touchscreen POS terminals (Windows / macOS / Linux).
- Types directly into whichever Entry / ttk.Entry / Combobox / Text widget is focused.
- Triggers <KeyRelease> and <Return> so live search, barcode scan, IMEI Luhn check, and Login work identically to a physical keyboard.
- Clean white-key Datly styling (zero rainbow colors).
- Persists Auto-Open preference in ~/.datly/touch_keyboard.json.
"""
import json
import os
import sys
import tkinter as tk

_CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".datly", "touch_keyboard.json")


def _load_auto_pref() -> bool:
    try:
        if os.path.exists(_CONFIG_PATH):
            with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
                return bool(json.load(f).get("auto_open", True))
    except Exception:
        pass
    return True


def _save_auto_pref(enabled: bool):
    try:
        os.makedirs(os.path.dirname(_CONFIG_PATH), exist_ok=True)
        with open(_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump({"auto_open": bool(enabled)}, f)
    except Exception:
        pass


class VirtualKeyboard:
    """Singleton floating on-screen touch keyboard for Datly POS."""

    _instance = None

    AZERTY_ROWS = [
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "⌫"],
        ["a", "z", "e", "r", "t", "y", "u", "i", "o", "p"],
        ["q", "s", "d", "f", "g", "h", "j", "k", "l", "m"],
        ["⇧", "w", "x", "c", "v", "b", "n", ".", ",", "-", "↵"],
    ]

    NUMPAD_ROWS = [
        ["7", "8", "9", "⌫"],
        ["4", "5", "6", "Effacer"],
        ["1", "2", "3", "."],
        ["0", ",", "-", "↵"],
    ]

    SYMBOLS_ROWS = [
        ["é", "è", "ê", "à", "ç", "ù", "ô", "î", "ï", "ë", "⌫"],
        ["@", "#", "/", ":", "_", "+", "*", "(", ")", "%"],
        ["!", "?", "&", "'", '"', "=", ";", "€", "$", "DT"],
        ["ABC", " ", "↵"],
    ]

    def __init__(self, root: tk.Misc):
        self.root = root
        self.target_widget = None
        self.shift_mode = 0  # 0=lower, 1=shift(1 char), 2=CAPS LOCK
        self.mode = "AZERTY"  # AZERTY | NUM | SYM
        self.auto_open = _load_auto_pref()
        self.win = None
        self.keys_frame = None
        self._drag_offset = (0, 0)
        self._suspended_grab = None
        self._bound_destroy_tops = set()
        self._build_window()
        self._install_global_hooks()

    @classmethod
    def get(cls, root=None):
        if root is not None:
            if cls._instance is None or cls._instance.root is not root:
                cls._instance = cls(root)
            else:
                try:
                    if not cls._instance.root.winfo_exists():
                        cls._instance = cls(root)
                except Exception:
                    cls._instance = cls(root)
        return cls._instance

    def _build_window(self):
        self.win = tk.Toplevel(self.root)
        self.win.withdraw()
        # Use native non-activating borderless floating panel so clicking keys NEVER steals
        # window focus from Login ("Se connecter"), Caisse, or any popup button!
        mac_styled = False
        if sys.platform == "darwin":
            try:
                self.win.tk.call("::tk::unsupported::MacWindowStyle", "style", self.win._w, "help", "noActivates")
                mac_styled = True
            except Exception:
                mac_styled = False
        if not mac_styled:
            self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg="#cbd5e1")
        if os.name == "nt":
            try:
                import ctypes
                self.win.update_idletasks()
                hwnd = ctypes.windll.user32.GetParent(self.win.winfo_id()) or self.win.winfo_id()
                GWL_EXSTYLE = -20
                WS_EX_NOACTIVATE = 0x08000000
                style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
                ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE)
            except Exception:
                pass

        outer = tk.Frame(self.win, bg="#e2e8f0", bd=0, highlightthickness=1, highlightbackground="#94a3b8")
        outer.pack(fill="both", expand=True)

        # Header bar (draggable, touch-sized)
        header = tk.Frame(outer, bg="#0f172a", height=48, cursor="fleur")
        header.pack(fill="x")
        header.pack_propagate(False)

        title = tk.Label(
            header, text="⌨️  Clavier Tactile", font=("Segoe UI", 11, "bold"),
            bg="#0f172a", fg="#ffffff"
        )
        title.pack(side="left", padx=14)

        for w in (header, title):
            w.bind("<ButtonPress-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)

        # Mode & utility controls on right of header (touch-friendly)
        def hdr_btn(txt, cmd, bg="#1e293b", fg="#f8fafc"):
            b = tk.Button(
                header, text=txt, bg=bg, fg=fg,
                activebackground="#334155", activeforeground="#ffffff",
                font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
                takefocus=0, padx=14, pady=7, cursor="hand2", command=cmd
            )
            b.pack(side="right", padx=4, pady=6)
            return b

        hdr_btn("✕ Fermer", self.hide, bg="#334155")
        self._btn_auto = hdr_btn(self._auto_label(), self.toggle_auto)
        hdr_btn("é@#", lambda: self.set_mode("SYM"))
        hdr_btn("123", lambda: self.set_mode("NUM"))
        hdr_btn("AZERTY", lambda: self.set_mode("AZERTY"))

        # Keys container
        self.keys_frame = tk.Frame(outer, bg="#e2e8f0", padx=8, pady=8)
        self.keys_frame.pack(fill="both", expand=True)

        self._render_keys()

    def _auto_label(self):
        return "Auto: ON" if self.auto_open else "Auto: OFF"

    def toggle_auto(self):
        self.auto_open = not self.auto_open
        _save_auto_pref(self.auto_open)
        if self._btn_auto and self._btn_auto.winfo_exists():
            self._btn_auto.config(text=self._auto_label())

    def _start_drag(self, event):
        self._drag_offset = (event.x_root - self.win.winfo_x(), event.y_root - self.win.winfo_y())

    def _on_drag(self, event):
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.win.geometry(f"+{x}+{y}")

    def set_mode(self, mode: str):
        self.mode = mode
        self._render_keys()

    def _render_keys(self):
        for w in self.keys_frame.winfo_children():
            w.destroy()

        if self.mode == "NUM":
            rows = self.NUMPAD_ROWS
        elif self.mode == "SYM":
            rows = self.SYMBOLS_ROWS
        else:
            rows = self.AZERTY_ROWS

        for row_keys in rows:
            row_f = tk.Frame(self.keys_frame, bg="#e2e8f0")
            row_f.pack(fill="x", expand=True, pady=2)
            for key in row_keys:
                disp = key
                is_upper = self.shift_mode in (1, 2)
                if self.mode == "AZERTY" and len(key) == 1 and key.isalpha():
                    disp = key.upper() if is_upper else key.lower()
                elif key == "⇧":
                    disp = "⇪ MAJ" if self.shift_mode == 2 else ("⇧ MAJ" if self.shift_mode == 1 else "⇧")

                is_primary = key == "↵"
                is_shift_on = (key == "⇧" and self.shift_mode > 0)
                bg = "#2563eb" if (is_primary or is_shift_on) else "#ffffff"
                fg = "#ffffff" if (is_primary or is_shift_on) else "#0f172a"
                abg = "#1d4ed8" if (is_primary or is_shift_on) else "#f1f5f9"

                btn = tk.Button(
                    row_f, text=disp, bg=bg, fg=fg,
                    activebackground=abg, activeforeground=fg,
                    font=("Segoe UI", 12, "bold"),
                    relief="flat", bd=0, takefocus=0,
                    highlightthickness=1, highlightbackground="#cbd5e1",
                    cursor="hand2", pady=10,
                    command=lambda k=key: self._press_key(k)
                )
                btn.pack(side="left", fill="both", expand=True, padx=2)

        # Bottom bar for AZERTY: Effacer | Espace | Suiv. (Tab) | 123
        if self.mode == "AZERTY":
            bot = tk.Frame(self.keys_frame, bg="#e2e8f0")
            bot.pack(fill="x", pady=(2, 0))
            tk.Button(
                bot, text="Effacer", bg="#ffffff", fg="#b91c1c", activebackground="#fee2e2",
                font=("Segoe UI", 10, "bold"), relief="flat", bd=0, takefocus=0,
                highlightthickness=1, highlightbackground="#cbd5e1",
                cursor="hand2", width=9, pady=10, command=lambda: self._press_key("Effacer")
            ).pack(side="left", padx=2)
            tk.Button(
                bot, text="Espace", bg="#ffffff", fg="#0f172a", activebackground="#f1f5f9",
                font=("Segoe UI", 10, "bold"), relief="flat", bd=0, takefocus=0,
                highlightthickness=1, highlightbackground="#cbd5e1",
                cursor="hand2", pady=10, command=lambda: self._press_key(" ")
            ).pack(side="left", fill="x", expand=True, padx=2)
            tk.Button(
                bot, text="⇥ Suiv.", bg="#ffffff", fg="#0f172a", activebackground="#f1f5f9",
                font=("Segoe UI", 10, "bold"), relief="flat", bd=0, takefocus=0,
                highlightthickness=1, highlightbackground="#cbd5e1",
                cursor="hand2", width=8, pady=10, command=lambda: self._press_key("TAB")
            ).pack(side="left", padx=2)
            tk.Button(
                bot, text="123", bg="#ffffff", fg="#0f172a", activebackground="#f1f5f9",
                font=("Segoe UI", 10, "bold"), relief="flat", bd=0, takefocus=0,
                highlightthickness=1, highlightbackground="#cbd5e1",
                cursor="hand2", width=8, pady=10, command=lambda: self.set_mode("NUM")
            ).pack(side="left", padx=2)

    def _is_editable(self, widget) -> bool:
        if widget is None:
            return False
        try:
            if not widget.winfo_exists():
                return False
            # Never attach to widgets inside our own keyboard (must check dot boundary!)
            if self.win:
                win_path = str(self.win)
                w_path = str(widget)
                if w_path == win_path or w_path.startswith(win_path + "."):
                    return False
            # Don't auto-open keyboard over DateEntry calendar dropdowns
            if type(widget).__name__ == "DateEntry":
                return False
            cls = widget.winfo_class()
            if cls not in ("Entry", "TEntry", "Text", "TCombobox", "Spinbox", "TSpinbox"):
                return False
            if cls in ("TEntry", "TCombobox", "TSpinbox"):
                st = widget.state()
                if "disabled" in st or "readonly" in st:
                    return False
            else:
                st = str(widget.cget("state"))
                if st in ("disabled", "readonly"):
                    return False
            return True
        except Exception:
            return False

    def _install_global_hooks(self):
        # Programmatic focus_set() (e.g. opening Caisse or clicking a product card) only tracks target_widget;
        # ONLY an explicit user tap (<Button-1>) auto-opens the virtual keyboard so it never jumps in uninvited!
        def _on_focus_in(event):
            w = event.widget
            if self._is_editable(w):
                self.target_widget = w

        def _on_tap(event):
            w = event.widget
            if self._is_editable(w):
                self.target_widget = w
                if self.auto_open:
                    self.root.after_idle(lambda tgt=w: self.show(tgt))

        for cls in ("Entry", "TEntry", "Text", "TCombobox", "Spinbox", "TSpinbox"):
            try:
                self.root.bind_class(cls, "<FocusIn>", _on_focus_in, add="+")
            except Exception:
                pass
        try:
            self.root.bind_all("<ButtonRelease-1>", _on_tap, add="+")
        except Exception:
            pass

    def _press_key(self, key: str):
        if key == "⇧":
            self.shift_mode = (self.shift_mode + 1) % 3
            self._render_keys()
            return
        if key == "ABC":
            self.set_mode("AZERTY")
            return

        w = self.target_widget
        if not self._is_editable(w):
            try:
                fw = self.root.focus_get()
                if self._is_editable(fw):
                    w = fw
                    self.target_widget = fw
                else:
                    return
            except Exception:
                return

        if key == "TAB":
            try:
                nxt = w.tk_focusNext()
                if nxt is not None and nxt.winfo_exists():
                    nxt.focus_set()
                    if self._is_editable(nxt):
                        self.target_widget = nxt
                        self.show(nxt)
            except Exception:
                pass
            return

        cls = w.winfo_class()
        try:
            def _delete_selection_if_any():
                try:
                    if cls == "Text":
                        if w.tag_ranges(tk.SEL):
                            w.delete(tk.SEL_FIRST, tk.SEL_LAST)
                            return True
                    else:
                        if w.selection_present():
                            w.delete(tk.SEL_FIRST, tk.SEL_LAST)
                            return True
                except Exception:
                    pass
                return False

            if key == "⌫":
                if not _delete_selection_if_any():
                    if cls == "Text":
                        w.delete("insert-1c", "insert")
                    else:
                        pos = w.index(tk.INSERT)
                        if pos > 0:
                            w.delete(pos - 1, pos)
            elif key == "Effacer":
                if cls == "Text":
                    w.delete("1.0", tk.END)
                else:
                    w.delete(0, tk.END)
            elif key == "↵":
                if cls == "Text":
                    w.insert(tk.INSERT, "\n")
                else:
                    w.focus_set()
                    w.event_generate("<Return>", keysym="Return")
                    self.hide()
                return
            else:
                _delete_selection_if_any()
                is_upper = self.shift_mode in (1, 2)
                ch = key.upper() if (is_upper and len(key) == 1 and key.isalpha()) else key
                w.insert(tk.INSERT, ch)
                if self.shift_mode == 1 and len(key) == 1 and key.isalpha():
                    self.shift_mode = 0
                    self._render_keys()

            # Fire <KeyRelease> so live searches & IMEI Luhn validation trigger immediately
            try:
                w.event_generate("<KeyRelease>", keysym="a")
            except Exception:
                pass
        except Exception:
            pass

    def show(self, target=None):
        if target is not None and self._is_editable(target):
            self.target_widget = target
            # Auto-hide keyboard if target's Toplevel dialog closes
            try:
                top = target.winfo_toplevel()
                if top is not self.root and top is not self.win:
                    tid = str(top)
                    if tid not in self._bound_destroy_tops:
                        self._bound_destroy_tops.add(tid)
                        def _on_top_destroy(ev, t_id=tid, t_win=top):
                            if ev.widget is t_win:
                                self._bound_destroy_tops.discard(t_id)
                                self.hide()
                        top.bind("<Destroy>", _on_top_destroy, add="+")
            except Exception:
                pass
        try:
            if not self.win or not self.win.winfo_exists():
                self._build_window()
            # Temporarily release modal grab_set() so virtual keyboard keys remain clickable on modal popups
            try:
                cur_grab = self.root.grab_current()
                if cur_grab is not None and cur_grab is not self.win:
                    self._suspended_grab = cur_grab
                    cur_grab.grab_release()
            except Exception:
                pass
            sw = self.win.winfo_screenwidth()
            sh = self.win.winfo_screenheight()
            kb_w = min(940, sw - 40)
            kb_h = 300
            x = max(10, (sw - kb_w) // 2)
            # Smart auto-dock: if target field sits in the bottom zone, dock keyboard at TOP so field stays visible!
            y = max(40, sh - kb_h - 68)
            try:
                t = self.target_widget
                if t is not None and t.winfo_exists():
                    t_bottom = t.winfo_rooty() + max(t.winfo_height(), 32)
                    if t_bottom > (sh - kb_h - 85):
                        y = 58
            except Exception:
                pass
            self.win.geometry(f"{kb_w}x{kb_h}+{x}+{y}")
            self.win.deiconify()
            self.win.attributes("-topmost", True)
            self.win.lift()
        except Exception:
            pass

    def hide(self):
        try:
            if self.win and self.win.winfo_exists():
                self.win.withdraw()
        except Exception:
            pass
        # Restore suspended modal grab if that modal is still open
        if self._suspended_grab is not None:
            g = self._suspended_grab
            self._suspended_grab = None
            try:
                if g.winfo_exists() and g.winfo_ismapped():
                    g.grab_set()
            except Exception:
                pass

    def toggle(self):
        try:
            if self.win and self.win.winfo_exists() and self.win.winfo_ismapped():
                self.hide()
            else:
                # Capture currently focused input if any
                try:
                    fw = self.root.focus_get()
                    if self._is_editable(fw):
                        self.target_widget = fw
                except Exception:
                    pass
                self.show()
        except Exception:
            pass


def install_virtual_keyboard(root: tk.Misc):
    """Initialize global touch virtual keyboard once on the Tk root."""
    return VirtualKeyboard.get(root)


def toggle_virtual_keyboard():
    """Toggle the floating touch virtual keyboard from any toolbar button."""
    kb = VirtualKeyboard.get()
    if kb:
        kb.toggle()
