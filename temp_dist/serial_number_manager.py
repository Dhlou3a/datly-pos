"""
Serial Number (IMEI) Manager
Backend for tracking individual devices by serial number/IMEI
"""
import sqlite3
from datetime import datetime, timedelta
from database import DB_NAME

class SerialNumberManager:
    """Manage serial numbers and IMEI tracking"""
    
    @staticmethod
    def initialize_table():
        """Create serial_numbers table"""
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS serial_numbers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER,
                serial_number TEXT UNIQUE NOT NULL,
                status TEXT DEFAULT 'in_stock',
                supplier TEXT,
                purchase_date DATE,
                purchase_price REAL,
                sale_date DATE,
                sale_price REAL,
                customer_name TEXT,
                customer_phone TEXT,
                invoice_number TEXT,
                warranty_months INTEGER DEFAULT 12,
                warranty_start_date DATE,
                warranty_end_date DATE,
                warranty_notes TEXT,
                imei TEXT,
                imei2 TEXT,
                color TEXT,
                storage TEXT,
                condition TEXT DEFAULT 'new',
                depot_id INTEGER DEFAULT 1,
                shelf_location TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    @staticmethod
    def add_serial(data):
        """Add new serial number"""
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO serial_numbers (
                    product_id, serial_number, imei, imei2, color, storage, condition,
                    supplier, purchase_date, purchase_price, depot_id, shelf_location,
                    warranty_months, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get('product_id'),
                data.get('serial_number'),
                data.get('imei'),
                data.get('imei2'),
                data.get('color'),
                data.get('storage'),
                data.get('condition', 'new'),
                data.get('supplier'),
                data.get('purchase_date'),
                data.get('purchase_price'),
                data.get('depot_id', 1),
                data.get('shelf_location'),
                data.get('warranty_months', 12),
                data.get('notes')
            ))
            
            serial_id = cursor.lastrowid
            conn.commit()
            return {"success": True, "id": serial_id}
        
        except sqlite3.IntegrityError:
            return {"success": False, "error": "Ce numéro de série existe déjà!"}
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            conn.close()
    
    @staticmethod
    def get_all_serials(filters=None):
        """Get all serial numbers with optional filters"""
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        query = """
            SELECT sn.*, s.product_name, s.barcode
            FROM serial_numbers sn
            LEFT JOIN stock s ON sn.product_id = s.id
            WHERE 1=1
        """
        params = []
        
        if filters:
            if filters.get('status'):
                query += " AND sn.status = ?"
                params.append(filters['status'])
            
            if filters.get('depot_id'):
                query += " AND sn.depot_id = ?"
                params.append(filters['depot_id'])
            
            if filters.get('search'):
                query += " AND (sn.serial_number LIKE ? OR sn.imei LIKE ? OR sn.customer_name LIKE ?)"
                search = f"%{filters['search']}%"
                params.extend([search, search, search])
        
        query += " ORDER BY sn.created_at DESC"
        
        cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return results
    
    @staticmethod
    def mark_as_sold(serial_id, sale_data):
        """Mark serial number as sold"""
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        warranty_start = sale_data.get('sale_date', datetime.now().strftime('%Y-%m-%d'))
        warranty_months = sale_data.get('warranty_months', 12)
        warranty_end = (datetime.strptime(warranty_start, '%Y-%m-%d') + 
                       timedelta(days=warranty_months * 30)).strftime('%Y-%m-%d')
        
        cursor.execute("""
            UPDATE serial_numbers
            SET status = 'sold',
                sale_date = ?,
                sale_price = ?,
                customer_name = ?,
                customer_phone = ?,
                invoice_number = ?,
                warranty_start_date = ?,
                warranty_end_date = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            warranty_start,
            sale_data.get('sale_price'),
            sale_data.get('customer_name'),
            sale_data.get('customer_phone'),
            sale_data.get('invoice_number'),
            warranty_start,
            warranty_end,
            serial_id
        ))
        
        conn.commit()
        conn.close()
        return {"success": True}
    
    @staticmethod
    def get_statistics():
        """Get serial number statistics"""
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        stats = {}
        
        cursor.execute("SELECT status, COUNT(*) FROM serial_numbers GROUP BY status")
        for status, count in cursor.fetchall():
            stats[status] = count
        
        cursor.execute("""
            SELECT COUNT(*) FROM serial_numbers
            WHERE status = 'sold'
            AND warranty_end_date <= date('now', '+30 days')
            AND warranty_end_date >= date('now')
        """)
        stats['warranty_expiring'] = cursor.fetchone()[0]
        
        conn.close()
        return stats

# Initialize table on import
SerialNumberManager.initialize_table()
