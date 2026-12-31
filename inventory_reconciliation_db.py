# ============================================
# INVENTORY RECONCILIATION FUNCTIONS
# ============================================

import sqlite3
from database import DB_NAME, get_db_connection


def _ensure_reconciliation_table(conn):
    """Ensure the inventory_reconciliation table exists."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS inventory_reconciliation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article_id INTEGER NOT NULL,
            system_quantity REAL DEFAULT 0,
            action_taken TEXT NOT NULL,
            actual_quantity REAL,
            notes TEXT,
            reconciled_by TEXT,
            reconciled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


def get_missing_inventory_articles(inventory_id=None):
    """Get articles not counted in a specific inventory"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # For now, get all active articles
        # In future, compare with actual inventory count
        cursor.execute("""
            SELECT 
                id, code_article, product_name, barcode,
                quantity, category, last_inventory_date,
                inventory_status
            FROM stock
            WHERE inventory_status = 'active' OR inventory_status IS NULL
            ORDER BY product_name
        """)
        
        return cursor.fetchall()
    except Exception as e:
        print(f"Error getting missing articles: {e}")
        return []
    finally:
        if conn:
            conn.close()


def reconcile_article(article_id, action, actual_quantity=None, notes=None, user="admin"):
    """Record reconciliation action for an article"""
    conn = None
    try:
        conn = get_db_connection()
        _ensure_reconciliation_table(conn)
        cursor = conn.cursor()
        
        # Get current system quantity
        cursor.execute("SELECT quantity FROM stock WHERE id = ?", (article_id,))
        result = cursor.fetchone()
        system_quantity = result[0] if result else 0
        
        # Insert reconciliation record
        cursor.execute("""
            INSERT INTO inventory_reconciliation 
            (article_id, system_quantity, action_taken, actual_quantity, notes, reconciled_by, reconciled_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
        """, (article_id, system_quantity, action, actual_quantity, notes, user))
        
        # Update stock quantity if action is 'counted' or 'zero'
        if action == 'counted' and actual_quantity is not None:
            cursor.execute("""
                UPDATE stock 
                SET quantity = ?, last_inventory_date = datetime('now')
                WHERE id = ?
            """, (actual_quantity, article_id))
        elif action == 'zero':
            cursor.execute("""
                UPDATE stock 
                SET quantity = 0, last_inventory_date = datetime('now'), inventory_status = 'zero'
                WHERE id = ?
            """, (article_id,))
        
        conn.commit()
        return True
    except Exception as e:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        print(f"Error reconciling article: {e}")
        return False
    finally:
        if conn:
            conn.close()


def get_inventory_statistics():
    """Calculate inventory statistics"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Total articles
        cursor.execute("SELECT COUNT(*) FROM stock WHERE inventory_status = 'active' OR inventory_status IS NULL")
        total = cursor.fetchone()[0]
        
        # Articles with recent inventory date (last 30 days)
        cursor.execute("""
            SELECT COUNT(*) FROM stock 
            WHERE last_inventory_date >= datetime('now', '-30 days')
        """)
        counted = cursor.fetchone()[0]
        
        # Missing (not counted)
        missing = total - counted
        
        # Variance percentage
        variance = (missing / total * 100) if total > 0 else 0
        
        return {
            'total': total,
            'counted': counted,
            'missing': missing,
            'variance': round(variance, 2)
        }
    except Exception as e:
        print(f"Error calculating statistics: {e}")
        return {'total': 0, 'counted': 0, 'missing': 0, 'variance': 0}
    finally:
        if conn:
            conn.close()


def get_reconciliation_history(article_id=None, limit=100):
    """Get reconciliation history"""
    conn = None
    try:
        conn = get_db_connection()
        _ensure_reconciliation_table(conn)
        cursor = conn.cursor()
        
        if article_id:
            cursor.execute("""
                SELECT r.*, s.product_name, s.code_article
                FROM inventory_reconciliation r
                JOIN stock s ON r.article_id = s.id
                WHERE r.article_id = ?
                ORDER BY r.reconciled_at DESC
                LIMIT ?
            """, (article_id, limit))
        else:
            cursor.execute("""
                SELECT r.*, s.product_name, s.code_article
                FROM inventory_reconciliation r
                JOIN stock s ON r.article_id = s.id
                ORDER BY r.reconciled_at DESC
                LIMIT ?
            """, (limit,))
        
        return cursor.fetchall()
    except Exception as e:
        print(f"Error getting reconciliation history: {e}")
        return []
    finally:
        if conn:
            conn.close()
