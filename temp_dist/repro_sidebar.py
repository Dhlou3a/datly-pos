
import tkinter as tk
from tkinter import ttk

class MockApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.geometry("1400x850")
        
        self.window = tk.Toplevel(self.root)
        self.window.geometry("1400x850")
        self.window.state("zoomed")
        
        self.create_layout()
        
    def create_layout(self):
        # === SIDEBAR ===
        self.sidebar_container = tk.Frame(self.window, bg="#f5f6fa", width=250)
        self.sidebar_container.pack(side="left", fill="y")
        self.sidebar_container.pack_propagate(False)

        # Scrollable area for sidebar
        self.sidebar_canvas = tk.Canvas(self.sidebar_container, bg="#f5f6fa", highlightthickness=0, width=250)
        self.sidebar_scrollbar = ttk.Scrollbar(self.sidebar_container, orient="vertical", command=self.sidebar_canvas.yview)
        self.sidebar = tk.Frame(self.sidebar_canvas, bg="#f5f6fa", width=250)

        self.sidebar.bind(
            "<Configure>",
            lambda e: self.sidebar_canvas.configure(scrollregion=self.sidebar_canvas.bbox("all"))
        )

        self.sidebar_canvas.create_window((0, 0), window=self.sidebar, anchor="nw", width=250)
        self.sidebar_canvas.configure(yscrollcommand=self.sidebar_scrollbar.set)

        self.sidebar_canvas.pack(side="left", fill="both", expand=True)
        self.sidebar_scrollbar.pack(side="right", fill="y")
        
        # Header "Gestion d'achats"
        tk.Label(self.sidebar, text="Gestion d'achats", font=("Segoe UI", 9, "bold"), 
                 bg="#f5f6fa", fg="#7f8c8d", anchor="w", padx=10, pady=5).pack(fill="x")

        self.sidebar_sections = [
            ("Opération", [
                ("👥", "Liste Fournisseurs", lambda: print("Suppliers")),
                ("📊", "État de crédit", lambda: print("Credit")),
                ("🛒", "Récapitulatif des achats", lambda: print("Recap"))
            ])
        ]
        
        for title, items in self.sidebar_sections:
            self.create_section(self.sidebar, title, items)

        # === MAIN CONTENT ===
        self.main_content = tk.Frame(self.window, bg="white")
        self.main_content.pack(side="left", fill="both", expand=True)
        
        tk.Label(self.main_content, text="Vue d'ensemble des Achats", font=("Segoe UI", 20, "bold"), bg="white").pack(pady=20)

    def create_section(self, parent, title, items):
        # Section Header
        lbl = tk.Label(parent, text=title, font=("Segoe UI", 9, "bold"), 
                 bg="#f5f6fa", fg="#7f8c8d", anchor="w", padx=10)
        lbl.pack(fill="x", pady=(10, 5))
        
        for item in items:
            icon, text, cmd = item
            
            wrapper = tk.Frame(parent, bg="#f5f6fa")
            wrapper.pack(fill="x")

            btn_frame = tk.Frame(wrapper, bg="#f5f6fa", cursor="hand2")
            btn_frame.pack(fill="x", pady=0)
            
            row = tk.Frame(btn_frame, bg="#f5f6fa")
            row.pack(fill="x", padx=15, pady=4)
            
            # Icon & Text
            tk.Label(row, text=f"{icon}  {text}", font=("Segoe UI", 9), 
                     bg="#f5f6fa", fg="#2c3e50", anchor="w").pack(side="left", fill="x")

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = MockApp()
    # app.run() # Can't run in this environment
