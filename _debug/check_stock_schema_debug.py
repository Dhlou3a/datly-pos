import sqlite3
import os

DB_NAME = "datly.db"

def check_stock_schema():
    if not os.path.exists(DB_NAME):
        print(f"Error: Database {DB_NAME} not found.")
        return

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(stock)")
        columns = cursor.fetchall()
        print("Columns in 'stock' table:")
        for col in columns:
            print(f"- {col[1]}")
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_stock_schema()
