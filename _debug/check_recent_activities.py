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

DB_NAME = get_db_path()

def check_activities():
    if not os.path.exists(DB_NAME):
        print(f"Database not found at {DB_NAME}")
        return
        
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT timestamp, action, details FROM pending_activities ORDER BY timestamp DESC LIMIT 5")
        rows = cursor.fetchall()
        for row in rows:
            print(f"{row[0]}: {row[1]} - {row[2]}")
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_activities()
