import tkinter as tk
from tkinter import ttk
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime, timedelta
import pro_dialog as messagebox

class DailyClosingView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        self.calculate_theoretical()

    def setup_ui(self):
        # Professional Cash Closing Interface
        self.main_frame = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_frame.pack(fill="both", expand=True, padx=40, pady=40)
        
        # Current date/time
        now = datetime.now()
        date_str = now.strftime("%A %d %B %Y").upper()
        time_str = now.strftime("%H:%M")

        # Header with date
        header = tk.Frame(self.main_frame, bg="#2c3e50", height=90)
        header.pack(fill="x", pady=(0, 20))
        header.pack_propagate(False)
        
        tk.Label(header, text="🔒 CLÔTURE DE CAISSE QUOTIDIENNE", font=("Segoe UI", 16, "bold"),
                 bg="#2c3e50", fg="white").pack(pady=(15, 0))
        tk.Label(header, text=f"📅  {date_str}   🕐 {time_str}", font=("Segoe UI", 10),
                 bg="#2c3e50", fg="#bdc3c7").pack()

        # Workspace
        content = tk.Frame(self.main_frame, bg="white", relief="solid", bd=1, padx=30, pady=30)
        content.pack(expand=True)

        # 1. Theoretical calculations
        theory_frame = tk.Frame(content, bg="white")
        theory_frame.pack(fill="x", pady=(0, 20))
        
        tk.Label(theory_frame, text="CAISSE THÉORIQUE (LOGICIEL)", font=("Segoe UI", 10, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
        tk.Label(theory_frame, text=f"Journée du : {now.strftime('%d/%m/%Y')}", font=("Segoe UI", 9), fg="#3498db", bg="white").pack(anchor="w", pady=(2,0))
        
        stats_frame = tk.Frame(theory_frame, bg="white")
        stats_frame.pack(fill="x", pady=10)
        
        self.lbl_start = self.create_stat_line(stats_frame, "Solde Ouverture:", "0.000 DT", 0)
        self.lbl_sales = self.create_stat_line(stats_frame, "(+) Total Ventes (Espèce):", "0.000 DT", 1, "#27ae60")
        self.lbl_exits = self.create_stat_line(stats_frame, "(-) Total Dépenses / Achats:", "0.000 DT", 2, "#e67e22")
        
        tk.Frame(stats_frame, height=2, bg="#dfe6e9").grid(row=3, column=0, columnspan=2, sticky="ew", pady=10)
        
        self.lbl_final = self.create_stat_line(stats_frame, "SOLDE THÉORIQUE FINAL:", "0.000 DT", 4, "#2c3e50", True)

        # 2. Daily count (Real cash)
        tk.Frame(content, height=2, bg="#dfe6e9").pack(fill="x", pady=20)
        
        tk.Label(content, text="COMPTAGE PHYSIQUE (RÉEL)", font=("Segoe UI", 10, "bold"), fg="#7f8c8d", bg="white").pack(anchor="w")
        
        count_frame = tk.Frame(content, bg="white", pady=20)
        count_frame.pack()
        
        tk.Label(count_frame, text="MONTANT TOTAL EN CAISSE (DT):", font=("Segoe UI", 12), bg="white").pack(side="left")
        self.ent_real = tk.Entry(count_frame, font=("Segoe UI", 14, "bold"), width=15, relief="solid", bd=2, justify="center")
        self.ent_real.pack(side="left", padx=20)
        self.ent_real.bind("<KeyRelease>", lambda e: self.update_gap())

        # 3. Gap Analysis
        self.gap_frame = tk.Frame(content, bg="#f8f9fa", padx=20, pady=15)
        self.gap_frame.pack(fill="x", pady=10)
        
        self.lbl_gap = tk.Label(self.gap_frame, text="ÉCART: 0.000 DT", font=("Segoe UI", 12, "bold"), bg="#f8f9fa")
        self.lbl_gap.pack()

        # 4. Final Action
        tk.Button(self.main_frame, text="💾 VALIDER LA CLÔTURE & GÉNÉRER RAPPORT", bg="#c0392b", fg="white", font=("Segoe UI", 12, "bold"), padx=50, pady=15, command=self.save_closing).pack(pady=20)

    def create_stat_line(self, parent, label, val, row, color="#2d3436", bold=False):
        font = ("Segoe UI", 11, "bold") if bold else ("Segoe UI", 10)
        tk.Label(parent, text=label, font=font, bg="white", fg="#7f8c8d").grid(row=row, column=0, sticky="w", pady=5)
        lbl = tk.Label(parent, text=val, font=font, bg="white", fg=color)
        lbl.grid(row=row, column=1, sticky="e", padx=50, pady=5)
        return lbl

    def calculate_theoretical(self):
        now = datetime.now()
        # Session starts at 4 AM. If current time is before 4 AM, we are in the session that started 4 AM yesterday.
        if now.hour < 4:
            session_start = now.replace(hour=4, minute=0, second=0, microsecond=0) - timedelta(days=1)
        else:
            session_start = now.replace(hour=4, minute=0, second=0, microsecond=0)
            
        session_start_str = session_start.strftime("%Y-%m-%d %H:%M:%S")
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Sales (income) in current session
            cursor.execute("""
                SELECT SUM(amount) FROM caisse 
                WHERE type IN ('income', 'recette', 'entrée', 'in') 
                AND date >= ? AND (status IS NULL OR status != 'Closed')
            """, (session_start_str,))
            sales = cursor.fetchone()[0] or 0.0
            
            # Exits (expense) in current session
            cursor.execute("""
                SELECT SUM(amount) FROM caisse 
                WHERE type IN ('expense', 'dépense', 'sortie', 'out') 
                AND date >= ? AND (status IS NULL OR status != 'Closed')
            """, (session_start_str,))
            exits = cursor.fetchone()[0] or 0.0
            
            # Theoretical Opening Balance:
            # The user specifically wants it to "return to 0" at 4 AM.
            # So we only consider movements in the session.
            start_bal = 0.0 
            
            total_now = start_bal + sales - exits
            self.theoretical_final = total_now
            
            self.lbl_start.config(text=f"{start_bal:.3f} DT")
            self.lbl_sales.config(text=f"{sales:.3f} DT")
            self.lbl_exits.config(text=f"{exits:.3f} DT")
            self.lbl_final.config(text=f"{total_now:.3f} DT")
            
            conn.close()
        except Exception as e:
            print(f"Closing Calc Error: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def update_gap(self):
        try:
            real = float((self.ent_real.get() or "0").strip().replace(",", "."))
            gap = real - self.theoretical_final
            
            color = "#27ae60" if gap == 0 else "#c0392b"
            text = f"ÉCART: {gap:+.3f} DT"
            if gap == 0: text = "CAISSE ÉQUILIBRÉE ✅"
            
            self.lbl_gap.config(text=text, fg=color)
        except Exception as _err:
            print(f"[WARN] daily_closing_view.py:143: {_err}")

    def save_closing(self):
        try:
            real_total = float((self.ent_real.get() or "0").strip().replace(",", "."))
        except ValueError:
            messagebox.showwarning("Attention", "Veuillez saisir un montant réel valide.")
            return

        if not self.ent_real.get():
            messagebox.showwarning("Attention", "Veuillez saisir le montant réel compté.")
            return
        
        # Use the advanced Fiscal Closing Modal (Billetage removed per user request)
        from caisse_closing_modal import CaisseClosingModal
        CaisseClosingModal(self.parent, self.theoretical_final, self.calculate_theoretical, physical_total_val=real_total)
