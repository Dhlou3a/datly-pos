"""
Promotions Management Module
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import tkcalendar
from database import DB_NAME, get_db_connection
from datetime import datetime

class ManagePromotionsWindow:
    """Manage promotions and discounts"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Promotions")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_promotions()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#e74c3c", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📢 Gestion des Promotions", font=("Segoe UI", 14, "bold"),
                 bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Add promotion section
        add_frame = tk.Frame(content, bg="#f8f9fa", relief="solid", bd=1)
        add_frame.pack(fill="x", pady=(0, 20), padx=10, ipady=10)
        
        tk.Label(add_frame, text="Nouvelle Promotion", bg="#f8f9fa",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=(5, 10))
        
        # Form fields
        fields_frame = tk.Frame(add_frame, bg="#f8f9fa")
        fields_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        # Name
        tk.Label(fields_frame, text="Nom:", bg="#f8f9fa", width=12, anchor="w").grid(row=0, column=0, padx=5, pady=5)
        self.name_var = tk.StringVar()
        tk.Entry(fields_frame, textvariable=self.name_var, width=30).grid(row=0, column=1, padx=5, pady=5)
        
        # Discount %
        tk.Label(fields_frame, text="Réduction (%):", bg="#f8f9fa", width=12, anchor="w").grid(row=0, column=2, padx=5, pady=5)
        self.discount_var = tk.StringVar()
        tk.Spinbox(fields_frame, textvariable=self.discount_var, from_=0, to=100, width=10).grid(row=0, column=3, padx=5, pady=5)
        
        # Start date
        tk.Label(fields_frame, text="Date début:", bg="#f8f9fa", width=12, anchor="w").grid(row=1, column=0, padx=5, pady=5)
        self.start_date_ent = tkcalendar.DateEntry(fields_frame, width=15, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.start_date_ent.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        # End date
        tk.Label(fields_frame, text="Date fin:", bg="#f8f9fa", width=12, anchor="w").grid(row=1, column=2, padx=5, pady=5)
        self.end_date_ent = tkcalendar.DateEntry(fields_frame, width=15, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.end_date_ent.grid(row=1, column=3, padx=5, pady=5, sticky="w")
        
        # Active checkbox
        self.active_var = tk.BooleanVar(value=True)
        tk.Checkbutton(fields_frame, text="Active", variable=self.active_var, bg="#f8f9fa").grid(row=2, column=0, columnspan=2, padx=5, pady=5, sticky="w")
        
        # Add button
        tk.Button(add_frame, text="+ Ajouter Promotion", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=20, pady=5,
                  command=self.add_promotion).pack(pady=(0, 10))
        
        # Promotions list
        tk.Label(content, text="Promotions actives et à venir:", bg="white",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 10))
        
        # Table
        cols = ("ID", "Nom", "Réduction", "Début", "Fin", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=10)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        widths = {"ID": 50, "Nom": 200, "Réduction": 100, "Début": 100, "Fin": 100, "Statut": 80}
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=widths.get(col, 100))
        
        self.tree.pack(fill="both", expand=True, pady=(0, 10))
        
        # Buttons
        button_frame = tk.Frame(content, bg="white")
        button_frame.pack(fill="x")
        
        tk.Button(button_frame, text="✏️ Modifier", bg="#3498db", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=15, pady=5,
                  command=self.edit_promotion).pack(side="left", padx=(0, 10))
        
        tk.Button(button_frame, text="🗑️ Supprimer", bg="#e74c3c", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=15, pady=5,
                  command=self.delete_promotion).pack(side="left", padx=(0, 10))
        
        tk.Button(button_frame, text="🔄 Actualiser", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=15, pady=5,
                  command=self.load_promotions).pack(side="left", padx=(0, 10))
        
        tk.Button(button_frame, text="✕ Fermer", bg="#7f8c8d", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=15, pady=5,
                  command=self.window.destroy).pack(side="left")
    
    def load_promotions(self):
        """Load promotions from database"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Create table if not exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS promotions (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    discount_percent REAL NOT NULL,
                    start_date TEXT,
                    end_date TEXT,
                    active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                SELECT id, name, discount_percent, start_date, end_date, active
                FROM promotions
                ORDER BY active DESC, start_date DESC
            """)
            
            for row in cursor.fetchall():
                promo_id, name, discount, start, end, active = row
                status = "✓ Active" if active else "✗ Inactive"
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    promo_id,
                    name,
                    f"{discount}%",
                    start or "",
                    end or "",
                    status
                ), tags=(zebra_tag,))
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_promotion(self):
        """Add new promotion"""
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning("Attention", "Veuillez entrer un nom de promotion.")
            return
        
        try:
            discount = float((self.discount_var.get() or "0").strip().replace(",", "."))
            if discount < 0 or discount > 100:
                messagebox.showwarning("Attention", "La réduction doit être entre 0 et 100%.")
                return
        except ValueError:
            messagebox.showwarning("Attention", "Réduction invalide.")
            return
        
        start_date = self.start_date_ent.get_date().strftime("%Y-%m-%d")
        end_date = self.end_date_ent.get_date().strftime("%Y-%m-%d")
        active = 1 if self.active_var.get() else 0
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO promotions (name, discount_percent, start_date, end_date, active)
                VALUES (?, ?, ?, ?, ?)
            """, (name, discount, start_date, end_date, active))
            conn.commit()
            conn.close()
            
            # Clear form
            self.name_var.set("")
            self.discount_var.set("")
            # DateEntry doesn't need clearing, stays at last val or reset to today
            
            self.load_promotions()
            messagebox.showinfo("Succès", "Promotion ajoutée!")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def edit_promotion(self):
        """Edit selected promotion"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Veuillez sélectionner une promotion.")
            return
        
        messagebox.showinfo("Modifier", "Fonctionnalité de modification en cours de développement.")
    
    def delete_promotion(self):
        """Delete selected promotion"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Veuillez sélectionner une promotion.")
            return
        
        if messagebox.askyesno("Confirmation", "Supprimer cette promotion?"):
            try:
                promo_id = self.tree.item(selected[0])['values'][0]
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM promotions WHERE id = ?", (promo_id,))
                conn.commit()
                conn.close()
                
                self.load_promotions()
                messagebox.showinfo("Succès", "Promotion supprimée!")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")
