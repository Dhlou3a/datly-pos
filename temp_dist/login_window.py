"""
Login System for Datly Supermarket
- Login screen on startup
- First-time setup for new clients
- Admin can view all credentials
- Users can change password
"""

import tkinter as tk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME


class LoginWindow:
    """Login window that appears on app startup"""
    
    def __init__(self, root):
        print("LoginWindow: __init__ started")
        self.root = root
        self.root.title("Datly Supermarket - Connexion")
        self.root.geometry("450x550")
        self.root.configure(bg="#2c3e50")
        
        # Simple centering
        x = (self.root.winfo_screenwidth() - 450) // 2
        y = (self.root.winfo_screenheight() - 550) // 2
        self.root.geometry(f"450x550+{x}+{y}")
        
        self.logged_in_user = None
        self.user_role = None
        self.user_depot_id = None
        
        # Check if this is first time (no users exist)
        print("LoginWindow: checking if first time")
        if self.is_first_time():
            print("LoginWindow: showing first time setup")
            self.show_first_time_setup()
        else:
            print("LoginWindow: showing login screen")
            self.show_login_screen()
        print("LoginWindow: __init__ finished")
    
    def is_first_time(self):
        """Check if any users exist in database and silently initialize admin if needed"""
        print("LoginWindow: is_first_time started")
        from database import get_db_connection
        try:
            print("LoginWindow: getting db connection")
            conn = get_db_connection()
            print("LoginWindow: got db connection")
            cursor = conn.cursor()
            
            # Ensure table exists first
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
            
            cursor.execute("SELECT COUNT(*) FROM employees WHERE is_active = 1")
            count = cursor.fetchone()[0]
            
            if count == 0:
                # Create default admin silently
                cursor.execute("""
                    INSERT INTO employees 
                    (employee_code, full_name, role, username, password, permissions, is_active)
                    VALUES ('EMP-0001', 'Administrator', 'Admin', 'admin', 'admin123', 'ALL', 1)
                """)
                conn.commit()
            
            conn.close()
            return False  # Always return False to skip setup UI
        except Exception as e:
            print(f"Bypassing setup check: {e}")
            return False
    
    def show_first_time_setup(self):
        """First-time setup for new client"""
        # Clear window
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Header
        header = tk.Frame(self.root, bg="#3498db", height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🎉 Bienvenue sur Datly Supermarket!",
                 font=("Segoe UI", 18, "bold"), bg="#3498db", fg="white").pack(pady=25)
        
        # Content
        content = tk.Frame(self.root, bg="#2c3e50")
        content.pack(fill="both", expand=True, padx=40, pady=30)
        
        tk.Label(content, text="Configuration initiale",
                 font=("Segoe UI", 14, "bold"), bg="#2c3e50", fg="white").pack(pady=(0, 10))
        
        tk.Label(content, text="Créez votre compte administrateur",
                 font=("Segoe UI", 10), bg="#2c3e50", fg="#bdc3c7").pack(pady=(0, 30))
        
        # Form
        form = tk.Frame(content, bg="#34495e", relief="solid", bd=1)
        form.pack(fill="x", pady=10)
        
        form_inner = tk.Frame(form, bg="#34495e")
        form_inner.pack(padx=20, pady=20)
        
        # Username
        tk.Label(form_inner, text="Nom d'utilisateur:", bg="#34495e", fg="white",
                font=("Segoe UI", 10)).grid(row=0, column=0, sticky="w", pady=10)
        username_entry = tk.Entry(form_inner, width=25, font=("Segoe UI", 11),
                                 relief="flat", bg="white")
        username_entry.grid(row=0, column=1, pady=10, padx=10)
        
        # Password
        tk.Label(form_inner, text="Mot de passe:", bg="#34495e", fg="white",
                font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", pady=10)
        password_entry = tk.Entry(form_inner, width=25, font=("Segoe UI", 11),
                                 show="●", relief="flat", bg="white")
        password_entry.grid(row=1, column=1, pady=10, padx=10)
        
        def create_account():
            username = username_entry.get().strip()
            password = password_entry.get()
            
            if not username or not password:
                messagebox.showerror("Erreur", "Tous les champs sont obligatoires!", parent=self.root)
                return
            
            if len(password) < 4:
                messagebox.showerror("Erreur", "Le mot de passe doit contenir au moins 4 caractères!", parent=self.root)
                return
            
            try:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO employees 
                    (employee_code, full_name, role, username, password, permissions, is_active)
                    VALUES ('EMP-0001', ?, 'Admin', ?, ?, 'ALL', 1)
                """, (username, username, password))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", 
                    f"Compte créé avec succès!\n\n"
                    f"Username: {username}\n\n"
                    f"Vous pouvez maintenant vous connecter.", parent=self.root)
                
                self.show_login_screen()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}", parent=self.root)
        
        # Button
        tk.Button(content, text="Créer mon compte", bg="#27ae60", fg="white",
                 font=("Segoe UI", 12, "bold"), padx=40, pady=12,
                 cursor="hand2", relief="flat",
                 command=create_account).pack(pady=30)
    
    def show_login_screen(self):
        """Show login screen"""
        # Clear window
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Header
        header = tk.Frame(self.root, bg="#3498db", height=100)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🔐 Datly Supermarket",
                 font=("Segoe UI", 24, "bold"), bg="#3498db", fg="white").pack(pady=30)
        
        # Content
        content = tk.Frame(self.root, bg="#2c3e50")
        content.pack(fill="both", expand=True, padx=40, pady=40)
        
        tk.Label(content, text="Connexion",
                 font=("Segoe UI", 16, "bold"), bg="#2c3e50", fg="white").pack(pady=(0, 30))
        
        # Form
        form = tk.Frame(content, bg="#34495e", relief="solid", bd=1)
        form.pack(fill="x")
        
        form_inner = tk.Frame(form, bg="#34495e")
        form_inner.pack(padx=30, pady=30)
        
        # Username
        tk.Label(form_inner, text="👤 Nom d'utilisateur",
                bg="#34495e", fg="#bdc3c7", font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 5))
        username_entry = tk.Entry(form_inner, width=30, font=("Segoe UI", 12),
                                 relief="flat", bg="white")
        username_entry.pack(ipady=8, pady=(0, 20))
        
        # Password
        tk.Label(form_inner, text="🔒 Mot de passe",
                bg="#34495e", fg="#bdc3c7", font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 5))
        password_entry = tk.Entry(form_inner, width=30, font=("Segoe UI", 12),
                                 show="●", relief="flat", bg="white")
        password_entry.pack(ipady=8)
        
        def do_login():
            username = username_entry.get().strip()
            password = password_entry.get()
            
            if not username or not password:
                messagebox.showerror("Erreur", "Veuillez remplir tous les champs!", parent=self.root)
                return
            
            try:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT employee_code, full_name, role, is_active, depot_id
                    FROM employees
                    WHERE username = ? AND password = ?
                """, (username, password))
                
                user = cursor.fetchone()
                conn.close()
                
                if user:
                    if user[3] == 0:  # is_active
                        messagebox.showerror("Erreur", "Ce compte est désactivé!", parent=self.root)
                        return
                    
                    self.logged_in_user = user[1]  # full_name
                    self.user_role = user[2]  # role
                    self.user_depot_id = user[4] if len(user) > 4 else None
                    self.root.quit()  # Exit mainloop
                else:
                    messagebox.showerror("Erreur", "Nom d'utilisateur ou mot de passe incorrect!", parent=self.root)
                    password_entry.delete(0, 'end')
                    
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}", parent=self.root)
        
        # Login button
        tk.Button(content, text="Se connecter", bg="#27ae60", fg="white",
                 font=("Segoe UI", 12, "bold"), padx=50, pady=12,
                 cursor="hand2", relief="flat",
                 command=do_login).pack(pady=30)
        
        # Bind Enter key
        password_entry.bind('<Return>', lambda e: do_login())
        username_entry.bind('<Return>', lambda e: password_entry.focus())
        
        # Focus on username
        username_entry.focus()
    
    def get_user_info(self):
        """Return logged in user info"""
        return self.logged_in_user, self.user_role, getattr(self, 'user_depot_id', None)