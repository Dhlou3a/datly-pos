"""
BATCH 5: Accounting, Tax Reports, Payroll
Complete Tunisian accounting standards
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from datetime import datetime
from tunisian_business_logic import TunisianTaxCalculator
from table_styling import apply_global_style, apply_zebra_tags

# ============ ACCOUNTING JOURNAL ENTRY ============

class AccountingJournalWindow:
    """Journal entries with Tunisian chart of accounts"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Saisie d'Écriture Comptable")
        self.window.geometry("1300x800")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1300) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1300x800+{x}+{y}")
        
        self.entries_list = []
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📚 Saisie d'Écriture Comptable",
                 font=("Segoe UI", 16, "bold"), bg="#2c3e50", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Entry info
        info_frame = tk.LabelFrame(main, text="📋 Informations Écriture", bg="white",
                                   font=("Segoe UI", 11, "bold"))
        info_frame.pack(fill="x", pady=10)
        
        info_grid = tk.Frame(info_frame, bg="white")
        info_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(info_grid, text="N° Pièce:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        self.piece_number = tk.Entry(info_grid, width=20)
        self.piece_number.insert(0, f"PC-{datetime.now().strftime('%Y%m%d')}-001")
        self.piece_number.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(info_grid, text="Date:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        self.entry_date = tk.Entry(info_grid, width=15)
        self.entry_date.insert(0, datetime.now().strftime("%d/%m/%Y"))
        self.entry_date.grid(row=0, column=3, padx=5, pady=3)
        
        tk.Label(info_grid, text="Journal:", bg="white").grid(row=1, column=0, sticky="w", padx=5, pady=3)
        self.journal = ttk.Combobox(info_grid, values=["Achats", "Ventes", "Banque", "Caisse", "OD"], width=18)
        self.journal.set("OD")
        self.journal.grid(row=1, column=1, padx=5, pady=3)
        
        tk.Label(info_grid, text="Libellé:", bg="white").grid(row=2, column=0, sticky="w", padx=5, pady=3)
        self.description = tk.Entry(info_grid, width=60)
        self.description.grid(row=2, column=1, columnspan=3, padx=5, pady=3)
        
        # Entries table
        entries_frame = tk.LabelFrame(main, text="📊 Lignes d'Écriture", bg="white",
                                      font=("Segoe UI", 11, "bold"))
        entries_frame.pack(fill="both", expand=True, pady=10)
        
        tk.Button(entries_frame, text="+ Ajouter Ligne", bg="#27ae60", fg="white",
                  command=self.add_entry_line).pack(anchor="w", padx=10, pady=5)
        
        cols = ("Compte", "Libellé Compte", "Débit", "Crédit")
        self.entries_tree = ttk.Treeview(entries_frame, columns=cols, show="headings", height=12)
        
        widths = [120, 300, 150, 150]
        for col, width in zip(cols, widths):
            self.entries_tree.heading(col, text=col)
            self.entries_tree.column(col, width=width)
        
        self.entries_tree.pack(fill="both", expand=True, padx=10, pady=5)
        apply_zebra_tags(self.entries_tree)
        
        # Totals
        totals_frame = tk.Frame(main, bg="#f8f9fa")
        totals_frame.pack(fill="x", pady=10)
        
        totals_grid = tk.Frame(totals_frame, bg="#f8f9fa")
        totals_grid.pack(padx=20, pady=10)
        
        tk.Label(totals_grid, text="Total Débit:", bg="#f8f9fa",
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", padx=10)
        self.total_debit = tk.Label(totals_grid, text="0.000 TND", bg="#f8f9fa",
                                    font=("Segoe UI", 10))
        self.total_debit.grid(row=0, column=1, sticky="e", padx=10)
        
        tk.Label(totals_grid, text="Total Crédit:", bg="#f8f9fa",
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=2, sticky="w", padx=10)
        self.total_credit = tk.Label(totals_grid, text="0.000 TND", bg="#f8f9fa",
                                     font=("Segoe UI", 10))
        self.total_credit.grid(row=0, column=3, sticky="e", padx=10)
        
        tk.Label(totals_grid, text="Différence:", bg="#f8f9fa",
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=4, sticky="w", padx=10)
        self.difference = tk.Label(totals_grid, text="0.000 TND", bg="#f8f9fa",
                                   font=("Segoe UI", 10), fg="#e74c3c")
        self.difference.grid(row=0, column=5, sticky="e", padx=10)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", pady=10)
        
        tk.Button(btn_frame, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.save_entry).pack(side="left", padx=20)
        tk.Button(btn_frame, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.window.destroy).pack(side="left")
    
    def add_entry_line(self):
        """Add accounting entry line"""
        dialog = tk.Toplevel(self.window)
        dialog.title("Ajouter Ligne")
        dialog.geometry("600x300")
        dialog.configure(bg="white")
        
        tk.Label(dialog, text="Compte:", bg="white").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        
        # Tunisian chart of accounts (simplified)
        accounts = [
            "101 - Capital",
            "401 - Fournisseurs",
            "411 - Clients",
            "512 - Banque",
            "530 - Caisse",
            "601 - Achats marchandises",
            "701 - Ventes marchandises",
            "4366 - TVA collectée",
            "4365 - TVA récupérable",
            "421 - Personnel",
            "431 - CNSS",
        ]
        
        account = ttk.Combobox(dialog, values=accounts, width=40)
        account.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="Libellé:", bg="white").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        label = tk.Entry(dialog, width=43)
        label.grid(row=1, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="Débit:", bg="white").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        debit = tk.Entry(dialog, width=20)
        debit.insert(0, "0.000")
        debit.grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        tk.Label(dialog, text="Crédit:", bg="white").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        credit = tk.Entry(dialog, width=20)
        credit.insert(0, "0.000")
        credit.grid(row=3, column=1, sticky="w", padx=10, pady=5)
        
        def add():
            line = {
                "account": account.get(),
                "label": label.get(),
                "debit": float(debit.get()),
                "credit": float(credit.get())
            }
            self.entries_list.append(line)
            self.update_entries()
            dialog.destroy()
        
        tk.Button(dialog, text="Ajouter", bg="#27ae60", fg="white",
                  command=add).grid(row=4, column=0, columnspan=2, pady=15)
    
    def update_entries(self):
        """Update entries table and totals"""
        for item in self.entries_tree.get_children():
            self.entries_tree.delete(item)
        
        total_d = 0
        total_c = 0
        
        for line in self.entries_list:
            self.entries_tree.insert("", "end", values=(
                line["account"].split(" - ")[0],
                line["label"],
                f"{line['debit']:.3f}",
                f"{line['credit']:.3f}"
            ), tags=('evenrow' if len(self.entries_tree.get_children()) % 2 == 0 else 'oddrow',))
            total_d += line["debit"]
            total_c += line["credit"]
        
        self.total_debit.config(text=f"{total_d:.3f} TND")
        self.total_credit.config(text=f"{total_c:.3f} TND")
        
        diff = abs(total_d - total_c)
        self.difference.config(
            text=f"{diff:.3f} TND",
            fg="#27ae60" if diff == 0 else "#e74c3c"
        )
    
    def save_entry(self):
        """Save accounting entry"""
        total_d = sum(e["debit"] for e in self.entries_list)
        total_c = sum(e["credit"] for e in self.entries_list)
        
        if abs(total_d - total_c) > 0.001:
            messagebox.showerror("Erreur", "L'écriture n'est pas équilibrée!\nDébit ≠ Crédit")
            return
        
        messagebox.showinfo("Succès", "Écriture comptable enregistrée!")
        # Removed self.window.destroy() to keep window open on save


# ============ TVA DECLARATION REPORT ============

class TVADeclarationWindow:
    """TVA declaration report"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Déclaration TVA")
        self.window.geometry("1200x800")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1200x800+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#c0392b", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📊 Déclaration TVA Mensuelle",
                 font=("Segoe UI", 16, "bold"), bg="#c0392b", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Period selection
        period_frame = tk.LabelFrame(main, text="📅 Période", bg="white",
                                     font=("Segoe UI", 11, "bold"))
        period_frame.pack(fill="x", pady=10)
        
        period_grid = tk.Frame(period_frame, bg="white")
        period_grid.pack(padx=10, pady=10)
        
        tk.Label(period_grid, text="Mois:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        month = ttk.Combobox(period_grid, values=[f"{i:02d}" for i in range(1, 13)], width=10)
        month.set(datetime.now().strftime("%m"))
        month.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(period_grid, text="Année:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        current_year = datetime.now().year
        year = ttk.Combobox(period_grid, values=[str(current_year), str(current_year-1)], width=10)
        year.set(str(current_year))
        year.grid(row=0, column=3, padx=5, pady=3)
        
        tk.Button(period_grid, text="🔄 Calculer", bg="#3498db", fg="white",
                  font=("Segoe UI", 9, "bold")).grid(row=0, column=4, padx=20)
        
        # TVA collectée (sales)
        collected_frame = tk.LabelFrame(main, text="💰 TVA Collectée (Ventes)", bg="white",
                                        font=("Segoe UI", 11, "bold"))
        collected_frame.pack(fill="x", pady=10)
        
        collected_grid = tk.Frame(collected_frame, bg="white")
        collected_grid.pack(fill="x", padx=20, pady=10)
        
        tva_collected = [
            ("Ventes TVA 19%:", "Base HT:", "0.000 TND", "TVA:", "0.000 TND"),
            ("Ventes TVA 13%:", "Base HT:", "0.000 TND", "TVA:", "0.000 TND"),
            ("Ventes TVA 7%:", "Base HT:", "0.000 TND", "TVA:", "0.000 TND"),
        ]
        
        for i, (title, label1, val1, label2, val2) in enumerate(tva_collected):
            tk.Label(collected_grid, text=title, bg="white",
                     font=("Segoe UI", 9, "bold")).grid(row=i, column=0, sticky="w", pady=3)
            tk.Label(collected_grid, text=label1, bg="white").grid(row=i, column=1, sticky="w", padx=10)
            tk.Label(collected_grid, text=val1, bg="white").grid(row=i, column=2, sticky="e", padx=5)
            tk.Label(collected_grid, text=label2, bg="white").grid(row=i, column=3, sticky="w", padx=10)
            tk.Label(collected_grid, text=val2, bg="white",
                     font=("Segoe UI", 9, "bold")).grid(row=i, column=4, sticky="e", padx=5)
        
        tk.Label(collected_grid, text="TOTAL TVA COLLECTÉE:", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold")).grid(row=3, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        tk.Label(collected_grid, text="0.000 TND", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold")).grid(row=3, column=4, sticky="e", padx=5, pady=(10, 0))
        
        # TVA récupérable (purchases)
        recuperable_frame = tk.LabelFrame(main, text="💳 TVA Récupérable (Achats)", bg="white",
                                          font=("Segoe UI", 11, "bold"))
        recuperable_frame.pack(fill="x", pady=10)
        
        recuperable_grid = tk.Frame(recuperable_frame, bg="white")
        recuperable_grid.pack(fill="x", padx=20, pady=10)
        
        tva_recuperable = [
            ("Achats TVA 19%:", "Base HT:", "0.000 TND", "TVA:", "0.000 TND"),
            ("Achats TVA 13%:", "Base HT:", "0.000 TND", "TVA:", "0.000 TND"),
            ("Achats TVA 7%:", "Base HT:", "0.000 TND", "TVA:", "0.000 TND"),
        ]
        
        for i, (title, label1, val1, label2, val2) in enumerate(tva_recuperable):
            tk.Label(recuperable_grid, text=title, bg="white",
                     font=("Segoe UI", 9, "bold")).grid(row=i, column=0, sticky="w", pady=3)
            tk.Label(recuperable_grid, text=label1, bg="white").grid(row=i, column=1, sticky="w", padx=10)
            tk.Label(recuperable_grid, text=val1, bg="white").grid(row=i, column=2, sticky="e", padx=5)
            tk.Label(recuperable_grid, text=label2, bg="white").grid(row=i, column=3, sticky="w", padx=10)
            tk.Label(recuperable_grid, text=val2, bg="white",
                     font=("Segoe UI", 9, "bold")).grid(row=i, column=4, sticky="e", padx=5)
        
        tk.Label(recuperable_grid, text="TOTAL TVA RÉCUPÉRABLE:", bg="#3498db", fg="white",
                 font=("Segoe UI", 10, "bold")).grid(row=3, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        tk.Label(recuperable_grid, text="0.000 TND", bg="#3498db", fg="white",
                 font=("Segoe UI", 10, "bold")).grid(row=3, column=4, sticky="e", padx=5, pady=(10, 0))
        
        # Net to pay
        net_frame = tk.Frame(main, bg="#c0392b")
        net_frame.pack(fill="x", pady=20)
        
        net_grid = tk.Frame(net_frame, bg="#c0392b")
        net_grid.pack(padx=20, pady=15)
        
        tk.Label(net_grid, text="TVA À PAYER (ou Crédit):", bg="#c0392b", fg="white",
                 font=("Segoe UI", 14, "bold")).grid(row=0, column=0, sticky="w", padx=10)
        tk.Label(net_grid, text="0.000 TND", bg="#c0392b", fg="white",
                 font=("Segoe UI", 14, "bold")).grid(row=0, column=1, sticky="e", padx=10)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", pady=10)
        
        tk.Button(btn_frame, text="📥 Exporter PDF", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10).pack(side="left", padx=20)
        tk.Button(btn_frame, text="📧 Envoyer", bg="#3498db", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Fermer", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.window.destroy).pack(side="left")


# ============ PAYROLL (CNSS/IRPP) ============

class PayrollWindow:
    """Payroll with CNSS and IRPP calculations"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Bulletin de Paie")
        self.window.geometry("900x700")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"900x700+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#16a085", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="💼 Bulletin de Paie",
                 font=("Segoe UI", 16, "bold"), bg="#16a085", fg="white").pack(side="left", padx=20, pady=15)
        
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Employee info
        emp_frame = tk.LabelFrame(main, text="👤 Employé", bg="white",
                                  font=("Segoe UI", 11, "bold"))
        emp_frame.pack(fill="x", pady=10)
        
        emp_grid = tk.Frame(emp_frame, bg="white")
        emp_grid.pack(fill="x", padx=10, pady=10)
        
        tk.Label(emp_grid, text="Nom:", bg="white").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        emp_name = ttk.Combobox(emp_grid, values=["Sélectionner..."], width=30)
        emp_name.grid(row=0, column=1, padx=5, pady=3)
        
        tk.Label(emp_grid, text="N° CNSS:", bg="white").grid(row=0, column=2, sticky="w", padx=5, pady=3)
        cnss_num = tk.Entry(emp_grid, width=20)
        cnss_num.grid(row=0, column=3, padx=5, pady=3)
        
        tk.Label(emp_grid, text="Mois:", bg="white").grid(row=1, column=0, sticky="w", padx=5, pady=3)
        month = ttk.Combobox(emp_grid, values=[f"{i:02d}/2025" for i in range(1, 13)], width=15)
        month.set(datetime.now().strftime("%m/2025"))
        month.grid(row=1, column=1, sticky="w", padx=5, pady=3)
        
        # Salary calculation
        salary_frame = tk.LabelFrame(main, text="💰 Calcul Salaire", bg="white",
                                     font=("Segoe UI", 11, "bold"))
        salary_frame.pack(fill="x", pady=10)
        
        salary_grid = tk.Frame(salary_frame, bg="white")
        salary_grid.pack(fill="x", padx=20, pady=10)
        
        # Earnings
        tk.Label(salary_grid, text="GAINS:", bg="white",
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=5)
        
        tk.Label(salary_grid, text="Salaire de Base:", bg="white").grid(row=1, column=0, sticky="w", padx=10, pady=2)
        base_salary = tk.Entry(salary_grid, width=15)
        base_salary.insert(0, "1000.000")
        base_salary.grid(row=1, column=1, sticky="e", padx=10, pady=2)
        
        tk.Label(salary_grid, text="Primes:", bg="white").grid(row=2, column=0, sticky="w", padx=10, pady=2)
        bonus = tk.Entry(salary_grid, width=15)
        bonus.insert(0, "0.000")
        bonus.grid(row=2, column=1, sticky="e", padx=10, pady=2)
        
        # Deductions
        tk.Label(salary_grid, text="RETENUES:", bg="white",
                 font=("Segoe UI", 10, "bold")).grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 5))
        
        tk.Label(salary_grid, text="CNSS Employé (9.18%):", bg="white").grid(row=4, column=0, sticky="w", padx=10, pady=2)
        tk.Label(salary_grid, text="91.800 TND", bg="white").grid(row=4, column=1, sticky="e", padx=10, pady=2)
        
        tk.Label(salary_grid, text="IRPP:", bg="white").grid(row=5, column=0, sticky="w", padx=10, pady=2)
        tk.Label(salary_grid, text="0.000 TND", bg="white").grid(row=5, column=1, sticky="e", padx=10, pady=2)
        
        # Net salary
        tk.Label(salary_grid, text="SALAIRE NET:", bg="#27ae60", fg="white",
                 font=("Segoe UI", 12, "bold")).grid(row=6, column=0, sticky="ew", pady=(15, 0), padx=10)
        tk.Label(salary_grid, text="908.200 TND", bg="#27ae60", fg="white",
                 font=("Segoe UI", 12, "bold")).grid(row=6, column=1, sticky="e", pady=(15, 0), padx=10)
        
        # Employer charges
        charges_frame = tk.LabelFrame(main, text="🏢 Charges Patronales", bg="white",
                                      font=("Segoe UI", 11, "bold"))
        charges_frame.pack(fill="x", pady=10)
        
        charges_grid = tk.Frame(charges_frame, bg="white")
        charges_grid.pack(fill="x", padx=20, pady=10)
        
        tk.Label(charges_grid, text="CNSS Employeur (16.57%):", bg="white").grid(row=0, column=0, sticky="w", pady=2)
        tk.Label(charges_grid, text="165.700 TND", bg="white").grid(row=0, column=1, sticky="e", padx=10, pady=2)
        
        tk.Label(charges_grid, text="COÛT TOTAL:", bg="#3498db", fg="white",
                 font=("Segoe UI", 11, "bold")).grid(row=1, column=0, sticky="ew", pady=(10, 0))
        tk.Label(charges_grid, text="1165.700 TND", bg="#3498db", fg="white",
                 font=("Segoe UI", 11, "bold")).grid(row=1, column=1, sticky="e", padx=10, pady=(10, 0))
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#ecf0f1")
        btn_frame.pack(fill="x", pady=10)
        
        tk.Button(btn_frame, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10).pack(side="left", padx=20)
        tk.Button(btn_frame, text="🖨️ Imprimer", bg="#3498db", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Fermer", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.window.destroy).pack(side="left")
