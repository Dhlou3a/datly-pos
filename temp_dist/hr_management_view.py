import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from datetime import datetime

class HRManagementView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        
        from table_styling import apply_global_style
        apply_global_style(self.parent)
        
        self.load_data()

    def setup_ui(self):
        # Professional HR Dashboard
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. Header Cards (Stats)
        header_frame = tk.Frame(self.main_layout, bg="#f1f2f6")
        header_frame.pack(fill="x", pady=(0, 20))

        self.cards = {}
        card_data = [
            ("TOTAL SALAIRES DU MOIS", "0.000 DT", "#2c3e50"),
            ("TOTAL AVANCES (ENCOURS)", "0.000 DT", "#e74c3c"),
            ("NOMBRE D'EMPLOYÉS", "0", "#2980b9"),
            ("PROCHAINE PAIE", "---", "#27ae60")
        ]

        for i, (title, val, color) in enumerate(card_data):
            f = tk.Frame(header_frame, bg="white", relief="solid", bd=1, padx=20, pady=15)
            f.pack(side="left", fill="both", expand=True, padx=(0 if i==0 else 10, 0))
            tk.Label(f, text=title, font=("Segoe UI", 9, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
            lbl_val = tk.Label(f, text=val, font=("Segoe UI", 16, "bold"), fg=color, bg="white")
            lbl_val.pack(anchor="w", pady=(5, 0))
            self.cards[title] = lbl_val

        # 2. Main Content (Two Columns)
        body = tk.Frame(self.main_layout, bg="#f1f2f6")
        body.pack(fill="both", expand=True)

        # LEFT: Employee List
        left_side = tk.LabelFrame(body, text="👥 LISTE DU PERSONNEL", bg="white", padx=10, pady=10, font=("Segoe UI", 10, "bold"))
        left_side.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Action bar for employees
        e_actions = tk.Frame(left_side, bg="white", pady=10)
        e_actions.pack(fill="x")
        tk.Button(e_actions, text="+ Engager", bg="#27ae60", fg="white", font=("Segoe UI", 9), command=self.add_employee).pack(side="left")
        tk.Button(e_actions, text="✏️ Modifier", bg="#3498db", fg="white", font=("Segoe UI", 9)).pack(side="left", padx=5)

        cols = ("ID", "Nom & Prénom", "Poste", "Salaire Base", "Encours Avance")
        self.tree_emp = ttk.Treeview(left_side, columns=cols, show="headings", height=15)
        for c in cols:
            self.tree_emp.heading(c, text=c)
            self.tree_emp.column(c, width=100, anchor="center")
        self.tree_emp.column("Nom & Prénom", width=200, anchor="w")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_emp)
        
        self.tree_emp.pack(fill="both", expand=True)
        
        from table_styling import add_placeholder_rows
        add_placeholder_rows(self.tree_emp, 10)

        # RIGHT: Advances & History
        right_side = tk.Frame(body, bg="#f1f2f6", width=400)
        right_side.pack(side="right", fill="both", expand=True)
        right_side.pack_propagate(False)

        # Advance Form
        adv_form = tk.LabelFrame(right_side, text="💸 ACCORDER UNE AVANCE", bg="white", padx=15, pady=15, font=("Segoe UI", 10, "bold"))
        adv_form.pack(fill="x", pady=(0, 15))

        tk.Label(adv_form, text="Employé:", bg="white").grid(row=0, column=0, sticky="w")
        self.cb_emp = ttk.Combobox(adv_form, width=30)
        self.cb_emp.grid(row=1, column=0, pady=(0, 10))

        tk.Label(adv_form, text="Montant de l'avance (DT):", bg="white").grid(row=2, column=0, sticky="w")
        self.ent_amount = tk.Entry(adv_form, width=33, relief="solid", bd=1)
        self.ent_amount.grid(row=3, column=0, pady=(0, 10))

        tk.Button(adv_form, text="✅ Valider l'Avance", bg="#e74c3c", fg="white", font=("Segoe UI", 9, "bold"), command=self.save_advance).grid(row=4, column=0, sticky="ew")

        # History table
        hist_side = tk.LabelFrame(right_side, text="📜 HISTORIQUE PAIE / AVANCES", bg="white", padx=10, pady=10, font=("Segoe UI", 10, "bold"))
        hist_side.pack(fill="both", expand=True)
        
        cols_h = ("Date", "Type", "Montant", "Statut")
        self.tree_hist = ttk.Treeview(hist_side, columns=cols_h, show="headings", height=10)
        for ch in cols_h:
            self.tree_hist.heading(ch, text=ch)
        self.tree_hist.column(ch, width=80, anchor="center")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_hist)
        
        self.tree_hist.pack(fill="both", expand=True)
        
        from table_styling import add_placeholder_rows
        add_placeholder_rows(self.tree_hist, 10)

    def load_data(self):
        # Setup tables if missing
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS hr_employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    position TEXT,
                    base_salary REAL DEFAULT 0,
                    active INTEGER DEFAULT 1,
                    hired_at DATE DEFAULT CURRENT_DATE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS hr_transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    emp_id INTEGER,
                    type TEXT, -- AVANCE, SALAIRE, BONUS
                    amount REAL,
                    date TEXT,
                    status TEXT DEFAULT 'PENDING',
                    FOREIGN KEY(emp_id) REFERENCES hr_employees(id)
                )
            """)
            
            # Load employees
            cursor.execute("SELECT id, full_name, position, base_salary FROM hr_employees WHERE active=1")
            emps = cursor.fetchall()
            
            for i in self.tree_emp.get_children(): self.tree_emp.delete(i)
            names = []
            for e in emps:
                # Calculate encours advances
                # Calculate encours advances
                cursor.execute("SELECT SUM(amount) FROM hr_transactions WHERE emp_id=? AND type='AVANCE' AND status='PENDING'", (e[0],))
                adv = cursor.fetchone()[0] or 0
                zebra_tag = "evenrow" if len(self.tree_emp.get_children()) % 2 == 0 else "oddrow"
                self.tree_emp.insert("", "end", values=(e[0], e[1], e[2], f"{e[3]:.3f}", f"{adv:.3f}"), tags=(zebra_tag,))
                names.append(f"{e[0]} - {e[1]}")
            
            if not emps:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree_emp, 10)
            
            self.cb_emp['values'] = names
            self.cards["NOMBRE D'EMPLOYÉS"].config(text=str(len(emps)))
            
            conn.close()
        except Exception as e:
            print(f"HR Load Error: {e}")

    def add_employee(self):
        # Quick popup
        modal = tk.Toplevel(self.parent)
        modal.title("Nouvel Employé")
        modal.geometry("300x250")
        
        tk.Label(modal, text="Nom Complet:").pack(pady=(10, 0))
        name = tk.Entry(modal, width=30); name.pack()
        
        tk.Label(modal, text="Poste:").pack(pady=(10, 0))
        pos = tk.Entry(modal, width=30); pos.pack()
        
        tk.Label(modal, text="Salaire de Base:").pack(pady=(10, 0))
        sal = tk.Entry(modal, width=30); sal.pack()
        
        def save():
            try:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                cursor.execute("INSERT INTO hr_employees (full_name, position, base_salary) VALUES (?, ?, ?)", 
                               (name.get(), pos.get(), float(sal.get())))
                conn.commit()
                conn.close()
                modal.destroy()
                self.load_data()
            except: pass
        
        tk.Button(modal, text="Engager", bg="#2ecc71", fg="white", command=save).pack(pady=20)

    def save_advance(self):
        sel_emp = self.cb_emp.get()
        amount = self.ent_amount.get()
        
        if not sel_emp or not amount:
            messagebox.showwarning("Erreur", "Veuillez remplir tous les champs.")
            return
            
        try:
            emp_id = sel_emp.split(" - ")[0]
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("INSERT INTO hr_transactions (emp_id, type, amount, date) VALUES (?, 'AVANCE', ?, ?)",
                           (emp_id, float(amount), datetime.now().strftime("%Y-%m-%d")))
            
            # Record in Caisse as well (Disbursement)
            from database import add_transaction
            add_transaction(datetime.now().strftime("%Y-%m-%d"), 
                           f"Avance sur salaire", 
                           float(amount), "expense", "Salaire", "Espèce", 
                           partner=sel_emp.split(" - ")[1])
            
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", "Avance enregistrée et déduite de la caisse.")
            self.ent_amount.delete(0, tk.END)
            self.load_data()
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
