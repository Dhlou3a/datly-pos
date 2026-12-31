"""
Table Styling Helper - System-Wide Professional Design
Provides blue headers, zebra stripes, and vertical lines globally.
"""
from tkinter import ttk
import tkinter as tk

def apply_global_style(root=None):
    """
    Configure the default Treeview and Treeview.Heading styles globally.
    Call this once at the start of the application (e.g., in main.py).
    """
    style = ttk.Style(root)
    try:
        # Clam supports header backgrounds and vertical lines best
        if style.theme_use() != 'clam':
            style.theme_use('clam')
    except Exception:
        pass

    # Professional "Accounting Blue" Theme
    style.configure("Treeview.Heading", 
                  background="#1e3799", 
                  foreground="white", 
                  font=("Segoe UI", 10, "bold"), 
                  relief="flat",
                  padding=12) # Premium padding
    
    # Configure Treeview Rows
    style.configure("Treeview", 
                  rowheight=40, 
                  font=("Segoe UI", 10), 
                  fieldbackground="white", 
                  background="white",
                  borderwidth=0)

    # Standard Treeview body - Remove !selected background to allow tags (zebra striping) to show
    style.map('Treeview', 
             background=[('selected', '#1e3799')], 
             foreground=[('selected', 'white')])

    # Mapping for headings
    style.map('Treeview.Heading', 
             background=[('active', '#0a3d62'), ('pressed', '#082d4d')],
             foreground=[('active', 'white')])

def apply_zebra_tags(tree):
    """Set up standard row tags for a treeview to create the zebra effect"""
    # Use a sharper light blue-gray for "odd" rows to match user image
    tree.tag_configure('oddrow', background='#f1f4f9')
    tree.tag_configure('evenrow', background='white')
    
    # Hover effect
    tree.tag_configure('hover', background='#e9f0f7')
    
    # Status-specific colors (harmonized with the blue theme)
    tree.tag_configure('success', background='#eafaf1', foreground='#27ae60')
    tree.tag_configure('warning', background='#fef9e7', foreground='#f39c12')
    tree.tag_configure('alert', background='#fdedec', foreground='#c0392b')
    
    # Ensure tags are ordered properly (zebra first, then status)
    # Actually tags are applied in the order they are defined in 'tags' tuple

def create_styled_table(parent, columns, widths=None, height=15):
    """Create a table that inherits the global professional style"""
    if widths is None:
        widths = [100] * len(columns)
    
    container = tk.Frame(parent, bg="white")
    
    # Ensure styles are loaded for this instance
    apply_global_style()
    
    # treeview will automatically use default styles if no style argument provided
    tree = ttk.Treeview(container, columns=columns, show="headings", height=height)
    
    # Apply tags
    apply_zebra_tags(tree)
    
    for i, (col, width) in enumerate(zip(columns, widths)):
        tree.heading(col, text=col)
        # Standard alignments
        anchor = "center" if col in ["ID", "Stock", "Qté", "Pax", "Status", "Code", "TVA %"] else "w"
        tree.column(col, width=width, anchor=anchor)
    
    vsb = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    
    container.grid_rowconfigure(0, weight=1)
    container.grid_columnconfigure(0, weight=1)
    
    return tree, vsb, hsb, container

def add_placeholder_rows(tree, count=15):
    """Fill table with striped empty grid lines to show the design"""
    col_count = len(tree['columns'])
    for i in range(count):
        tag = 'evenrow' if i % 2 == 0 else 'oddrow'
        # Insert empty strings but ensure they have some width/content if needed
        # We also put a small dot or space to ensure it's not totally ignored by some themes
        tree.insert("", "end", values=[" "] * col_count, tags=(tag,))

def clear_and_fill_placeholders(tree, count=15):
    """Helper to clear table and reset grid"""
    for item in tree.get_children():
        tree.delete(item)
    add_placeholder_rows(tree, count)

def pack_table_with_scrollbars(tree, vsb, hsb, container=None):
    """Kept for backward compatibility"""
    pass
