
import sqlite3
import os

appdata = os.getenv('APPDATA')
db_path = os.path.join(appdata, 'Datly_Supermarket', 'datly.db')

if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT DISTINCT status FROM caisse")
        rows = cursor.fetchall()
        print("Caisse Statuses:", rows)
    except Exception as e:
        print("Error:", e)
    finally:
        conn.close()
else:
    print("DB not found at", db_path)
