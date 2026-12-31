import tkinter as tk
from tkinter import ttk

class ModernDialog(tk.Toplevel):
    """A sleek, custom-styled dialog for confirmations and alerts"""
    def __init__(self, parent, title, message, dialog_type="confirm"):
        super().__init__(parent)
        self.title(title)
        
        # Increased height to ensure buttons are visible
        width, height = 480, 320
        self.geometry(f"{width}x{height}")
        self.resizable(False, False)
        self.configure(bg="white")
        self.result = False
        
        # Center in parent
        self.transient(parent)
        self.grab_set()
        
        x = parent.winfo_rootx() + (parent.winfo_width() // 2) - (width // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        
        self.create_widgets(title, message, dialog_type)

    def create_widgets(self, title, message, dialog_type):
        # Header Decor
        header_color = "#2ecc71" if dialog_type == "success" else "#3498db"
        if dialog_type == "error": header_color = "#e74c3c"
        
        strip = tk.Frame(self, bg=header_color, height=8)
        strip.pack(fill="x")
        
        # Reduced vertical padding to save space
        main_frame = tk.Frame(self, bg="white", padx=30, pady=20)
        main_frame.pack(fill="both", expand=True)
        
        # Icon/Symbol
        symbols = {"confirm": "❓", "success": "✅", "error": "❌", "info": "ℹ️"}
        symbol = symbols.get(dialog_type, "ℹ️")
        
        tk.Label(main_frame, text=symbol, font=("Segoe UI Emoji", 45), bg="white").pack(pady=(0, 10))
        
        tk.Label(main_frame, text=title.upper(), font=("Segoe UI", 13, "bold"), 
                 bg="white", fg="#2c3e50").pack()
        
        tk.Label(main_frame, text=message, font=("Segoe UI", 10), bg="white", 
                 fg="#7f8c8d", wraplength=400, justify="center").pack(pady=15)
        
        # Buttons - separate from main_frame to ensure they stay at bottom
        btn_frame = tk.Frame(self, bg="#f8f9fa", pady=15, padx=20)
        btn_frame.pack(side="bottom", fill="x")
        
        def on_hover(event, color): event.widget.config(bg=color)
        def on_leave(event, color): event.widget.config(bg=color)

        if dialog_type == "confirm":
            yes_btn = tk.Button(btn_frame, text="OUI, VALIDER", bg="#27ae60", fg="white", 
                      relief="flat", font=("Segoe UI", 9, "bold"), padx=25, pady=8,
                      command=self.on_yes, cursor="hand2")
            yes_btn.pack(side="right", padx=5)
            yes_btn.bind("<Enter>", lambda e: on_hover(e, "#219150"))
            yes_btn.bind("<Leave>", lambda e: on_leave(e, "#27ae60"))

            no_btn = tk.Button(btn_frame, text="ANNULER", bg="#ecf0f1", fg="#7f8c8d", 
                      relief="flat", font=("Segoe UI", 9, "bold"), padx=25, pady=8,
                      command=self.on_no, cursor="hand2")
            no_btn.pack(side="right", padx=5)
            no_btn.bind("<Enter>", lambda e: on_hover(e, "#dfe4ea"))
            no_btn.bind("<Leave>", lambda e: on_leave(e, "#ecf0f1"))
        else:
            ok_btn = tk.Button(btn_frame, text="D'ACCORD", bg="#3498db", fg="white", 
                      relief="flat", font=("Segoe UI", 9, "bold"), padx=40, pady=8,
                      command=self.destroy, cursor="hand2")
            ok_btn.pack(side="top")
            ok_btn.bind("<Enter>", lambda e: on_hover(e, "#2980b9"))
            ok_btn.bind("<Leave>", lambda e: on_leave(e, "#3498db"))

    def on_yes(self):
        self.result = True
        self.destroy()
        
    def on_no(self):
        self.result = False
        self.destroy()

class ModernInputForm(tk.Toplevel):
    """A premium, modern modal for unified data input"""
    def __init__(self, parent, title, fields, icon="📝", color="#3498db"):
        super().__init__(parent)
        self.title(title)
        self.result = None
        self.color = color
        
        # Adjust size based on number of fields
        height = 200 + (len(fields) * 80)
        width = 450
        self.geometry(f"{width}x{height}")
        self.resizable(False, False)
        self.configure(bg="white")
        
        # Center in parent
        self.transient(parent)
        self.grab_set()
        
        x = parent.winfo_rootx() + (parent.winfo_width() // 2) - (width // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        
        self.entries = {}
        self.create_widgets(title, fields, icon)

    def create_widgets(self, title, fields, icon):
        # Header
        header = tk.Frame(self, bg=self.color, height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text=icon, font=("Segoe UI Emoji", 24), bg=self.color, fg="white").pack(side="left", padx=(20, 10))
        tk.Label(header, text=title.upper(), font=("Segoe UI", 14, "bold"), bg=self.color, fg="white").pack(side="left")
        
        # Body
        body = tk.Frame(self, bg="white", padx=30, pady=25)
        body.pack(fill="both", expand=True)
        
        for label, key, *options in fields:
            f = tk.Frame(body, bg="white")
            f.pack(fill="x", pady=10)
            
            tk.Label(f, text=label, font=("Segoe UI", 10, "bold"), bg="white", fg="#34495e").pack(anchor="w")
            
            # Entry/Combobox/DateEntry logic
            if options and options[0] == "list":
                ent = ttk.Combobox(f, values=options[1], font=("Segoe UI", 11))
                if len(options) > 2: ent.set(options[2])
            elif options and options[0] == "date":
                import tkcalendar
                ent = tkcalendar.DateEntry(f, background='darkblue', foreground='white', 
                                         borderwidth=2, date_pattern='yyyy-mm-dd',
                                         font=("Segoe UI", 11))
                if len(options) > 1: ent.set_date(options[1])
            else:
                ent = tk.Entry(f, font=("Segoe UI", 11), relief="flat", highlightthickness=1, 
                               highlightbackground="#dfe6e9", highlightcolor=self.color)
                if options and options[0] == "default":
                    ent.insert(0, options[1])
            
            ent.pack(fill="x", pady=(5, 0), ipady=5)
            self.entries[key] = ent

        # Footer Actions
        footer = tk.Frame(self, bg="#f8f9fa", pady=20, padx=30)
        footer.pack(fill="x")
        
        def on_hover(event, color): event.widget.config(bg=color)
        def on_leave(event, color): event.widget.config(bg=color)

        save_btn = tk.Button(footer, text="VALIDER & ENREGISTRER", bg=self.color, fg="white",
                           relief="flat", font=("Segoe UI", 10, "bold"), pady=10,
                           command=self.on_save, cursor="hand2")
        save_btn.pack(fill="x")
        
        # Hover effect
        hover_color = "#2980b9" if self.color == "#3498db" else self.color # Simplified
        save_btn.bind("<Enter>", lambda e: on_hover(e, hover_color))
        save_btn.bind("<Leave>", lambda e: on_leave(e, self.color))
        
        cancel_btn = tk.Button(footer, text="Annuler", bg="#f8f9fa", fg="#95a5a6",
                             relief="flat", font=("Segoe UI", 9), command=self.destroy, cursor="hand2")
        cancel_btn.pack(pady=(10, 0))

    def on_save(self):
        data = {k: v.get() for k, v in self.entries.items()}
        self.result = data
        self.destroy()

def show_success_advanced(parent, title, message, buttons=None):
    """
    Shows a persistent success screen with multiple action options.
    Buttons: List of ("Text", hex_color, callback)
    """
    overlay = tk.Toplevel(parent)
    overlay.title(title)
    overlay.geometry("540x450")
    overlay.configure(bg="white")
    overlay.resizable(False, False)
    overlay.transient(parent)
    overlay.grab_set()
    
    x = parent.winfo_rootx() + (parent.winfo_width() // 2) - 270
    y = parent.winfo_rooty() + (parent.winfo_height() // 2) - 225
    overlay.geometry(f"540x450+{x}+{y}")
    
    # Header strip like confirmation
    tk.Frame(overlay, bg="#2ecc71", height=8).pack(fill="x")

    # Content
    tk.Label(overlay, text="🎉", font=("Segoe UI Emoji", 65), bg="white").pack(pady=(40, 10))
    tk.Label(overlay, text="OPÉRATION RÉUSSIE !", font=("Segoe UI", 18, "bold"), 
             fg="#27ae60", bg="white").pack()
    tk.Label(overlay, text=message, font=("Segoe UI", 11), fg="#7f8c8d", 
             bg="white", wraplength=480, justify="center").pack(pady=25)
    
    # Button Section with subtle bg
    btn_area = tk.Frame(overlay, bg="#f8f9fa", pady=25)
    btn_area.pack(side="bottom", fill="x")
    
    btn_container = tk.Frame(btn_area, bg="#f8f9fa")
    btn_container.pack()
    
    def handle_click(cb):
        overlay.destroy()
        if cb: cb()

    def on_hover(event, color): event.widget.config(bg=color)
    def on_leave(event, color): event.widget.config(bg=color)

    if not buttons:
        buttons = [("Fermer la fenêtre", "#95a5a6", None)]

    for txt, color, callback in buttons:
        btn = tk.Button(btn_container, text=txt, bg=color, fg="white", 
                        relief="flat", font=("Segoe UI", 10, "bold"), 
                        padx=30, pady=10, cursor="hand2",
                        command=lambda c=callback: handle_click(c))
        btn.pack(side="left", padx=10)
        
        # Calculate hover color (slightly darker)
        # For simplicity, we'll just use a few predefined hovers or generic darken
        hover_map = {"#3498db": "#2980b9", "#2ecc71": "#27ae60", "#c0392b": "#a93226", "#95a5a6": "#7f8c8d"}
        h_color = hover_map.get(color.lower(), color)
        
        btn.bind("<Enter>", lambda e, h=h_color: on_hover(e, h))
        btn.bind("<Leave>", lambda e, c=color: on_leave(e, c))

    return overlay
