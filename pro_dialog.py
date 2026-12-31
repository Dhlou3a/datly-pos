"""
Professional Custom Dialog System for DATLY
Modern, colorful, and professional message boxes
"""
import tkinter as tk
from tkinter import ttk

class ProDialog:
    """Professional custom dialog with modern design"""
    
    # Color scheme
    COLOR_SUCCESS = "#27ae60"
    COLOR_INFO = "#3498db"
    COLOR_WARNING = "#f39c12"
    COLOR_ERROR = "#e74c3c"
    COLOR_QUESTION = "#9b59b6"
    
    def __init__(self, parent, title, message, dialog_type="info", buttons=None):
        """
        Create a professional dialog
        
        Args:
            parent: Parent window
            title: Dialog title
            message: Message to display
            dialog_type: "success", "info", "warning", "error", "question"
            buttons: List of button labels (default: ["OK"])
        """
        self.result = None
        # Hide virtual keyboard if open so dialog buttons are never covered on touchscreens
        try:
            from virtual_keyboard import VirtualKeyboard
            kb = VirtualKeyboard.get()
            if kb:
                kb.hide()
        except Exception:
            pass
        top_parent = parent.winfo_toplevel() if parent is not None and hasattr(parent, "winfo_toplevel") else parent
        self.parent_window = top_parent
        self.window = tk.Toplevel(top_parent)
        self.window.title(title)
        self.window.configure(bg="white")
        
        # Make it modal
        if top_parent is not None:
            try:
                self.window.transient(top_parent)
            except tk.TclError:
                pass
        self.window.grab_set()
        
        # Set size based on message length - always ensure buttons are visible
        width = max(480, min(620, len(message) * 5))
        # Minimum height: 80 (header) + 40 (title bar) + message lines + 120 (buttons + padding)
        num_lines = len(message.split('\n'))
        msg_height = max(60, num_lines * 28)
        height = 80 + 40 + msg_height + 120  # always at least enough for buttons
        height = max(350, min(500, height))
        
        # Center the window relative to parent
        try:
            parent_x = parent.winfo_rootx()
            parent_y = parent.winfo_rooty()
            parent_w = parent.winfo_width()
            parent_h = parent.winfo_height()
        except Exception:
            parent_x = parent_y = 100
            parent_w = parent_h = 400
        
        x = parent_x + (parent_w - width) // 2
        y = parent_y + (parent_h - height) // 2
        
        # Clamp to screen bounds just in case
        screen_w = self.window.winfo_screenwidth()
        screen_h = self.window.winfo_screenheight()
        x = max(0, min(x, screen_w - width))
        y = max(0, min(y, screen_h - height))
        
        self.window.geometry(f"{width}x{height}+{x}+{y}")
        self.window.minsize(480, 350)
        
        # Use transient and grab_set for modal behavior
        # focus_force() helps ensure the window comes to the front on some Windows versions
        self.window.lift()
        self.window.focus_force()
        
        # Add a border frame for look
        self.window.configure(bg="#2c3e50", padx=1, pady=1)
        
        # Main container
        main_frame = tk.Frame(self.window, bg="white")
        main_frame.pack(fill="both", expand=True)
        
        # Get color based on type
        if dialog_type == "success":
            color = self.COLOR_SUCCESS
            icon = "✓"
        elif dialog_type == "warning":
            color = self.COLOR_WARNING
            icon = "⚠"
        elif dialog_type == "error":
            color = self.COLOR_ERROR
            icon = "✕"
        elif dialog_type == "question":
            color = self.COLOR_QUESTION
            icon = "?"
        else:  # info
            color = self.COLOR_INFO
            icon = "ⓘ"
        
        # Header with gradient effect (using colored bar)
        header = tk.Frame(main_frame, bg=color, height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        # Icon in header
        icon_label = tk.Label(header, text=icon, font=("Segoe UI", 36, "bold"),
                             bg=color, fg="white")
        icon_label.pack(pady=15)
        
        # Title bar with close button
        title_bar = tk.Frame(main_frame, bg="#ecf0f1", height=40)
        title_bar.pack(fill="x")
        title_bar.pack_propagate(False)
        
        tk.Label(title_bar, text=title, font=("Segoe UI", 12, "bold"),
                bg="#ecf0f1", fg="#2c3e50").pack(side="left", padx=15, pady=8)
        
        close_btn = tk.Button(title_bar, text="✕", font=("Segoe UI", 12, "bold"),
                             bg="#ecf0f1", fg="#7f8c8d", bd=0, cursor="hand2",
                             command=self.close)
        close_btn.pack(side="right", padx=10)
        close_btn.bind("<Enter>", lambda e: close_btn.config(fg="#e74c3c"))
        close_btn.bind("<Leave>", lambda e: close_btn.config(fg="#7f8c8d"))
        
        # Message area
        message_frame = tk.Frame(main_frame, bg="white", pady=20)
        message_frame.pack(fill="both", expand=True, padx=20)
        
        # Message text with word wrap
        message_label = tk.Label(message_frame, text=message,
                                font=("Segoe UI", 11), bg="white", fg="#2c3e50",
                                justify="left", wraplength=width-80)
        message_label.pack(pady=10)
        
        # Buttons area
        button_frame = tk.Frame(main_frame, bg="white", pady=15)
        button_frame.pack(fill="x", padx=20)
        
        # Default buttons
        if buttons is None:
            buttons = ["OK"]
        
        # Create buttons
        for btn_text in buttons:
            self.create_button(button_frame, btn_text, color)
        
        # Bind Escape key to close
        self.window.bind("<Escape>", lambda e: self.close())
        
        # Focus the window
        self.window.focus_set()
    
    def create_button(self, parent, text, color):
        """Create a styled button - Balanced size"""
        btn = tk.Button(parent, text=text, font=("Segoe UI", 14, "bold"),
                       bg=color, fg="white", bd=0, padx=40, pady=10,
                       cursor="hand2", relief="flat",
                       command=lambda: self.button_clicked(text))
        btn.pack(side="left", expand=True, padx=10, pady=5)
        
        # Hover effects
        def on_enter(e):
            btn.config(bg=self.darken_color(color))
        
        def on_leave(e):
            btn.config(bg=color)
        
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        
        return btn
    
    def darken_color(self, color):
        """Darken a hex color by 20%"""
        # Simple darkening - remove # and convert to int
        color = color.lstrip('#')
        r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
        r, g, b = int(r * 0.8), int(g * 0.8), int(b * 0.8)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def button_clicked(self, text):
        """Handle button click"""
        self.result = text
        self.window.grab_release()
        self.window.destroy()
        if hasattr(self, 'parent_window') and self.parent_window:
            self.parent_window.focus_force()
    
    def close(self):
        """Close the dialog"""
        self.result = None
        self.window.grab_release()
        self.window.destroy()
        if hasattr(self, 'parent_window') and self.parent_window:
            self.parent_window.focus_force()
    
    def show(self):
        """Show the dialog and wait for result"""
        self.window.wait_window()
        return self.result


def _get_best_parent(parent):
    """Helper to find the best parent window if none specified"""
    if parent is not None:
        return parent
    try:
        root = tk._default_root
        if not root: return None
        # Look for the last created viewable Toplevel
        for child in reversed(root.winfo_children()):
            if isinstance(child, tk.Toplevel) and child.winfo_viewable():
                return child
        return root
    except Exception:
        return tk._default_root

# Convenience functions to replace messagebox
def showinfo(title, message, parent=None):
    """Show info dialog"""
    parent = _get_best_parent(parent)
    dialog = ProDialog(parent, title, message, "info")
    return dialog.show()

def showsuccess(title, message, parent=None):
    """Show success dialog"""
    parent = _get_best_parent(parent)
    dialog = ProDialog(parent, title, message, "success")
    return dialog.show()

def showwarning(title, message, parent=None):
    """Show warning dialog"""
    parent = _get_best_parent(parent)
    dialog = ProDialog(parent, title, message, "warning")
    return dialog.show()

def showerror(title, message, parent=None):
    """Show error dialog"""
    parent = _get_best_parent(parent)
    dialog = ProDialog(parent, title, message, "error")
    return dialog.show()

def askyesno(title, message, parent=None):
    """Show yes/no question dialog"""
    parent = _get_best_parent(parent)
    dialog = ProDialog(parent, title, message, "question", buttons=["Oui", "Non"])
    result = dialog.show()
    return result == "Oui"

def askokcancel(title, message, parent=None):
    """Show OK/Cancel dialog"""
    parent = _get_best_parent(parent)
    dialog = ProDialog(parent, title, message, "question", buttons=["OK", "Annuler"])
    result = dialog.show()
    return result == "OK"
