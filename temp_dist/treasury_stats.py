"""
Treasury Statistics Calculator
Provides real-time calculations from database for Treasury dashboard
"""
import sqlite3
from datetime import datetime
from database import DB_NAME

def get_treasury_stats(start_date=None, end_date=None):
    """Calculate all treasury statistics from real database data with optional date filtering"""
    from database import get_db_connection
    conn = get_db_connection()
    cursor = conn.cursor()
    
    stats = {}
    
    # Use SQLite date() function for robust string/timestamp comparison
    date_cond = ""
    params = []
    if start_date and end_date:
        date_cond = " BETWEEN ? AND ?"
        params = [start_date, end_date]
    elif start_date:
        date_cond = " >= ?"
        params = [start_date]
    elif end_date:
        date_cond = " <= ?"
        params = [end_date]

    try:
        # ACHAT (Purchases) - total from purchase_documents (Uses doc_date column)
        q_achat = f"SELECT IFNULL(SUM(total_ttc), 0) FROM purchase_documents WHERE status = 'Validé'"
        if date_cond:
            cursor.execute(q_achat + f" AND date(doc_date){date_cond}", params)
        else:
            cursor.execute(q_achat)
        stats['achat_total'] = cursor.fetchone()[0]
        
        q_achat_credit = f"SELECT IFNULL(SUM(amount_remaining), 0) FROM purchase_documents WHERE status = 'Validé' AND amount_remaining > 0"
        if date_cond:
            cursor.execute(q_achat_credit + f" AND date(doc_date){date_cond}", params)
        else:
            cursor.execute(q_achat_credit)
        stats['achat_credit'] = cursor.fetchone()[0]
        
        # VENTE (Turnover) - sales_documents (Uses date column)
        q_vente = f"SELECT IFNULL(SUM(total_ttc), 0) FROM sales_documents WHERE status IN ('Validé', 'Payé')"
        if date_cond:
            cursor.execute(q_vente + f" AND date(date){date_cond}", params)
        else:
            cursor.execute(q_vente)
        stats['vente_total'] = cursor.fetchone()[0]
        
        # Vente Credit (Cumulative)
        cursor.execute("SELECT IFNULL(SUM(solde), 0) FROM clients WHERE solde > 0")
        stats['vente_credit'] = cursor.fetchone()[0]
        
        # STOCK (Current snapshot) - Use purchase_price for inventory asset value
        cursor.execute("SELECT IFNULL(SUM(quantity * purchase_price), 0) FROM stock")
        stats['stock_value'] = cursor.fetchone()[0]
        
        # RETOURS (Returns Tracking)
        # 1. Client Returns
        q_returns_client = "SELECT IFNULL(SUM(total_ttc), 0) FROM returns_header WHERE status = 'Validé' AND type = 'Retour Client'"
        if date_cond:
            cursor.execute(q_returns_client + f" AND date(date){date_cond}", params)
        else:
            cursor.execute(q_returns_client)
        returns_client_total = cursor.fetchone()[0]
        stats['total_avoir_client'] = returns_client_total

        # 2. Supplier Returns (Remboursement Fournisseur) - Querying dedicated purchase_returns table
        q_returns_supp = "SELECT IFNULL(SUM(total_amount_ttc), 0) FROM purchase_returns WHERE status = 'Validé'"
        if date_cond:
            cursor.execute(q_returns_supp + f" AND date(date){date_cond}", params)
        else:
            cursor.execute(q_returns_supp)
        stats['total_avoir_fournisseur'] = cursor.fetchone()[0]

        # Use the generic 'total_avoir' for backward compatibility or general display
        stats['total_avoir'] = returns_client_total

        # DEPENSE (Expenses) - Subtracting client returns from total expenses to separate them
        q_depense = f"SELECT IFNULL(SUM(amount), 0) FROM caisse WHERE type='expense'"
        if date_cond:
            cursor.execute(q_depense + f" AND date(date){date_cond}", params)
        else:
            cursor.execute(q_depense)
        raw_expenses = cursor.fetchone()[0]
        stats['depense_total'] = raw_expenses - returns_client_total
        
        # Adjust VENTE to show NET Turnover (Sales - Client Returns)
        stats['vente_total'] = stats['vente_total'] - returns_client_total
        
        # BENEFICE (Profit)
        try:
            # 1. Gross margin from sales (using historical costs from sales_lines)
            q_margin = """
                SELECT SUM(sl.quantity * (sl.price_unit * (1 - IFNULL(sl.remise_percent, 0) / 100.0) - IFNULL(sl.purchase_unit, 0)))
                FROM sales_lines sl
                JOIN sales_documents sd ON sl.doc_id = sd.id
                WHERE sd.status IN ('Validé', 'Payé')
            """
            # 2. Margin lost from client returns (using historical costs from returns_lines)
            q_return_margin = """
                SELECT SUM(rl.quantity * (rl.price_unit * (1 - IFNULL(rl.remise_percent, 0) / 100.0) - IFNULL(rl.purchase_unit, 0)))
                FROM returns_lines rl
                JOIN returns_header rh ON rl.return_id = rh.id
                WHERE rh.status = 'Validé' AND rh.type = 'Retour Client'
            """
            
            if date_cond:
                cursor.execute(q_margin + f" AND date(sd.date){date_cond}", params)
                margin_sales = cursor.fetchone()[0] or 0
                cursor.execute(q_return_margin + f" AND date(rh.date){date_cond}", params)
                margin_returns = cursor.fetchone()[0] or 0
            else:
                cursor.execute(q_margin)
                margin_sales = cursor.fetchone()[0] or 0
                cursor.execute(q_return_margin)
                margin_returns = cursor.fetchone()[0] or 0
                
            stats['benefice_brut'] = margin_sales - margin_returns
        except Exception as e:
            print(f"Error calculating margin: {e}")
            stats['benefice_brut'] = stats['vente_total'] - stats['achat_total']
            
        stats['benefice_net'] = stats['benefice_brut'] - stats['depense_total']
        stats['capital'] = stats['benefice_net']
        
        # COMPTES (Activity)
        if date_cond:
            cursor.execute(f"SELECT IFNULL(SUM(CASE WHEN type='income' THEN amount ELSE -amount END), 0) FROM caisse WHERE date(date){date_cond}", params)
        else:
            cursor.execute("SELECT IFNULL(SUM(CASE WHEN type='income' THEN amount ELSE -amount END), 0) FROM caisse")
        stats['caisse_balance'] = cursor.fetchone()[0]
        
        # Add Bank Balances to Total Accounts
        cursor.execute("SELECT IFNULL(SUM(solde), 0) FROM comptes_bancaires")
        stats['bank_balance_total'] = cursor.fetchone()[0]
        
        stats['total_compte'] = stats['caisse_balance'] + stats['bank_balance_total']
        
        # REMISES
        try:
            q_remise = "SELECT IFNULL(SUM(sl.quantity * sl.price_unit * sl.remise_percent / 100), 0) FROM sales_lines sl JOIN sales_documents sd ON sl.doc_id = sd.id WHERE 1=1"
            if date_cond:
                cursor.execute(q_remise + f" AND date(sd.date){date_cond}", params)
            else:
                cursor.execute(q_remise)
            stats['vente_remise'] = cursor.fetchone()[0]
        except:
            stats['vente_remise'] = 0

        # Placeholders
        keys = ['achat_remise', 'total_escompte', 'total_ristourne', 'total_perte', 'total_reduction', 'credit_impaye', 'difference_caisse']
        for k in keys: 
            if k not in stats: stats[k] = 0
            
        cursor.execute("SELECT IFNULL(SUM(solde), 0) FROM fournisseurs")
        stats['total_dette_fournisseur'] = cursor.fetchone()[0]
        stats['total_credit_dette'] = stats['total_dette_fournisseur']
        stats['total_credit_client'] = stats['vente_credit']
        
        return stats

    except Exception as e:
        print(f"Error in get_treasury_stats: {e}")
        return {k: 0 for k in ['achat_total', 'achat_credit', 'vente_total', 'vente_credit', 'stock_value', 'depense_total', 'benefice_brut', 'benefice_net', 'capital', 'total_compte', 'vente_remise', 'achat_remise', 'total_escompte', 'total_ristourne', 'total_avoir', 'total_perte', 'total_reduction', 'credit_impaye', 'difference_caisse', 'total_dette_fournisseur', 'total_credit_dette', 'total_credit_client']}
    finally:
        conn.close()

def get_account_list():
    """Get list of accounts with real balances from comptes_bancaires and caisse"""
    from database import get_db_connection
    conn = get_db_connection()
    cursor = conn.cursor()
    accounts = []
    
    try:
        # 1. Main Caisse (from caisse table)
        cursor.execute("SELECT IFNULL(SUM(CASE WHEN type='income' THEN amount ELSE -amount END), 0) FROM caisse")
        bal_caisse = cursor.fetchone()[0]
        # format: ("Type Compte", "Numero", "Solde", "Banque/Caisse", "Modifier le")
        accounts.append(("Caisse Principale", "CP-PRIN", f"{bal_caisse:,.3f}", "Interne", datetime.now().strftime("%d/%m/%Y")))
        
        # 2. Bank Accounts (from comptes_bancaires table)
        cursor.execute("SELECT type, numero, solde, banque, date_creation FROM comptes_bancaires")
        rows = cursor.fetchall()
        for r in rows:
            accounts.append((r[0], r[1], f"{r[2]:,.3f}", r[3], r[4]))
            
    except Exception as e:
        print(f"Error fetching accounts: {e}")
        
    finally:
        conn.close()
        
    return accounts

if __name__ == "__main__":
    # Test the functions
    stats = get_treasury_stats()
    print("Treasury Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value:,.3f}" if isinstance(value, (int, float)) else f"  {key}: {value}")
