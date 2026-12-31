import sys
import sqlite3
from treasury_stats import get_treasury_stats

def test_stats():
    print("Testing treasury stats resilience...")
    try:
        stats = get_treasury_stats()
        required_keys = [
            'achat_total', 'vente_total', 'stock_value', 'depense_total',
            'tva_collected', 'tva_paid', 'achat_remise', 'vente_remise',
            'benefice_brut', 'benefice_net', 'capital', 'total_compte'
        ]
        
        missing = [k for k in required_keys if k not in stats]
        if missing:
            print(f"FAILED: Missing keys: {missing}")
            sys.exit(1)
        else:
            print("SUCCESS: All keys present.")
            for k in required_keys:
                print(f"  {k}: {stats[k]}")
    except Exception as e:
        print(f"FAILED: Exception raised: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_stats()
