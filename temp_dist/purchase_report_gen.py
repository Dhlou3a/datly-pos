import tkinter as tk
from tkinter import messagebox
import os
import tempfile
import webbrowser

def show_print_preview(title, data_dict):
    """
    Shows a simple professional print preview window.
    data_dict: {
        'header': {'Label': 'Value', ...},
        'table': {'cols': [...], 'rows': [[...], ...]},
        'footer': {'Total': 'Value'}
    }
    """
    root = tk.Toplevel()
    root.title(f"Aperçu Impression - {title}")
    root.geometry("800x900")
    root.configure(bg="white")

    # Scrollable area
    canvas = tk.Canvas(root, bg="white")
    scroll = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
    content = tk.Frame(canvas, bg="white", padx=50, pady=50)
    
    content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=content, anchor="nw")
    canvas.configure(yscrollcommand=scroll.set)
    
    canvas.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")

    # Header section
    tk.Label(content, text=title.upper(), font=("Segoe UI", 18, "bold"), bg="white").pack(pady=(0, 20))
    
    h_frame = tk.Frame(content, bg="white")
    h_frame.pack(fill="x")
    
    for k, v in data_dict.get('header', {}).items():
        row = tk.Frame(h_frame, bg="white")
        row.pack(fill="x", pady=2)
        tk.Label(row, text=f"{k}:", font=("Segoe UI", 10, "bold"), bg="white", width=20, anchor="w").pack(side="left")
        tk.Label(row, text=str(v), font=("Segoe UI", 10), bg="white").pack(side="left")

    # Table
    table_data = data_dict.get('table', {})
    if table_data:
        tk.Frame(content, height=2, bg="black").pack(fill="x", pady=20)
        
        t_frame = tk.Frame(content, bg="white")
        t_frame.pack(fill="x")
        
        # Cols
        c_row = tk.Frame(t_frame, bg="#f1f2f6")
        c_row.pack(fill="x")
        for col in table_data['cols']:
            tk.Label(c_row, text=col, font=("Segoe UI", 9, "bold"), bg="#f1f2f6", padx=5, pady=5).pack(side="left", expand=True, fill="x")
            
        # Rows
        for r in table_data['rows']:
            r_row = tk.Frame(t_frame, bg="white")
            r_row.pack(fill="x")
            for val in r:
                tk.Label(r_row, text=str(val), font=("Segoe UI", 9), bg="white", padx=5, pady=5).pack(side="left", expand=True, fill="x")
            tk.Frame(t_frame, height=1, bg="#ecf0f1").pack(fill="x")

    # Footer
    tk.Frame(content, height=2, bg="black").pack(fill="x", pady=20)
    f_frame = tk.Frame(content, bg="white")
    f_frame.pack(fill="x")
    for k, v in data_dict.get('footer', {}).items():
        row = tk.Frame(f_frame, bg="white")
        row.pack(fill="x", pady=2)
        tk.Label(row, text=f"{k}:", font=("Segoe UI", 12, "bold"), bg="white").pack(side="right", padx=10)
        tk.Label(row, text=str(v), font=("Segoe UI", 12, "bold"), bg="white", fg="#27ae60").pack(side="right")

    # Print Button (Export to HTML)
    def export_html():
        html = f"<html><head><style>body{{font-family:sans-serif; padding:50px;}} table{{width:100%; border-collapse:collapse;}} th,td{{border:1px solid #ddd; padding:8px;}} th{{background:#f2f2f2;}}</style></head><body>"
        html += f"<h1>{title}</h1>"
        for k, v in data_dict.get('header', {}).items():
            html += f"<p><b>{k}:</b> {v}</p>"
        html += "<table><thead><tr>"
        for c in table_data['cols']: html += f"<th>{c}</th>"
        html += "</tr></thead><tbody>"
        for r in table_data['rows']:
            html += "<tr>"
            for v in r: html += f"<td>{v}</td>"
            html += "</tr>"
        html += "</tbody></table>"
        for k, v in data_dict.get('footer', {}).items():
            html += f"<h3 style='text-align:right;'>{k}: {v}</h3>"
        html += "</body></html>"
        
        path = os.path.join(tempfile.gettempdir(), f"{title.replace(' ', '_')}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        webbrowser.open(path)

    btn_row = tk.Frame(root, bg="#f1f2f6", pady=10)
    btn_row.pack(side="bottom", fill="x")
    tk.Button(btn_row, text="Imprimer (Navigateur)", bg="#0984e3", fg="white", font=("Segoe UI", 10, "bold"), command=export_html).pack()

    return root
