"""
TUNISIAN LEGAL COMPLIANCE - INVOICE NUMBERING SYSTEM
Ensures sequential invoice numbering with no gaps (legally required)
"""
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
import threading

# Thread lock to prevent concurrent invoice number conflicts
_numbering_lock = threading.Lock()

class InvoiceNumberingSystem:
    """
    Manages sequential invoice numbering for Tunisian legal compliance.
    
    Features:
    - Sequential numbering per document type
    - No gaps allowed (legal requirement)
    - Yearly reset option
    - Thread-safe operations
    """
    
    # Document type prefixes
    PREFIXES = {
        "facture": "FAC",
        "facture_achat": "FACH",
        "avoir": "AV",
        "avoir_achat": "AVACH",
        "devis": "DEV",
        "bon_livraison": "BL",
        "bon_commande": "BC",
        "bon_reception": "BR"
    }
    
    def __init__(self):
        self._ensure_table_exists()
    
    def _ensure_table_exists(self):
        """Create invoice_sequences table if it doesn't exist"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoice_sequences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_type TEXT NOT NULL,
                year INTEGER NOT NULL,
                last_number INTEGER NOT NULL DEFAULT 0,
                prefix TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(doc_type, year)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def get_next_number(self, doc_type):
        """
        Get the next sequential invoice number for the given document type.
        
        Args:
            doc_type: Type of document (facture, avoir, devis, etc.)
        
        Returns:
            str: Next invoice number (e.g., "FAC-2026-001")
        
        Raises:
            ValueError: If doc_type is invalid
        """
        if doc_type not in self.PREFIXES:
            raise ValueError(f"Invalid document type: {doc_type}")
        
        with _numbering_lock:
            current_year = datetime.now().year
            prefix = self.PREFIXES[doc_type]
            
            conn = get_db_connection()
            cursor = conn.cursor()
            
            try:
                # Get or create sequence for this doc_type and year
                cursor.execute("""
                    SELECT last_number FROM invoice_sequences
                    WHERE doc_type = ? AND year = ?
                """, (doc_type, current_year))
                
                result = cursor.fetchone()
                
                if result:
                    # Increment existing sequence
                    last_number = result[0]
                    next_number = last_number + 1
                    
                    cursor.execute("""
                        UPDATE invoice_sequences
                        SET last_number = ?
                        WHERE doc_type = ? AND year = ?
                    """, (next_number, doc_type, current_year))
                else:
                    # Create new sequence for this year
                    next_number = 1
                    cursor.execute("""
                        INSERT INTO invoice_sequences (doc_type, year, last_number, prefix)
                        VALUES (?, ?, ?, ?)
                    """, (doc_type, current_year, next_number, prefix))
                
                conn.commit()
                
                # Format: PREFIX-YEAR-NUMBER (e.g., FAC-2026-001)
                invoice_number = f"{prefix}-{current_year}-{next_number:03d}"
                
                return invoice_number
                
            except Exception as e:
                conn.rollback()
                raise Exception(f"Error generating invoice number: {e}")
            finally:
                conn.close()
    
    def validate_sequence(self, doc_type):
        """
        Validate that there are no gaps in the invoice sequence.
        
        Args:
            doc_type: Type of document to validate
        
        Returns:
            dict: Validation result with status and details
        """
        current_year = datetime.now().year
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get expected last number from sequences table
            cursor.execute("""
                SELECT last_number FROM invoice_sequences
                WHERE doc_type = ? AND year = ?
            """, (doc_type, current_year))
            
            result = cursor.fetchone()
            expected_count = result[0] if result else 0
            
            # Count actual invoices in database
            # This assumes you have a table tracking all invoices
            # Adjust table name based on your schema
            table_name = "sales_documents" if "achat" not in doc_type else "purchase_documents"
            
            cursor.execute(f"""
                SELECT COUNT(*) FROM {table_name}
                WHERE doc_type = ? AND strftime('%Y', date) = ?
            """, (doc_type, str(current_year)))
            
            row_cnt = cursor.fetchone()
            actual_count = (row_cnt[0] if row_cnt else 0) or 0
            
            is_valid = (expected_count == actual_count)
            
            return {
                "valid": is_valid,
                "expected_count": expected_count,
                "actual_count": actual_count,
                "gap_count": expected_count - actual_count if expected_count > actual_count else 0
            }
            
        finally:
            conn.close()
    
    def get_current_number(self, doc_type):
        """Get the current (last used) invoice number without incrementing"""
        current_year = datetime.now().year
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT last_number, prefix FROM invoice_sequences
                WHERE doc_type = ? AND year = ?
            """, (doc_type, current_year))
            
            result = cursor.fetchone()
            
            if result:
                last_number, prefix = result
                return f"{prefix}-{current_year}-{last_number:03d}"
            else:
                return None
                
        finally:
            conn.close()
    
    def reset_sequence(self, doc_type, year=None):
        """
        Reset sequence for a document type (admin function).
        Use with caution - only for corrections.
        """
        if year is None:
            year = datetime.now().year
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE invoice_sequences
                SET last_number = 0
                WHERE doc_type = ? AND year = ?
            """, (doc_type, year))
            
            conn.commit()
            
            return True
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"Error resetting sequence: {e}")
        finally:
            conn.close()


# Convenience functions
def get_next_invoice_number(doc_type="facture"):
    """Get next invoice number (most common use case)"""
    system = InvoiceNumberingSystem()
    return system.get_next_number(doc_type)

def validate_invoice_sequence(doc_type="facture"):
    """Validate invoice sequence has no gaps"""
    system = InvoiceNumberingSystem()
    return system.validate_sequence(doc_type)


if __name__ == "__main__":
    # Test the system
    system = InvoiceNumberingSystem()
    
    print("Testing Invoice Numbering System...")
    print("-" * 50)
    
    # Test getting next numbers
    for doc_type in ["facture", "avoir", "devis"]:
        try:
            number = system.get_next_number(doc_type)
            print(f"✅ {doc_type}: {number}")
        except Exception as e:
            print(f"❌ {doc_type}: {e}")
    
    print("-" * 50)
    
    # Test validation
    validation = system.validate_sequence("facture")
    print(f"Validation: {validation}")
    
    if validation["valid"]:
        print("✅ No gaps in sequence")
    else:
        print(f"⚠️ Warning: {validation['gap_count']} gaps detected")
