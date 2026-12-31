"""
COMPLETE Tunisian Client Management - Professional Grade
Rich forms with ALL necessary business information
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime

class AddClientWindow:
    """Simplified Premium Client Form - Only 5 Essential Fields"""
    def __init__(self, parent, client_id=None, callback=None):
        self.client_id = client_id
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.title("Nouveau Client" if not client_id else "Modifier Client")
        self.window.configure(bg="#f5f6fa")
        
        # Premium Sizing
        width, height = 500, 750
        x = (self.window.winfo_screenwidth() - width) // 2
        y = max(10, (self.window.winfo_screenheight() - height) // 2 - 20)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
        self.window.resizable(False, False)
        
        # Styles
        self.colors = {
            "primary": "#2c3e50",
            "action": "#27ae60",
            "bg": "#f5f6fa",
            "card": "#ffffff",
            "text": "#2d3436"
        }
        
        self.fonts = {
            "header": ("Segoe UI", 16, "bold"),
            "label": ("Segoe UI", 11, "bold"),
            "entry": ("Segoe UI", 13),
            "btn": ("Segoe UI", 12, "bold")
        }
        
        self.entries = {}
        self.create_premium_form()
        
        if client_id:
            self.load_client_data()

    def create_premium_form(self):
        # Header
        header = tk.Frame(self.window, bg=self.colors["primary"], height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="👤 NOUVEAU CLIENT", 
                 font=self.fonts["header"], bg=self.colors["primary"], fg="white").pack(expand=True)
        
        # Main Card Area
        card = tk.Frame(self.window, bg=self.colors["card"], padx=30, pady=30, relief="solid", bd=0)
        card.pack(fill="both", expand=True, padx=20, pady=20)
        
        fields = [
            ("👥 Nom / Raison Sociale *", "nom", "Ex: Jean Dupont ou SARL Datly"),
            ("📞 Numéro de Téléphone", "telephone", "Ex: +216 12 345 678"),
            ("📍 Adresse complète", "adresse", "Rue, Ville, Code Postal"),
            ("💰 Limite de Crédit (TND)", "limite_credit", "Ex: 500.000"),
        ]
        
        # Social Media section
        tk.Label(card, text="🌐 Réseaux Sociaux", font=self.fonts["label"], 
                  bg=self.colors["card"], fg=self.colors["text"]).pack(anchor="w", pady=(10, 0))
        
        social_f = tk.Frame(card, bg=self.colors["card"])
        social_f.pack(fill="x", pady=5)
        
        self.social_type_var = tk.StringVar(value="Facebook")
        social_opt = ttk.Combobox(social_f, textvariable=self.social_type_var, 
                                 values=["Facebook", "Instagram", "Twitter", "WhatsApp"],
                                 font=self.fonts["entry"], state="readonly", width=12)
        social_opt.pack(side="left", padx=(0, 10))
        
        self.entries["social_handle"] = tk.Entry(social_f, font=self.fonts["entry"], bg="#f9f9f9", 
                                              bd=1, relief="solid", highlightthickness=0)
        self.entries["social_handle"].pack(side="left", fill="x", expand=True, ipady=8)
        
        for i, (label_text, key, hint) in enumerate(fields):
            lbl = tk.Label(card, text=label_text, font=self.fonts["label"], 
                          bg=self.colors["card"], fg=self.colors["text"])
            lbl.pack(anchor="w", pady=(10, 0))
            
            ent = tk.Entry(card, font=self.fonts["entry"], bg="#f9f9f9", 
                          bd=1, relief="solid", highlightthickness=0)
            ent.pack(fill="x", pady=(5, 15), ipady=8)
            self.entries[key] = ent
        
        # Notes field (Text)
        tk.Label(card, text="📝 Notes / Observations", font=self.fonts["label"], 
                 bg=self.colors["card"], fg=self.colors["text"]).pack(anchor="w")
        self.entries["notes"] = tk.Text(card, font=self.fonts["entry"], bg="#f9f9f9", 
                                     bd=1, relief="solid", height=3)
        self.entries["notes"].pack(fill="x", pady=(5, 20))
        
        # Buttons
        btn_frame = tk.Frame(card, bg=self.colors["card"])
        btn_frame.pack(fill="x", side="bottom")
        
        tk.Button(btn_frame, text="SAUVEGARDER 💾", bg=self.colors["action"], fg="white",
                  font=self.fonts["btn"], bd=0, relief="flat", padx=20, pady=12,
                  command=self.save_client).pack(fill="x", side="top", pady=5)
        
        tk.Button(btn_frame, text="ANNULER", bg="#b2bec3", fg="white",
                  font=self.fonts["btn"], bd=0, relief="flat", padx=20, pady=8,
                  command=self.window.destroy).pack(fill="x", side="top")

    def load_client_data(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT nom, telephone, adresse, solde, social_type, social_handle FROM clients WHERE id = ?", (self.client_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                self.entries["nom"].insert(0, row[0] or "")
                self.entries["telephone"].insert(0, row[1] or "")
                self.entries["adresse"].insert(0, row[2] or "")
                self.entries["limite_credit"].insert(0, str(row[3]) if row[3] is not None else "0.000")
                if row[4]: self.social_type_var.set(row[4])
                if row[5]: self.entries["social_handle"].insert(0, row[5])
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du chargement: {e}", parent=self.window)

    def save_client(self):
        nom = self.entries["nom"].get().strip()
        tel = self.entries["telephone"].get().strip()
        adr = self.entries["adresse"].get().strip()
        limit = self.entries["limite_credit"].get().strip()
        social_type = self.social_type_var.get()
        social_handle = self.entries["social_handle"].get().strip()
        notes = self.entries["notes"].get("1.0", tk.END).strip()
        
        if not nom:
            messagebox.showwarning("Attention", "Le nom du client est obligatoire.", parent=self.window)
            return
            
        try:
            limit_val = float(limit) if limit else 0.0
            conn = get_db_connection()
            cursor = conn.cursor()
            
            if self.client_id:
                # Edit: update name, phone, address — DON'T overwrite solde
                cursor.execute("""
                    UPDATE clients SET nom = ?, telephone = ?, adresse = ?, social_type = ?, social_handle = ?
                    WHERE id = ?
                """, (nom, tel, adr, social_type, social_handle, self.client_id))
            else:
                # New client: solde starts at 0 (not the credit limit)
                cursor.execute("""
                    INSERT INTO clients (nom, telephone, adresse, email, ville, solde, social_type, social_handle)
                    VALUES (?, ?, ?, '', '', 0, ?, ?)
                """, (nom, tel, adr, social_type, social_handle))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("Succès", "Client enregistré avec succès!", parent=self.window)
            if self.callback:
                self.callback()
            self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {e}", parent=self.window)
