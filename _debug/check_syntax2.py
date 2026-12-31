import os
import py_compile

def check_syntax():
    directory = r"c:\Users\amin\Desktop\Datly_Supermarket_Backup_2026-03-09_07-57"
    errors = []
    
    for root, dirs, files in os.walk(directory):
        if '.venv' in root or '__pycache__' in root:
            continue
            
        for file in files:
            if file.endswith(".py") or file.endswith(".pyw"):
                filepath = os.path.join(root, file)
                try:
                    py_compile.compile(filepath, doraise=True)
                except py_compile.PyCompileError as e:
                    errors.append(f"Syntax Error in {filepath}:\n{e}")
                except Exception as e:
                    errors.append(f"Error checking {filepath}: {e}")
                    
    with open("syntax_errors_output.txt", "w", encoding="utf-8") as f:
        if errors:
            f.write("Found errors:\n")
            for err in errors:
                f.write("----------------------------------------\n")
                f.write(str(err) + "\n")
        else:
            f.write("All Python files compiled successfully. No syntax errors found.\n")

if __name__ == "__main__":
    check_syntax()
