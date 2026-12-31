import os
import sqlite3
import tkinter as tk
from tkinter import messagebox

def main():
    root = tk.Tk()
    root.withdraw()
    
    appdata = os.getenv('APPDATA')
    if not appdata:
        messagebox.showerror("Erreur", "Impossible de localiser le dossier AppData.")
        return
        
    db_path = os.path.join(appdata, 'Datly_Supermarket', 'datly.db')
    if not os.path.exists(db_path):
        messagebox.showerror("Erreur", f"Aucune base de données trouvée à cet emplacement:\n{db_path}\n\nAvez-vous déjà activé Datly sur ce PC ?")
        return
        
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get Admins
        cursor.execute("SELECT username, password FROM employees WHERE role='Admin' OR permissions='ALL' OR username='admin'")
        users = cursor.fetchall()
        
        # Get business settings
        cursor.execute("SELECT key, value FROM app_settings WHERE key IN ('business_name', 'business_address')")
        settings = dict(cursor.fetchall())
        
        conn.close()
        
        msg = "📋 VOS INFORMATIONS D'ACTIVATION DATLY :\n\n"
        
        business_name = settings.get('business_name', 'Non défini')
        business_address = settings.get('business_address', 'Non défini')
        msg += f"🏢 Entreprise : {business_name}\n"
        msg += f"📍 Adresse : {business_address}\n"
        msg += "-" * 40 + "\n\n"
        
        msg += "🔑 VOS COMPTES ADMINISTRATEURS :\n"
        if not users:
            msg += "Aucun compte trouvé."
        else:
            for usr, pwd in set(users):
                msg += f"\n👤 Utilisateur : {usr}\n"
                msg += f"🔒 Mot de passe : {pwd}\n"
                
        messagebox.showinfo("Récupération de compte - Datly", msg)
        
    except Exception as e:
        messagebox.showerror("Erreur système", f"Erreur lors de la lecture :\n{e}")

if __name__ == '__main__':
    main()
