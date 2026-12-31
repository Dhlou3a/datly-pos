#! /usr/bin/env python3
import ctypes
import os
import sys

# Detach from console window immediately on Windows
if os.name == 'nt':
    try:
        # FreeConsole() is more effective at removing the window than ShowWindow(..., 0)
        # ctypes.windll.kernel32.FreeConsole()
        pass
    except:
        pass

import tkinter as tk
from database import init_db, migrate_database
from main_app import MainApp
from login_window import LoginWindow
from license_manager import LicenseManager
from license_activation import LicenseActivationWindow
from activity_logger import log_activity
from table_styling import apply_global_style
from updater_service import UpdateManager

def run_pre_startup():
    """Operations to run before UI initialized (DB init, Updates, etc)"""
    print("ENTRY: Pre-startup check")
    
    # 1. Initialize DB first
    init_db()
    migrate_database()
    
    # 2. Check and Apply Updates (Consolidated into main entry point)
    try:
        updater = UpdateManager()
        updater.apply_pending_updates()
        print("Updates applied if any.")
    except Exception as e:
        print(f"Post-patching failure: {e}")

if __name__ == "__main__":
    run_pre_startup()
    print("migrate_database done")
    print("Logging activity...")
    log_activity("Démarrage de l'application", "L'application a été lancée sur cet ordinateur.")
    print("log_activity done")
    
    print("Initializing LicenseManager...")
    lm = LicenseManager()
    print("LicenseManager initialized")
    
    # Check if license is already activated
    if lm.is_developer():
        print("Developer mode detected")
    elif not lm.is_licensed():
        print("License not found, showing activation...")
        activation_root = tk.Tk()
        activation_root.withdraw()
        apply_global_style(activation_root)
        
        activation_window = LicenseActivationWindow(activation_root)
        activation_root.deiconify()
        activation_root.mainloop()
        
        if not lm.is_licensed():
            print("License still not found, exiting.")
            sys.exit()
    
    print("Showing login window...")
    root = tk.Tk()
    root.title("Datly Supermarket")
    
    # Aggressive visibility for touch screen
    root.attributes("-topmost", True)
    root.focus_force()
    
    print("Applying global style...")
    apply_global_style(root)
    print("Instantiating LoginWindow...")
    login_window = LoginWindow(root)
    
    # Release topmost after 2 seconds
    root.after(2000, lambda: root.attributes("-topmost", False))
    
    print("Starting mainloop...")
    root.mainloop()
    print("Mainloop finished")
    
    # Get logged in user info
    try:
        logged_in_user, user_role, user_depot_id = login_window.get_user_info()
    except (tk.TclError, AttributeError):
        logged_in_user, user_role, user_depot_id = None, None, None
    
    if not logged_in_user:
        try:
            root.destroy()
        except:
            pass
        sys.exit()
    
    # User logged in
    log_activity("Connexion utilisateur", f"L'utilisateur {logged_in_user} s'est connecté.")
    
    # Clear the login window content and reuse the same root
    for widget in root.winfo_children():
        try:
            widget.destroy()
        except:
            pass
    
    # Reconfigure the window for main app
    root.state('zoomed')  # Maximize
    root.title("Datly Supermarket - Gestion Commerciale")
    
    try:
        print("Instantiating MainApp...")
        app = MainApp(root, role=user_role.lower())
        print("MainApp instantiated successfully")
        root.mainloop()
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        with open("error_log.txt", "w") as f:
            f.write(error_msg)
        print(f"CRITICAL ERROR: {e}")
        from tkinter import messagebox
        messagebox.showerror("Erreur Fatale", f"L'application a crashé lors du démarrage:\n{e}\n\nConsultez error_log.txt pour plus de détails.")
