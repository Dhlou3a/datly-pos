
import sqlite3
import os

try:
    if os.path.exists("datly.db"):
        conn = sqlite3.connect("datly.db")
        c = conn.cursor()
        c.execute("DROP TABLE IF EXISTS fournisseurs")
        c.execute("DROP TABLE IF EXISTS fournisseurs_old")
        conn.commit()
        conn.close()
        print("✅ DB Fixed: Dropped fournisseurs tables.")
    else:
        print("ℹ️ DB not found, skipping fix.")
except Exception as e:
    print(f"❌ Error fixing DB: {e}")
