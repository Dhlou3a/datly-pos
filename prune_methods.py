import sys
import os

def prune_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    methods_to_remove = [
        "open_reglement_bon_livraison_popup",
        "show_reglement_comptable",
        "open_ordre_paiement_popup",
        "save_bon_livraison",
        "show_ordre_paiement",
        "show_deposit_contract"
    ]

    new_lines = []
    skip = False
    indent_to_match = -1

    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith("def "):
            method_name = stripped.split('(')[0].split('def ')[1].strip()
            if method_name in methods_to_remove:
                skip = True
                indent_to_match = len(line) - len(stripped)
                continue
            else:
                if skip:
                    # Check if this new def has the same or less indent
                    current_indent = len(line) - len(stripped)
                    if current_indent <= indent_to_match:
                        skip = False
        
        if skip:
            # Continue skipping until we find another def at same or less indent
            # or a non-empty line with less indent (end of class)
            if stripped and not stripped.startswith("#"):
                current_indent = len(line) - len(stripped)
                if current_indent <= indent_to_match and not stripped.startswith("def "):
                    skip = False
            else:
                continue

        if not skip:
            new_lines.append(line)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)

if __name__ == "__main__":
    prune_file(sys.argv[1])
