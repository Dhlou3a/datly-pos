import sqlite3
import os

def get_db_path():
    import platform
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        db_dir = os.path.join(appdata, 'Datly')
    else:
        home = os.path.expanduser('~')
        db_dir = os.path.join(home, '.datly')
    return os.path.join(db_dir, 'datly.db')

DB_NAME = get_db_path()

def check_stock_schema():
    print(f"Checking database at: {DB_NAME}")
    if not os.path.exists(DB_NAME):
        print(f"Error: Database file not found.")
        return

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(stock)")
        columns = cursor.fetchall()
        print("\nColumns in 'stock' table:")
        for col in columns:
            print(f"- {col[1]} ({col[2]})")
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_stock_schema()
