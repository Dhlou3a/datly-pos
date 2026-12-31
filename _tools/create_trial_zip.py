import os
import zipfile
import shutil
from pathlib import Path

def create_demo_zip():
    source_dir = r"c:\Users\amin\Desktop\superette hamdoullah"
    output_filename = r"c:\Users\amin\Desktop\Datly_Trial_Demo.zip"
    
    # Files and folders to exclude
    exclude_files = {
        "datly.db", 
        ".developer_mode", 
        ".encryption_key", 
        ".license_key",
        "license.dat",
        " (2).developer_mode",
        " (2).encryption_key",
        "error.log",
        "error_log.txt",
        "syntax_errors_output.txt"
    }
    exclude_dirs = {
        ".git", 
        ".github", 
        "__pycache__", 
        "build", 
        "dist", 
        "temp_dist",
        "exports",
        "pending_updates"
    }
    
    print(f"Creating ZIP from {source_dir}...")
    
    with zipfile.ZipFile(output_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(source_dir):
            # Remove excluded directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            for file in files:
                if file in exclude_files:
                    continue
                if file.endswith(('.zip', '.spec', '.xlsx')):
                    if file != "Datly_Trial_Demo.zip": # Avoid self-recursion if somehow inside
                        continue
                
                file_path = os.path.join(root, file)
                # Keep original path structure relative to source
                rel_path = os.path.relpath(file_path, source_dir)
                zipf.write(file_path, rel_path)
                
    print(f"SUCCESS: ZIP created at {output_filename}")

if __name__ == "__main__":
    create_demo_zip()
