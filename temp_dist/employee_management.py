"""
Employee Management System
Professional interface for managing employees, roles, and permissions
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from datetime import datetime


class EmployeeManagementWindow:
    """Professional Employee Management Interface"""
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Employés")
        self.window.geometry("1300x750")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.geometry(f"1300x750+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_employees()
    
    def create_layout(self):
        """Create professional layout"""
        
        # ========== HEADER ==========
        header = tk.Frame(self.window, bg="#9b59b6", height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="👥 Gestion des Employés",
                 font=("Segoe UI", 18, "bold"), bg="#9b59b6", fg="white").pack(
                     side="left", padx=30, pady=20)
        
        # Add employee button in header
        add_btn = tk.Button(header, text="+ Nouvel Employé", bg="#8e44ad", fg="white",
                           font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=10,
                           cursor="hand2", command=self.add_employee)
        add_btn.pack(side="right", padx=30, pady=20)
        
        # ========== TOOLBAR ==========
        toolbar = tk.Frame(self.window, bg="white", relief="solid", bd=1)
        toolbar.pack(fill="x", padx=30, pady=20)
        
        # Search
        tk.Label(toolbar, text="🔍", font=("Segoe UI", 14), bg="white").pack(
            side="left", padx=(15, 5), pady=10)
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.filter_employees())
        search_entry = tk.Entry(toolbar, textvariable=self.search_var, width=30,
                               font=("Segoe UI", 10), relief="flat", bg="#f8f9fa")
        search_entry.pack(side="left", padx=5, pady=10, ipady=5)
        
        # Filter by role
        tk.Label(toolbar, text="Rôle:", bg="white", font=("Segoe UI", 9)).pack(
            side="left", padx=(20, 5))
        
        self.role_filter = tk.StringVar(value="Tous")
        role_combo = ttk.Combobox(toolbar, textvariable=self.role_filter,
                                  values=["Tous", "Admin", "Manager", "Cashier", "Stock Manager"],
                                  width=15, state="readonly")
        role_combo.pack(side="left", padx=5)
        role_combo.bind("<<ComboboxSelected>>", lambda e: self.filter_employees())
        
        # Status filter
        tk.Label(toolbar, text="Statut:", bg="white", font=("Segoe UI", 9)).pack(
            side="left", padx=(20, 5))
        
        self.status_filter = tk.StringVar(value="Actifs")
        status_combo = ttk.Combobox(toolbar, textvariable=self.status_filter,
                                    values=["Tous", "Actifs", "Inactifs"],
                                    width=12, state="readonly")
        status_combo.pack(side="left", padx=5)
        status_combo.bind("<<ComboboxSelected>>", lambda e: self.filter_employees())
        
        # ========== EMPLOYEE TABLE ==========
        table_frame = tk.Frame(self.window, bg="white", relief="solid", bd=1)
        table_frame.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        
        # Table header
        tk.Label(table_frame, text="Liste des Employés", bg="white",
                font=("Segoe UI", 11, "bold"), fg="#2c3e50").pack(
                    anchor="w", padx=15, pady=10)
        
        # Create treeview
        columns = ("Code", "Nom Complet", "Rôle", "Téléphone", "Salaire", "Statut")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Column configuration
        col_widths = [120, 300, 150, 150, 120, 120]
        for col, width in zip(columns, col_widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="center" if col != "Nom Complet" else "w")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True, padx=15, pady=(0, 15))
        scrollbar.pack(side="right", fill="y", pady=(0, 15), padx=(0, 15))
        
        # Context menu on right-click
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Double-1>", self.edit_employee)
        
        # ========== ACTION BUTTONS ==========
        btn_frame = tk.Frame(self.window, bg="#f5f6fa")
        btn_frame.pack(fill="x", padx=30, pady=(0, 20))
        
        tk.Button(btn_frame, text="✏️ Modifier", bg="#3498db", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                 command=self.edit_employee).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="🔑 Gérer Permissions", bg="#e67e22", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                 command=self.open_permissions_manager).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="👁️ Voir Mots de Passe", bg="#9b59b6", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                 command=self.view_all_passwords).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="🔒 Désactiver", bg="#e74c3c", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                 command=self.toggle_employee_status).pack(side="left", padx=5)
        
        
        # ========== STATUS BAR ==========
        status_bar = tk.Frame(self.window, bg="#34495e", height=30)
        status_bar.pack(fill="x", side="bottom")
        status_bar.pack_propagate(False)
        
        self.status_label = tk.Label(status_bar, text="Prêt", bg="#34495e", fg="white",
                                     font=("Segoe UI", 9), anchor="w")
        self.status_label.pack(side="left", padx=15)
        
        self.count_label = tk.Label(status_bar, text="0 employés", bg="#34495e", fg="white",
                                    font=("Segoe UI", 9))
        self.count_label.pack(side="right", padx=15)
    
    def load_employees(self):
        """Load employees from database"""
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT employee_code, full_name, role, is_active, phone, salary
                FROM employees
                ORDER BY full_name
            """)
            
            self.all_employees = []
            for row in cursor.fetchall():
                self.all_employees.append({
                    'code': row[0],
                    'name': row[1],
                    'role': row[2] or 'N/A',
                    'is_active': row[3],
                    'phone': row[4] or '-',
                    'salary': row[5] or 0.0
                })
            
            conn.close()
            self.filter_employees()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")
    
    def filter_employees(self):
        """Filter and display employees"""
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        search_term = self.search_var.get().lower()
        role_filter = self.role_filter.get()
        status_filter = self.status_filter.get()
        
        displayed = 0
        for emp in self.all_employees:
            # Apply filters
            if search_term and search_term not in emp['name'].lower():
                continue
            
            if role_filter != "Tous" and emp['role'] != role_filter:
                continue
            
            if status_filter == "Actifs" and emp['is_active'] != 1:
                continue
            elif status_filter == "Inactifs" and emp['is_active'] != 0:
                continue
            
            # Status display
            status = "✅ Actif" if emp['is_active'] else "🔴 Inactif"
            status_color = "#27ae60" if emp['is_active'] else "#e74c3c"
            
            # Insert into tree
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=(
                emp['code'],
                emp['name'],
                emp['role'],
                emp['phone'],
                f"{emp['salary']:,.3f}",
                status
            ), tags=(status_color, zebra_tag))
            
            displayed += 1
        
        # Configure row colors
        self.tree.tag_configure("#27ae60", foreground="#27ae60")
        self.tree.tag_configure("#e74c3c", foreground="#e74c3c")
        
        self.count_label.config(text=f"{displayed} employés affichés")
    
    def add_employee(self):
        """Open dialog to add new employee"""
        dialog = tk.Toplevel(self.window)
        dialog.title("Nouvel Employé")
        dialog.geometry("550x550")
        dialog.configure(bg="#ecf0f1")
        dialog.transient(self.window)
        dialog.grab_set()
        
        # Center dialog
        x = (dialog.winfo_screenwidth() - 550) // 2
        y = (dialog.winfo_screenheight() - 550) // 2
        dialog.geometry(f"550x550+{x}+{y}")
        
        # Header
        header = tk.Frame(dialog, bg="#3498db", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="➕ Nouvel Employé",
                 font=("Segoe UI", 14, "bold"), bg="#3498db", fg="white").pack(pady=18)
        
        # Form container
        form_container = tk.Frame(dialog, bg="#ecf0f1")
        form_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Form in a white card
        form_card = tk.Frame(form_container, bg="white", relief="solid", bd=1)
        form_card.pack(fill="both", expand=True)
        
        form = tk.Frame(form_card, bg="white")
        form.pack(padx=25, pady=20)
        
        fields = [
            ("Nom Complet", "name"),
            ("Rôle", "role"),
            ("Téléphone", "phone"),
            ("Salaire (TND)", "salary"),
            ("CIN", "cin"),
            ("Nom d'utilisateur", "username"),
            ("Mot de passe", "password")
        ]
        
        entries = {}
        row = 0
        for label, key in fields:
            # Label
            tk.Label(form, text=label, bg="white", 
                    font=("Segoe UI", 10), fg="#2c3e50").grid(
                row=row, column=0, sticky="w", pady=10, padx=5)
            
            # Entry
            if key == "role":
                entries[key] = ttk.Combobox(form, 
                    values=["Admin", "Manager", "Cashier", "Stock Manager"],
                    width=28, state="readonly", font=("Segoe UI", 10))
                entries[key].set("Cashier")
            elif key == "password":
                entries[key] = tk.Entry(form, width=30, show="●",
                                       font=("Segoe UI", 10), relief="solid", bd=1)
            else:
                entries[key] = tk.Entry(form, width=30, font=("Segoe UI", 10),
                                       relief="solid", bd=1)
            
            entries[key].grid(row=row, column=1, pady=10, sticky="w", padx=5)
            row += 1
        
        def save():
            try:
                import time
                # REMOVED PER USER REQUEST: no mandatory fields
                name = entries['name'].get() or "Nouvel Employé"
                role = entries['role'].get() or "Cashier"
                phone = entries['phone'].get()
                salary = float(entries['salary'].get() or 0)
                cin = entries['cin'].get()
                username = entries['username'].get() or f"user_{int(time.time())}"
                password = entries['password'].get() or "1234"
                h_date = datetime.now().strftime("%Y-%m-%d")
                
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                
                # Generate employee code
                cursor.execute("SELECT employee_code FROM employees ORDER BY id DESC LIMIT 1")
                result = cursor.fetchone()
                if result:
                    last_num = int(result[0].split('-')[1])
                    emp_code = f"EMP-{last_num + 1:04d}"
                else:
                    emp_code = "EMP-0002"
                
                # Insert employee
                cursor.execute("""
                    INSERT INTO employees 
                    (employee_code, full_name, role, username, password, phone, salary, cin, hire_date, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """, (emp_code, name, role, username, password, phone, salary, cin, h_date))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", f"Employé {emp_code} créé avec succès!\n\nUsername: {entries['username'].get()}\nPassword: {entries['password'].get()}")
                dialog.destroy()
                self.load_employees()
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")
        
        # Buttons
        btn_frame = tk.Frame(dialog, bg="#ecf0f1")
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text="✓ Enregistrer", bg="#27ae60", fg="white",
                 font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                 cursor="hand2", relief="flat",
                 command=save).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Annuler", bg="#e74c3c", fg="white",
                 font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                 cursor="hand2", relief="flat",
                 command=dialog.destroy).pack(side="left", padx=5)
    
    def edit_employee(self, event=None):
        """Edit selected employee with all fields"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un employé")
            return
        
        item = self.tree.item(selection[0])
        emp_code = item['values'][0]
        
        # Fetch current details
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT full_name, role, username, password, salary, phone, address, cin, hire_date
                FROM employees WHERE employee_code = ?
            """, (emp_code,))
            emp = cursor.fetchone()
            conn.close()
            
            if not emp:
                messagebox.showerror("Erreur", "Employé introuvable")
                return
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")
            return

        # Create edit dialog
        dialog = tk.Toplevel(self.window)
        dialog.title(f"Modifier Employé - {emp_code}")
        dialog.geometry("600x750")
        dialog.configure(bg="#f5f6fa")
        dialog.transient(self.window)
        dialog.grab_set()
        
        # Header
        header = tk.Frame(dialog, bg="#3498db", height=60)
        header.pack(fill="x")
        tk.Label(header, text=f"✏️ Modifier: {emp[0]}", 
                 font=("Segoe UI", 12, "bold"), bg="#3498db", fg="white").pack(pady=15)
        
        # Scrollable form area
        canvas = tk.Canvas(dialog, bg="#f5f6fa", highlightthickness=0)
        scrollbar = ttk.Scrollbar(dialog, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#f5f6fa")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=20, pady=10)
        scrollbar.pack(side="right", fill="y")

        # Form fields
        fields = [
            ("Nom Complet", emp[0]),
            ("Rôle", emp[1]),
            ("Nom d'utilisateur", emp[2]),
            ("Mot de passe", emp[3]),
            ("Salaire (TND)", str(emp[4] or 0.0)),
            ("Téléphone", emp[5] or ""),
            ("Adresse", emp[6] or ""),
            ("CIN", emp[7] or ""),
            ("Date d'embauche", emp[8] or datetime.now().strftime("%Y-%m-%d"))
        ]
        
        entries = {}
        for i, (label, value) in enumerate(fields):
            row_f = tk.Frame(scrollable_frame, bg="#f5f6fa")
            row_f.pack(fill="x", pady=5)
            
            tk.Label(row_f, text=label, bg="#f5f6fa", font=("Segoe UI", 9, "bold")).pack(anchor="w")
            
            if label == "Rôle":
                entries[label] = ttk.Combobox(row_f, values=["Admin", "Manager", "Cashier", "Stock Manager"], state="readonly")
                entries[label].set(value)
                entries[label].pack(fill="x", pady=2)
            else:
                entries[label] = tk.Entry(row_f, font=("Segoe UI", 10), relief="solid", bd=1)
                entries[label].insert(0, value)
                entries[label].pack(fill="x", pady=2, ipady=3)

        def save_changes():
            try:
                # Basic validation
                new_salary = float(entries["Salaire (TND)"].get() or 0)
                
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE employees 
                    SET full_name=?, role=?, username=?, password=?, 
                        salary=?, phone=?, address=?, cin=?, hire_date=?
                    WHERE employee_code=?
                """, (
                    entries["Nom Complet"].get(),
                    entries["Rôle"].get(),
                    entries["Nom d'utilisateur"].get(),
                    entries["Mot de passe"].get(),
                    new_salary,
                    entries["Téléphone"].get(),
                    entries["Adresse"].get(),
                    entries["CIN"].get(),
                    entries["Date d'embauche"].get(),
                    emp_code
                ))
                conn.commit()
                conn.close()
                
                # Log audit
                from database import log_audit
                log_audit("MODIF EMPLOYÉ", "employees", emp_code, "admin", f"Modification employé: {emp_code}")
                
                messagebox.showinfo("Succès", "Informations mises à jour avec succès!")
                dialog.destroy()
                self.load_employees()
                
            except ValueError:
                messagebox.showerror("Erreur", "Le salaire doit être un nombre valide")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur de sauvegarde: {e}")

        # Save Button
        tk.Button(dialog, text="💾 Enregistrer les modifications", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=20, pady=10, command=save_changes).pack(pady=20)
    
    def toggle_employee_status(self):
        """Activate/deactivate employee"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un employé")
            return
        
        item = self.tree.item(selection[0])
        emp_code = item['values'][0]
        
        if messagebox.askyesno("Confirmation", "Changer le statut de cet employé?"):
            try:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                
                cursor.execute("""
                    UPDATE employees 
                    SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END
                    WHERE employee_code = ?
                """, (emp_code,))
                
                conn.commit()
                conn.close()
                
                self.load_employees()
                messagebox.showinfo("Succès", "Statut modifié!")
                
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def view_all_passwords(self):
        """Show all employee usernames and passwords (Admin only)"""
        # Create dialog
        dialog = tk.Toplevel(self.window)
        dialog.title("Tous les Mots de Passe")
        dialog.geometry("700x500")
        dialog.configure(bg="white")
        dialog.transient(self.window)
        
        # Center
        x = (dialog.winfo_screenwidth() - 700) // 2
        y = (dialog.winfo_screenheight() - 500) // 2
        dialog.geometry(f"700x500+{x}+{y}")
        
        # Header
        header = tk.Frame(dialog, bg="#e74c3c", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🔐 Tous les Identifiants",
                 font=("Segoe UI", 14, "bold"), bg="#e74c3c", fg="white").pack(pady=18)
        
        # Warning
        warning = tk.Frame(dialog, bg="#fff3cd")
        warning.pack(fill="x", padx=20, pady=10)
        
        tk.Label(warning, text="⚠️ Information confidentielle - Admin uniquement",
                 font=("Segoe UI", 9, "bold"), bg="#fff3cd", fg="#856404").pack(pady=8)
        
        # Table
        table_frame = tk.Frame(dialog, bg="white")
        table_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Treeview
        cols = ("Nom", "Rôle", "Username", "Mot de Passe")
        tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=15)
        
        col_widths = [180, 120, 150, 150]
        for col, width in zip(cols, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width, anchor="center" if col != "Nom" else "w")
        
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Load data
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT full_name, role, username, password
                FROM employees
                WHERE is_active = 1
                ORDER BY full_name
            """)
            
            for row in cursor.fetchall():
                tree.insert("", "end", values=row)
            
            conn.close()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
        
        # Close button
        tk.Button(dialog, text="Fermer", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=30, pady=10,
                 command=dialog.destroy).pack(pady=20)

    
    def open_permissions_manager(self):
        """Open permissions manager window"""
        from permissions_manager import PermissionsManagerWindow
        PermissionsManagerWindow(self.window)
    
    def manage_permissions(self):
        """Manage employee permissions - redirect to permissions manager"""
        self.open_permissions_manager()
    
    def show_context_menu(self, event):
        """Show context menu on right-click"""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            menu = tk.Menu(self.window, tearoff=0)
            menu.add_command(label="✏️ Modifier", command=self.edit_employee)
            menu.add_command(label="🔒 Changer statut", command=self.toggle_employee_status)
            menu.add_command(label="🔑 Permissions", command=self.manage_permissions)
            menu.post(event.x_root, event.y_root)
