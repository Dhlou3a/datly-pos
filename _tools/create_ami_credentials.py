import sqlite3

# Connect to backend database
conn = sqlite3.connect('backend_server/saas_master.db')
cursor = conn.cursor()

# First, let's see what tables exist
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print(f"Tables in database: {[t[0] for t in tables]}")

# If ClientLicense table exists, update it
# If not, we'll create it
table_exists = any(t[0] == 'ClientLicense' for t in tables)

if not table_exists:
    print("\nCreating ClientLicense table...")
    cursor.execute("""
        CREATE TABLE ClientLicense (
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
    print("Table created!")

# Now add/update the ami account with new credentials
new_username = "ami_user"
new_password = "Ami2026!"
license_key = "1BE3-015A-1AF7-D9D7"  # From the screenshot

# Check if account exists
cursor.execute("SELECT id FROM ClientLicense WHERE license_key = ?", (license_key,))
existing = cursor.fetchone()

if existing:
    print(f"\nUpdating existing ami account (ID: {existing[0]})...")
    cursor.execute("""
        UPDATE ClientLicense 
        SET client_name = ?, pending_password = ?, email = ?
        WHERE license_key = ?
    """, (new_username, new_password, "ami@datly.com", license_key))
else:
    print("\nCreating new ami account...")
    cursor.execute("""
        INSERT INTO ClientLicense (client_name, license_key, pending_password, email, is_active)
        VALUES (?, ?, ?, ?, 1)
    """, (new_username, license_key, new_password, "ami@datly.com"))

conn.commit()

# Verify the update
cursor.execute("SELECT client_name, email, pending_password, license_key FROM ClientLicense WHERE license_key = ?", (license_key,))
result = cursor.fetchone()

if result:
    print("\n✅ Account successfully created/updated!")
    print(f"   Username: {result[0]}")
    print(f"   Email: {result[1]}")
    print(f"   Password: {result[2]}")
    print(f"   License Key: {result[3]}")
else:
    print("\n❌ Failed to create/update account")

conn.close()
