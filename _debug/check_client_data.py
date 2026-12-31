import sqlite3

# Check backend database
conn = sqlite3.connect('backend_server/saas_master.db')
cursor = conn.cursor()

# List tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tables in backend DB:", [t[0] for t in tables])

# Try to get client data from ClientLicense table
try:
    cursor.execute("SELECT client_name, email, phone, address, agency_address, pending_password, license_key FROM ClientLicense")
    rows = cursor.fetchall()
    print("\nClients in backend DB:")
    for r in rows:
        print(f"  Nom: {r[0]}")
        print(f"  Email: {r[1]}")
        print(f"  Tel: {r[2]}")
        print(f"  Adresse: {r[3]}")
        print(f"  Agence: {r[4]}")
        print(f"  Password: {r[5]}")
        print(f"  License: {r[6]}")
        print("  ---")
except Exception as e:
    print(f"Error: {e}")

conn.close()
