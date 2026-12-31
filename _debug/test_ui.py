import tkinter as tk
from gestion_achats import GestionAchatsWindow

root = tk.Tk()
root.withdraw()
app = GestionAchatsWindow(root)
app.window.update()
app.show_ajouter_reglement()
app.window.update()
app.window.after(2000, lambda: root.destroy())
root.mainloop()
