from database import get_db_connection
"""
Extended System Audit - Additional Checks
Looking for: missing imports, error handling, validation, database issues
"""
import os
import re
import sys

sys.path.insert(0, r'C:\Users\amin\Desktop\Datly')

print("=" * 80)
print("EXTENDED SYSTEM AUDIT - ADDITIONAL CHECKS")
print("=" * 80)

issues = []
warnings = []

# Files to check
key_files = [
    'pending_arrivals_view.py',
    'ordre_paiement_view.py',
    'utils_fournisseur.py',
    'bon_chargement.py',
    'gestion_depots.py',
    'main_app.py',
    'gsm_inventory_report.py',
    'comprehensive_product_form.py'
]

datly_path = r'C:\Users\amin\Desktop\Datly'

# Check 1: Missing Error Handling
print("\n[1] CHECKING ERROR HANDLING COVERAGE")
print("-" * 80)

for filename in key_files:
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Count try-except blocks
        try_count = content.count('try:')
        except_count = content.count('except')
        
        # Check for bare excepts
        bare_except = len(re.findall(r'except\s*:', content))
        
        # Check for database operations without error handling
        db_ops = len(re.findall(r'sqlite3\.connect|cursor\.execute', content))
        
        if db_ops > 0 and try_count == 0:
            warnings.append(f"{filename}: {db_ops} DB operations with no try-except")
            print(f"  WARNING: {filename} - {db_ops} DB ops, no error handling")
        elif try_count > 0:
            print(f"  OK: {filename} - {try_count} try blocks, {except_count} except blocks")
            
        if bare_except > 0:
            warnings.append(f"{filename}: {bare_except} bare except: blocks (should specify exception type)")
    
    except Exception: pass

# Check 2: Missing Input Validation
print("\n[2] CHECKING INPUT VALIDATION")
print("-" * 80)

for filename in key_files:
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Look for .get() calls without validation
        gets = re.findall(r'\.get\(\)', content)
        strips = re.findall(r'\.strip\(\)', content)
        
        if len(gets) > 10 and len(strips) < 5:
            warnings.append(f"{filename}: Many .get() calls but few .strip() - possible validation gap")
    
    except Exception: pass

# Check 3: Database Schema Issues
print("\n[3] CHECKING DATABASE SCHEMA CONSISTENCY")
print("-" * 80)

try:
    import sqlite3
    from database import DB_NAME
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check for tables mentioned in code but not in DB
    tables_in_code = set()
    
    for filename in key_files:
        filepath = os.path.join(datly_path, filename)
        if not os.path.exists(filepath):
            continue
        
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            # Find table names in SQL queries
            tables = re.findall(r'FROM\s+(\w+)', content, re.IGNORECASE)
            tables += re.findall(r'INTO\s+(\w+)', content, re.IGNORECASE)
            tables += re.findall(r'UPDATE\s+(\w+)', content, re.IGNORECASE)
            tables_in_code.update(tables)
    
    # Get actual tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables_in_db = {row[0] for row in cursor.fetchall()}
    
    # Find mismatches
    referenced_but_missing = tables_in_code - tables_in_db
    
    # Filter out common SQL keywords
    keywords = {'SET', 'VALUES', 'WHERE', 'SELECT', 'NULL', 'NOT', 'DEFAULT'}
    referenced_but_missing = referenced_but_missing - keywords
    
    if referenced_but_missing:
        for table in referenced_but_missing:
            if len(table) > 3:  # Skip short names (likely false positives)
                issues.append(f"Table '{table}' referenced in code but not in database")
                print(f"  ISSUE: Table '{table}' missing from database")
    else:
        print(f"  OK: All referenced tables exist in database")
    
    conn.close()
    
except Exception as e:
    warnings.append(f"Could not check database schema: {e}")

# Check 4: Missing Imports
print("\n[4] CHECKING FOR MISSING IMPORTS")
print("-" * 80)

common_imports = {
    'tkinter': ['tk', 'ttk', 'messagebox', 'filedialog'],
    'sqlite3': ['sqlite3'],
    'datetime': ['datetime', 'timedelta'],
}

for filename in key_files:
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Check if file uses tk but doesn't import it
        if 'tk.Button' in content or 'tk.Label' in content:
            if 'import tkinter as tk' not in content:
                issues.append(f"{filename}: Uses 'tk.' but doesn't import tkinter as tk")
                print(f"  ISSUE: {filename} - Missing tkinter import")
        
        # Check for messageboxusage
        if 'messagebox.' in content:
            if 'import messagebox' not in content and 'from tkinter import' not in content:
                issues.append(f"{filename}: Uses messagebox but may not import it")
                print(f"  ISSUE: {filename} - Missing messagebox import")
        
    except Exception: pass

# Check 5: File Path Issues
print("\n[5] CHECKING FILE OPERATIONS")
print("-" * 80)

for filename in key_files:
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Check for open() without close() or context manager
        opens = len(re.findall(r'open\(', content))
        withs = len(re.findall(r'with open\(', content))
        closes = len(re.findall(r'\.close\(\)', content))
        
        if opens > withs + closes:
            warnings.append(f"{filename}: Potential file handle leak (opens: {opens}, with: {withs}, closes: {closes})")
    
    except Exception: pass

# Check 6: UI Window Management
print("\n[6] CHECKING WINDOW MANAGEMENT")
print("-" * 80)

for filename in key_files:
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Check for Toplevel windows
        if 'Toplevel' in content:
            # Should have destroy or withdraw
            if '.destroy()' not in content and '.withdraw()' not in content:
                warnings.append(f"{filename}: Toplevel window without explicit destroy()")
                print(f"  INFO: {filename} - Toplevel window (check cleanup)")
    
    except Exception: pass

# Summary
print("\n" + "=" * 80)
print("EXTENDED AUDIT SUMMARY")
print("=" * 80)

print(f"\nCritical Issues: {len(issues)}")
print(f"Warnings: {len(warnings)}")

if issues:
    print("\nCRITICAL ISSUES:")
    for i, issue in enumerate(issues, 1):
        print(f"  {i}. {issue}")

if warnings:
    print("\nWARNINGS:")
    for i, warning in enumerate(warnings[:15], 1):  # Show first 15
        print(f"  {i}. {warning}")
    if len(warnings) > 15:
        print(f"  ... and {len(warnings)-15} more warnings")

if len(issues) == 0:
    print("\n*** EXTENDED AUDIT STATUS: CLEAN ***")
    print("No critical issues found in extended checks.")
else:
    print(f"\n*** EXTENDED AUDIT STATUS: {len(issues)} ISSUE(S) ***")
    print("Review issues above.")

print("\nChecks performed:")
print("  - Error handling coverage")
print("  - Input validation patterns")
print("  - Database schema consistency")
print("  - Import statements")
print("  - File operations (handle leaks)")
print("  - Window lifecycle management")
