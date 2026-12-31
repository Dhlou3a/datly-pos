"""
TUNISIAN COMPLIANCE - INTEGRATION HELPER
Provides easy-to-use functions to integrate all compliance features
"""
from invoice_numbering import InvoiceNumberingSystem, get_next_invoice_number
from rs_certificate_generator import RSCertificateGenerator, generate_rs_certificate
import sqlite3
from database import DB_NAME, get_db_connection

class TunisianComplianceHelper:
    """
    Helper class to easily integrate all Tunisian compliance features.
    
    Use this in your invoice GUIs to ensure legal compliance.
    """
    
    def __init__(self):
        self.numbering = InvoiceNumberingSystem()
        self.rs_generator = RSCertificateGenerator()
    
    def get_client_type(self, client_name=None, client_id=None):
        """
        Get client type (B2B or B2C) from database.
        
        Args:
            client_name: Client name (will search in clients table)
            client_id: Client ID (direct lookup)
        
        Returns:
            str: "B2B" or "B2C" (defaults to "B2B" for safety)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            if client_id:
                cursor.execute("SELECT client_type FROM clients WHERE id = ?", (client_id,))
            elif client_name:
                cursor.execute("SELECT client_type FROM clients WHERE nom = ?", (client_name,))
            else:
                return "B2B"  # Default to B2B for safety
            
            result = cursor.fetchone()
            return result[0] if result and result[0] else "B2B"
            
        except Exception:
            return "B2B"  # Default to B2B if any error
        finally:
            conn.close()
    
    def get_supplier_type(self, supplier_name=None, supplier_id=None):
        """
        Get supplier type (B2B or B2C) from database.
        
        Args:
            supplier_name: Supplier name
            supplier_id: Supplier ID
        
        Returns:
            str: "B2B" or "B2C" (defaults to "B2B")
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            if supplier_id:
                cursor.execute("SELECT client_type FROM fournisseurs WHERE id = ?", (supplier_id,))
            elif supplier_name:
                cursor.execute("SELECT client_type FROM fournisseurs WHERE raison_sociale = ?", (supplier_name,))
            else:
                return "B2B"
            
            result = cursor.fetchone()
            return result[0] if result and result[0] else "B2B"
            
        except Exception:
            return "B2B"
        finally:
            conn.close()
    
    def create_invoice_with_compliance(self, doc_type, invoice_data):
        """
        Create an invoice with full Tunisian compliance.
        
        This function:
        1. Gets sequential invoice number (no gaps)
        2. Determines client type (B2B/B2C)
        3. Applies timbre automatically for B2B
        4. Generates R.S. certificate if applicable
        
        Args:
            doc_type: "facture", "facture_achat", "avoir", etc.
            invoice_data: dict with:
                - client_name or supplier_name
                - lines: list of invoice lines
                - apply_fodec: bool
                - rs_rate: float (0.0 to 0.15)
        
        Returns:
            dict with:
                - invoice_number: str
                - client_type: str
                - totals: dict (from TunisianTaxCalculator)
                - rs_certificate_number: str (if R.S. applied)
        """
        # 1. Get next invoice number
        invoice_number = self.numbering.get_next_number(doc_type)
        
        # 2. Determine client type
        if 'client_name' in invoice_data:
            client_type = self.get_client_type(client_name=invoice_data['client_name'])
            partner_name = invoice_data['client_name']
        elif 'supplier_name' in invoice_data:
            client_type = self.get_supplier_type(supplier_name=invoice_data['supplier_name'])
            partner_name = invoice_data['supplier_name']
        else:
            client_type = "B2B"
            partner_name = "Unknown"
        
        # 3. Calculate totals (timbre auto-applied for B2B)
        from tunisian_business_logic import TunisianTaxCalculator
        
        totals = TunisianTaxCalculator.calculate_invoice_totals(
            invoice_data['lines'],
            apply_fodec=invoice_data.get('apply_fodec', False),
            retenue_rate=invoice_data.get('rs_rate', 0.0),
            client_type=client_type
        )
        
        # 4. Generate R.S. certificate if applicable
        rs_certificate_number = None
        if totals['retenue'] > 0:
            cert_data = {
                'invoice_number': invoice_number,
                'invoice_id': invoice_data.get('invoice_id'),
                'supplier_name': partner_name,
                'supplier_mf': invoice_data.get('supplier_mf', ''),
                'rs_amount': totals['retenue'],
                'rs_rate': invoice_data.get('rs_rate', 0.0),
                'base_amount': totals['total_ttc']
            }
            rs_certificate_number = self.rs_generator.generate_certificate(cert_data)
        
        return {
            'invoice_number': invoice_number,
            'client_type': client_type,
            'totals': totals,
            'rs_certificate_number': rs_certificate_number,
            'timbre_applied': totals.get('timbre_applied', False)
        }
    
    def validate_all_sequences(self):
        """
        Validate all invoice sequences for gaps.
        
        Returns:
            dict: Validation results for all document types
        """
        results = {}
        
        for doc_type in InvoiceNumberingSystem.PREFIXES.keys():
            validation = self.numbering.validate_sequence(doc_type)
            results[doc_type] = validation
        
        return results


# Convenience functions for quick integration

def create_compliant_invoice(doc_type, invoice_data):
    """
    Quick function to create a compliant invoice.
    
    Example:
        result = create_compliant_invoice("facture", {
            'client_name': 'Client ABC',
            'lines': [
                {'quantity': 10, 'price_ht': 100, 'tva_rate': '19%'}
            ],
            'apply_fodec': False,
            'rs_rate': 0.015
        })
        
        print(f"Invoice: {result['invoice_number']}")
        print(f"Total TTC: {result['totals']['total_ttc']}")
        if result['rs_certificate_number']:
            print(f"R.S. Certificate: {result['rs_certificate_number']}")
    """
    helper = TunisianComplianceHelper()
    return helper.create_invoice_with_compliance(doc_type, invoice_data)


def get_next_compliant_number(doc_type="facture"):
    """Get next sequential invoice number"""
    return get_next_invoice_number(doc_type)


def check_compliance_status():
    """
    Check overall compliance status.
    
    Returns:
        dict: Status of all compliance features
    """
    helper = TunisianComplianceHelper()
    
    # Check sequences
    sequences = helper.validate_all_sequences()
    
    # Check if tables exist
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='invoice_sequences'")
    has_sequences = cursor.fetchone() is not None
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='rs_certificates'")
    has_certificates = cursor.fetchone() is not None
    
    cursor.execute("PRAGMA table_info(clients)")
    client_cols = [col[1] for col in cursor.fetchall()]
    has_client_type = 'client_type' in client_cols
    
    conn.close()
    
    return {
        'sequential_numbering': has_sequences,
        'rs_certificates': has_certificates,
        'client_type_tracking': has_client_type,
        'sequence_validation': sequences,
        'all_compliant': has_sequences and has_certificates and has_client_type
    }


if __name__ == "__main__":
    print("=" * 60)
    print("TUNISIAN COMPLIANCE - STATUS CHECK")
    print("=" * 60)
    print()
    
    status = check_compliance_status()
    
    print("COMPLIANCE FEATURES:")
    print(f"  Sequential Numbering: {'✅' if status['sequential_numbering'] else '❌'}")
    print(f"  R.S. Certificates:    {'✅' if status['rs_certificates'] else '❌'}")
    print(f"  Client Type Tracking: {'✅' if status['client_type_tracking'] else '❌'}")
    print()
    
    if status['all_compliant']:
        print("✅ ALL COMPLIANCE FEATURES ACTIVE!")
    else:
        print("⚠️  Some features missing - run update_compliance_schema.py")
    
    print()
    print("=" * 60)
