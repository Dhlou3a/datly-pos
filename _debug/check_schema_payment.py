import sqlite3
import os
import sys

# Add current directory to sys.path to import database
sys.path.append(r'c:\Users\amin\Desktop\Datly_Supermarket')
from database import DB_NAME

print(f"Checking DB at {DB_NAME}")
if not os.path.exists(DB_NAME):
    print(f"DB not found at {DB_NAME}")
else:
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    print("\n--- caisse table ---")
    cursor.execute("PRAGMA table_info(caisse)")
    for col in cursor.fetchall():
        print(col)
    
    print("\n--- reglements table ---")
    cursor.execute("PRAGMA table_info(reglements)")
    for col in cursor.fetchall():
        print(col)
    conn.close()
