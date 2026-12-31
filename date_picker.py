import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
import calendar
import time

class DatePicker(tk.Toplevel):
    def __init__(self, parent, callback, initial_date=None):
        super().__init__(parent)
        self.callback = callback
        self._opened_at = time.monotonic()
        self.withdraw()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        
        self.current_date = initial_date or datetime.now()
        # Keep track of what we are displaying (M/Y) separately from selection
        self.display_year = self.current_date.year
        self.display_month = self.current_date.month
        
        self.create_layout()
        self.update_calendar()
        
        # Click outside to close (safe on macOS & combobox clicks)
        self.bind("<FocusOut>", self.on_focus_out)
        self.bind("<Escape>", lambda e: self.destroy())
        
        # Force focus to catch keys
        self.focus_force()

    def on_focus_out(self, event):
        if (time.monotonic() - getattr(self, "_opened_at", 0.0)) < 0.45:
            return
        self.after(120, self.check_focus_loss)

    def check_focus_loss(self):
        try:
            if not self.winfo_exists():
                return
            if (time.monotonic() - getattr(self, "_opened_at", 0.0)) < 0.45:
                return
            focus = self.focus_get()
            if focus and (focus == self or focus.winfo_toplevel() == self):
                return
            px, py = self.winfo_pointerxy()
            xc, yc = self.winfo_rootx(), self.winfo_rooty()
            w = max(self.winfo_width(), self.winfo_reqwidth())
            h = max(self.winfo_height(), self.winfo_reqheight())
            if (xc - 4) <= px <= (xc + w + 4) and (yc - 4) <= py <= (yc + h + 4):
                self.focus_force()
                return
            self.destroy()
        except Exception:
            pass

    def create_layout(self):
        main_frame = tk.Frame(self, bg="white", bd=1, relief="solid")
        main_frame.pack(fill="both", expand=True)
        
        # Header with Dropdowns
        header = tk.Frame(main_frame, bg="#0984e3", pady=5)
        header.pack(fill="x")
        
        # Month
        self.months = list(calendar.month_name)[1:] # Jan..Dec
        self.cb_month = ttk.Combobox(header, values=self.months, width=12, state="readonly")
        self.cb_month.pack(side="left", padx=(5, 2))
        self.cb_month.set(calendar.month_name[self.display_month])
        self.cb_month.bind("<<ComboboxSelected>>", self.on_combo_change)
        
        # Year
        current_year = datetime.now().year
        self.years = [str(y) for y in range(current_year - 10, current_year + 11)] # 20 year span
        self.cb_year = ttk.Combobox(header, values=self.years, width=8, state="readonly")
        self.cb_year.pack(side="left", padx=(2, 5))
        self.cb_year.set(str(self.display_year))
        self.cb_year.bind("<<ComboboxSelected>>", self.on_combo_change)
        
        # Close Button (Small X)
        tk.Button(header, text="✕", bg="#0984e3", fg="white", bd=0, 
                 command=self.destroy, cursor="hand2").pack(side="right", padx=5)
                 
        # Days Header
        days_frame = tk.Frame(main_frame, bg="#dfe6e9")
        days_frame.pack(fill="x")
        days = ["Lu", "Ma", "Me", "Je", "Ve", "Sa", "Di"]
        for day in days:
            tk.Label(days_frame, text=day, font=("Segoe UI", 8, "bold"), bg="#dfe6e9", width=3).pack(side="left", fill="x", expand=True)
            
        # Calendar Grid
        self.cal_frame = tk.Frame(main_frame, bg="white")
        self.cal_frame.pack(fill="both", expand=True, padx=2, pady=2)

    def on_combo_change(self, event=None):
        try:
            m_str = self.cb_month.get()
            if m_str in self.months:
                self.display_month = self.months.index(m_str) + 1
            
            self.display_year = int(float((self.cb_year.get() or str(datetime.now().year)).strip().replace(",", ".")))
            
            self.update_calendar()
        except Exception: pass

    def update_calendar(self):
        # Clear existing buttons
        for widget in self.cal_frame.winfo_children():
            widget.destroy()
            
        cal = calendar.monthcalendar(self.display_year, self.display_month)
        
        for r, week in enumerate(cal):
            for c, day in enumerate(week):
                if day == 0:
                    tk.Label(self.cal_frame, text="", bg="white", width=4).grid(row=r, column=c)
                else:
                    btn = tk.Label(self.cal_frame, text=str(day), font=("Segoe UI", 9),
                                 bg="white", cursor="hand2", width=4, pady=2)
                    btn.grid(row=r, column=c, padx=1, pady=1)
                    
                    # Highlight selection if in displaying month/year
                    is_selected = (day == self.current_date.day and 
                                 self.display_month == self.current_date.month and 
                                 self.display_year == self.current_date.year)
                    
                    # Highlight today
                    now = datetime.now()
                    is_today = (day == now.day and self.display_month == now.month and self.display_year == now.year)

                    if is_selected:
                        btn.config(bg="#0984e3", fg="white")
                    elif is_today:
                        btn.config(bg="#fab1a0", fg="white")
                    
                    # Events
                    btn.bind("<Button-1>", lambda e, d=day: self.select_date(d))
                    
                    if not is_selected and not is_today:
                        btn.bind("<Enter>", lambda e, b=btn: b.config(bg="#dfe6e9"))
                        btn.bind("<Leave>", lambda e, b=btn: b.config(bg="white"))

    def select_date(self, day):
        selected = datetime(self.display_year, self.display_month, day)
        self.callback(selected)
        self.destroy()

class DateEntry(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=kwargs.get("bg", "white"))
        
        self.variable = tk.StringVar(self)
        self.entry = tk.Entry(self, textvariable=self.variable, 
                            font=kwargs.get("font", ("Segoe UI", 9)),
                            width=kwargs.get("width", 10),
                            bd=kwargs.get("bd", 1),
                            relief=kwargs.get("relief", "solid"))
        self.entry.pack(side="left", fill="both", expand=True)
        
        self.btn = tk.Button(self, text="📅", cursor="hand2", bd=0, bg="white",
                           command=self.show_picker)
        self.btn.pack(side="right", padx=1)
        
        # Bind click on entry too (DISABLED to allow typing)
        # self.entry.bind("<Button-1>", self.show_picker)
        
    def show_picker(self, event=None):
        x = self.entry.winfo_rootx()
        y = self.entry.winfo_rooty() + self.entry.winfo_height()
        
        # Parse current value if any
        init_date = None
        try:
            init_date = datetime.strptime(self.variable.get(), "%d/%m/%Y")
        except Exception: pass
        
        picker = DatePicker(self.winfo_toplevel(), self.set_date, init_date)
        picker.geometry(f"+{x}+{y}")
        picker.deiconify() # Ensure visible
        picker.focus_set() # Grab focus
        # picker.grab_set() # Unomment if blocking desired, but focus_out handles closure

    def set_date(self, date_obj):
        self.variable.set(date_obj.strftime("%d/%m/%Y"))
