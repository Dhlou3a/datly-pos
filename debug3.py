import sqlite3
from database import DB_NAME, get_db_connection

conn = get_db_connection()
c = conn.cursor()
c.execute("PRAGMA table_info(purchase_documents)")
print([col[1] for col in c.fetchall()])
