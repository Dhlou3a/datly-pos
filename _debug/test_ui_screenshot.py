import tkinter as tk
from gestion_achats import GestionAchatsWindow
import base64
from PIL import ImageGrab

root = tk.Tk()
# Keep it visible but small or normal
root.geometry("1400x850")
app = GestionAchatsWindow(root)
app.show_etat_credit()
root.update_idletasks()
root.update()

# Save a quick screenshot
x = root.winfo_rootx()
y = root.winfo_rooty()
w = root.winfo_width()
h = root.winfo_height()

# Pillow grab
bbox = (x, y, x+w, y+h)
im = ImageGrab.grab(bbox)
im.save("etat_credit_screenshot.png")

root.destroy()
