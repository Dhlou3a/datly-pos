import sqlite3
import os
import sys

# Add current directory to sys.path to import database
sys.path.append(r'c:\Users\amin\Desktop\Datly_Supermarket')
from database import DB_NAME, get_db_connection

conn = get_db_connection()
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
for table in cursor.fetchall():
    print(table[0])
conn.close()
