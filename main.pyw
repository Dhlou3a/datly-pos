#! /usr/bin/env python3
import ctypes
import os
import sys

# Detach from console window immediately on Windows & set AppUserModelID for Taskbar icon
if os.name == 'nt':
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Datly.POS.App")
    except Exception:
        pass

def _resource_path(filename):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)

def _apply_app_icon(win):
    """Apply Datly logo to window titlebar, taskbar, and dock."""
    try:
        png_path = _resource_path("datly_logo.png")
        if os.path.exists(png_path):
            from PIL import Image, ImageTk
            img = Image.open(png_path).resize((64, 64), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            win.iconphoto(True, photo)
            win._datly_icon_ref = photo
    except Exception:
        pass
    if os.name == "nt":
        try:
            ico_path = _resource_path("datly_logo.ico")
            if os.path.exists(ico_path):
                win.iconbitmap(default=ico_path)
        except Exception:
            pass

import tkinter as tk
import mac_button_fix  # noqa: F401  (macOS: make coloured buttons readable; no-op elsewhere)
import touch_button_sizing  # noqa: F401  (global POS touchscreen minimum button sizing)
import window_fit  # noqa: F401  (large pages open maximized / full screen)
import date_fix  # noqa: F401  (global tkcalendar.DateEntry macOS/Toplevel instant-close fix)
from database import init_db, migrate_database, auto_backup_database, run_self_maintenance
from main_app import MainApp
from login_window import LoginWindow
from license_manager import LicenseManager
from license_activation import LicenseActivationWindow
from activity_logger import log_activity
from table_styling import apply_global_style
from updater_service import UpdateManager

def _log_unhandled_error(exc_type, exc_val, exc_tb):
    """Write unexpected errors to rotating monthly log (~/.datly/logs/) without crashing the POS."""
    import traceback
    from datetime import datetime
    try:
        log_dir = os.path.join(os.path.expanduser("~"), ".datly", "logs")
        os.makedirs(log_dir, exist_ok=True)
        # Rotate: keep only the 3 most recent monthly crash logs
        logs = sorted(f for f in os.listdir(log_dir) if f.startswith("crash_") and f.endswith(".log"))
        for old in logs[:-3]:
            try:
                os.remove(os.path.join(log_dir, old))
            except Exception:
                pass
        log_file = os.path.join(log_dir, f"crash_{datetime.now().strftime('%Y-%m')}.log")
        with open(log_file, "a", encoding="utf-8") as lf:
            lf.write(f"\n[{datetime.now().isoformat()}]\n")
            lf.write("".join(traceback.format_exception(exc_type, exc_val, exc_tb)))
    except Exception:
        pass


def _install_crash_guard(tk_root):
    """Prevent unhandled Tkinter callback exceptions from freezing or killing the app."""
    def _tk_handler(exc_type, exc_val, exc_tb):
        if issubclass(exc_type, (KeyboardInterrupt, SystemExit)):
            return
        _log_unhandled_error(exc_type, exc_val, exc_tb)
        try:
            from tkinter import messagebox
            messagebox.showerror(
                "Erreur Inattendue",
                f"Une erreur s'est produite mais l'application reste active :\n\n{exc_val}",
                parent=tk_root,
            )
        except Exception:
            pass
    tk_root.report_callback_exception = _tk_handler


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
    db_ok, db_msg = run_self_maintenance(log_keep_days=180)
    if not db_ok:
        print(f"[WARN] DB integrity check issue: {db_msg}")
        try:
            _warn_r = tk.Tk(); _warn_r.withdraw()
            from tkinter import messagebox as _mb
            _mb.showwarning(
                "Vérification Base de Données",
                f"⚠️ Anomalie détectée sur la base de données ({db_msg}).\n\n"
                f"Des sauvegardes automatiques sont disponibles dans :\n"
                f"{os.path.join(os.path.expanduser('~'), '.datly', 'backups')}",
            )
            _warn_r.destroy()
        except Exception:
            pass
    backup_path = auto_backup_database(keep_days=14)
    if backup_path:
        print(f"Daily backup ready: {backup_path}")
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
        status, message = lm.get_license_status()
        print(f"License check: {status} - {message}")
        
        activation_root = tk.Tk()
        activation_root.title("Datly")
        _apply_app_icon(activation_root)
        activation_root.withdraw()
        apply_global_style(activation_root)
        try:
            from virtual_keyboard import install_virtual_keyboard
            install_virtual_keyboard(activation_root)
        except Exception:
            pass
        
        if status == "expired":
            from tkinter import messagebox
            messagebox.showwarning("Licence Expirée", 
                f"🚨 Votre accès a expiré.\n\n"
                f"Détail: {message}\n\n"
                "Veuillez entrer une nouvelle clé de licence pour continuer à utiliser Datly Supermarket.")
        
        activation_window = LicenseActivationWindow(activation_root)
        activation_root.deiconify()
        activation_root.mainloop()
        
        if not lm.is_licensed():
            print("License still not found, exiting.")
            sys.exit()
    
    print("Showing login window...")
    root = tk.Tk()
    root.title("Datly")
    _apply_app_icon(root)
    _install_crash_guard(root)
    
    # Aggressive visibility for touch screen
    root.attributes("-topmost", True)
    root.focus_force()
    
    print("Applying global style...")
    apply_global_style(root)
    try:
        from virtual_keyboard import install_virtual_keyboard
        install_virtual_keyboard(root)
    except Exception as _vk_err:
        print(f"[WARN] virtual_keyboard init: {_vk_err}")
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
        except Exception:
            pass
        sys.exit()
    
    # User logged in
    log_activity("Connexion utilisateur", f"L'utilisateur {logged_in_user} s'est connecté.")
    
    # Clear the login window content and reuse the same root
    for widget in root.winfo_children():
        try:
            widget.destroy()
        except Exception:
            pass
    
    # Reconfigure the window for main app
    try:
        root.state('zoomed')  # Maximize (Windows)
    except tk.TclError:
        try:
            root.attributes('-zoomed', True)  # Linux
        except tk.TclError:
            root.geometry("1280x800")  # macOS fallback
    root.title("Datly")
    
    try:
        print("Instantiating MainApp...")
        safe_role = (user_role or "admin").lower()
        app = MainApp(root, role=safe_role, depot_id=user_depot_id, username=logged_in_user)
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
