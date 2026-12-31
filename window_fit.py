"""
window_fit.py
-------------
Makes every "page" window (any window whose requested size is large, e.g. 1100x700)
open maximized / full screen instead of a small fixed rectangle. Small dialogs
(login, pop-ups, confirmation boxes, ...) keep their size.

Works on Windows ('zoomed'), macOS ('zoomed') and Linux ('-zoomed'), with a
screen-size fallback. Import this BEFORE any other app module (done in main.pyw).
"""
import re
import tkinter as tk

_GEOM_RE = re.compile(r"^\s*(\d+)x(\d+)")
_MIN_AREA = 800 * 600      # windows at least this big are treated as pages
_MIN_WIDTH = 800
_PATCHED = False
_orig_geometry = tk.Wm.wm_geometry
_orig_create_window = tk.Canvas.create_window
_orig_toplevel_init = tk.Toplevel.__init__


def _toplevel_init(self, master=None, cnf={}, **kw):
    _orig_toplevel_init(self, master, cnf, **kw)
    try:
        if master is not None:
            parent_win = master.winfo_toplevel()
            if parent_win is not self and str(parent_win.state()) != "withdrawn":
                self.transient(parent_win)
                self.lift(parent_win)
    except Exception:
        pass


def _create_window(self, *args, **kw):
    """Auto-stretch scrollable full-page Canvas inner frames to match Canvas width.

    Narrow sidebars (width <= 320) and non-(0,0) positioned canvas items are untouched.
    """
    item_id = _orig_create_window(self, *args, **kw)
    try:
        # Detect typical scrollable page pattern: create_window((0, 0), window=..., anchor="nw")
        coords = args[0] if (len(args) == 1 and isinstance(args[0], (tuple, list))) else args[:2]
        is_origin = len(coords) >= 2 and coords[0] == 0 and coords[1] == 0
        req_w = kw.get("width")
        is_narrow_sidebar = req_w is not None and int(req_w) <= 320
        anchor = str(kw.get("anchor", "nw")).lower()
        if is_origin and anchor == "nw" and not is_narrow_sidebar and "window" in kw:
            def _fit_canvas_width(e, c=self, iid=item_id):
                try:
                    if e.width > 320 and c.winfo_exists():
                        c.itemconfig(iid, width=e.width)
                except tk.TclError:
                    pass
            self.bind("<Configure>", _fit_canvas_width, add="+")
    except Exception:
        pass
    return item_id


def _maximize(win):
    try:
        win.state("zoomed")
        return
    except tk.TclError:
        pass
    try:
        win.attributes("-zoomed", True)
        return
    except tk.TclError:
        pass
    try:
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        _orig_geometry(win, f"{sw}x{max(sh - 80, 400)}+0+0")
    except tk.TclError:
        pass


def _safe_maximize(win):
    """Maximize once the window really exists on screen (zoom is ignored before that).

    The reported state can be stale right after a geometry() call, so we judge by the
    real width: if the window is clearly narrower than the screen, force a fresh zoom.
    """
    try:
        if not win.winfo_exists():
            return
        if str(win.state()) in ("withdrawn", "iconic"):
            return
        if win.winfo_width() >= win.winfo_screenwidth() * 0.95 and str(win.state()) == "zoomed":
            return
        try:
            win.state("normal")
            win.update_idletasks()
        except tk.TclError:
            pass
        _maximize(win)
    except tk.TclError:
        pass


def _geometry(self, newGeometry=None):
    if isinstance(newGeometry, str):
        m = _GEOM_RE.match(newGeometry)
        if m:
            w, h = int(m.group(1)), int(m.group(2))
            if w >= _MIN_WIDTH and w * h >= _MIN_AREA:
                try:
                    already_big = self.winfo_ismapped() and str(self.state()) == "zoomed"
                except tk.TclError:
                    already_big = False
                if already_big:
                    # Window is already maximized: do NOT shrink it back to a fixed size.
                    return None
                result = _orig_geometry(self, newGeometry)
                try:
                    for delay in (30, 250, 800, 1600):
                        self.after(delay, lambda s=self: _safe_maximize(s))
                except Exception:
                    pass
                return result
    return _orig_geometry(self, newGeometry)


def apply():
    global _PATCHED
    if _PATCHED:
        return
    tk.Wm.wm_geometry = _geometry
    tk.Wm.geometry = _geometry
    tk.Canvas.create_window = _create_window
    tk.Toplevel.__init__ = _toplevel_init
    _PATCHED = True


apply()
