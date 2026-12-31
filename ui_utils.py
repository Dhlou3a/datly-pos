
import tkinter as tk
from tkinter import ttk

class ToastNotification:
    def __init__(self, parent, message, mode="success", duration=3000):
        self.parent = parent
        self.message = message
        self.mode = mode
        self.duration = duration
        
        # Colors
        self.bg_color = "#27ae60" if mode == "success" else "#e74c3c"
        if mode == "info": self.bg_color = "#3498db"
        if mode == "warning": self.bg_color = "#f39c12"
        
        self.show()

    def show(self):
        # Create toast frame
        self.toast = tk.Frame(self.parent, bg=self.bg_color, relief="flat", bd=0)
        
        # Position at the top center of the parent
        self.toast.place(relx=0.5, y=-50, anchor="n")
        
        icon = "✓" if self.mode == "success" else "⚠️"
        if self.mode == "info": icon = "ℹ️"
        
        lbl = tk.Label(self.toast, text=f"{icon} {self.message}", 
                       font=("Segoe UI", 11, "bold"), bg=self.bg_color, fg="white",
                       padx=20, pady=10)
        lbl.pack()

        # Animation: Slide down
        self.animate_in(0)

    def animate_in(self, y):
        try:
            if not self.toast.winfo_exists() or not self.parent.winfo_exists():
                return
            if y < 20:
                self.toast.place(relx=0.5, y=y, anchor="n")
                self.parent.after(10, lambda: self.animate_in(y + 2))
            else:
                self.parent.after(self.duration, lambda: self.animate_out(20))
        except tk.TclError:
            pass

    def animate_out(self, curr_y=20):
        try:
            if not self.toast.winfo_exists() or not self.parent.winfo_exists():
                return
            if curr_y > -60:
                self.toast.place(relx=0.5, y=curr_y - 2, anchor="n")
                self.parent.after(10, lambda: self.animate_out(curr_y - 2))
            else:
                self.toast.destroy()
        except tk.TclError:
            pass

def show_toast(parent, message, mode="success"):
    # Find top level window if parent is just a frame
    root = parent.winfo_toplevel()
    ToastNotification(root, message, mode)
