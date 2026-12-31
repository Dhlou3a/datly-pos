import sqlite3
import sys
sys.path.append(r'c:\Users\amin\Desktop\Datly_Supermarket')
from database import DB_NAME

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()
cursor.execute("SELECT id, date, description, amount, type FROM caisse WHERE description LIKE '%R_DUCTION%' OR description LIKE '%remise%' OR payment_method = 'RÉDUCTION'")
for row in cursor.fetchall():
    print("caisse:", row)

cursor.execute("SELECT id, date, amount, mode, doc_id FROM reglements WHERE mode = 'RÉDUCTION' OR mode = 'R_DUCTION'")
for row in cursor.fetchall():
    print("reglements:", row)

cursor.execute("SELECT doc_id, amount FROM payment_allocations ORDER BY id DESC LIMIT 5")
for row in cursor.fetchall():
    print("alloc:", row)

conn.close()
