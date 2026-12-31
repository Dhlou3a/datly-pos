"""
License Activation Window
Appears on first run to activate the software
"""

import tkinter as tk
from tkinter import messagebox
from license_manager import LicenseManager
from hardware_fingerprint import get_hardware_fingerprint


class LicenseActivationWindow:
    """License activation dialog"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Datly Supermarket - Activation de Licence")
        self.root.geometry("550x550")
        self.root.configure(bg="#ecf0f1")
        
        # Center window
        x = (self.root.winfo_screenwidth() - 550) // 2
        y = (self.root.winfo_screenheight() - 550) // 2
        self.root.geometry(f"550x550+{x}+{y}")
        
        self.license_manager = LicenseManager()
        self.activated = False
        
        self.create_layout()
    
    def create_layout(self):
        """Create activation window layout"""
        
        # Header
        header = tk.Frame(self.root, bg="#3498db", height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🔐 Activation de Licence",
                 font=("Segoe UI", 18, "bold"), bg="#3498db", fg="white").pack(pady=25)
        
        # Content
        content = tk.Frame(self.root, bg="#ecf0f1")
        content.pack(fill="both", expand=True, padx=40, pady=30)
        
        # Info message
        info_frame = tk.Frame(content, bg="white", relief="solid", bd=1)
        info_frame.pack(fill="x", pady=(0, 20))
        
        tk.Label(info_frame, 
                text="Bienvenue sur Datly Supermarket!\n\n"
                     "Pour activer votre logiciel, veuillez entrer\n"
                     "la clé de licence fournie par votre vendeur.",
                font=("Segoe UI", 10), bg="white", fg="#2c3e50",
                justify="center").pack(pady=20)
        
        # License key input
        form_frame = tk.Frame(content, bg="white", relief="solid", bd=1)
        form_frame.pack(fill="x", pady=10)
        
        form_inner = tk.Frame(form_frame, bg="white")
        form_inner.pack(padx=30, pady=20)
        
        tk.Label(form_inner, text="Clé de Licence:",
                bg="white", font=("Segoe UI", 10, "bold"), fg="#2c3e50").pack(anchor="w", pady=(0, 5))
        
        self.license_key_entry = tk.Entry(form_inner, width=35, font=("Segoe UI", 12),
                                          relief="solid", bd=1)
        self.license_key_entry.pack(ipady=8)
        self.license_key_entry.insert(0, "XXXX-XXXX-XXXX-XXXX")
        self.license_key_entry.bind("<FocusIn>", lambda e: self.license_key_entry.delete(0, "end") 
                                    if self.license_key_entry.get() == "XXXX-XXXX-XXXX-XXXX" else None)
        
        tk.Label(form_inner, text="Nom du Client:",
                bg="white", font=("Segoe UI", 10, "bold"), fg="#2c3e50").pack(anchor="w", pady=(15, 5))
        
        self.client_name_entry = tk.Entry(form_inner, width=35, font=("Segoe UI", 12),
                                          relief="solid", bd=1)
        self.client_name_entry.pack(ipady=8)

        tk.Label(form_inner, text="Adresse de l'entreprise:",
                bg="white", font=("Segoe UI", 10, "bold"), fg="#2c3e50").pack(anchor="w", pady=(15, 5))
        
        self.address_entry = tk.Entry(form_inner, width=35, font=("Segoe UI", 12),
                                          relief="solid", bd=1)
        self.address_entry.pack(ipady=8)

        tk.Label(form_inner, text="Nom d'utilisateur (Admin):",
                bg="white", font=("Segoe UI", 10, "bold"), fg="#2c3e50").pack(anchor="w", pady=(15, 5))
        
        self.username_entry = tk.Entry(form_inner, width=35, font=("Segoe UI", 12),
                                          relief="solid", bd=1)
        self.username_entry.pack(ipady=8)

        tk.Label(form_inner, text="Nouveau Mot de passe Administrateur:",
                bg="white", font=("Segoe UI", 10, "bold"), fg="#2c3e50").pack(anchor="w", pady=(15, 5))
        
        self.password_entry = tk.Entry(form_inner, width=35, font=("Segoe UI", 12),
                                          show="●", relief="solid", bd=1)
        self.password_entry.pack(ipady=8)
        
        # Hardware ID display
        hw_frame = tk.Frame(content, bg="#f8f9fa", relief="solid", bd=1)
        hw_frame.pack(fill="x", pady=10)
        
        tk.Label(hw_frame, text="ID Matériel (pour support):",
                bg="#f8f9fa", font=("Segoe UI", 8), fg="#7f8c8d").pack(anchor="w", padx=10, pady=(10, 2))
        
        from hardware_fingerprint import get_hardware_fingerprint
        hardware_id = get_hardware_fingerprint()
        tk.Label(hw_frame, text=hardware_id,
                bg="#f8f9fa", font=("Segoe UI", 8, "bold"), fg="#2c3e50").pack(anchor="w", padx=10, pady=(0, 10))
        
        # Activate button
        tk.Button(content, text="✓ Activer & Configurer le Logiciel", bg="#27ae60", fg="white",
                 font=("Segoe UI", 12, "bold"), padx=40, pady=12,
                 cursor="hand2", relief="flat",
                 command=self.activate).pack(pady=20)
        
        # Focus on license key
        self.license_key_entry.focus()
    
    def activate(self):
        """Activate the license and perform initial setup"""
        license_key = self.license_key_entry.get().strip()
        client_name = self.client_name_entry.get().strip()
        address = self.address_entry.get().strip()
        username = self.username_entry.get().strip().lower().replace(" ", "")
        password = self.password_entry.get().strip()
        
        # Validate inputs
        if not license_key or license_key == "XXXX-XXXX-XXXX-XXXX":
            messagebox.showerror("Erreur", "Veuillez entrer une clé de licence valide!")
            return
        
        if not client_name or not username or not password:
            messagebox.showerror("Erreur", "Tous les champs sont obligatoires!")
            return
        
        if len(password) < 4:
            messagebox.showerror("Erreur", "Le mot de passe doit contenir au moins 4 caractères!")
            return

        # Validate license key format
        if not self.license_manager.validate_license_key(license_key):
            messagebox.showerror("Erreur", 
                "Format de clé invalide!\n\n"
                "Le format doit être: XXXX-XXXX-XXXX-XXXX")
            return
        
        try:
            # 1. Activate license
            success = self.license_manager.activate_license(license_key, client_name)
            
            if success:
                # 2. Perform initial onboarding (Seed DB settings and Admin)
                from database import DB_NAME
                import sqlite3
                
                print(f"Activation: Setting up initial data in {DB_NAME}...")
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                
                # Ensure tables exist (they should, but just in case)
                cursor.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT)")
                
                # Setup Branding
                settings = {
                    "business_name": client_name,
                    "business_address": address,
                    "mode_pro": "1",
                    "tva_enabled": "1",
                    "timbre_enabled": "1"
                }
                for key, val in settings.items():
                    cursor.execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)", (key, val))
                
                # Setup Admin Credentials
                cursor.execute("DELETE FROM employees")
                cursor.execute("""
                    INSERT INTO employees 
                    (employee_code, full_name, role, username, password, permissions, is_active)
                    VALUES ('EMP-0001', ?, 'Admin', ?, ?, 'ALL', 1)
                """, (client_name.capitalize(), username, password))
                
                conn.commit()
                conn.close()

                messagebox.showinfo("Succès",
                    f"✅ Logiciel activé et configuré!\n\n"
                    f"Client: {client_name}\n"
                    f"Username: {username}\n\n"
                    f"Vous pouvez maintenant vous connecter.")
                
                self.activated = True
                self.root.destroy()
            else:
                messagebox.showerror("Erreur", "Échec de l'activation de la licence!")
                
        except Exception as e:
            import traceback
            traceback.print_exc()
            messagebox.showerror("Erreur", f"Erreur de configuration: {e}")
    
    def is_activated(self):
        """Check if activation was successful"""
        return self.activated


if __name__ == "__main__":
    # Test activation window
    root = tk.Tk()
    activation = LicenseActivationWindow(root)
    root.mainloop()
    
    if activation.is_activated():
        print("License activated successfully!")
    else:
        print("Activation cancelled or failed")
