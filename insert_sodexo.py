#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Read the caisse.py file
with open('C:/Users/amin/Desktop/Datly/caisse.py', 'r', encoding='utf-8') as f:
    caisse_content = f.read()

# Read the Sodexo dialog code
with open('C:/Users/amin/Desktop/Datly/sodexo_complete.txt', 'r', encoding='utf-8') as f:
    sodexo_content = f.read()

# Find the insertion point (after ChequeDetailDialog ends)
# Look for the pattern where the window is destroyed
marker = "        self.window.destroy()\r\n\r\n\r\n"

if marker in caisse_content:
    # Insert the Sodexo class after this marker
    caisse_content = caisse_content.replace(marker, marker + sodexo_content + "\r\n\r\n", 1)
    
    # Write back to file
    with open('C:/Users/amin/Desktop/Datly/caisse.py', 'w', encoding='utf-8') as f:
        f.write(caisse_content)
    
    print("✓ Sodexo class successfully added to caisse.py")
else:
    print("✗ ERROR: Could not find insertion point in caisse.py")
    print("Looking for alternative markers...")
    
    # Try alternative marker
    alt_marker = "self.window.destroy()"
    if alt_marker in caisse_content:
        # Find the last occurrence (should be ChequeDetailDialog)
        parts = caisse_content.rsplit(alt_marker, 1)
        if len(parts) == 2:
            caisse_content = parts[0] + alt_marker + "\r\n\r\n\r\n" + sodexo_content + "\r\n\r\n" + parts[1]
            
            with open('C:/Users/amin/Desktop/Datly/caisse.py', 'w', encoding='utf-8') as f:
                f.write(caisse_content)
            
            print("✓ Sodexo class successfully added using alternative method")
        else:
            print("✗ ERROR: Could not split file properly")
    else:
        print("✗ ERROR: No suitable insertion point found")
