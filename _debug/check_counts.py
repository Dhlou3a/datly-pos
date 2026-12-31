import sqlite3
DB_NAME = "datly.db"
conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

def check_table(table):
    try:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"Table '{table}' has {count} rows.")
    except Exception as e:
        print(f"Table '{table}' error: {e}")

check_table("clients")
check_table("clients_complete")
conn.close()
