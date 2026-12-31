"""
Quick launcher for Depot Management Admin Panel
Run this to open the depot management window
"""
import tkinter as tk
from depot_management_ui import DepotManagementWindow

if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()  # Hide main window
    DepotManagementWindow(root)
    root.mainloop()
