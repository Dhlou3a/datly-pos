"""
Comprehensive System Audit Script
Checks for common problems across the application
"""
import os
import sys
import sqlite3
from database import get_db_connection
import importlib.util

sys.path.insert(0, r'C:\Users\amin\Desktop\Datly')

print("=" * 80)
print("COMPREHENSIVE SYSTEM AUDIT")
print("=" * 80)

issues = []
warnings = []
files_checked = 0

# Test 1: Check Database Integrity
print("\n[1] DATABASE INTEGRITY CHECK")
print("-" * 80)

try:
    from database import DB_NAME
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check critical tables exist
    critical_tables = [
        'stock', 'product_imeis', 'sales_documents', 'sales_lines',
        'caisse', 'stock_movements', 'employees'
    ]
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    existing_tables = [row[0] for row in cursor.fetchall()]
    
    for table in critical_tables:
        if table in existing_tables:
            print(f"  OK: {table}")
        else:
            issues.append(f"Missing table: {table}")
            print(f"  MISSING: {table}")
    
    # Check stock table has GSM columns
    cursor.execute("PRAGMA table_info(stock)")
    stock_cols = [row[1] for row in cursor.fetchall()]
    
    gsm_cols = ['model', 'capacity', 'color', 'is_imei_product']
    for col in gsm_cols:
        if col in stock_cols:
            print(f"  OK: stock.{col}")
        else:
            issues.append(f"Missing column: stock.{col}")
            print(f"  MISSING: stock.{col}")
    
    conn.close()
    print("  Database integrity: OK" if not issues else f"  Issues found: {len(issues)}")
    
except Exception as e:
    issues.append(f"Database error: {e}")
    print(f"  ERROR: {e}")

# Test 2: Check Critical Python Files Compile
print("\n[2] PYTHON SYNTAX CHECK")
print("-" * 80)

critical_files = [
    'main_app.py',
    'caisse.py',
    'database.py',
    'comprehensive_product_form.py',
    'inventory.py',
    'stock_movements_report_gui.py',
    'gsm_inventory_report.py',
    'procurement_summary_view.py',
    'vat_report_view.py',
    'tax_audit_view.py'
]

datly_path = r'C:\Users\amin\Desktop\Datly'

for filename in critical_files:
    filepath = os.path.join(datly_path, filename)
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                compile(f.read(), filename, 'exec')
            print(f"  OK: {filename}")
            files_checked += 1
        except SyntaxError as e:
            issues.append(f"Syntax error in {filename}: Line {e.lineno}")
            print(f"  SYNTAX ERROR: {filename} (Line {e.lineno})")
        except Exception as e:
            warnings.append(f"Could not check {filename}: {e}")
            print(f"  WARNING: {filename} - {str(e)[:50]}")
    else:
        issues.append(f"File not found: {filename}")
        print(f"  NOT FOUND: {filename}")

# Test 3: Check Import Dependencies
print("\n[3] IMPORT DEPENDENCY CHECK")
print("-" * 80)

required_packages = [
    ('tkinter', 'GUI framework'),
    ('sqlite3', 'Database'),
    ('datetime', 'Date/time handling'),
]

optional_packages = [
    ('openpyxl', 'Excel export'),
    ('matplotlib', 'Charts'),
    ('pandas', 'Data analysis'),
]

for package, description in required_packages:
    try:
        __import__(package)
        print(f"  OK: {package} ({description})")
    except ImportError:
        issues.append(f"Missing required package: {package}")
        print(f"  MISSING: {package} - {description}")

for package, description in optional_packages:
    try:
        __import__(package)
        print(f"  OK: {package} ({description})")
    except ImportError:
        warnings.append(f"Optional package not installed: {package}")
        print(f"  INFO: {package} - {description} (optional)")

# Test 4: Check for Common Code Issues
print("\n[4] CODE PATTERN ANALYSIS")
print("-" * 80)

# Check for hardcoded paths
import glob
py_files = glob.glob(os.path.join(datly_path, '*.py'))

hardcoded_paths = 0
for py_file in py_files[:20]:  # Sample first 20 files
    try:
        with open(py_file, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            if 'C:\\\\Users' in content or 'C:/Users' in content:
                if 'sys.path.insert' not in content:  # Ignore sys.path additions
                    hardcoded_paths += 1
    except Exception: pass

if hardcoded_paths > 0:
    warnings.append(f"{hardcoded_paths} files contain hardcoded paths")
    print(f"  WARNING: {hardcoded_paths} files may contain hardcoded paths")
else:
    print(f"  OK: No obvious hardcoded paths found")

# Test 5: Database Connectivity
print("\n[5] DATABASE WRITE TEST")
print("-" * 80)

try:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Try to create and delete a test record
    cursor.execute("DELETE FROM stock WHERE barcode = 'AUDIT_TEST_123'")
    cursor.execute("""
        INSERT INTO stock (barcode, product_name, price, quantity)
        VALUES ('AUDIT_TEST_123', 'Test Product', 1.0, 1)
    """)
    conn.commit()
    
    cursor.execute("SELECT * FROM stock WHERE barcode = 'AUDIT_TEST_123'")
    result = cursor.fetchone()
    
    if result:
        print("  OK: Database write successful")
        cursor.execute("DELETE FROM stock WHERE barcode = 'AUDIT_TEST_123'")
        conn.commit()
        print("  OK: Database cleanup successful")
    else:
        issues.append("Database write test failed")
        print("  ERROR: Could not write to database")
    
    conn.close()
    
except Exception as e:
    issues.append(f"Database connectivity issue: {e}")
    print(f"  ERROR: {e}")

# Summary
print("\n" + "=" * 80)
print("AUDIT SUMMARY")
print("=" * 80)

print(f"\nFiles Checked: {files_checked}")
print(f"Critical Issues: {len(issues)}")
print(f"Warnings: {len(warnings)}")

if issues:
    print("\nCRITICAL ISSUES:")
    for i, issue in enumerate(issues, 1):
        print(f"  {i}. {issue}")

if warnings:
    print("\nWARNINGS:")
    for i, warning in enumerate(warnings, 1):
        print(f"  {i}. {warning}")

if not issues:
    print("\n*** SYSTEM STATUS: HEALTHY ***")
    print("No critical issues found. Application is operational.")
else:
    print(f"\n*** SYSTEM STATUS: {len(issues)} ISSUE(S) FOUND ***")
    print("Please review and fix critical issues above.")

print("\nRecommendation: " + ("System ready for use" if len(issues) == 0 else "Fix critical issues before deployment"))
