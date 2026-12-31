"""
Complete Client Management Module
Handles all client-related operations
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
from complete_client_form import AddClientWindow  # Import complete form

# Base client management window
class ManageClientsWindow:
    """Main client management interface"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Clients")
        self.window.geometry("1000x600")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"1000x600+{x}+{y}")
        
        self.create_layout()
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.load_clients()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#3498db", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="👥 Gestion des Clients", font=("Segoe UI", 14, "bold"),
                 bg="#3498db", fg="white").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Search
        search_frame = tk.Frame(content, bg="white")
        search_frame.pack(fill="x", pady=(0, 10))
        
        tk.Label(search_frame, text="Rechercher:", bg="white").pack(side="left", padx=(0, 10))
        self.search_var = tk.StringVar()
        tk.Entry(search_frame, textvariable=self.search_var, width=30).pack(side="left", padx=(0, 10))
        tk.Button(search_frame, text="🔍", command=self.load_clients).pack(side="left")
        
        # Table
        cols = ("ID", "Nom", "Téléphone", "Email", "Ville", "Réseau", "Solde")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=15)
        
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        
        self.tree.pack(fill="both", expand=True, pady=(0, 10))
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons (Clean Datly 3-tone palette)
        btn_frame = tk.Frame(content, bg="white")
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="+ Nouveau", bg="#2563eb", fg="white", font=("Segoe UI", 9, "bold"),
                  relief="flat", bd=0, padx=14, pady=6, cursor="hand2",
                  command=self.add_client).pack(side="left", padx=(0, 8))
        tk.Button(btn_frame, text="Modifier", bg="#f1f5f9", fg="#1e293b", font=("Segoe UI", 9),
                  relief="flat", bd=0, padx=14, pady=6, cursor="hand2",
                  command=self.edit_client).pack(side="left", padx=(0, 8))
        tk.Button(btn_frame, text="Supprimer", bg="#fee2e2", fg="#b91c1c", font=("Segoe UI", 9),
                  relief="flat", bd=0, padx=14, pady=6, cursor="hand2",
                  command=self.delete_client).pack(side="left", padx=(0, 8))
        tk.Button(btn_frame, text="Fermer", bg="#f1f5f9", fg="#475569", font=("Segoe UI", 9),
                  relief="flat", bd=0, padx=14, pady=6, cursor="hand2",
                  command=self.window.destroy).pack(side="right")
    
    def load_clients(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Correct column names matching database.py schema:
            # nom, telephone, email, adresse, ville, solde
            search = f"%{self.search_var.get()}%"
            cursor.execute("""
                SELECT id, nom, telephone, email, ville, 
                       COALESCE(social_type, '') || ': ' || COALESCE(social_handle, ''), 
                       solde
                FROM clients
                WHERE nom LIKE ? OR telephone LIKE ? OR email LIKE ?
                ORDER BY nom
            """, (search, search, search))
            
            for i, row in enumerate(cursor.fetchall()):
                row_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(row_tag,))
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")
    
    def add_client(self):
        AddClientWindow(self.window, callback=self.load_clients)
    
    def edit_client(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Sélectionnez un client.")
            return
        client_id = self.tree.item(selected[0])['values'][0]
        AddClientWindow(self.window, client_id=client_id, callback=self.load_clients)
    
    def delete_client(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Sélectionnez un client.")
            return
        
        if messagebox.askyesno("Confirmation", "Supprimer ce client?"):
            try:
                client_id = self.tree.item(selected[0])['values'][0]
                client_name = self.tree.item(selected[0])['values'][1]
                solde = float(self.tree.item(selected[0])['values'][6] or 0)
                
                if abs(solde) > 0.001:
                    messagebox.showerror("Action Interdite", 
                                       f"Impossible de supprimer '{client_name}'.\n"
                                       f"Le solde actuel est de {solde:.3f} DT.\n"
                                       "Veuillez régulariser le compte avant suppression.", 
                                       parent=self.window)
                    return

                conn = get_db_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute("SELECT COALESCE(solde, 0) FROM clients WHERE id = ?", (client_id,))
                    srow = cursor.fetchone()
                    if srow and abs(float(srow[0] or 0)) > 0.001:
                        messagebox.showwarning("Suppression bloquée", f"Impossible de supprimer ce client : solde impayé ({float(srow[0]):.3f} DT).")
                        return
                    cursor.execute("DELETE FROM clients WHERE id = ?", (client_id,))
                    conn.commit()
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.close()
                self.load_clients()
                messagebox.showinfo("Succès", "Client supprimé!")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")



# Import complete implementations
from rich_loyalty_forms import ManageLoyaltyWindow, LoyaltySettingsWindow
from client_features_complete import (
    ClientsVentesReport,
    ManageReferralsWindow,
    ManageTraitesWindow,
    OverdueCreditsWindow
)


