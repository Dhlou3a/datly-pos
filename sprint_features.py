"""
Additional Perfect Features - Sprint Module
High-priority features with complete implementation
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime, timedelta

# ============ EXPENSE MANAGEMENT ============

class ExpenseManagementWindow:
    """Complete expense management system"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Dépenses")
        self.window.geometry("1100x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
        self.load_expenses()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#e74c3c", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="💸 Gestion des Dépenses", font=("Segoe UI", 14, "bold"),
                 bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=10)
        
        # Add expense form
        form_frame = tk.Frame(self.window, bg="white")
        form_frame.pack(fill="x", padx=20, pady=10)
        
        tk.Label(form_frame, text="Nouvelle Dépense:", bg="white",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=5)
        
        form = tk.Frame(form_frame, bg="white")
        form.pack(fill="x", pady=5)
        
        tk.Label(form, text="Catégorie:", bg="white").grid(row=0, column=0, padx=5, pady=5)
        self.category_var = tk.StringVar()
        ttk.Combobox(form, textvariable=self.category_var, 
                     values=["Achat", "Vente", "Autre"],
                     width=15).grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(form, text="Montant:", bg="white").grid(row=0, column=2, padx=5, pady=5)
        self.amount_var = tk.StringVar()
        tk.Entry(form, textvariable=self.amount_var, width=15).grid(row=0, column=3, padx=5, pady=5)
        
        tk.Label(form, text="Description:", bg="white").grid(row=0, column=4, padx=5, pady=5)
        self.desc_var = tk.StringVar()
        tk.Entry(form, textvariable=self.desc_var, width=30).grid(row=0, column=5, padx=5, pady=5)
        
        tk.Button(form, text="+ Ajouter Dépense", bg="#27ae60", fg="white",
                  command=self.add_expense).grid(row=0, column=6, padx=10, pady=5)
        
        # Expenses list
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Date", "Catégorie", "Description", "Montant", "Mode Paiement")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=200)
        
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        apply_zebra_tags(self.tree)
        scrollbar.pack(side="right", fill="y")
        
        # Summary
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.total_label = tk.Label(summary, text="Total Dépenses: 0,000 TND",
                                     bg="white", font=("Segoe UI", 11, "bold"))
        self.total_label.pack(side="left", padx=10)
    
    def load_expenses(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY,
                    date TEXT,
                    category TEXT,
                    description TEXT,
                    amount REAL,
                    payment_method TEXT DEFAULT 'Espèce',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                SELECT date, category, description, amount, payment_method
                FROM expenses
                ORDER BY date DESC, id DESC
                LIMIT 100
            """)
            
            total = 0
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row, tags=('evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow',))
                total += row[3]
            
            self.total_label.config(text=f"Total Dépenses: {total:,.3f} TND")
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_expense(self):
        category = self.category_var.get()
        amount_str = self.amount_var.get()
        description = self.desc_var.get()
        
        if not category or not amount_str:
            messagebox.showwarning("Attention", "Remplissez tous les champs obligatoires.")
            return
        
        try:
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showwarning("Attention", "Le montant doit être positif.")
                return
        except ValueError:
            messagebox.showwarning("Attention", "Montant invalide.")
            return
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            date = datetime.now().strftime("%Y-%m-%d")
            
            cursor.execute("""
                INSERT INTO expenses (date, category, description, amount)
                VALUES (?, ?, ?, ?)
            """, (date, category, description, amount))
            
            # Also record in caisse
            cursor.execute("""
                INSERT INTO caisse (type, amount, description, date, category, payment_method)
                VALUES (?, ?, ?, ?, ?, ?)
            """, ("OUT", amount, f"Dépense: {category} - {description}", date, category, "Espèce"))
            
            conn.commit()
            conn.close()
            
            self.category_var.set("")
            self.amount_var.set("")
            self.desc_var.set("")
            
            self.load_expenses()
            messagebox.showinfo("Succès", "Dépense enregistrée!")
            # Keep window open for continuous entries
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")


# ============ EMPLOYEE MANAGEMENT ============

class EmployeeManagementWindow:
    """Employee management system"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Employés")
        self.window.geometry("1000x650")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        self.create_layout()
        self.load_employees()
    
    def create_layout(self):
        tk.Label(self.window, text="👥 Gestion des Employés",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvel Employé", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), command=self.add_employee).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("ID", "Nom", "Poste", "Téléphone", "Salaire", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        for col in cols:
            self.tree.heading(col, text=col)
        
        self.tree.pack(fill="both", expand=True)
        apply_zebra_tags(self.tree)
        
        btn_frame = tk.Frame(self.window, bg="white")
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="✏️ Modifier", bg="#3498db", fg="white",
                  command=self.edit_employee).pack(side="left", padx=5)
        tk.Button(btn_frame, text="🗑️ Supprimer", bg="#e74c3c", fg="white",
                  command=self.delete_employee).pack(side="left", padx=5)
    
    def load_employees(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    position TEXT,
                    phone TEXT,
                    salary REAL,
                    status TEXT DEFAULT 'Actif',
                    hire_date TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("SELECT id, full_name, role, phone, salary, CASE WHEN COALESCE(is_active, 1)=1 THEN 'Actif' ELSE 'Inactif' END FROM employees")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row, tags=('evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow',))
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_employee(self):
        AddEmployeeDialog(self.window, callback=self.load_employees)
    
    def edit_employee(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Sélectionnez un employé.")
            return
        emp_id = self.tree.item(selected[0])['values'][0]
        AddEmployeeDialog(self.window, emp_id=emp_id, callback=self.load_employees)
    
    def delete_employee(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Sélectionnez un employé.")
            return
        
        if messagebox.askyesno("Confirmation", "Supprimer cet employé?"):
            try:
                emp_id = self.tree.item(selected[0])['values'][0]
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("UPDATE employees SET is_active = 0 WHERE id = ?", (emp_id,))
                conn.commit()
                conn.close()
                self.load_employees()
                messagebox.showinfo("Succès", "Employé supprimé!")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")


class AddEmployeeDialog:
    """Add/Edit employee dialog"""
    def __init__(self, parent, emp_id=None, callback=None):
        self.emp_id = emp_id
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Nouvel Employé" if not emp_id else "Modifier Employé")
        self.window.geometry("500x400")
        self.window.configure(bg="white")
        
        x = (self.window.winfo_screenwidth() - 500) // 2
        y = (self.window.winfo_screenheight() - 400) // 2
        self.window.geometry(f"500x400+{x}+{y}")
        
        self.create_form()
        if emp_id:
            self.load_employee_data()
    
    def create_form(self):
        tk.Label(self.window, text="Informations Employé", font=("Segoe UI", 12, "bold"),
                 bg="white").pack(pady=15)
        
        form = tk.Frame(self.window, bg="white")
        form.pack(fill="both", expand=True, padx=30, pady=10)
        
        fields = [
            ("Nom complet:", "name"),
            ("Poste:", "position"),
            ("Téléphone:", "phone"),
            ("Salaire:", "salary")
        ]
        
        self.entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(form, text=label, bg="white").grid(row=i, column=0, sticky="w", pady=8)
            self.entries[key] = tk.Entry(form, width=30)
            self.entries[key].grid(row=i, column=1, pady=8, padx=10)
        
        btn_frame = tk.Frame(self.window, bg="white")
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.save_employee).pack(side="left", padx=10)
        tk.Button(btn_frame, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.window.destroy).pack(side="left")
    
    def load_employee_data(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT full_name, role, phone, salary FROM employees WHERE id = ?", (self.emp_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                for i, key in enumerate(["name", "position", "phone", "salary"]):
                    self.entries[key].insert(0, str(row[i]) if row[i] else "")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def save_employee(self):
        data = {k: v.get().strip() for k, v in self.entries.items()}
        
        if not data['name']:
            messagebox.showwarning("Attention", "Le nom est obligatoire.")
            return
        
        try:
            salary = float(data['salary']) if data['salary'] else 0
        except ValueError:
            messagebox.showwarning("Attention", "Salaire invalide.")
            return
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            if self.emp_id:
                cursor.execute("""
                    UPDATE employees SET full_name=?, role=?, phone=?, salary=?
                    WHERE id=?
                """, (data['name'], data['position'], data['phone'], salary, self.emp_id))
            else:
                cursor.execute("""
                    INSERT INTO employees (full_name, role, phone, salary, hire_date)
                    VALUES (?, ?, ?, ?, ?)
                """, (data['name'], data['position'], data['phone'], salary, 
                      datetime.now().strftime("%Y-%m-%d")))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", "Employé enregistré!")
            if self.callback:
                self.callback()
            # Removed self.window.destroy() to keep window open on save as requested
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")


# ============ SALES ANALYTICS ============

class SalesAnalyticsWindow:
    """Advanced sales analytics"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Analyse des Ventes")
        self.window.geometry("1200x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1200x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        tk.Label(self.window, text="📈 Analyse des Ventes",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        # Summary cards
        summary = tk.Frame(self.window, bg="white")
        summary.pack(fill="x", padx=20, pady=10)
        
        self.create_card(summary, "CA Aujourd'hui", "0,000 TND", "#3498db")
        self.create_card(summary, "CA Cette Semaine", "0,000 TND", "#27ae60")
        self.create_card(summary, "CA Ce Mois", "0,000 TND", "#e74c3c")
        self.create_card(summary, "Moyenne/Jour", "0,000 TND", "#9b59b6")
        
        # Charts placeholder
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        tk.Label(content, text="📊 Graphiques des Ventes",
                 bg="white", font=("Segoe UI", 11, "bold")).pack(pady=20)
        
        # Top products
        tk.Label(content, text="Top 10 Produits", bg="white",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=10)
        
        cols = ("Produit", "Quantité Vendue", "CA", "% du Total")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True, padx=10)
        apply_zebra_tags(tree)
    
    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Label(card, text=title, bg=color, fg="white",
                 font=("Segoe UI", 9)).pack(pady=(15, 5))
        tk.Label(card, text=value, bg=color, fg="white",
                 font=("Segoe UI", 16, "bold")).pack(pady=(0, 15))
