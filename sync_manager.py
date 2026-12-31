
import os
import tempfile
import requests
import sqlite3
import threading
import time
import json
from datetime import datetime, timedelta
from database import DB_NAME, get_hardware_id, get_license_info, get_db_connection
from activity_logger import get_unsynced_activities, mark_activities_synced

SERVER_URL = os.environ.get("DATLY_SERVER_URL", "https://api.datly.local")

class SyncManager:
    def __init__(self):
        self.stop_event = threading.Event()
        self.interval = 60 # Sync every 60 seconds (for testing, normally 1 hour)
        self.hardware_id = get_hardware_id()
        self.license_key = self._get_license_key()

    def _get_license_key(self):
        info = get_license_info()
        return info['license_key'] if info else None

    def start(self):
        """Start the background sync thread"""
        if not self.license_key:
            print("SyncManager: No active license found. Sync disabled.")
            return
            
        thread = threading.Thread(target=self._run_loop, daemon=True)
        thread.start()
        print("✅ SyncManager started in background.")

    def stop(self):
        self.stop_event.set()

    def _run_loop(self):
        while not self.stop_event.is_set():
            try:
                self.verify_license_with_server()
                self.sync_sales_data()
                self.sync_activities()
                self.sync_remote_config()
                self.check_and_upload_backup()
            except Exception as e:
                print(f"SyncManager Error: {e}")
            
            # Sleep for interval or until stopped
            if self.stop_event.wait(self.interval):
                break

    def verify_license_with_server(self):
        """Check if license is still valid on server"""
        try:
            payload = {
                "license_key": self.license_key,
                "hardware_id": self.hardware_id
            }
            response = requests.post(f"{SERVER_URL}/api/verify_license", json=payload, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if not data.get("valid"):
                    print(f"⚠️ LICENSE INVALIDATED BY SERVER: {data.get('message')}")
                    conn = None
                    try:
                        conn = get_db_connection()
                        conn.execute("UPDATE license SET activated = 0")
                        conn.commit()
                    except Exception as db_err:
                        print(f"SyncManager: Failed to deactivate local license: {db_err}")
                    finally:
                        if conn:
                            conn.close()
            else:
                print(f"SyncManager: Server verification failed ({response.status_code})")
                
        except requests.RequestException:
            print("SyncManager: Could not reach server (Offline mode active).")

    def sync_sales_data(self):
        """Push unsynced sales data to server"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Aggregate daily sales not yet synced (Mock logic: just send last 7 days for now)
        # In a real app, you'd mark 'synced' in a column.
        # Here we just calculate aggregate stats.
        
        cursor.execute("""
            SELECT substr(date, 1, 10) as day, COALESCE(SUM(total_ttc), 0) as revenue, COUNT(id) as count
            FROM sales_documents
            WHERE status IN ('Validé', 'Payé') AND date >= date('now', '-7 days')
            GROUP BY day
        """)
        
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return

        sales_payload = [
            {"date": row[0], "total": row[1], "count": row[2]} 
            for row in rows
        ]
        
        try:
            payload = {
                "license_key": self.license_key,
                "sales": sales_payload
            }
            requests.post(f"{SERVER_URL}/api/sync_stats", json=payload, timeout=5)
            # print(f"SyncManager: Pushed {len(rows)} days of sales stats.")
        except Exception:
            pass

    def sync_activities(self):
        """Push pending activity logs to server"""
        pending = get_unsynced_activities()
        if not pending:
            return
            
        payload_activities = []
        ids = []
        for p in pending:
            ids.append(p[0])
            payload_activities.append({
                "timestamp": p[1],
                "action": p[2],
                "details": p[3]
            })
            
        try:
            payload = {
                "license_key": self.license_key,
                "activities": payload_activities
            }
            response = requests.post(f"{SERVER_URL}/api/sync_activity", json=payload, timeout=5)
            if response.status_code == 200:
                mark_activities_synced(ids)
        except Exception:
            pass

    def sync_remote_config(self):
        """Check for remote config (remote code execution disabled for security)"""
        try:
            payload = {"license_key": self.license_key}
            response = requests.post(f"{SERVER_URL}/api/get_config", json=payload, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                patch_script = data.get('patch_script')
                
                if patch_script:
                    print("⚠️ SyncManager: Remote script execution (patch_script) rejected for security.")
        except Exception as e:
            print(f"SyncManager: Remote config error: {e}")

    def check_and_upload_backup(self):
        """Upload database backup occasionally (e.g., once a day)"""
        if not str(SERVER_URL).lower().startswith("https://"):
            print("⚠️ SyncManager: Refusing to upload database backup over non-HTTPS URL.")
            return

        # For simplicity, check if we've uploaded today
        last_backup_file = ".last_backup_upload"
        now = datetime.now()
        
        if os.path.exists(last_backup_file):
            with open(last_backup_file, 'r') as f:
                last_upload = datetime.fromisoformat(f.read().strip())
                if now - last_upload < timedelta(days=1):
                    return # Already uploaded today
        
        tmp_path = None
        src_conn = None
        dst_conn = None
        try:
            fd, tmp_path = tempfile.mkstemp(prefix="datly_sync_backup_", suffix=".db")
            os.close(fd)
            src_conn = get_db_connection()
            dst_conn = sqlite3.connect(tmp_path)
            src_conn.backup(dst_conn)
            dst_conn.close()
            dst_conn = None
            src_conn.close()
            src_conn = None

            with open(tmp_path, 'rb') as f:
                files = {'backup': (os.path.basename(DB_NAME), f, 'application/octet-stream')}
                data = {'license_key': self.license_key}
                response = requests.post(f"{SERVER_URL}/api/upload_backup", data=data, files=files, timeout=30)
                
                if response.status_code == 200:
                    with open(last_backup_file, 'w') as f:
                        f.write(now.isoformat())
                    print("✅ SyncManager: Database backup uploaded successfully.")
        except Exception as e:
            print(f"SyncManager: Backup upload failed: {e}")
        finally:
            if dst_conn:
                dst_conn.close()
            if src_conn:
                src_conn.close()
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
