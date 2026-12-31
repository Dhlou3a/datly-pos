import tkinter as tk
from gestion_achats import GestionAchatsWindow

root = tk.Tk()
app = GestionAchatsWindow(root)
app.show_etat_credit()
root.update_idletasks()
root.update()

def print_tree(widget, indent=0):
    print(" " * indent + str(widget) + " pack_info: " + str(widget.pack_info() if widget.winfo_manager() == 'pack' else widget.grid_info() if widget.winfo_manager() == 'grid' else 'none'))
    for child in widget.winfo_children():
        print_tree(child, indent + 2)

print_tree(root)
root.destroy()
