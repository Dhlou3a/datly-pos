
import sys
import os
import traceback

# Add current directory to path
sys.path.append(os.getcwd())

print("Attempting to import gestion_achats...")
try:
    import gestion_achats
    print("SUCCESS: gestion_achats imported successfully.")
except Exception:
    print("FAILURE: Could not import gestion_achats.")
    traceback.print_exc()
