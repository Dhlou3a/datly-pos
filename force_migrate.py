import sqlite3
import os
import platform

def get_db_path():
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly_Supermarket')
    else:
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    return os.path.join(db_dir, 'datly.db')

db_path = get_db_path()
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE stock ADD COLUMN expiry_date TEXT")
    print("Added expiry_date to stock")
except Exception as e:
    print(f"Stock: {e}")

try:
    cursor.execute("ALTER TABLE warranties ADD COLUMN expiry_date TEXT")
    print("Added expiry_date to warranties")
except Exception as e:
    print(f"Warranties: {e}")

conn.commit()
conn.close()
print("Migration done.")
