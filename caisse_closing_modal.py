import tkinter as tk
from tkinter import ttk
import sqlite3
from database import DB_NAME
from datetime import datetime
import pro_dialog as messagebox

class CaisseClosingModal:
    def __init__(self, parent, software_total, callback, current_user="ADMIN", physical_total_val=0.0):
        self.parent = parent
        self.software_total = software_total
        self.callback = callback
        self.current_user = current_user
        self.physical_total = physical_total_val
        self.diff = self.physical_total - self.software_total
        from database import get_next_z_number
        self.z_number = get_next_z_number()
        self.create_window()

    def create_window(self):
        self.top = tk.Toplevel(self.parent)
        self.top.title(f"💰 Rapport Z N°{self.z_number:04d}")
        self.top.geometry("500x450")
        self.top.configure(bg="white")
        self.top.resizable(False, False)
        
        # Center in parent
        self.top.transient(self.parent)
        self.top.grab_set()

        # Modern Header (Brand Style)
        color = "#2c3e50"
        header = tk.Frame(self.top, bg=color, height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📑", font=("Segoe UI Emoji", 24), bg=color, fg="white").pack(side="left", padx=(20, 10))
        tk.Label(header, text=f"CLÔTURE DE CAISSE Z-{self.z_number:04d}", font=("Segoe UI", 14, "bold"), bg=color, fg="white").pack(side="left")

        # Body
        body = tk.Frame(self.top, bg="white", padx=40, pady=30)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="Veuillez confirmer les montants de clôture :", font=("Segoe UI", 11), bg="white", fg="#7f8c8d").pack(anchor="w", pady=(0, 20))

        # Totals Display
        totals_f = tk.Frame(body, bg="#f8f9fa", pady=20, padx=20, relief="flat")
        totals_f.pack(fill="x")
        
        # Helper for rows
        def add_row(parent, label, value, color="#2d3436", bold=False, large=False):
            f = tk.Frame(parent, bg="#f8f9fa")
            f.pack(fill="x", pady=5)
            font = ("Segoe UI", 12 if large else 10, "bold" if bold or large else "normal")
            tk.Label(f, text=label, font=font, bg="#f8f9fa", fg="#7f8c8d").pack(side="left")
            tk.Label(f, text=f"{value:,.3f} DT", font=font, bg="#f8f9fa", fg=color).pack(side="right")

        add_row(totals_f, "Solde Logiciel:", self.software_total)
        add_row(totals_f, "Solde Physique:", self.physical_total, color="#2980b9", bold=True)
        
        tk.Frame(totals_f, height=1, bg="#dfe6e9").pack(fill="x", pady=10)
        
        diff_color = "#27ae60" if abs(self.diff) < 0.001 else "#e74c3c"
        add_row(totals_f, "Écart de Caisse:", self.diff, color=diff_color, large=True)

        # Actions
        footer = tk.Frame(self.top, bg="#f8f9fa", pady=20, padx=40)
        footer.pack(fill="x")
        
        tk.Button(footer, text="VALIDER & GÉNÉRER RAPPORT Z", bg=color, fg="white", 
                  font=("Segoe UI", 10, "bold"), padx=25, pady=12, relief="flat", cursor="hand2",
                  command=self.save_closing).pack(fill="x", pady=(0, 10))
        
        tk.Button(footer, text="✕ Annuler", bg="#f8f9fa", fg="#95a5a6", command=self.top.destroy,
                  font=("Segoe UI", 9), relief="flat", cursor="hand2").pack()

    def save_closing(self):
        if not messagebox.askyesno("Confirmation", f"Voulez-vous valider le Rapport Z N°{self.z_number:04d}?\n\nCette action verrouillera le journal de caisse.", parent=self.top):
            return
            
        conn = None
        try:
            from database import get_db_connection
            conn = get_db_connection()
            c = conn.cursor()
            
            # Ensure closing_date columns exist (migration for older databases)
            try:
                c.execute("ALTER TABLE caisse_closings ADD COLUMN closing_date TEXT")
            except Exception as _err:
                print(f"[WARN] caisse_closing_modal.py:89: {_err}")
            try:
                c.execute("ALTER TABLE caisse_closings ADD COLUMN closing_time TEXT")
            except Exception as _err:
                print(f"[WARN] caisse_closing_modal.py:92: {_err}")

            now = datetime.now()
            
            # Simplified map (all denominations 0)
            data_map = {
                'billet_50': 0, 'billet_20': 0, 'billet_10': 0, 'billet_5': 0,
                'piece_2': 0, 'piece_1': 0, 'piece_500': 0, 'piece_200': 0,
                'piece_100': 0, 'piece_50': 0, 'piece_20': 0, 'piece_10': 0,
                'software_total': self.software_total,
                'physical_total': self.physical_total,
                'difference': self.diff,
                'z_number': self.z_number,
                'closed_by': self.current_user,
                'closing_date': now.strftime("%Y-%m-%d"),
                'closing_time': now.strftime("%H:%M:%S"),
            }
            
            columns = ", ".join(data_map.keys())
            placeholders = ", ".join(["?"] * len(data_map))
            values = list(data_map.values())
            
            c.execute(f"INSERT INTO caisse_closings ({columns}) VALUES ({placeholders})", values)
            closing_id = c.lastrowid
            
            # Lock existing transactions
            c.execute("UPDATE caisse SET status = 'Closed' WHERE status IS NULL OR status IN ('Validé', 'Open', 'En attente')")
            
            # Commit and CLOSE connection BEFORE calling log_audit_event
            # (prevents "database is locked" from two concurrent connections)
            conn.commit()
            conn.close()
            
            # Now safe to audit log (no active connection to conflict with)
            from database import log_audit_event
            log_audit_event("Z_REPORT_CREATED", "caisse_closings", closing_id, self.current_user, 
                           f"Rapport Z N°{self.z_number} validé. Total: {self.physical_total:.3f} DT")
            
            # Print Z-Report
            try:
                from print_fiscal import print_z_report
                print_z_report(data_map)
            except Exception as e:
                print(f"Z-Report Print Error: {e}")
            
            messagebox.showinfo("Succès", f"Rapport Z N°{self.z_number:04d} validé.\nLe journal est maintenant verrouillé.", parent=self.top)
            self.callback()
            self.top.destroy()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"Échec de la clôture: {e}", parent=self.top)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
