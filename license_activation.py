from database import get_db_connection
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
        w, h = 640, 780
        self.root.configure(bg="#f4f6f9")
        
        # Center window (fit comfortably on smaller laptop screens too)
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        h = min(h, max(640, sh - 80))
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.minsize(580, 640)
        self.root.resizable(True, True)
        
        self.license_manager = LicenseManager()
        self.activated = False
        
        self.create_layout()
    
    def create_layout(self):
        """Create activation window layout"""
        
        # Header (Top)
        header = tk.Frame(self.root, bg="#2980b9", height=90)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        
        tk.Label(header, text="🔐 Activation de Licence",
                 font=("Segoe UI", 20, "bold"), bg="#2980b9", fg="white").pack(pady=(15, 0))
        tk.Label(header, text="Configuration initiale de Datly Supermarket",
                 font=("Segoe UI", 10), bg="#2980b9", fg="#d1d8e0").pack()

        # Footer (Bottom) - Ensures it's always visible
        footer = tk.Frame(self.root, bg="#f4f6f9", height=90)
        footer.pack(fill="x", side="bottom")
        
        # Hardware ID at very bottom
        from hardware_fingerprint import get_hardware_fingerprint
        hardware_id = get_hardware_fingerprint()
        hw_lbl = tk.Label(footer, text=f"ID Matériel: {hardware_id}", font=("Segoe UI", 8), bg="#f4f6f9", fg="#bdc3c7")
        hw_lbl.pack(side="bottom", pady=(0, 10))
        
        # Activate Button inside footer
        btn_activate = tk.Button(footer, text="✓ Activer & Configurer le Logiciel", bg="#27ae60", fg="white",
                 font=("Segoe UI", 12, "bold"), padx=30, pady=10,
                 cursor="hand2", relief="flat", command=self.activate)
        btn_activate.pack(side="bottom", pady=5)
        
        # Hover effect for button
        btn_activate.bind("<Enter>", lambda e: btn_activate.config(bg="#2ecc71"))
        btn_activate.bind("<Leave>", lambda e: btn_activate.config(bg="#27ae60"))

        # Add Trial Button next to it
        btn_trial = tk.Button(footer, text="⚡ Essai Gratuit (15 Jours)", bg="#e67e22", fg="white",
                 font=("Segoe UI", 11, "bold"), padx=20, pady=8,
                 cursor="hand2", relief="flat", command=self.start_trial)
        btn_trial.pack(side="bottom", pady=5)
        
        btn_trial.bind("<Enter>", lambda e: btn_trial.config(bg="#f39c12"))
        btn_trial.bind("<Leave>", lambda e: btn_trial.config(bg="#e67e22"))

        # Main Content area (Middle)
        content = tk.Frame(self.root, bg="#f4f6f9")
        content.pack(fill="both", expand=True, padx=40, pady=15)
        
        # Helper function for modern input fields
        def create_input_group(parent, label_text, is_password=False, default_val=""):
            group = tk.Frame(parent, bg="white")
            group.pack(fill="x", pady=5)
            tk.Label(group, text=label_text, bg="white", font=("Segoe UI", 9, "bold"), fg="#34495e").pack(anchor="w", pady=(0, 2))
            
            entry_frame = tk.Frame(group, bg="#bdc3c7", padx=1, pady=1) # Fake border
            entry_frame.pack(fill="x")
            
            entry = tk.Entry(
                entry_frame,
                font=("Segoe UI", 11),
                relief="flat",
                bg="#f8f9fa",
                fg="#1e293b",
                insertbackground="#1e293b",
                show="●" if is_password else "",
            )
            entry.pack(fill="x", ipady=5, padx=1, pady=1)
            if default_val:
                entry.insert(0, default_val)
            
            # Focus effects
            def on_focus_in(e):
                entry_frame.config(bg="#3498db")
                entry.config(bg="white")
            def on_focus_out(e):
                entry_frame.config(bg="#bdc3c7")
                entry.config(bg="#f8f9fa")
                
            entry.bind("<FocusIn>", on_focus_in)
            entry.bind("<FocusOut>", on_focus_out)
            
            return entry

        # Section 1: License Info
        sec1 = tk.Frame(content, bg="white", relief="flat", bd=0)
        sec1.pack(fill="x", pady=(0, 10))
        sec1_border = tk.Frame(sec1, bg="#e0e6ed", padx=1, pady=1)
        sec1_border.pack(fill="both", expand=True)
        sec1_inner = tk.Frame(sec1_border, bg="white", padx=25, pady=15)
        sec1_inner.pack(fill="both", expand=True)
        
        tk.Label(sec1_inner, text="1. Informations de Licence", font=("Segoe UI", 11, "bold"), bg="white", fg="#2980b9").pack(anchor="w", pady=(0, 5))
        
        self.license_key_entry = create_input_group(sec1_inner, "Clé de Licence Officielle *", default_val="XXXX-XXXX-XXXX-XXXX")
        
        # Clear placeholder on click
        def clear_placeholder(e):
            if self.license_key_entry.get() == "XXXX-XXXX-XXXX-XXXX":
                self.license_key_entry.delete(0, "end")
        self.license_key_entry.bind("<FocusIn>", clear_placeholder, add="+")
        
        self.client_name_entry = create_input_group(sec1_inner, "Nom du Client / Entreprise *")
        self.address_entry = create_input_group(sec1_inner, "Adresse de l'entreprise *")
        
        # Section 2: Admin Account
        sec2 = tk.Frame(content, bg="white", relief="flat", bd=0)
        sec2.pack(fill="x", pady=5)
        sec2_border = tk.Frame(sec2, bg="#e0e6ed", padx=1, pady=1)
        sec2_border.pack(fill="both", expand=True)
        sec2_inner = tk.Frame(sec2_border, bg="white", padx=25, pady=15)
        sec2_inner.pack(fill="both", expand=True)
        
        tk.Label(sec2_inner, text="2. Compte Administrateur (Admin)", font=("Segoe UI", 11, "bold"), bg="white", fg="#2980b9").pack(anchor="w", pady=(0, 5))
        
        # Two columns for username/password to save vertical space
        cols = tk.Frame(sec2_inner, bg="white")
        cols.pack(fill="x")
        
        col1 = tk.Frame(cols, bg="white")
        col1.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        col2 = tk.Frame(cols, bg="white")
        col2.pack(side="right", fill="x", expand=True, padx=(5, 0))
        
        self.username_entry = create_input_group(col1, "Nom d'utilisateur *")
        self.password_entry = create_input_group(col2, "Mot de passe *", is_password=True)
        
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
        
        conn = None
        try:
            # 1. Activate license
            success, message = self.license_manager.activate_license(license_key, client_name)
            
            if success:
                # 2. Perform initial onboarding (Seed DB settings and Admin)
                from database import DB_NAME
                import sqlite3
                
                print(f"Activation: Setting up initial data in {DB_NAME}...")
                conn = get_db_connection()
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
                    try:
                        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, val))
                    except Exception as _db_err:
                        print(f"[DB WARN] license_activation.py:220: {_db_err}")
                
                # Setup Admin Credentials (update untouched default seeded 'admin'/'admin123' or upsert user's chosen Admin)
                from login_window import hash_password
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS employees (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        employee_code TEXT UNIQUE,
                        full_name TEXT NOT NULL,
                        role TEXT DEFAULT 'Cashier',
                        is_active INTEGER DEFAULT 1,
                        username TEXT UNIQUE,
                        password TEXT,
                        permissions TEXT,
                        depot_id INTEGER,
                        salary REAL DEFAULT 0.0,
                        phone TEXT,
                        address TEXT,
                        cin TEXT,
                        hire_date TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                hashed_pw = hash_password(password)
                cursor.execute(
                    "SELECT id FROM employees WHERE username = 'admin' AND password = 'admin123' LIMIT 1"
                )
                default_row = cursor.fetchone()
                if default_row:
                    cursor.execute(
                        "UPDATE employees SET full_name = ?, username = ?, password = ?, role = 'Admin', permissions = 'ALL', is_active = 1 WHERE id = ?",
                        (client_name.capitalize(), username, hashed_pw, default_row[0]),
                    )
                else:
                    cursor.execute("SELECT id FROM employees WHERE LOWER(username) = LOWER(?)", (username,))
                    existing_u = cursor.fetchone()
                    if existing_u:
                        cursor.execute(
                            "UPDATE employees SET full_name = ?, password = ?, role = 'Admin', permissions = 'ALL', is_active = 1 WHERE id = ?",
                            (client_name.capitalize(), hashed_pw, existing_u[0]),
                        )
                    else:
                        cursor.execute("SELECT COUNT(*) FROM employees")
                        emp_n = (cursor.fetchone()[0] or 0) + 1
                        cursor.execute("""
                            INSERT INTO employees 
                            (employee_code, full_name, role, username, password, permissions, is_active)
                            VALUES (?, ?, 'Admin', ?, ?, 'ALL', 1)
                        """, (f"EMP-{emp_n:04d}", client_name.capitalize(), username, hashed_pw))
                
                conn.commit()
                conn.close()
                conn = None

                messagebox.showinfo("Succès",
                    f"✅ Logiciel activé et configuré!\n\n"
                    f"Client: {client_name}\n"
                    f"Username: {username}\n\n"
                    f"Vous pouvez maintenant vous connecter.")
                
                self.activated = True
                self.root.destroy()
            else:
                messagebox.showerror("Erreur d'Activation", f"❌ {message}")
                
        except Exception as e:
            if conn is not None:
                try:
                    conn.rollback()
                except Exception:
                    pass
            import traceback
            traceback.print_exc()
            messagebox.showerror("Erreur", f"Erreur de configuration: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def start_trial(self):
        """Auto-generate a trial license and fill the license key field"""
        try:
            client_name = self.client_name_entry.get().strip() or "Client Demo Trial"
            trial_key = self.license_manager.generate_license_key(client_name, prefix="DEMO")
            
            # Reset and fill the license key
            self.license_key_entry.delete(0, tk.END)
            self.license_key_entry.insert(0, trial_key)
            
            if not self.client_name_entry.get().strip():
                self.client_name_entry.delete(0, tk.END)
                self.client_name_entry.insert(0, client_name)
                
            if not self.address_entry.get().strip():
                self.address_entry.delete(0, tk.END)
                self.address_entry.insert(0, "Demo Address")

            messagebox.showinfo("Information de Trial", 
                "✓ Mode Démo activé!\n\n"
                "Une clé d'essai de 15 jours a été générée.\n"
                "Veuillez choisir votre nom d'utilisateur et mot de passe administrateur, puis cliquer sur 'Activer'.")
                
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de générer la démo: {e}")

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
