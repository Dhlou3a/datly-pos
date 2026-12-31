import shutil
import os

source = r"c:\Users\amin\Desktop\Datly_Supermarket_Backup_2026-03-09_07-57"
dest = r"c:\Users\amin\Desktop\superette hamdoullah"

if os.path.exists(dest):
    print("Le dossier existe déjà.")
else:
    print("Création de la sauvegarde...")
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns('__pycache__', 'build', 'dist', '*.zip', 'datly.db-journal'))
    print("✅ Sauvegarde terminée :", dest)
