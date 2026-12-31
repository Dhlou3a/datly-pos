"""
Sales Operations Module - Edit and Delete Sales
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class ModifierVenteWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Modifier Vente")
        self.window.geometry("900x600")
        self.window.configure(bg="#ecf0f1")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 900) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"900x600+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.selected_sale = None
        self.create_layout()
        self.load_recent_sales()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#f39c12", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🖊️ Modifier Vente", font=("Segoe UI", 14, "bold"),
                 bg="#f39c12", fg="white").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Sales list
        tk.Label(content, text="Ventes récentes (50 dernières):", bg="white",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 10))
        
        # Table
        cols = ("ID", "Date", "Montant", "Articles", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        
        self.tree.pack(fill="both", expand=True, pady=(0, 20))
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.bind("<Double-1>", lambda e: self.edit_selected_sale())
        
        # Buttons
        button_frame = tk.Frame(content, bg="white")
        button_frame.pack(fill="x")
        
        tk.Button(button_frame, text="✏️ Modifier", bg="#3498db", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=8,
                  command=self.edit_selected_sale).pack(side="left", padx=(0, 10))
        
        tk.Button(button_frame, text="🔄 Actualiser", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=8,
                  command=self.load_recent_sales).pack(side="left", padx=(0, 10))
        
        tk.Button(button_frame, text="✕ Fermer", bg="#7f8c8d", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=8,
                  command=self.window.destroy).pack(side="left")
    
    def load_recent_sales(self):
        """Load recent sales from database"""
        # Clear existing
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get recent sales from caisse
            cursor.execute("""
                SELECT id, date, amount, description, category
                FROM caisse
                WHERE type = 'IN'
                ORDER BY date DESC, id DESC
                LIMIT 50
            """)
            
            for row in cursor.fetchall():
                sale_id, date, amount, description, category = row
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    sale_id,
                    date,
                    f"{amount:,.3f}",
                    description or "Vente",
                    category or "Vente"
                ), tags=(zebra_tag,))
            
            conn.close()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du chargement: {e}")
    
    def edit_selected_sale(self):
        """Edit the selected sale"""
        selected = self.tree.selection()
        if not selected:
            # messagebox.showwarning("Attention", "Veuillez sélectionner une vente.")
            return
        
        values = self.tree.item(selected[0])['values']
        sale_id = values[0]
        
        # For now, show a simple edit dialog
        messagebox.showinfo("Modifier Vente", 
                           f"Fonctionnalité en cours de développement.\n\n"
                           f"Vente ID: {sale_id}\n"
                           f"Montant: {values[2]}\n\n"
                           f"Cette fonctionnalité permettra de modifier les détails de la vente.")


class SupprimerVenteWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Supprimer Vente")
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
        self.load_recent_sales()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#e74c3c", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="❌ Supprimer Vente", font=("Segoe UI", 14, "bold"),
                 bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=10)
        
        # Warning
        warning = tk.Frame(self.window, bg="#fff3cd", bd=1, relief="solid")
        warning.pack(fill="x", padx=20, pady=(20, 0))
        
        tk.Label(warning, text="⚠️ Attention: La suppression d'une vente est irréversible!",
                 bg="#fff3cd", fg="#856404", font=("Segoe UI", 9, "bold")).pack(pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Sales list
        tk.Label(content, text="Ventes récentes (50 dernières):", bg="white",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 10))
        
        # Table
        cols = ("ID", "Date", "Montant", "Articles", "Statut")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=12)
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        
        self.tree.pack(fill="both", expand=True, pady=(0, 20))
        
        # Buttons
        button_frame = tk.Frame(content, bg="white")
        button_frame.pack(fill="x")
        
        tk.Button(button_frame, text="🗑️ Supprimer", bg="#e74c3c", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=8,
                  command=self.delete_selected_sale).pack(side="left", padx=(0, 10))
        
        tk.Button(button_frame, text="🔄 Actualiser", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=8,
                  command=self.load_recent_sales).pack(side="left", padx=(0, 10))
        
        tk.Button(button_frame, text="✕ Fermer", bg="#7f8c8d", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=20, pady=8,
                  command=self.window.destroy).pack(side="left")
    
    def load_recent_sales(self):
        """Load recent sales from database"""
        # Clear existing
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Get recent sales from caisse
            cursor.execute("""
                SELECT id, date, amount, description, category
                FROM caisse
                WHERE type = 'IN'
                ORDER BY date DESC, id DESC
                LIMIT 50
            """)
            
            for row in cursor.fetchall():
                sale_id, date, amount, description, category = row
                zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(
                    sale_id,
                    date,
                    f"{amount:,.3f}",
                    description or "Vente",
                    category or "Active"
                ), tags=(zebra_tag,))
            
            conn.close()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du chargement: {e}")
    
    def delete_selected_sale(self):
        """Delete the selected sale"""
        selected = self.tree.selection()
        if not selected:
            # messagebox.showwarning("Attention", "Veuillez sélectionner une vente.")
            return
        
        values = self.tree.item(selected[0])['values']
        sale_id = values[0]
        amount = values[2]
        
        # Confirm deletion
        confirm_msg = f"""
⚠️ CONFIRMATION DE SUPPRESSION

Vente ID: {sale_id}
Montant: {amount} TND
Date: {values[1]}

Cette action va:
- Marquer la vente comme annulée
- Enregistrer l'annulation dans le journal

Voulez-vous continuer?
        """
        
        if not messagebox.askyesno("Confirmation", confirm_msg):
            return
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Mark as cancelled (update description)
            cursor.execute("""
                UPDATE caisse
                SET description = description || ' [ANNULÉE]',
                    category = 'Annulée'
                WHERE id = ?
            """, (sale_id,))
            
            # Log the cancellation
            cursor.execute("""
                INSERT INTO caisse (type, amount, description, date, category, payment_method)
                VALUES (?, ?, ?, ?, ?, ?)
            """, ("OUT", float(amount.replace(",", "").replace(" TND", "")),
                  f"Annulation vente #{sale_id}",
                  datetime.now().strftime("%Y-%m-%d"),
                  "Annulation",
                  "Système"))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", f"Vente #{sale_id} annulée avec succès!")
            
            # Refresh list
            self.load_recent_sales()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la suppression: {e}")
