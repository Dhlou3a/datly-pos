import os
import subprocess
import sys

# Requirements: pip install pyinstaller

def build_exe():
    print("DATLY SUPERMARKET - EXE BUILDER")
    print("-------------------------------")
    
    # Check if pyinstaller is installed
    try:
        import PyInstaller
        print("PyInstaller found. Starting build...")
    except ImportError:
        print("Error: PyInstaller not found.")
        print("Please run: pip install pyinstaller")
        return

    # Configuration
    main_script = "main.pyw"
    app_name = "Datly_Supermarket"
    icon_file = "datly_logo.ico"  # Ensure this exists
    
    # Command arguments
    # --noconsole: Hide the console window
    # --onefile: Bundle everything into one single .exe (optional, usually slower to start)
    # --onedir: Keep in a folder with DLLs (recommended for stability)
    # --add-data: Include static assets like logos/db (adjust syntax for Windows ;)
    
    cmd = [
        "pyinstaller",
        "--noconsole", 
        # "--console",
        "--onefile",  # Bundle everything into one single .exe
        "--clean",    # Wipe cache
        f"--name={app_name}",
        "--noconfirm",
        f"--icon={icon_file}" if os.path.exists(icon_file) else "",
        
        # EXCLUDE BLOAT (keep matplotlib/numpy for DashboardTab charts)
        "--exclude-module=torch",
        "--exclude-module=torchvision",
        "--exclude-module=torchaudio",
        "--exclude-module=pandas",
        "--exclude-module=scipy",
        "--exclude-module=IPython",
        "--exclude-module=jedi",
        
        # Add data files (Source;Destination)
        "--add-data=datly_logo.png;.",
        # Hidden imports
        "--hidden-import=pro_dialog",
        "--hidden-import=database",
        "--hidden-import=scale_driver",
        "--hidden-import=cryptography",
        "--hidden-import=cryptography.fernet",
        main_script
    ]
    
    # Remove empty strings from cmd
    cmd = [arg for arg in cmd if arg]

    print(f"Running command: {' '.join(cmd)}")
    try:
        # Pre-cleanup to save space
        import shutil
        if os.path.exists("build"): shutil.rmtree("build")
        if os.path.exists("dist"): shutil.rmtree("dist")
        
        subprocess.run(cmd, check=True)
        print("\nBUILD SUCCESSFUL!")
        
        # AUTOMATED ZIPPING
        print("\nCreating ZIP for distribution...")
        dist_path = os.path.join("dist", app_name)
        zip_name = f"{app_name}.zip"
        # shutil.make_archive creates the zip
        shutil.make_archive(os.path.join("dist", app_name), 'zip', "dist", app_name)
        
        print(f"[SUCCESS] Packaged app is ready: dist/{zip_name}")
        print("Send this ZIP to your client. They just need to extract and run the EXE.")
        
    except subprocess.CalledProcessError as e:
        print(f"\nBUILD FAILED: {e}")
    except Exception as e:
        print(f"\nError during packaging: {e}")

if __name__ == "__main__":
    build_exe()
