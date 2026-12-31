import os
import webbrowser
from datetime import datetime
import tempfile

def print_treeview(tree, title="Report"):
    """
    Generates an HTML report from a Tkinter Treeview and opens it in the browser.
    """
    # Get columns
    columns = tree["columns"]
    headers = [tree.heading(col)["text"] for col in columns]
    
    # Get data
    rows = []
    for item in tree.get_children():
        rows.append(tree.item(item)["values"])
        
    # Generate HTML
    html = f"""
    <html>
    <head>
        <title>{title}</title>
        <style>
            /* Branding: Datly Supermarket */
            body {{ font-family: 'Segoe UI', sans-serif; padding: 20px; }}
            h1 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
            .meta {{ color: #7f8c8d; margin-bottom: 20px; font-size: 0.9em; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
            th {{ background-color: #34495e; color: white; padding: 10px; text-align: left; }}
            td {{ border-bottom: 1px solid #bdc3c7; padding: 8px; color: #2c3e50; }}
            tr:nth-child(even) {{ background-color: #ecf0f1; }}
            .footer {{ margin_top: 30px; text-align: center; color: #95a5a6; font-size: 0.8em; }}
        </style>
    </head>
    <body>
        <h1>{title}</h1>
        <div class="meta">
            Généré le: {datetime.now().strftime("%d/%m/%Y %H:%M")}
        </div>
        
        <table>
            <thead>
                <tr>
    """
    
    for h in headers:
        html += f"<th>{h}</th>"
        
    html += """
                </tr>
            </thead>
            <tbody>
    """
    
    for row in rows:
        html += "<tr>"
        for cell in row:
            html += f"<td>{cell}</td>"
        html += "</tr>"
        
    html += """
            </tbody>
        </table>
        
        <div class="footer">
            Datly Supermarket System - Rapport Automatique
        </div>
        
        <script>
            window.onload = function() { window.print(); }
        </script>
    </body>
    </html>
    """
    
    # Save to temp file
    filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    filepath = os.path.join(tempfile.gettempdir(), filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
        
    # Open
    webbrowser.open(f"file://{filepath}")
