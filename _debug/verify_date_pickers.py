import sys
import os
import tkinter as tk

# Add project root to path
sys.path.append(os.getcwd())

def verify_imports():
    print("Verifying imports for Date Picker standardization...")
    
    try:
        import tkcalendar
        print("✅ tkcalendar imported successfully.")
    except ImportError:
        print("❌ tkcalendar NOT installed.")
        return

    modules_to_check = [
        "gestion_cheques",
        "daily_journal_view",
        "legacy_dashboard_view",
        "inventory",
        "stock_loss_gui",
        "promotions_management",
        "sales_archive_view",
        "purchase_order_gui",
        "profit_loss_view",
        "stock_movements_report_gui"
    ]

    # Initialize Tkinter root (needed for some widget instantiations if they happen at module level, though usually they are in classes)
    root = tk.Tk()
    
    for mod_name in modules_to_check:
        try:
            timestamp_start = os.times()
            __import__(mod_name)
            print(f"✅ Module '{mod_name}' imported successfully.")
        except Exception as e:
            print(f"❌ Failed to import '{mod_name}': {e}")
            
    print("Verification complete.")

if __name__ == "__main__":
    verify_imports()
