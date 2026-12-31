
import tkinter as tk
from gestion_achats import GestionAchatsWindow
from database import init_db

# Ensure DB is initialized
init_db()

root = tk.Tk()
root.withdraw() # Hide root

try:
    print("Launching GestionAchatsWindow...")
    app = GestionAchatsWindow(root)
    print("Window initialized.")
    root.mainloop()
except Exception as e:
    print(f"CRITICAL ERROR: {e}")
    import traceback
    traceback.print_exc()
