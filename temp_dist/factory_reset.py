import sqlite3
import shutil
import os
from database import DB_NAME

def reset_database():
    backup_name = "datly_backup_pre_reset.db"
    print(f"Creating backup: {backup_name}")
    try:
        shutil.copy2(DB_NAME, backup_name)
        print("Backup created successfully.")
    except Exception as e:
        print(f"Failed to create backup: {e}")
        return

    tables_to_clear = [
        # Sales & Quotes
        'sales', 'sales_documents', 'sales_lines', 'offres_prix', 'factures_a_recevoir', 'invoice_sequences',
        # Cash & Payments
        'caisse', 'caisse_closings', 'payments', 'payment_allocations', 'payment_orders', 'cheques', 
        'cheque_books', 'installments', 'treasury_accounts', 'comptes_bancaires', 'reglement_caisse', 
        'accounting_payments', 'accounting_payment_lines',
        # Inventory & Stock
        'stock', 'stock_logs', 'stock_loss_documents', 'stock_loss_lines', 'stock_movements', 
        'stock_transfers', 'stock_transfer_lines', 'stock_depots', 'inventaires', 'lignes_inventaire', 
        'serial_numbers', 'reception_imeis', 'imei_blacklist', 'warranties', 'packing_lists', 'packing_list_lines',
        # Entities
        'fournisseurs', 'clients', 'employees',
        # Purchases
        'purchase_documents', 'purchase_lines', 'purchase_document_lines', 'purchase_orders', 
        'purchase_order_lines', 'purchase_receptions', 'purchase_reception_lines', 'purchase_returns', 
        'purchase_return_lines', 'supplier_invoices',
        # Expenses
        'expense_documents', 'recurring_expenses', 'expense_categories', 'expense_vendors', 
        'expense_budgets', 'expense_approvals',
        # Others
        'repairs', 'returns_header', 'returns_lines', 'loading_slips', 'loading_slip_lines', 
        'audit_logs', 'op_history', 'pending_activities', 'internal_consumption_documents', 
        'internal_consumption_lines', 'withholding_certificates', 'withholding_certificate_lines', 
        'retenue_certificates', 'rs_certificates', 'deposit_contracts', 'deposit_items', 'bank_reconciliations',
        # Classifications
        'brands', 'families', 'shelves', 'product_components'
    ]

    print(f"Connecting to database: {DB_NAME}")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Disable foreign keys to allow clearing all tables without constraint errors
    cursor.execute("PRAGMA foreign_keys = OFF")

    print("Clearing tables...")
    for table in tables_to_clear:
        try:
            cursor.execute(f"DELETE FROM {table}")
            print(f"Cleared table: {table}")
        except sqlite3.OperationalError as e:
            print(f"Skipping table {table} (might not exist): {e}")
        except Exception as e:
            print(f"Error clearing table {table}: {e}")

    print("Resetting auto-increment counters...")
    try:
        cursor.execute("DELETE FROM sqlite_sequence")
        print("Sequence counters reset.")
    except Exception as e:
        print(f"Failed to reset sequence: {e}")

    # Re-enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON")

    conn.commit()
    conn.close()
    print("\nDATABASE RESET COMPLETED SUCCESSFULLY.")
    print("Preserved tables: users, settings, app_settings, license, depots.")

if __name__ == "__main__":
    reset_database()
