import subprocess
import os
import sys

if __name__ == "__main__":
    # Check and apply updates before launching
    try:
        from updater_service import UpdateManager
        updater = UpdateManager()
        updater.apply_pending_updates()
        # Optional: Start a separate thread to check for new updates in background
    except Exception as e:
        print(f"Update check failed: {e}")

    # Get direct path to pythonw.exe using the current interpreter's path
    pythonw = sys.executable.replace("python.exe", "pythonw.exe")
    
    # Path to the actual app file
    app_file = os.path.join(os.path.dirname(__file__), "main.pyw")
    
    # Creation flags to ensure no console window for the child process
    CREATE_NO_WINDOW = 0x08000000
    DETACHED_PROCESS = 0x00000008
    
    # Launch main.pyw and exit immediately
    subprocess.Popen([pythonw, app_file], creationflags=CREATE_NO_WINDOW | DETACHED_PROCESS, shell=False)
    sys.exit(0)
