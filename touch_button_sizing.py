"""
touch_button_sizing.py
----------------------
Global POS touchscreen sizing safeguard for Datly (Windows, macOS, Linux).
Automatically enlarges small interactive controls across all modules:
  - tk.Button   : minimum pady=7, padx=10, width>=4 (tiny icons), font>=10pt
  - tk.Entry    : minimum font>=11pt + minimum ipady=6 on pack()/grid()
  - ttk.Combobox: minimum font>=11pt + comfortable touch padding & bigger dropdown arrow
  - ttk.Entry   : minimum font>=11pt + comfortable touch padding

Import AFTER mac_button_fix and BEFORE any app modules (done at top of main.pyw).
"""
import tkinter as tk
from tkinter import ttk

_APPLIED = False
_BASE_BUTTON = tk.Button
_BASE_ENTRY = tk.Entry
_BASE_COMBOBOX = ttk.Combobox
_BASE_TENTRY = ttk.Entry

MIN_BTN_PADY = 7
MIN_BTN_PADX = 10
MIN_BTN_FONT = 10

MIN_INPUT_FONT = 11
MIN_INPUT_IPADY = 6


def _bump_font(kw: dict, min_size: int, default_family: str = "Segoe UI"):
    font = kw.get("font")
    if font is None:
        kw["font"] = (default_family, min_size)
    elif isinstance(font, tuple) and len(font) >= 2 and isinstance(font[1], (int, float)):
        if 0 < font[1] < min_size:
            kw["font"] = (font[0], min_size, *font[2:])


def _upgrade_button_kwargs(kw: dict):
    """Apply safe minimum touchscreen dimensions to tk.Button."""
    if kw.get("image") is not None and not kw.get("text"):
        return

    font = kw.get("font")
    if isinstance(font, tuple) and len(font) >= 2 and isinstance(font[1], (int, float)):
        if 0 < font[1] < MIN_BTN_FONT:
            kw["font"] = (font[0], MIN_BTN_FONT, *font[2:])

    h = kw.get("height")
    has_tall_height = isinstance(h, (int, float)) and h >= 2
    if not has_tall_height:
        py = kw.get("pady")
        if py is None:
            kw["pady"] = MIN_BTN_PADY
        elif isinstance(py, (int, float)) and py < MIN_BTN_PADY:
            kw["pady"] = MIN_BTN_PADY

    w = kw.get("width")
    px = kw.get("padx")
    if isinstance(w, (int, float)) and 0 < w <= 3:
        kw["width"] = 4
    if px is None:
        if not (isinstance(w, (int, float)) and w >= 12):
            kw["padx"] = MIN_BTN_PADX
    elif isinstance(px, (int, float)) and px < MIN_BTN_PADX:
        if isinstance(w, (int, float)) and w >= 12:
            kw["padx"] = max(int(px), 6)
        else:
            kw["padx"] = MIN_BTN_PADX


def _ensure_ipady(kw: dict, min_ipady: int = MIN_INPUT_IPADY):
    ip = kw.get("ipady")
    if ip is None or (isinstance(ip, (int, float)) and ip < min_ipady):
        kw["ipady"] = min_ipady


def apply():
    global _APPLIED, _BASE_BUTTON, _BASE_ENTRY, _BASE_COMBOBOX, _BASE_TENTRY
    if _APPLIED:
        return

    _BASE_BUTTON = tk.Button
    _BASE_ENTRY = tk.Entry
    _BASE_COMBOBOX = ttk.Combobox
    _BASE_TENTRY = ttk.Entry

    class _TouchButton(_BASE_BUTTON):
        def __init__(self, master=None, cnf=None, **kw):
            if cnf:
                kw = {**cnf, **kw}
            _upgrade_button_kwargs(kw)
            super().__init__(master, **kw)

    class _TouchEntry(_BASE_ENTRY):
        def __init__(self, master=None, cnf=None, **kw):
            if cnf:
                kw = {**cnf, **kw}
            _bump_font(kw, MIN_INPUT_FONT)
            super().__init__(master, **kw)

        def pack(self, cnf=None, **kw):
            if cnf:
                kw = {**cnf, **kw}
            _ensure_ipady(kw, MIN_INPUT_IPADY)
            return super().pack(**kw)

        def grid(self, cnf=None, **kw):
            if cnf:
                kw = {**cnf, **kw}
            _ensure_ipady(kw, MIN_INPUT_IPADY)
            return super().grid(**kw)

    class _TouchCombobox(_BASE_COMBOBOX):
        def __init__(self, master=None, **kw):
            _bump_font(kw, MIN_INPUT_FONT)
            super().__init__(master, **kw)

        def pack(self, cnf=None, **kw):
            if cnf:
                kw = {**cnf, **kw}
            _ensure_ipady(kw, 5)
            return super().pack(**kw)

        def grid(self, cnf=None, **kw):
            if cnf:
                kw = {**cnf, **kw}
            _ensure_ipady(kw, 5)
            return super().grid(**kw)

    class _TouchTEntry(_BASE_TENTRY):
        def __init__(self, master=None, widget=None, **kw):
            _bump_font(kw, MIN_INPUT_FONT)
            if widget is not None:
                _BASE_TENTRY.__init__(self, master, widget, **kw)
            else:
                _BASE_TENTRY.__init__(self, master, **kw)

        def pack(self, cnf=None, **kw):
            if cnf:
                kw = {**cnf, **kw}
            _ensure_ipady(kw, 5)
            return super().pack(**kw)

        def grid(self, cnf=None, **kw):
            if cnf:
                kw = {**cnf, **kw}
            _ensure_ipady(kw, 5)
            return super().grid(**kw)

    tk.Button = _TouchButton
    tk.Entry = _TouchEntry
    ttk.Combobox = _TouchCombobox
    ttk.Entry = _TouchTEntry
    _APPLIED = True


apply()
