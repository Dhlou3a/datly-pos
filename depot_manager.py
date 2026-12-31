"""
Depot Manager - Multi-Depot Support for Datly
Handles depot creation, management, and license generation
"""
import sqlite3
import random
import string
from datetime import datetime, timedelta
from database import DB_NAME, get_db_connection

class DepotManager:
    """Manage multiple depots for multi-location businesses"""
    
    @staticmethod
    def initialize_depot_table():
        """Create depots table if it doesn't exist"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS depots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                client_name TEXT,
                client_contact TEXT,
                license_key TEXT UNIQUE,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                max_users INTEGER DEFAULT 5,
                notes TEXT
            )
        """)
        
        # Create default depot if none exists
        cursor.execute("SELECT COUNT(*) FROM depots")
        if cursor.fetchone()[0] == 0:
            default_license = DepotManager.generate_license_key(1)
            cursor.execute("""
                INSERT INTO depots (id, name, client_name, license_key, status, expires_at)
                VALUES (1, 'Dépôt Principal', 'Default Client', ?, 'active', ?)
            """, (default_license, (datetime.now() + timedelta(days=365)).isoformat()))
        
        conn.commit()
        conn.close()
    
    @staticmethod
    def generate_license_key(depot_id):
        """Generate unique license key for depot"""
        random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        return f"DATLY-{depot_id:03d}-{random_part}"
    
    @staticmethod
    def create_depot(name, client_name, client_contact, duration_days=365, max_users=5, notes=""):
        """Create a new depot"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Insert depot
            cursor.execute("""
                INSERT INTO depots (name, client_name, client_contact, status, expires_at, max_users, notes)
                VALUES (?, ?, ?, 'active', ?, ?, ?)
            """, (name, client_name, client_contact, 
                  (datetime.now() + timedelta(days=duration_days)).isoformat(),
                  max_users, notes))
            
            depot_id = cursor.lastrowid
            
            # Generate and update license key
            license_key = DepotManager.generate_license_key(depot_id)
            cursor.execute("UPDATE depots SET license_key = ? WHERE id = ?", (license_key, depot_id))
            
            conn.commit()
            return {"success": True, "depot_id": depot_id, "license_key": license_key}
        
        except sqlite3.IntegrityError as e:
            return {"success": False, "error": f"Depot name already exists: {str(e)}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            conn.close()
    
    @staticmethod
    def get_all_depots():
        """Get list of all depots"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, name, client_name, client_contact, license_key, 
                   status, created_at, expires_at, max_users, notes
            FROM depots
            ORDER BY id
        """)
        
        columns = ['id', 'name', 'client_name', 'client_contact', 'license_key', 
                   'status', 'created_at', 'expires_at', 'max_users', 'notes']
        depots = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return depots
    
    @staticmethod
    def get_depot_by_id(depot_id):
        """Get depot by ID"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, name, client_name, client_contact, license_key, 
                   status, created_at, expires_at, max_users, notes
            FROM depots WHERE id = ?
        """, (depot_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            columns = ['id', 'name', 'client_name', 'client_contact', 'license_key', 
                       'status', 'created_at', 'expires_at', 'max_users', 'notes']
            return dict(zip(columns, row))
        return None
    
    @staticmethod
    def update_depot(depot_id, **kwargs):
        """Update depot information"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        allowed_fields = ['name', 'client_name', 'client_contact', 'status', 'expires_at', 'max_users', 'notes']
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not updates:
            conn.close()
            return {"success": False, "error": "No valid fields to update"}
        
        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [depot_id]
        
        try:
            cursor.execute(f"UPDATE depots SET {set_clause} WHERE id = ?", values)
            conn.commit()
            return {"success": True}
        except Exception as e:
            conn.rollback()
            return {"success": False, "error": str(e)}
        finally:
            conn.close()
    
    @staticmethod
    def delete_depot(depot_id):
        """Delete a depot (soft delete by setting status to 'deleted')"""
        if depot_id == 1:
            return {"success": False, "error": "Cannot delete default depot"}
        
        return DepotManager.update_depot(depot_id, status='deleted')
    
    @staticmethod
    def validate_license(license_key):
        """Validate license key and return depot info"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, name, status, expires_at
            FROM depots WHERE license_key = ?
        """, (license_key,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return {"valid": False, "error": "Invalid license key"}
        
        depot_id, name, status, expires_at = row
        
        if status != 'active':
            return {"valid": False, "error": f"License is {status}"}
        
        if expires_at and datetime.fromisoformat(expires_at) < datetime.now():
            return {"valid": False, "error": "License expired"}
        
        return {"valid": True, "depot_id": depot_id, "depot_name": name}

# Initialize depot table on import
DepotManager.initialize_depot_table()
