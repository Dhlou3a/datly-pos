import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class RecurringExpenseEngine:
    @staticmethod
    def check_and_trigger():
        """
        Check for recurring expenses that need to be triggered for the current month.
        This should be called when the Treasury module or Disbursement view opens.
        """
        try:
            conn = get_db_connection()
            c = conn.cursor()
            
            # Get active recurring definitions
            c.execute("SELECT id, label, amount, nature, day_of_month, last_triggered_date FROM recurring_disbursements WHERE is_active = 1")
            recurring = c.fetchall()
            
            today = datetime.now()
            current_month_str = today.strftime("%Y-%m")
            
            triggered_count = 0
            
            for rid, label, amount, nature, dom, last_date in recurring:
                # Check if already triggered this month
                if last_date and last_date.startswith(current_month_str):
                    continue
                
                # Check if it's past the day of month
                if today.day >= dom:
                    # Trigger!
                    ref = f"REC-{rid}-{current_month_str}"
                    date_val = today.strftime("%Y-%m-%d")
                    
                    # 1. Insert into caisse_sorties
                    c.execute("""
                        INSERT INTO caisse_sorties 
                        (reference, date_sortie, caisse_type, beneficiary, nature, net_paye, payment_mode, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (ref, date_val, 'Caisse Principale', 'Système (Récurrence)', nature, amount, 'Espèces', 'Validé'))
                    
                    # 2. Update last_triggered_date
                    c.execute("UPDATE recurring_disbursements SET last_triggered_date = ? WHERE id = ?", (date_val, rid))
                    
                    triggered_count += 1
            
            conn.commit()
            conn.close()
            return triggered_count
        except Exception as e:
            print(f"Error in recurring engine: {e}")
            return 0
