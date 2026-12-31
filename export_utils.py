import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
import tkinter as tk
from tkinter import filedialog, messagebox
import datetime
import os

def _sanitize_excel_cell(value):
    """Neutralize Excel formula/DDE injection (CWE-1236) on string cells."""
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value

def export_treeview_to_excel(tree, filename_prefix="export", parent=None):
    """
    Exports the content of a ttk.Treeview to a real Excel (.xlsx) file using openpyxl directly.
    """
    try:
        # Ask user for file location
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        default_filename = f"{filename_prefix}_{timestamp}.xlsx"
        
        filepath = filedialog.asksaveasfilename(
            parent=parent,
            defaultextension=".xlsx",
            initialfile=default_filename,
            filetypes=[("Classeur Excel", "*.xlsx"), ("Tous les fichiers", "*.*")],
            title="Exporter vers Excel"
        )
        
        if not filepath:
            return # User cancelled

        # Create workbook and sheet
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Export"

        # Get and Write Headers
        columns = []
        display_columns = tree.cget("displaycolumns")
        if not display_columns or display_columns == "#all" or display_columns == ("#all",):
            display_columns = tree.cget("columns")
        
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
        
        for col_idx, col_id in enumerate(display_columns, start=1):
            heading = tree.heading(col_id)["text"]
            cell = ws.cell(row=1, column=col_idx, value=heading)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
        
        # Write Data
        col_ids = list(tree["columns"])
        for row_idx, item in enumerate(tree.get_children(), start=2):
            item_values = tree.item(item)["values"]
            
            for col_idx, col_id in enumerate(display_columns, start=1):
                try:
                    val_idx = col_ids.index(col_id)
                    value = _sanitize_excel_cell(item_values[val_idx])
                    ws.cell(row=row_idx, column=col_idx, value=value)
                except (ValueError, IndexError):
                    pass

        # Auto-adjust column widths
        for column_cells in ws.columns:
            length = max(len(str(cell.value or "")) for cell in column_cells)
            ws.column_dimensions[column_cells[0].column_letter].width = length + 2

        # Save to Excel
        wb.save(filepath)
            
        messagebox.showinfo("Succès", f"Export Excel réussi !\nFichier : {os.path.basename(filepath)}", parent=parent)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        messagebox.showerror("Erreur", f"Échec de l'export Excel :\n{e}", parent=parent)

def export_treeview_to_csv(tree, filename_prefix="export", parent=None):
    """Legacy wrapper that now points to Excel export to fulfill 'only excel' request"""
    export_treeview_to_excel(tree, filename_prefix, parent)
