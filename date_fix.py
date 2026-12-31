import time
import tkcalendar

# Global fix for tkcalendar.DateEntry across all 49 modules (macOS & Windows):
# 1. Prevents immediate auto-close on macOS Cocoa Tk (where overrideredirect Toplevel
#    fires <FocusOut> milliseconds after deiconify).
# 2. Keeps the dropdown open when clicking month/year arrows or inside the popup.
# 3. Ensures the calendar popup always lifts above Toplevel windows (Trésorerie, Pertes, etc.).

if hasattr(tkcalendar.DateEntry, "drop_down") and not getattr(tkcalendar.DateEntry, "_datly_patched", False):
    _orig_init = tkcalendar.DateEntry.__init__
    _orig_drop_down = tkcalendar.DateEntry.drop_down
    _orig_on_focus_out = tkcalendar.DateEntry._on_focus_out_cal

    def _patched_init(self, master=None, **kw):
        # Touch-friendly larger input + larger calendar popup cells across all 49 modules
        if "font" not in kw:
            kw["font"] = ("Segoe UI", 11)
        _orig_init(self, master=master, **kw)
        try:
            self._calendar.configure(font=("Segoe UI", 12))
            for lbl in getattr(self._calendar, "_week_days", []):
                lbl.configure(padx=6, pady=5)
            for row in getattr(self._calendar, "_calendar", []):
                for cell in row:
                    cell.configure(padx=7, pady=6)
        except Exception:
            pass

    _orig_pack = tkcalendar.DateEntry.pack
    _orig_grid = tkcalendar.DateEntry.grid

    def _patched_pack(self, cnf=None, **kw):
        if cnf:
            kw = {**cnf, **kw}
        if kw.get("ipady", 0) < 5:
            kw["ipady"] = 5
        return _orig_pack(self, **kw)

    def _patched_grid(self, cnf=None, **kw):
        if cnf:
            kw = {**cnf, **kw}
        if kw.get("ipady", 0) < 5:
            kw["ipady"] = 5
        return _orig_grid(self, **kw)

    def _pointer_inside_cal(entry):
        try:
            top = getattr(entry, "_top_cal", None)
            if not top or not top.winfo_exists() or not top.winfo_ismapped():
                return False
            px, py = top.winfo_pointerxy()
            xc = top.winfo_rootx()
            yc = top.winfo_rooty()
            w = max(top.winfo_width(), top.winfo_reqwidth())
            h = max(top.winfo_height(), top.winfo_reqheight())
            return (xc - 4) <= px <= (xc + w + 4) and (yc - 4) <= py <= (yc + h + 4)
        except Exception:
            return False

    def _patched_drop_down(self):
        was_mapped = False
        try:
            was_mapped = bool(self._calendar.winfo_ismapped())
        except Exception:
            pass

        if was_mapped:
            try:
                self._top_cal.withdraw()
                self.state(["!pressed"])
            except Exception:
                pass
            return

        self._datly_opened_at = time.monotonic()
        _orig_drop_down(self)
        try:
            # Ensure popup sits cleanly on top of Toplevel windows (Trésorerie, Pertes, etc.)
            self._top_cal.attributes("-topmost", True)
            self._top_cal.lift()
            self._top_cal.update_idletasks()
            self._calendar.focus_force()
        except Exception:
            pass

    def _patched_on_focus_out(self, event):
        try:
            if "disabled" in self.state():
                return
            # 1. Grace period right after opening (stops macOS instant-close bug)
            if (time.monotonic() - getattr(self, "_datly_opened_at", 0.0)) < 0.45:
                try:
                    if self._top_cal.winfo_ismapped():
                        self._calendar.focus_force()
                except Exception:
                    pass
                return

            # 2. Ignore focus out if newly focused widget is inside the calendar popup
            w = self.focus_get()
            if w is not None and getattr(self, "_top_cal", None):
                cal_path = str(self._top_cal)
                w_path = str(w)
                if w_path == cal_path or w_path.startswith(cal_path + "."):
                    return

            # 3. Ignore focus out if the mouse pointer is currently inside the calendar popup
            #    (e.g., clicking month/year buttons or arrows on macOS)
            if _pointer_inside_cal(self):
                try:
                    self._calendar.focus_force()
                except Exception:
                    pass
                return
        except Exception:
            pass

        try:
            self._top_cal.withdraw()
            self.state(["!pressed"])
        except Exception:
            try:
                _orig_on_focus_out(self, event)
            except Exception:
                pass

    tkcalendar.DateEntry.__init__ = _patched_init
    tkcalendar.DateEntry.pack = _patched_pack
    tkcalendar.DateEntry.grid = _patched_grid
    tkcalendar.DateEntry.drop_down = _patched_drop_down
    tkcalendar.DateEntry._on_focus_out_cal = _patched_on_focus_out
    tkcalendar.DateEntry._datly_patched = True
