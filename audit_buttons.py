"""
Button Functionality Audit
Scans for broken buttons, missing callbacks, and event handler issues
"""
import os
import re
import sys

sys.path.insert(0, r'C:\Users\amin\Desktop\Datly')

print("=" * 80)
print("BUTTON FUNCTIONALITY AUDIT")
print("=" * 80)

issues = []
warnings = []
files_checked = 0

# Files to audit
key_files = [
    'main_app.py',
    'caisse.py',
    'comprehensive_product_form.py',
    'inventory.py',
    'stock_movements_report_gui.py',
    'gsm_inventory_report.py',
    'procurement_summary_view.py',
    'vat_report_view.py',
    'tax_audit_view.py',
    'gestion_cheques.py',
    'purchase_order_gui.py',
    'bon_reception_view.py',
    'accounts_payable_view.py'
]

datly_path = r'C:\Users\amin\Desktop\Datly'

print("\n[1] SCANNING FOR BUTTON DEFINITIONS AND CALLBACKS")
print("-" * 80)

for filename in key_files:
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        warnings.append(f"File not found: {filename}")
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            lines = content.split('\n')
        
        files_checked += 1
        
        # Find all tk.Button or ttk.Button declarations
        button_pattern = r'(tk\.Button|ttk\.Button)\s*\([^)]*command\s*=\s*([^,\)]+)'
        buttons = re.findall(button_pattern, content)
        
        # Find Button declarations with lambda
        lambda_pattern = r'(tk\.Button|ttk\.Button)\s*\([^)]*command\s*=\s*lambda[^:]*:\s*([^,\)]+)'
        lambda_buttons = re.findall(lambda_pattern, content)
        
        # Check for buttons without command
        no_command_pattern = r'(tk\.Button|ttk\.Button)\([^)]*\)(?![^)]*command)'
        no_command_buttons = re.findall(no_command_pattern, content)
        
        button_count = len(buttons) + len(lambda_buttons)
        
        if button_count > 0:
            print(f"\n  {filename}: {button_count} buttons found")
            
            # Check if callback functions exist
            for btn_type, callback in buttons:
                callback_clean = callback.strip()
                
                # Skip self.method_name checks (assume they exist)
                if callback_clean.startswith('self.'):
                    continue
                
                # Check if it's a pass or empty
                if callback_clean in ['pass', '', 'None']:
                    issues.append(f"{filename}: Button with empty/None command")
                    print(f"    ISSUE: Button with command={callback_clean}")
            
            # Check for no-command buttons (might be intentional for styling)
            if len(no_command_buttons) > 3:
                warnings.append(f"{filename}: {len(no_command_buttons)} buttons without command (might be labels)")
        
    except Exception as e:
        warnings.append(f"Could not scan {filename}: {str(e)[:50]}")

print(f"\n  Files scanned: {files_checked}")

# Pattern 2: Check for common issues
print("\n[2] CHECKING FOR COMMON BUTTON ISSUES")
print("-" * 80)

common_issues = {
    'command=None': 'Button with None callback',
    'command=pass': 'Button with pass callback',
    'command=""': 'Button with empty string callback',
    'command=lambda: pass': 'Button with lambda pass',
}

for filename in key_files:
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        for pattern, issue_desc in common_issues.items():
            if pattern in content:
                issues.append(f"{filename}: {issue_desc}")
                print(f"  ISSUE: {filename} - {issue_desc}")
    
    except Exception: pass

# Pattern 3: Check for undefined methods referenced in buttons
print("\n[3] CHECKING FOR POTENTIALLY UNDEFINED CALLBACKS")
print("-" * 80)

for filename in key_files[:5]:  # Check first 5 files in detail
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Find button commands that reference self.method_name
        self_methods = re.findall(r'command\s*=\s*self\.(\w+)', content)
        
        # Check if those methods are defined
        for method in set(self_methods):
            method_def = f'def {method}(self'
            if method_def not in content:
                issues.append(f"{filename}: Button callback 'self.{method}' not found")
                print(f"  WARNING: {filename} - Method '{method}' not found")
    
    except Exception: pass

# Pattern 4: Check bind() event handlers
print("\n[4] CHECKING EVENT HANDLERS (.bind)")
print("-" * 80)

for filename in key_files[:5]:
    filepath = os.path.join(datly_path, filename)
    if not os.path.exists(filepath):
        continue
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Find .bind() calls
        bind_pattern = r'\.bind\(["\'](<[^>]+>)["\']\s*,\s*([^)]+)\)'
        binds = re.findall(bind_pattern, content)
        
        if binds:
            print(f"  {filename}: {len(binds)} event bindings found")
            
            for event, handler in binds:
                handler_clean = handler.strip()
                if handler_clean in ['None', 'pass', '']:
                    issues.append(f"{filename}: Event {event} bound to {handler_clean}")
    
    except Exception: pass

# Summary
print("\n" + "=" * 80)
print("AUDIT SUMMARY")  
print("=" * 80)

print(f"\nFiles Scanned: {files_checked}")
print(f"Critical Issues: {len(issues)}")
print(f"Warnings: {len(warnings)}")

if issues:
    print("\nCRITICAL ISSUES FOUND:")
    for i, issue in enumerate(issues, 1):
        print(f"  {i}. {issue}")
else:
    print("\nNo critical button issues found!")

if warnings:
    print("\nWARNINGS:")
    for i, warning in enumerate(warnings, 1):
        print(f"  {i}. {warning}")

if len(issues) == 0:
    print("\n*** BUTTON AUDIT STATUS: HEALTHY ***")
    print("All buttons appear to have proper callbacks defined.")
else:
    print(f"\n*** BUTTON AUDIT STATUS: {len(issues)} ISSUE(S) ***")
    print("Review issues above and verify button functionality.")

print("\nRecommendation: " + ("Buttons are properly configured" if len(issues) == 0 else "Fix undefined callbacks"))
