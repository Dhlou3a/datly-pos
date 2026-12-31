import sqlite3
from datetime import datetime
from database import DB_NAME, get_db_connection

def log_activity(action, details=""):
    """Log an activity locally to be synced to the master server later"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Create table if not exists (in case it wasn't created during init_db)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pending_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                action TEXT,
                details TEXT,
                synced INTEGER DEFAULT 0
            )
        """)
        
        cursor.execute("""
            INSERT INTO pending_activities (timestamp, action, details)
            VALUES (?, ?, ?)
        """, (datetime.now().isoformat(), action, details))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error logging activity: {e}")

def get_unsynced_activities():
    """Retrieve all activities that haven't been synced yet"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, timestamp, action, details FROM pending_activities WHERE synced = 0")
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception:
        return []

def mark_activities_synced(ids):
    """Mark a list of activity IDs as synced"""
    if not ids: return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        # Use simple string formatting since we control the IDs list (it's from our own query)
        placeholders = ','.join(['?'] * len(ids))
        cursor.execute(f"UPDATE pending_activities SET synced = 1 WHERE id IN ({placeholders})", ids)
        # Optional: Delete synced activities older than 7 days to keep DB small
        cursor.execute("DELETE FROM pending_activities WHERE synced = 1 AND timestamp < date('now', '-7 days')")
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error marking activities: {e}")
