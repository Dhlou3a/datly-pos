"""
Login System for Datly Supermarket
- Login screen on startup
- First-time setup for new clients
- Admin can view all credentials
- Users can change password
"""

import hashlib
import hmac
import os
import tkinter as tk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection


PBKDF2_ITERATIONS = 100_000


def hash_password(password: str) -> str:
    """Hash a password using salted PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_password: str):
    """Verify password against stored PBKDF2 hash or legacy plaintext.
    Returns (is_valid: bool, needs_upgrade: bool).
    """
    if not stored_password:
        return False, False
    if stored_password.startswith("pbkdf2$"):
        parts = stored_password.split("$")
        if len(parts) != 3:
            return False, False
        try:
            salt = bytes.fromhex(parts[1])
            expected = bytes.fromhex(parts[2])
        except ValueError:
            return False, False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
        return hmac.compare_digest(dk, expected), False
    # Legacy plaintext fallback with transparent upgrade flag (only upgrade when valid)
    is_valid = hmac.compare_digest(password.encode("utf-8"), stored_password.encode("utf-8"))
    return is_valid, is_valid


class LoginWindow:
    """Login window that appears on app startup"""
    
    def __init__(self, root):
        print("LoginWindow: __init__ started")
        self.root = root
        self.root.title("Datly — Connexion")
        self.root.configure(bg="#0f172a")
        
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

    def _fit_and_center(self, min_w=470, min_h=580):
        self.root.update_idletasks()
        w = max(min_w, self.root.winfo_reqwidth() + 24)
        h = max(min_h, self.root.winfo_reqheight() + 24)
        x = max(20, (self.root.winfo_screenwidth() - w) // 2)
        y = max(40, (self.root.winfo_screenheight() - h) // 2 - 20)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _clear_root_keep_toplevels(self):
        """Clear login frames without destroying floating Toplevels like VirtualKeyboard."""
        for widget in self.root.winfo_children():
            if not isinstance(widget, tk.Toplevel):
                widget.destroy()
    
    def is_first_time(self):
        """Ensure employees schema (including depot_id) exists and check if any user row exists."""
        print("LoginWindow: is_first_time started")
        from database import get_db_connection
        conn = None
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
            # Ensure depot_id column exists even on older/unmigrated DBs
            cols = {r[1] for r in cursor.execute("PRAGMA table_info(employees)").fetchall()}
            if "depot_id" not in cols:
                try:
                    cursor.execute("ALTER TABLE employees ADD COLUMN depot_id INTEGER")
                    conn.commit()
                except Exception:
                    pass
            
            # Check total rows (not just active) so deactivating an admin never triggers EMP-0001 collision
            cursor.execute("SELECT COUNT(*) FROM employees")
            count = cursor.fetchone()[0]
            
            return count == 0
        except Exception as e:
            print(f"First-time setup check error: {e}")
            return False
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def show_first_time_setup(self):
        """First-time setup for new client"""
        self._clear_root_keep_toplevels()
        
        # Header (Datly Deep Slate)
        header = tk.Frame(self.root, bg="#0f172a", height=84)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="Bienvenue sur Datly",
                 font=("Segoe UI", 20, "bold"), bg="#0f172a", fg="#ffffff").pack(pady=(22, 2))
        tk.Label(header, text="Configuration initiale — Créez votre compte administrateur",
                 font=("Segoe UI", 10), bg="#0f172a", fg="#94a3b8").pack()
        
        # Content
        content = tk.Frame(self.root, bg="#0f172a")
        content.pack(fill="both", expand=True, padx=32, pady=18)
        
        # Form card
        form = tk.Frame(content, bg="#1e293b", bd=0, highlightthickness=1, highlightbackground="#334155")
        form.pack(fill="x", pady=6)
        
        form_inner = tk.Frame(form, bg="#1e293b")
        form_inner.pack(fill="x", padx=24, pady=20)
        
        # Username
        tk.Label(form_inner, text="NOM D'UTILISATEUR *", bg="#1e293b", fg="#cbd5e1",
                font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        username_entry = tk.Entry(form_inner, font=("Segoe UI", 12),
                                 relief="flat", bg="#ffffff", fg="#0f172a")
        username_entry.pack(fill="x", ipady=7, pady=(0, 14))
        
        # Password
        tk.Label(form_inner, text="MOT DE PASSE * (min. 4 caractères)", bg="#1e293b", fg="#cbd5e1",
                font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        password_entry = tk.Entry(form_inner, font=("Segoe UI", 12),
                                 show="●", relief="flat", bg="#ffffff", fg="#0f172a")
        password_entry.pack(fill="x", ipady=7, pady=(0, 14))

        # Confirm Password
        tk.Label(form_inner, text="CONFIRMER LE MOT DE PASSE *", bg="#1e293b", fg="#cbd5e1",
                font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        confirm_entry = tk.Entry(form_inner, font=("Segoe UI", 12),
                                show="●", relief="flat", bg="#ffffff", fg="#0f172a")
        confirm_entry.pack(fill="x", ipady=7)
        
        def create_account():
            username = username_entry.get().strip()
            password = password_entry.get()
            confirm = confirm_entry.get()
            
            if not username or not password:
                messagebox.showerror("Erreur", "Tous les champs sont obligatoires!", parent=self.root)
                return
            
            if len(password) < 4:
                messagebox.showerror("Erreur", "Le mot de passe doit contenir au moins 4 caractères!", parent=self.root)
                return

            if confirm and password != confirm:
                messagebox.showerror("Erreur", "Les deux mots de passe ne correspondent pas!", parent=self.root)
                return
            
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                max_id = cursor.execute("SELECT COALESCE(MAX(id), 0) FROM employees").fetchone()[0]
                emp_code = f"EMP-{int(max_id) + 1:04d}"
                
                cursor.execute("""
                    INSERT INTO employees 
                    (employee_code, full_name, role, username, password, permissions, is_active)
                    VALUES (?, ?, 'Admin', ?, ?, 'ALL', 1)
                """, (emp_code, username, username, hash_password(password)))
                
                conn.commit()
                
                messagebox.showinfo("Succès", 
                    f"Compte créé avec succès!\n\n"
                    f"Username: {username}\n\n"
                    f"Vous pouvez maintenant vous connecter.", parent=self.root)
                
                self.show_login_screen()
                
            except Exception as e:
                if conn is not None:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                messagebox.showerror("Erreur", f"Erreur: {e}", parent=self.root)
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
        
        # Button
        tk.Button(content, text="Créer mon compte", bg="#2563eb", fg="white",
                 font=("Segoe UI", 12, "bold"), padx=32, pady=12,
                 cursor="hand2", relief="flat",
                 command=create_account).pack(fill="x", pady=(20, 8))

        username_entry.bind("<Return>", lambda _e: password_entry.focus_set())
        password_entry.bind("<Return>", lambda _e: confirm_entry.focus_set())
        confirm_entry.bind("<Return>", lambda _e: create_account())
        self._fit_and_center(480, 560)
        username_entry.focus_set()
    
    def show_login_screen(self):
        """Show login screen"""
        self._clear_root_keep_toplevels()
        
        # Header (Datly Deep Slate)
        header = tk.Frame(self.root, bg="#0f172a", height=92)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="DATLY",
                 font=("Segoe UI", 24, "bold"), bg="#0f172a", fg="#ffffff").pack(pady=(22, 2))
        tk.Label(header, text="Connexion à votre espace",
                 font=("Segoe UI", 10), bg="#0f172a", fg="#94a3b8").pack()
        
        # Content
        content = tk.Frame(self.root, bg="#0f172a")
        content.pack(fill="both", expand=True, padx=32, pady=18)
        
        # Form card
        form = tk.Frame(content, bg="#1e293b", bd=0, highlightthickness=1, highlightbackground="#334155")
        form.pack(fill="x")
        
        form_inner = tk.Frame(form, bg="#1e293b")
        form_inner.pack(fill="x", padx=24, pady=24)
        
        # Username
        tk.Label(form_inner, text="NOM D'UTILISATEUR",
                bg="#1e293b", fg="#cbd5e1", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 5))
        username_entry = tk.Entry(form_inner, font=("Segoe UI", 12),
                                 relief="flat", bg="#ffffff", fg="#0f172a")
        username_entry.pack(fill="x", ipady=8, pady=(0, 18))
        
        # Password
        tk.Label(form_inner, text="MOT DE PASSE",
                bg="#1e293b", fg="#cbd5e1", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 5))
        password_entry = tk.Entry(form_inner, font=("Segoe UI", 12),
                                 show="●", relief="flat", bg="#ffffff", fg="#0f172a")
        password_entry.pack(fill="x", ipady=8)
        
        def do_login():
            username = username_entry.get().strip()
            password = password_entry.get()
            
            if not username or not password:
                messagebox.showerror("Erreur", "Veuillez remplir tous les champs!", parent=self.root)
                return
            
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cols = {r[1] for r in cursor.execute("PRAGMA table_info(employees)").fetchall()}
                depot_expr = "depot_id" if "depot_id" in cols else "NULL AS depot_id"
                
                cursor.execute(f"""
                    SELECT employee_code, full_name, role, is_active, {depot_expr}, password
                    FROM employees
                    WHERE LOWER(username) = LOWER(?)
                """, (username,))
                
                user = None
                for row in cursor.fetchall():
                    valid, needs_upgrade = verify_password(password, row[5])
                    if valid:
                        user = row
                        if needs_upgrade:
                            try:
                                cursor.execute(
                                    "UPDATE employees SET password = ? WHERE employee_code = ?",
                                    (hash_password(password), row[0]))
                                conn.commit()
                            except Exception as _up_err:
                                print(f"[LOGIN WARN] password upgrade failed: {_up_err}")
                        break
                
                if user:
                    if user[3] == 0:  # is_active
                        messagebox.showerror("Erreur", "Ce compte est désactivé!", parent=self.root)
                        return
                    
                    self.logged_in_user = user[1]  # full_name
                    self.user_role = user[2]  # role
                    self.user_depot_id = user[4] if len(user) > 4 else None
                    try:
                        from virtual_keyboard import VirtualKeyboard
                        kb = VirtualKeyboard.get()
                        if kb:
                            kb.hide()
                    except Exception:
                        pass
                    self.root.quit()  # Exit mainloop
                else:
                    messagebox.showerror("Erreur", "Nom d'utilisateur ou mot de passe incorrect!", parent=self.root)
                    password_entry.delete(0, 'end')
                    
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}", parent=self.root)
            finally:
                if conn:
                    conn.close()
        
        # Login button (Datly Primary Blue)
        tk.Button(content, text="Se connecter", bg="#2563eb", fg="white",
                 font=("Segoe UI", 12, "bold"), padx=40, pady=12,
                 cursor="hand2", relief="flat",
                 command=do_login).pack(fill="x", pady=(22, 10))

        # Forgot password button (resets via active License Key)
        tk.Button(content, text="🔑 Mot de passe oublié ?", bg="#1e293b", fg="#cbd5e1",
                 font=("Segoe UI", 10), padx=18, pady=8,
                 cursor="hand2", relief="flat",
                 command=lambda: self.show_forgot_password_dialog(username_entry.get().strip())).pack(fill="x", pady=(0, 8))
        
        # Bind Enter key
        password_entry.bind('<Return>', lambda e: do_login())
        username_entry.bind('<Return>', lambda e: password_entry.focus())
        
        self._fit_and_center(470, 520)
        # Focus on username
        username_entry.focus()

    def show_forgot_password_dialog(self, prefill_username=""):
        """Allow store owner to reset their password by proving ownership with their License Key."""
        dlg = tk.Toplevel(self.root)
        dlg.title("Réinitialiser le mot de passe — Datly")
        dlg.configure(bg="#0f172a")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        tk.Label(dlg, text="🔑 Réinitialisation du mot de passe", font=("Segoe UI", 14, "bold"),
                 bg="#0f172a", fg="#ffffff").pack(pady=(18, 4))
        tk.Label(dlg, text="Entrez votre clé de licence pour définir un nouveau mot de passe.",
                 font=("Segoe UI", 9), bg="#0f172a", fg="#94a3b8").pack(pady=(0, 14))

        box = tk.Frame(dlg, bg="#1e293b", padx=20, pady=16, highlightthickness=1, highlightbackground="#334155")
        box.pack(fill="x", padx=24)

        def _field(lbl, is_pw=False, val=""):
            tk.Label(box, text=lbl, bg="#1e293b", fg="#e2e8f0", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(6, 2))
            e = tk.Entry(box, font=("Segoe UI", 11), bg="#ffffff", fg="#0f172a", relief="flat", show="●" if is_pw else "")
            e.pack(fill="x", ipady=6)
            if val:
                e.insert(0, val)
            return e

        ent_key = _field("Clé de licence *")
        ent_user = _field("Nom d'utilisateur (laisser vide pour Admin)", val=prefill_username)
        ent_pw1 = _field("Nouveau mot de passe * (min. 4 car.)", is_pw=True)
        ent_pw2 = _field("Confirmer le mot de passe *", is_pw=True)

        def do_reset():
            key_in = ent_key.get().strip().upper()
            uname = ent_user.get().strip()
            pw1 = ent_pw1.get()
            pw2 = ent_pw2.get()

            if not key_in or not pw1 or not pw2:
                messagebox.showerror("Erreur", "Veuillez remplir la clé de licence et le nouveau mot de passe.", parent=dlg)
                return
            if len(pw1) < 4:
                messagebox.showerror("Erreur", "Le mot de passe doit contenir au moins 4 caractères.", parent=dlg)
                return
            if pw1 != pw2:
                messagebox.showerror("Erreur", "Les deux mots de passe ne correspondent pas.", parent=dlg)
                return

            ok, msg = reset_password_with_license_key(key_in, pw1, username=uname)
            if ok:
                messagebox.showinfo("Succès", msg, parent=dlg)
                dlg.destroy()
            else:
                messagebox.showerror("Erreur", msg, parent=dlg)

        bf = tk.Frame(dlg, bg="#0f172a")
        bf.pack(fill="x", padx=24, pady=18)
        tk.Button(bf, text="Annuler", bg="#334155", fg="#f8fafc", font=("Segoe UI", 10),
                  padx=18, pady=9, relief="flat", cursor="hand2", command=dlg.destroy).pack(side="left")
        tk.Button(bf, text="Réinitialiser", bg="#2563eb", fg="#ffffff", font=("Segoe UI", 10, "bold"),
                  padx=24, pady=9, relief="flat", cursor="hand2", command=do_reset).pack(side="right")

        dlg.update_idletasks()
        w = max(460, dlg.winfo_reqwidth() + 24)
        h = max(490, dlg.winfo_reqheight() + 16)
        x = max(20, (dlg.winfo_screenwidth() - w) // 2)
        y = max(40, (dlg.winfo_screenheight() - h) // 2 - 20)
        dlg.geometry(f"{w}x{h}+{x}+{y}")
        ent_pw2.bind("<Return>", lambda _e: do_reset())
        ent_key.focus_set()
    
    def get_user_info(self):
        """Return logged in user info"""
        return self.logged_in_user, self.user_role, getattr(self, 'user_depot_id', None)


def reset_password_with_license_key(license_key: str, new_password: str, username: str = ""):
    """Verify the active license key on this PC and reset the matching (or Admin) password.
    Returns (success: bool, message: str).
    """
    if len(new_password or "") < 4:
        return False, "Le mot de passe doit contenir au moins 4 caractères !"
    from license_manager import LicenseManager
    lm = LicenseManager()
    lic = lm.load_license()
    stored_key = (lic or {}).get("license_key", "").strip().upper()
    if not stored_key or not hmac.compare_digest(license_key.strip().upper().encode("utf-8"), stored_key.encode("utf-8")):
        return False, "Clé de licence incorrecte ! Veuillez saisir la clé utilisée pour activer cet ordinateur."

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        target_row = None
        if username:
            cursor.execute("SELECT id, username FROM employees WHERE LOWER(username) = LOWER(?) LIMIT 1", (username.strip(),))
            target_row = cursor.fetchone()
        if not target_row:
            cursor.execute("SELECT id, username FROM employees WHERE LOWER(role) IN ('admin', 'owner', 'administrateur') ORDER BY id ASC LIMIT 1")
            target_row = cursor.fetchone()
        if not target_row:
            cursor.execute("SELECT id, username FROM employees ORDER BY id ASC LIMIT 1")
            target_row = cursor.fetchone()
        if not target_row:
            return False, "Aucun compte trouvé dans la base de données."

        emp_id, resolved_username = target_row[0], target_row[1]
        cursor.execute("UPDATE employees SET password = ?, is_active = 1 WHERE id = ?", (hash_password(new_password), emp_id))
        conn.commit()
        return True, f"Mot de passe réinitialisé avec succès !\n\nNom d'utilisateur : {resolved_username}\nVous pouvez maintenant vous connecter."
    except Exception as e:
        if conn:
            try: conn.rollback()
            except Exception: pass
        return False, f"Erreur lors de la réinitialisation : {e}"
    finally:
        if conn:
            try: conn.close()
            except Exception: pass