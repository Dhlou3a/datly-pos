import tkinter as tk
from database import init_db
from main_app import MainApp
from sync_manager import SyncManager
import traceback
import time

def debug_blank():
    print("DEBUG: Starting debug_blank...")
    try:
        # 1. Initialize DB
        init_db()
        print("DEBUG: DB Initialized.")

        # 2. Start SyncManager (Suspect #1)
        print("DEBUG: Starting SyncManager...")
        try:
            sync_manager = SyncManager()
            sync_manager.start()
            print("DEBUG: SyncManager started.")
        except Exception as e:
            print(f"DEBUG: SyncManager failed: {e}")

        # 3. Create Root
        root = tk.Tk()
        root.state('zoomed')
        root.title("Debug Blank Screen")
        
        # 4. Initialize MainApp
        print("DEBUG: Initializing MainApp...")
        app = MainApp(root, role='owner')
        print("DEBUG: MainApp initialized.")
        
        # 5. Start Mainloop
        print("DEBUG: Starting mainloop... (Window should appear now)")
        root.after(5000, lambda: print("DEBUG: 5 seconds passed, UI should be responsive."))
        root.after(10000, root.destroy)
        root.mainloop()
        print("DEBUG: Mainloop finished.")
        
    except Exception:
        print("CRASH DETECTED!")
        traceback.print_exc()

if __name__ == "__main__":
    debug_blank()
