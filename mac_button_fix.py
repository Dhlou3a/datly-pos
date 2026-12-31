"""
mac_button_fix.py
-----------------
On macOS, the native Aqua tk.Button ignores bg/fg, so coloured buttons with white
text show up as white-on-white (unreadable). This module replaces tk.Button, on macOS
only, with a Label-based button that honours colours, and guarantees readable contrast.

Import this BEFORE any other app module (done at the top of main.pyw).
"""
import sys
import tkinter as tk

_APPLIED = False

_DEFAULT_BG = "#e5e7eb"
_DEFAULT_FG = "#111827"
_DISABLED_FG = "#9ca3af"
_LABEL_OPTS_REMOVE = (
    "command", "default", "overrelief", "repeatdelay", "repeatinterval",
    "offrelief", "selectcolor", "indicatoron", "activebackground", "activeforeground",
)


def _lum(widget, color):
    try:
        r, g, b = widget.winfo_rgb(color)
    except Exception:
        return None
    def f(c):
        c = c / 65535.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _contrast(l1, l2):
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _shade(widget, color, delta):
    try:
        r, g, b = [c // 257 for c in widget.winfo_rgb(color)]
    except Exception:
        return color
    r, g, b = [max(0, min(255, c + delta)) for c in (r, g, b)]
    return "#%02x%02x%02x" % (r, g, b)


class MacButton(tk.Label):
    """Label-based button that behaves like tk.Button and always shows readable colours."""

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw = {**cnf, **kw}
        self._command = kw.pop("command", None)
        for k in _LABEL_OPTS_REMOVE:
            if k in ("activebackground", "activeforeground"):
                kw.pop(k, None)
            else:
                kw.pop(k, None)
        state = kw.pop("state", "normal")
        kw.setdefault("relief", "raised")
        kw.setdefault("bd", 1)
        kw.setdefault("padx", 8)
        kw.setdefault("pady", 4)
        kw.setdefault("cursor", "hand2")
        if "bg" not in kw and "background" not in kw:
            kw["bg"] = _DEFAULT_BG
        if "fg" not in kw and "foreground" not in kw:
            kw["fg"] = _DEFAULT_FG
        super().__init__(master, **kw)
        self._base_bg = self.cget("bg")
        self._fix_contrast()
        self._state = "normal"
        self._pressed = False
        self.bind("<Enter>", self._on_enter, add="+")
        self.bind("<Leave>", self._on_leave, add="+")
        self.bind("<ButtonPress-1>", self._on_press, add="+")
        self.bind("<ButtonRelease-1>", self._on_release, add="+")
        self.bind("<space>", lambda e: self.invoke(), add="+")
        if state == "disabled":
            self._set_state("disabled")

    # --- colours -------------------------------------------------------
    def _fix_contrast(self):
        try:
            bg_l = _lum(self, self.cget("bg"))
            fg_l = _lum(self, self.cget("fg"))
            if bg_l is None or fg_l is None:
                return
            if _contrast(bg_l, fg_l) < 3.0:
                tk.Label.configure(self, fg="#ffffff" if bg_l < 0.4 else "#111827")
        except Exception:
            pass

    def _set_state(self, state):
        self._state = state
        if state == "disabled":
            tk.Label.configure(self, fg=_DISABLED_FG, cursor="arrow")
        else:
            tk.Label.configure(self, cursor="hand2")
            self._fix_contrast()

    def _on_enter(self, _e=None):
        if self._state != "disabled":
            tk.Label.configure(self, bg=_shade(self, self._base_bg, -18))

    def _on_leave(self, _e=None):
        tk.Label.configure(self, bg=self._base_bg)
        if self._pressed:
            self._pressed = False
            tk.Label.configure(self, relief="raised")

    def _on_press(self, _e=None):
        if self._state != "disabled":
            self._pressed = True
            tk.Label.configure(self, relief="sunken")

    def _on_release(self, e=None):
        if self._state == "disabled":
            return
        was = self._pressed
        self._pressed = False
        tk.Label.configure(self, relief="raised")
        if was and e is not None and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.invoke()

    # --- tk.Button API -------------------------------------------------
    def invoke(self):
        if self._state != "disabled" and self._command:
            return self._command()

    def flash(self):
        pass

    def configure(self, cnf=None, **kw):
        if cnf:
            kw = {**cnf, **kw}
        if "command" in kw:
            self._command = kw.pop("command")
        if "state" in kw:
            self._set_state(kw.pop("state"))
        for k in _LABEL_OPTS_REMOVE:
            kw.pop(k, None)
        if "bg" in kw or "background" in kw:
            self._base_bg = kw.get("bg", kw.get("background"))
        if kw:
            tk.Label.configure(self, **kw)
            if "bg" in kw or "background" in kw or "fg" in kw or "foreground" in kw:
                self._fix_contrast()
        return None

    config = configure

    def cget(self, key):
        if key == "command":
            return self._command
        if key == "state":
            return self._state
        return tk.Label.cget(self, key)

    __getitem__ = cget

    def __setitem__(self, key, value):
        self.configure(**{key: value})


def apply():
    global _APPLIED
    if _APPLIED or sys.platform != "darwin":
        return
    tk.Button = MacButton
    _APPLIED = True


apply()
