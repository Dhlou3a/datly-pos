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
    
    # SARGable ISO range filtering (uses idx_caisse_date / idx_sales_docs_date / idx_purchase_docs_date)
    date_cond = ""
    params = []
    if start_date and end_date:
        date_cond = " BETWEEN ? AND ?"
        params = [str(start_date)[:10], str(end_date)[:10] + " 23:59:59"]
    elif start_date:
        date_cond = " >= ?"
        params = [str(start_date)[:10]]
    elif end_date:
        date_cond = " <= ?"
        params = [str(end_date)[:10] + " 23:59:59"]

    def _fval():
        r = cursor.fetchone()
        return float((r[0] if r else 0) or 0)

    try:
        # ACHAT (Purchases) - total from purchase_documents (Uses doc_date column)
        q_achat = "SELECT IFNULL(SUM(total_ttc), 0) FROM purchase_documents WHERE status = 'Validé'"
        if date_cond:
            cursor.execute(q_achat + f" AND doc_date{date_cond}", params)
        else:
            cursor.execute(q_achat)
        stats['achat_total'] = _fval()
        
        q_achat_credit = "SELECT IFNULL(SUM(amount_remaining), 0) FROM purchase_documents WHERE status = 'Validé' AND amount_remaining > 0"
        if date_cond:
            cursor.execute(q_achat_credit + f" AND doc_date{date_cond}", params)
        else:
            cursor.execute(q_achat_credit)
        stats['achat_credit'] = _fval()
        
        # VENTE (Turnover) - sales_documents (Uses date column)
        q_vente = "SELECT IFNULL(SUM(total_ttc), 0) FROM sales_documents WHERE status IN ('Validé', 'Payé')"
        if date_cond:
            cursor.execute(q_vente + f" AND date{date_cond}", params)
        else:
            cursor.execute(q_vente)
        stats['vente_total'] = _fval()
        
        # Vente Credit (Cumulative)
        cursor.execute("SELECT IFNULL(SUM(solde), 0) FROM clients WHERE solde > 0")
        stats['vente_credit'] = _fval()
        
        # STOCK (Current snapshot) - Use purchase_price for inventory asset value
        cursor.execute("SELECT IFNULL(SUM(quantity * purchase_price), 0) FROM stock")
        stats['stock_value'] = _fval()
        
        # RETOURS (Returns Tracking)
        # 1. Client Returns (Handle schema variations and encoding)
        q_returns_client = "SELECT IFNULL(SUM(total_ttc), 0) FROM returns_header WHERE status LIKE 'Valid%' AND (type = 'Retour Client' OR type_retour = 'Retour Client')"
        try:
            if date_cond:
                cursor.execute(q_returns_client + f" AND COALESCE(date, date_retour){date_cond}", params)
            else:
                cursor.execute(q_returns_client)
            returns_client_total = _fval()
        except Exception:
             # Fallback to simple query if COALESCE fails due to missing columns
             try:
                 cursor.execute("SELECT IFNULL(SUM(total_ttc), 0) FROM returns_header WHERE status LIKE 'Valid%' AND type = 'Retour Client'")
                 returns_client_total = _fval()
             except Exception:
                 returns_client_total = 0.0
        
        stats['total_avoir_client'] = returns_client_total

        # 2. Supplier Returns (Check purchase_returns, returns_header, and purchase_documents for 'Avoir')
        stats['total_avoir_fournisseur'] = 0.0
        # Check purchase_returns table
        try:
            q_returns_supp = "SELECT IFNULL(SUM(total_amount_ttc), 0) FROM purchase_returns WHERE status LIKE 'Valid%'"
            if date_cond:
                cursor.execute(q_returns_supp + f" AND date{date_cond}", params)
            else:
                cursor.execute(q_returns_supp)
            stats['total_avoir_fournisseur'] += _fval()
        except Exception as _db_err:
            print(f"[DB WARN] treasury_stats.py:95: {_db_err}")

        # Also check returns_header for 'Retour Fournisseur'
        try:
            q_returns_supp_h = "SELECT IFNULL(SUM(total_ttc), 0) FROM returns_header WHERE status LIKE 'Valid%' AND (type = 'Retour Fournisseur' OR type_retour = 'Retour Fournisseur')"
            if date_cond:
                cursor.execute(q_returns_supp_h + f" AND COALESCE(date, date_retour){date_cond}", params)
            else:
                cursor.execute(q_returns_supp_h)
            stats['total_avoir_fournisseur'] += _fval()
        except Exception as _db_err:
            print(f"[DB WARN] treasury_stats.py:105: {_db_err}")

        # NEW: Check purchase_documents for 'Avoir' type
        try:
            q_avoir_p = "SELECT IFNULL(SUM(total_ttc), 0) FROM purchase_documents WHERE status = 'Validé' AND (doc_type = 'Avoir')"
            if date_cond:
                cursor.execute(q_avoir_p + f" AND doc_date{date_cond}", params)
            else:
                cursor.execute(q_avoir_p)
            stats['total_avoir_fournisseur'] += _fval()
        except Exception as _db_err:
            print(f"[DB WARN] treasury_stats.py:115: {_db_err}")

        # Use the generic 'total_avoir' for backward compatibility
        stats['total_avoir'] = stats['total_avoir_client'] + stats['total_avoir_fournisseur']

        # DEPENSE (Expenses) - Subtracting client returns from total expenses to separate them
        q_depense = "SELECT IFNULL(SUM(amount), 0) FROM caisse WHERE type='expense'"
        if date_cond:
            cursor.execute(q_depense + f" AND date{date_cond}", params)
        else:
            cursor.execute(q_depense)
        raw_expenses = _fval()
        stats['depense_total'] = max(0.0, raw_expenses - returns_client_total)
        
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
                cursor.execute(q_margin + f" AND sd.date{date_cond}", params)
                margin_sales = _fval()
                cursor.execute(q_return_margin + f" AND rh.date{date_cond}", params)
                margin_returns = _fval()
            else:
                cursor.execute(q_margin)
                margin_sales = _fval()
                cursor.execute(q_return_margin)
                margin_returns = _fval()
                
            stats['benefice_brut'] = margin_sales - margin_returns
        except Exception as e:
            print(f"Error calculating margin: {e}")
            stats['benefice_brut'] = stats['vente_total'] - stats['achat_total']
            
        # STOCK LOSSES (Pertes)
        q_perte = "SELECT IFNULL(SUM(total_ttc), 0) FROM stock_loss_documents WHERE status = 'Validé'"
        if date_cond:
            cursor.execute(q_perte + f" AND date_creation{date_cond}", params)
        else:
            cursor.execute(q_perte)
        stats['total_perte'] = _fval()

        stats['benefice_net'] = stats['benefice_brut'] - stats['depense_total'] - stats['total_perte']
        stats['capital'] = stats['benefice_net']
        
        # COMPTES (Activity) - handle all inflow type aliases without sign inversion
        inflow_expr = "CASE WHEN type IN ('income', 'IN', 'in', 'entrée', 'recette') THEN amount ELSE -ABS(amount) END"
        if date_cond:
            cursor.execute(f"SELECT IFNULL(SUM({inflow_expr}), 0) FROM caisse WHERE date{date_cond}", params)
        else:
            cursor.execute(f"SELECT IFNULL(SUM({inflow_expr}), 0) FROM caisse")
        stats['caisse_balance'] = _fval()
        
        # Add Bank Balances - Note: Bank balances are currently absolute, while caisse is period-based here.
        # This matches the "Period Performance" logic of the dashboard.
        cursor.execute("SELECT IFNULL(SUM(solde), 0) FROM comptes_bancaires")
        stats['bank_balance_total'] = _fval()
        
        stats['total_compte'] = stats['caisse_balance'] + stats['bank_balance_total']
        

        # REMISES & REDUCTIONS
        # 1. Purchase Remise
        stats['achat_remise'] = 0.0
        try:
            q_remise_a = "SELECT IFNULL(SUM(total_remise), 0) FROM purchase_documents WHERE status = 'Validé'"
            if date_cond:
                cursor.execute(q_remise_a + f" AND doc_date{date_cond}", params)
            else:
                cursor.execute(q_remise_a)
            stats['achat_remise'] = _fval()
        except Exception as _db_err:
            print(f"[DB WARN] treasury_stats.py:202: {_db_err}")
        
        # Fallback for Purchase Remise from lines
        if stats['achat_remise'] == 0:
            try:
                q_remise_l = "SELECT IFNULL(SUM(pdl.quantity * pdl.price_ht * pdl.remise_percent / 100), 0) FROM purchase_document_lines pdl JOIN purchase_documents pd ON pdl.doc_id = pd.id WHERE pd.status = 'Validé'"
                if date_cond:
                    cursor.execute(q_remise_l + f" AND pd.doc_date{date_cond}", params)
                else:
                    cursor.execute(q_remise_l)
                stats['achat_remise'] = _fval()
            except Exception as _db_err:
                print(f"[DB WARN] treasury_stats.py:213: {_db_err}")

        # 2. Sales Remise
        stats['vente_remise'] = 0.0
        try:
            q_remise_v = "SELECT IFNULL(SUM(total_remise), 0) FROM sales_documents WHERE status IN ('Validé', 'Payé')"
            if date_cond:
                cursor.execute(q_remise_v + f" AND date{date_cond}", params)
            else:
                cursor.execute(q_remise_v)
            stats['vente_remise'] = _fval()
        except Exception as _db_err:
            print(f"[DB WARN] treasury_stats.py:224: {_db_err}")

        # Fallback for Sales Remise from lines
        if stats['vente_remise'] == 0:
            try:
                q_remise_v_l = "SELECT IFNULL(SUM(sl.quantity * sl.price_unit * sl.remise_percent / 100), 0) FROM sales_lines sl JOIN sales_documents sd ON sl.doc_id = sd.id WHERE sd.status IN ('Validé', 'Payé')"
                if date_cond:
                    cursor.execute(q_remise_v_l + f" AND sd.date{date_cond}", params)
                else:
                    cursor.execute(q_remise_v_l)
                stats['vente_remise'] = _fval()
            except Exception as _db_err:
                print(f"[DB WARN] treasury_stats.py:235: {_db_err}")

        # CAISSE DIFFERENCE (Difference de caisse)
        try:
            q_diff = "SELECT IFNULL(SUM(difference), 0) FROM caisse_closings"
            if date_cond:
                cursor.execute(q_diff + f" WHERE closed_at{date_cond}", params)
            else:
                cursor.execute(q_diff)
            stats['difference_caisse'] = _fval()
        except Exception:
            stats['difference_caisse'] = 0.0

        # REDUCTIONS / ESCOMPTES / RISTOURNES (Linking to actual data where available)
        # 1. Total Escompte (Linked to Withholding Tax / Retenues in Tunisian context)
        try:
            cursor.execute("SELECT IFNULL(SUM(montant_retenue), 0) FROM retenue_certificates")
            stats['total_escompte'] = _fval()
        except Exception:
            stats['total_escompte'] = 0.0
            
        # 2. Total Ristourne & Reduction (Placeholders for now, or linked to specific account if exists)
        stats['total_ristourne'] = 0
        stats['total_reduction'] = 0

        # UNPAID CREDIT (Client balance)
        try:
            cursor.execute("SELECT IFNULL(SUM(solde), 0) FROM clients WHERE solde > 0")
            stats['credit_impaye'] = cursor.fetchone()[0]
        except Exception:
            stats['credit_impaye'] = 0

        # SUPPLIER DEBT (Fournisseur balance)
        try:
            cursor.execute("SELECT IFNULL(SUM(solde), 0) FROM fournisseurs")
            stats['total_dette_fournisseur'] = cursor.fetchone()[0]
        except Exception:
            stats['total_dette_fournisseur'] = 0

        stats['total_credit_dette'] = stats['total_dette_fournisseur']
        stats['total_credit_client'] = stats.get('vente_credit', 0)
        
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
        cursor.execute("SELECT IFNULL(SUM(CASE WHEN type IN ('income', 'IN', 'in', 'entrée', 'recette') THEN amount ELSE -ABS(amount) END), 0) FROM caisse")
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
