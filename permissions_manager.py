"""
Custom Permissions Manager
Admin can select which pages each employee can access
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
import json


class PermissionsManagerWindow:
    """Manage custom permissions for each employee"""
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Permissions")
        self.window.geometry("900x700")
        self.window.configure(bg="#ecf0f1")
        
        # Center window
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"900x700+{x}+{y}")
        
        self.selected_employee = None
        self.all_pages = self.get_all_pages()
        
        self.create_layout()
        self.load_employees()
    
    def get_all_pages(self):
        """Get list of all pages in the app including sub-pages"""
        return [
            # Raccourci
            ("Raccourci", "Caisse / Vente"),
            ("Raccourci", "Stock"),
            ("Raccourci > Stock", "Voir Stock"),
            ("Raccourci > Stock", "Ajouter Produit"),
            ("Raccourci > Stock", "Modifier Produit"),
            ("Raccourci > Stock", "Supprimer Produit"),
            ("Raccourci > Stock", "Recherche IMEI"),
            ("Raccourci", "Gestion d'achats"),
            ("Raccourci > Achats", "Fournisseurs"),
            ("Raccourci > Achats", "Bon de Commande"),
            ("Raccourci > Achats", "Réception"),
            ("Raccourci", "Clients"),
            ("Raccourci", "Dépenses"),
            ("Raccourci", "Bénéfice"),
            ("Raccourci", "Gestion des chèques"),
            ("Raccourci", "Profile"),
            ("Raccourci", "Certificat de retenue"),
            ("Raccourci", "État de crédit client"),
            
            # Opérations Caisse
            ("Opérations Caisse", "Modifier Vente"),
            ("Opérations Caisse", "Supprimer Vente"),

            ("Opérations Caisse", "Ouvrir Tiroir"),
            
            # Articles
            ("Articles", "Offre de prix"),
            ("Articles", "Packs"),
            ("Articles", "Promotions"),
            ("Articles", "Marque"),
            
            # Clients
            ("Clients", "Liste Clients"),
            ("Clients", "Clients / Ventes"),
            ("Clients", "Nouveau Client"),
            ("Clients", "Crédit en retard"),
            
            # Ventes
            ("Ventes", "Bon de livraison"),
            ("Ventes", "Factures"),

            
            # Paramètre
            ("Paramètre", "Gestion Employés"),
            ("Paramètre", "Ticket"),
            ("Paramètre", "Clôture"),
            ("Paramètre", "Paramètre Impression"),
            ("Paramètre", "Suppression")
        ]
    
    def create_layout(self):
        """Create the layout"""
        # Header
        header = tk.Frame(self.window, bg="#e74c3c", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🔑 Gestion des Permissions",
                 font=("Segoe UI", 16, "bold"), bg="#e74c3c", fg="white").pack(pady=15)
        
        # Main container
        main = tk.Frame(self.window, bg="#ecf0f1")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Left: Employee list
        left = tk.Frame(main, bg="white", width=250, relief="solid", bd=1)
        left.pack(side="left", fill="both", padx=(0, 10))
        left.pack_propagate(False)
        
        tk.Label(left, text="Employés", bg="white", font=("Segoe UI", 11, "bold"),
                fg="#2c3e50").pack(pady=10)
        
        # Employee listbox
        self.emp_listbox = tk.Listbox(left, font=("Segoe UI", 10), relief="flat",
                                      selectmode="single", bg="white")
        self.emp_listbox.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.emp_listbox.bind("<<ListboxSelect>>", self.on_employee_select)
        
        # Right: Permissions checkboxes
        right = tk.Frame(main, bg="white", relief="solid", bd=1)
        right.pack(side="right", fill="both", expand=True)
        
        tk.Label(right, text="Pages accessibles", bg="white",
                font=("Segoe UI", 11, "bold"), fg="#2c3e50").pack(pady=10)
        
        # Scrollable frame for checkboxes
        canvas = tk.Canvas(right, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(right, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="white")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=10, pady=(0, 10))
        scrollbar.pack(side="right", fill="y", pady=(0, 10))
        
        # Create checkboxes grouped by section
        self.permission_vars = {}
        current_section = None
        
        for section, page in self.all_pages:
            # Check if this is a sub-page (contains >)
            is_subpage = ">" in section
            
            if is_subpage:
                # Extract main section and sub-section
                _sec_parts = section.split(">")
                main_section = _sec_parts[0].strip()
                sub_section = _sec_parts[1].strip() if len(_sec_parts) > 1 else ""
                
                # Show sub-section header if needed
                if current_section != section:
                    tk.Label(scrollable_frame, text=f"    ▸ {sub_section}",
                            font=("Segoe UI", 9, "bold"), bg="white",
                            fg="#7f8c8d", anchor="w").pack(fill="x", pady=(5, 2), padx=25)
                    current_section = section
                
                # Checkbox for sub-page (more indented)
                var = tk.BooleanVar(value=False)  # Default: fail-closed
                self.permission_vars[f"{section}|{page}"] = var
                
                cb = tk.Checkbutton(scrollable_frame, text=page, variable=var,
                                   font=("Segoe UI", 9), bg="white", anchor="w")
                cb.pack(fill="x", padx=40, pady=2)
                
            else:
                # Regular page
                if section != current_section:
                    # Section header
                    tk.Label(scrollable_frame, text=f"▼ {section}",
                            font=("Segoe UI", 10, "bold"), bg="#ecf0f1",
                            fg="#2c3e50", anchor="w").pack(fill="x", pady=(10, 5), padx=5)
                    current_section = section
                
                # Checkbox for page
                var = tk.BooleanVar(value=False)  # Default: fail-closed
                self.permission_vars[f"{section}|{page}"] = var
                
                cb = tk.Checkbutton(scrollable_frame, text=page, variable=var,
                                   font=("Segoe UI", 9), bg="white", anchor="w")
                cb.pack(fill="x", padx=20, pady=2)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        tk.Button(btn_frame, text="✓ Enregistrer les permissions", bg="#27ae60", fg="white",
                 font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                 command=self.save_permissions).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="☑ Tout cocher", bg="#3498db", fg="white",
                 font=("Segoe UI", 10), padx=20, pady=10,
                 command=self.check_all).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="☐ Tout décocher", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10), padx=20, pady=10,
                 command=self.uncheck_all).pack(side="left", padx=5)
    
    def load_employees(self):
        """Load employees into listbox"""
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT employee_code, full_name, role
                FROM employees
                WHERE is_active = 1 AND role != 'Admin'
                ORDER BY full_name
            """)
            
            self.employees = []
            for row in cursor.fetchall():
                self.employees.append({
                    'code': row[0],
                    'name': row[1],
                    'role': row[2]
                })
                self.emp_listbox.insert("end", f"{row[1]} ({row[2]})")
            
            conn.close()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def on_employee_select(self, event):
        """When employee is selected, load their permissions"""
        selection = self.emp_listbox.curselection()
        if not selection:
            return
        
        idx = selection[0]
        self.selected_employee = self.employees[idx]
        
        # Load permissions for this employee
        self.load_employee_permissions()
    
    def load_employee_permissions(self):
        """Load permissions for selected employee"""
        if not self.selected_employee:
            return
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT permissions FROM employees WHERE employee_code = ?
            """, (self.selected_employee['code'],))
            
            result = cursor.fetchone()
            conn.close()
            
            if result and result[0]:
                # Parse JSON permissions
                try:
                    perms = json.loads(result[0])
                except Exception:
                    perms = None
            else:
                perms = None
            
            # Update checkboxes
            if perms is None:
                # No permissions set yet - fail-closed (deny all by default)
                for key, var in self.permission_vars.items():
                    var.set(False)
            else:
                # Load saved permissions
                for key, var in self.permission_vars.items():
                    var.set(key in perms)
                
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def save_permissions(self):
        """Save permissions for selected employee"""
        if not self.selected_employee:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un employé")
            return
        
        # Get checked permissions
        permissions = []
        for key, var in self.permission_vars.items():
            if var.get():
                permissions.append(key)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Save as JSON
            perms_json = json.dumps(permissions)
            
            cursor.execute("""
                UPDATE employees SET permissions = ? WHERE employee_code = ?
            """, (perms_json, self.selected_employee['code']))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès",
                f"Permissions enregistrées pour {self.selected_employee['name']}!\n\n"
                f"{len(permissions)} pages accessibles")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def check_all(self):
        """Check all permissions"""
        for var in self.permission_vars.values():
            var.set(True)
    
    def uncheck_all(self):
        """Uncheck all permissions"""
        for var in self.permission_vars.values():
            var.set(False)
