
import os

def find_unstyled_tables(root_dir):
    unstyled_files = []
    partially_styled_files = []
    
    for dirpath, _, filenames in os.walk(root_dir):
        if 'venv' in dirpath or '.git' in dirpath or '__pycache__' in dirpath:
            continue
            
        for filename in filenames:
            if not filename.endswith('.py'):
                continue
                
            filepath = os.path.join(dirpath, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                has_treeview = 'ttk.Treeview' in content or 'Treeview(' in content
                has_styling_import = 'table_styling' in content
                has_global_style = 'apply_global_style' in content
                has_zebra = 'apply_zebra_tags' in content
                
                if has_treeview:
                    if not has_styling_import and not has_global_style:
                        unstyled_files.append(filepath)
                    elif not has_zebra:
                        partially_styled_files.append(filepath)
            except Exception as e:
                print(f"Error reading {filepath}: {e}")

    with open('unstyled_report.txt', 'w', encoding='utf-8') as report:
        report.write("=== UNSTYLED FILES (Missing import/apply_global_style) ===\n")
        for f in unstyled_files:
            report.write(f"{f}\n")
            
        report.write("\n=== PARTIALLY STYLED (Missing zebra tags) ===\n")
        for f in partially_styled_files:
            report.write(f"{f}\n")

if __name__ == "__main__":
    find_unstyled_tables(".")
