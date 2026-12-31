import sqlite3
import os

def get_clients():
    db_path = r"c:\Users\amin\Desktop\Datly\backend_server\instance\saas_master.db"
    if not os.path.exists(db_path):
        print(f"Database not found at: {db_path}")
        return

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='ClientLicense'")
        if not cursor.fetchone():
            print("Table 'ClientLicense' not found in database.")
            return

        cursor.execute("SELECT id, client_name, license_key, is_active, last_sync, email, phone, is_trial, expiry_date FROM ClientLicense")
        clients = cursor.fetchall()
        
        if not clients:
            print("No clients found in saas_master.db.")
        else:
            print(f"\n{'ID':<5} | {'Client Name':<20} | {'License Key':<40} | {'Type':<10} | {'Status':<10}")
            print("-" * 110)
            for client in clients:
                status = "Active" if client[3] else "Inactive"
                ltype = "Trial" if client[7] else "Full"
                print(f"{client[0]:<5} | {client[1]:<20} | {client[2]:<40} | {ltype:<10} | {status:<10}")
        
        conn.close()
    except Exception as e:
        print(f"Error querying database: {e}")

if __name__ == "__main__":
    get_clients()
