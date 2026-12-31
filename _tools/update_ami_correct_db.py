import sqlite3
import os

# Connect to the CORRECT backend database
db_path = "backend_server/instance/saas_master.db"

# Create instance directory if it doesn't exist
os.makedirs("backend_server/instance", exist_ok=True)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Check what tables exist
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print(f"Tables in {db_path}: {[t[0] for t in tables]}")

# Create ClientLicense table if it doesn't exist
cursor.execute("""
    CREATE TABLE IF NOT EXISTS ClientLicense (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_name TEXT NOT NULL,
        license_key TEXT UNIQUE NOT NULL,
        is_active INTEGER DEFAULT 1,
        last_sync TEXT,
        address TEXT,
        phone TEXT,
        recovery_code TEXT,
        pending_password TEXT,
        is_trial INTEGER DEFAULT 0,
        expiry_date TEXT,
        email TEXT,
        agency_address TEXT
    )
""")

# New credentials for ami account
new_username = "ami_user"
new_password = "Ami2026!"
new_email = "ami@datly.com"
license_key = "1BE3-015A-1AF7-D9D7"

# Check if account exists
cursor.execute("SELECT id, client_name FROM ClientLicense WHERE license_key = ?", (license_key,))
existing = cursor.fetchone()

if existing:
    print(f"\nUpdating existing account (ID: {existing[0]}, Name: {existing[1]})...")
    cursor.execute("""
        UPDATE ClientLicense 
        SET client_name = ?, pending_password = ?, email = ?
        WHERE license_key = ?
    """, (new_username, new_password, new_email, license_key))
    print("✅ Account updated!")
else:
    print("\nCreating new ami account...")
    cursor.execute("""
        INSERT INTO ClientLicense (client_name, license_key, pending_password, email, is_active)
        VALUES (?, ?, ?, ?, 1)
    """, (new_username, license_key, new_password, new_email))
    print("✅ Account created!")

conn.commit()

# Verify the update
cursor.execute("SELECT id, client_name, email, pending_password, license_key FROM ClientLicense WHERE license_key = ?", (license_key,))
result = cursor.fetchone()

if result:
    print("\n📋 Account Details:")
    print(f"   ID: {result[0]}")
    print(f"   Username: {result[1]}")
    print(f"   Email: {result[2]}")
    print(f"   Password: {result[3]}")
    print(f"   License Key: {result[4]}")
else:
    print("\n❌ Failed to create/update account")

conn.close()
print(f"\n✅ Database updated: {db_path}")
