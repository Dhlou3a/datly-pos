"""
Treasury Manager Module
Multi-account treasury management, cheque tracking, and bank reconciliation
"""

import sqlite3
from datetime import datetime, timedelta
from database import DB_NAME, get_db_connection


class TreasuryManager:
    """Manage treasury accounts (cash, banks)"""
    
    def get_account_balance(self, account_id):
        """Get current balance of treasury account"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT current_balance FROM treasury_accounts WHERE id = ?
        """, (account_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else 0
    
    def update_account_balance(self, account_id, amount, operation="ADD"):
        """Update treasury account balance"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if operation == "ADD":
            cursor.execute("""
                UPDATE treasury_accounts
                SET current_balance = COALESCE(current_balance, 0) + ?
                WHERE id = ?
            """, (amount, account_id))
        else:  # SUBTRACT
            cursor.execute("""
                UPDATE treasury_accounts
                SET current_balance = COALESCE(current_balance, 0) - ?
                WHERE id = ?
            """, (amount, account_id))
        
        conn.commit()
        conn.close()
        return True
    
    def get_all_accounts(self):
        """Get all treasury accounts"""
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM treasury_accounts WHERE is_active = 1
            ORDER BY account_type, account_name
        """)
        
        accounts = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return accounts
    
    def get_total_treasury(self):
        """Get total treasury across all accounts"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT SUM(current_balance) FROM treasury_accounts WHERE is_active = 1
        """)
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result[0] else 0


class ChequeManager:
    """Manage cheques (received and issued)"""
    
    def add_cheque_received(self, cheque_number, amount, issue_date, due_date,
                           client_id=None, bank_name="", notes=""):
        """
        Add received cheque from client
        Returns: (success, message, cheque_id)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get client name if provided
            beneficiary = "Client"
            if client_id:
                cursor.execute("SELECT nom FROM clients WHERE id = ?", (client_id,))
                result = cursor.fetchone()
                if result:
                    beneficiary = result[0]
            
            cursor.execute("""
                INSERT INTO cheques
                (cheque_type, cheque_number, amount, issue_date, due_date,
                 beneficiary, bank_name, status, client_id, notes)
                VALUES ('RECEIVED', ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?)
            """, (cheque_number, amount, issue_date, due_date, beneficiary,
                  bank_name, client_id, notes))
            
            cheque_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return True, f"Chèque {cheque_number} enregistré", cheque_id
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}", None
    
    def add_cheque_issued(self, cheque_number, amount, issue_date, due_date,
                         supplier_id=None, bank_name="", notes=""):
        """
        Add issued cheque to supplier
        Returns: (success, message, cheque_id)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get supplier name if provided
            beneficiary = "Fournisseur"
            if supplier_id:
                cursor.execute("SELECT raison_sociale FROM fournisseurs WHERE id = ?", (supplier_id,))
                result = cursor.fetchone()
                if result:
                    beneficiary = result[0]
            
            cursor.execute("""
                INSERT INTO cheques
                (cheque_type, cheque_number, amount, issue_date, due_date,
                 beneficiary, bank_name, status, supplier_id, notes)
                VALUES ('ISSUED', ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?)
            """, (cheque_number, amount, issue_date, due_date, beneficiary,
                  bank_name, supplier_id, notes))
            
            cheque_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return True, f"Chèque {cheque_number} émis", cheque_id
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}", None
    
    def encash_cheque(self, cheque_id, account_id=None):
        """
        Encash a received cheque
        Returns: (success, message)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get cheque details
            cursor.execute("""
                SELECT amount, status, cheque_type FROM cheques WHERE id = ?
            """, (cheque_id,))
            
            result = cursor.fetchone()
            if not result:
                conn.close()
                return False, "Chèque non trouvé"
            
            amount, status, cheque_type = result
            
            if cheque_type != "RECEIVED":
                conn.close()
                return False, "Seuls les chèques reçus peuvent être encaissés"
            
            if status != "PENDING":
                conn.close()
                return False, f"Chèque déjà {status}"
            
            # Update cheque status atomically to prevent double-encashment race
            encashment_date = datetime.now().strftime("%Y-%m-%d")
            cursor.execute("""
                UPDATE cheques
                SET status = 'ENCASHED', encashment_date = ?
                WHERE id = ? AND status = 'PENDING'
            """, (encashment_date, cheque_id))
            if cursor.rowcount != 1:
                conn.rollback()
                conn.close()
                return False, "Chèque déjà encaissé ou modifié"
            
            # Update treasury if account specified
            if account_id:
                cursor.execute("""
                    UPDATE treasury_accounts
                    SET current_balance = COALESCE(current_balance, 0) + ?
                    WHERE id = ?
                """, (amount, account_id))
            
            conn.commit()
            conn.close()
            
            return True, f"Chèque encaissé: {amount} TND"
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}"
    
    def reject_cheque(self, cheque_id, reason=""):
        """
        Mark cheque as rejected
        Returns: (success, message)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE cheques
                SET status = 'REJECTED', rejection_reason = ?
                WHERE id = ? AND status = 'PENDING'
            """, (reason, cheque_id))
            
            if cursor.rowcount == 0:
                conn.close()
                return False, "Chèque non trouvé ou déjà traité"
            
            conn.commit()
            conn.close()
            
            return True, "Chèque rejeté"
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}"
    
    def get_pending_cheques(self, cheque_type=None):
        """Get all pending cheques"""
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if cheque_type:
            cursor.execute("""
                SELECT * FROM cheques
                WHERE status = 'PENDING' AND cheque_type = ?
                ORDER BY due_date
            """, (cheque_type,))
        else:
            cursor.execute("""
                SELECT * FROM cheques
                WHERE status = 'PENDING'
                ORDER BY due_date
            """)
        
        cheques = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return cheques
    
    def get_overdue_cheques(self):
        """Get cheques past due date"""
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        today = datetime.now().strftime("%Y-%m-%d")
        
        cursor.execute("""
            SELECT * FROM cheques
            WHERE status = 'PENDING' AND due_date < ?
            ORDER BY due_date
        """, (today,))
        
        cheques = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return cheques


class BankReconciliationManager:
    """Manage bank reconciliations"""
    
    def create_reconciliation(self, account_id, statement_balance, reconciliation_date=None):
        """
        Create bank reconciliation
        Returns: (success, message, reconciliation_id)
        """
        if reconciliation_date is None:
            reconciliation_date = datetime.now().strftime("%Y-%m-%d")
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Get system balance
            cursor.execute("""
                SELECT current_balance FROM treasury_accounts WHERE id = ?
            """, (account_id,))
            
            result = cursor.fetchone()
            if not result:
                conn.close()
                return False, "Compte non trouvé", None
            
            system_balance = result[0]
            difference = statement_balance - system_balance
            
            # Determine status
            status = "RECONCILED" if abs(difference) < 0.01 else "PENDING"
            
            cursor.execute("""
                INSERT INTO bank_reconciliations
                (account_id, reconciliation_date, statement_balance, system_balance,
                 difference, status, reconciled_by)
                VALUES (?, ?, ?, ?, ?, ?, 'ADMIN')
            """, (account_id, reconciliation_date, statement_balance, system_balance,
                  difference, status))
            
            reconciliation_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            if status == "RECONCILED":
                return True, "Rapprochement OK (équilibré)", reconciliation_id
            else:
                return True, f"Rapprochement créé (écart: {difference} TND)", reconciliation_id
            
        except Exception as e:
            conn.rollback()
            conn.close()
            return False, f"Erreur: {str(e)}", None
    
    def get_reconciliations(self, account_id=None):
        """Get bank reconciliations"""
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if account_id:
            cursor.execute("""
                SELECT * FROM bank_reconciliations
                WHERE account_id = ?
                ORDER BY reconciliation_date DESC
            """, (account_id,))
        else:
            cursor.execute("""
                SELECT * FROM bank_reconciliations
                ORDER BY reconciliation_date DESC
            """)
        
        reconciliations = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return reconciliations


# Helper functions

def get_treasury_summary():
    """Get complete treasury summary"""
    treasury_mgr = TreasuryManager()
    cheque_mgr = ChequeManager()
    
    accounts = treasury_mgr.get_all_accounts()
    total_treasury = treasury_mgr.get_total_treasury()
    
    pending_received = cheque_mgr.get_pending_cheques("RECEIVED")
    pending_issued = cheque_mgr.get_pending_cheques("ISSUED")
    overdue = cheque_mgr.get_overdue_cheques()
    
    total_pending_received = sum(c['amount'] for c in pending_received)
    total_pending_issued = sum(c['amount'] for c in pending_issued)
    
    return {
        'accounts': accounts,
        'total_treasury': total_treasury,
        'pending_cheques_received': pending_received,
        'pending_cheques_issued': pending_issued,
        'overdue_cheques': overdue,
        'total_pending_received': total_pending_received,
        'total_pending_issued': total_pending_issued,
        'net_treasury': total_treasury + total_pending_received - total_pending_issued
    }
