import tkinter as tk
from tkinter import ttk, filedialog
import pro_dialog as messagebox
import sqlite3
import csv
from datetime import datetime

from database import DB_NAME, get_db_connection

class FournisseursTab:
    def __init__(self, master):
        self.master = master
        self.frame = tk.Frame(master, bg="#f5f7fa")
        
        from table_styling import apply_global_style
        apply_global_style(master)
        
        # Track selected fournisseur
        self.selected_id = None

        # --- Header with modern styling ---
        header_frame = tk.Frame(self.frame, bg="#4f8a8b", height=80)
        header_frame.pack(fill="x", pady=(0, 20))
        header_frame.pack_propagate(False)
        
        tk.Label(header_frame, text="Gestion des Fournisseurs", font=("Segoe UI", 24, "bold"), 
                 bg="#4f8a8b", fg="white").pack(expand=True)

        # --- Main content frame (Left: Form, Right: Table) ---
        main_content = tk.Frame(self.frame, bg="#f5f7fa")
        main_content.pack(fill="both", expand=True, padx=20, pady=10)

        # Left side - Form Frame
        left_frame = tk.Frame(main_content, bg="#ffffff", bd=1, relief="solid", padx=25, pady=25)
        left_frame.pack(side="left", fill="y", padx=(0, 20))
        left_frame.pack_propagate(False)
        # Manually set width for better separation
        left_frame.configure(width=400) 

        tk.Label(left_frame, text="Formulaire Fournisseur", font=("Segoe UI", 16, "bold"), 
                 bg="#ffffff", fg="#2c3e50").pack(anchor="w", pady=(0, 25))

        # Form fields with professional style
        field_frame = tk.Frame(left_frame, bg="#ffffff")
        field_frame.pack(fill="both")

        # Name
        tk.Label(field_frame, text="Nom / Raison Sociale:", font=("Segoe UI", 11), bg="#ffffff", fg="#333").grid(
            row=0, column=0, sticky="w", pady=10, padx=5)
        self.name_var = tk.StringVar()
        name_entry = ttk.Entry(field_frame, textvariable=self.name_var, width=30, 
                              font=("Segoe UI", 11))
        name_entry.grid(row=0, column=1, pady=10, padx=10, sticky="ew")

        # Phone
        tk.Label(field_frame, text="Téléphone:", font=("Segoe UI", 11), bg="#ffffff", fg="#333").grid(
            row=1, column=0, sticky="w", pady=10, padx=5)
        self.phone_var = tk.StringVar()
        phone_entry = ttk.Entry(field_frame, textvariable=self.phone_var, width=30, 
                                font=("Segoe UI", 11))
        phone_entry.grid(row=1, column=1, pady=10, padx=10, sticky="ew")

        # Email
        tk.Label(field_frame, text="Email:", font=("Segoe UI", 11), bg="#ffffff", fg="#333").grid(
            row=2, column=0, sticky="w", pady=10, padx=5)
        self.email_var = tk.StringVar()
        email_entry = ttk.Entry(field_frame, textvariable=self.email_var, width=30, 
                                font=("Segoe UI", 11))
        email_entry.grid(row=2, column=1, pady=10, padx=10, sticky="ew")
        
        field_frame.columnconfigure(1, weight=1)

        # Buttons with modern styling
        btn_frame = tk.Frame(left_frame, bg="#ffffff")
        btn_frame.pack(fill="x", pady=(30, 0))

        self.save_btn = tk.Button(btn_frame, text="Enregistrer", bg="#27ae60", fg="white", 
                                 width=12, height=1, font=("Segoe UI", 11, "bold"),
                                 command=self.save_fournisseur, relief="flat", activebackground="#2ecc71")
        self.save_btn.pack(side="left", padx=5, fill="x", expand=True)

        self.delete_btn = tk.Button(btn_frame, text="Supprimer", bg="#e74c3c", fg="white", 
                                    width=12, height=1, font=("Segoe UI", 11, "bold"),
                                    command=self.delete_fournisseur, relief="flat", activebackground="#c0392b")
        self.delete_btn.pack(side="left", padx=5, fill="x", expand=True)

        self.cancel_btn = tk.Button(btn_frame, text="Annuler", bg="#7f8c8d", fg="white", 
                                    width=12, height=1, font=("Segoe UI", 11, "bold"),
                                    command=self.cancel_selection, relief="flat", activebackground="#95a5a6")
        self.cancel_btn.pack(side="left", padx=5, fill="x", expand=True)

        # Right side - Table Frame
        right_frame = tk.Frame(main_content, bg="#ffffff", bd=1, relief="solid")
        right_frame.pack(side="right", fill="both", expand=True)

        # Table header
        table_header = tk.Frame(right_frame, bg="#34495e", height=50) # Darker header
        table_header.pack(fill="x")
        table_header.pack_propagate(False)
        
        tk.Label(table_header, text="Liste des Fournisseurs", font=("Segoe UI", 16, "bold"), 
                 bg="#34495e", fg="white").pack(side="left", padx=10)
        
        # --- NEW: Print Button ---
        print_btn = tk.Button(table_header, text="Imprimer (CSV)", command=self.print_fournisseurs, 
                              bg="#1abc9c", fg="white", font=("Segoe UI", 10, "bold"), relief="flat")
        print_btn.pack(side="right", padx=10)


        # Table with modern style
        from table_styling import apply_global_style
        apply_global_style(self.frame)
        # Treeview
        columns = ("ID", "Nom", "Téléphone", "Email")
        self.tree = ttk.Treeview(right_frame, columns=columns, show="headings", height=15)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.heading("ID", text="ID")
        self.tree.column("ID", width=50, anchor="center")
        self.tree.heading("Nom", text="Nom")
        self.tree.column("Nom", width=200, anchor="w")
        
        self.tree.heading("Téléphone", text="Téléphone")
        self.tree.column("Téléphone", width=150, anchor="center")
        
        self.tree.heading("Email", text="Email")
        self.tree.column("Email", width=250, anchor="w")
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=10, side="left")
        
        # Apply Global Zebra Styling
        # This line is now redundant as apply_zebra_tags is called above
        # apply_zebra_tags(self.tree)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        # Scrollbar
        scrollbar = ttk.Scrollbar(right_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        
        from table_styling import add_placeholder_rows
        add_placeholder_rows(self.tree, 15)

        # Load fournisseurs from DB
        self.load_fournisseurs()

    def get_db_connection(self):
        return get_db_connection()

    def load_fournisseurs(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        conn = self.get_db_connection()
        cursor = conn.cursor()
        # Fetch ID, Raison Sociale (Name), Mobile (Contact), Email
        # Schema: id, matricule_fiscal, raison_sociale, adresse, code_tva, categorie, contact, mobile, tel, fax, email, solde...
        cursor.execute("SELECT id, raison_sociale, mobile, email FROM fournisseurs ORDER BY raison_sociale")
        for row_data in cursor.fetchall():
            zebra_tag = "evenrow" if len(self.tree.get_children()) % 2 == 0 else "oddrow"
            self.tree.insert("", "end", values=row_data, tags=(zebra_tag, row_data[0])) # Store ID in tags for selection
        
        # Add placeholder rows if table is empty
        if len(self.tree.get_children()) == 0:
            from table_styling import add_placeholder_rows
            add_placeholder_rows(self.tree, 15)
        conn.close()

    def save_fournisseur(self):
        name = self.name_var.get().strip()
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()

        if not name or not phone:
            messagebox.showerror("Erreur", "Le nom et le téléphone sont obligatoires.")
            return

        conn = self.get_db_connection()
        cursor = conn.cursor()
        
        try:
            if self.selected_id:
                # Update existing fournisseur
                cursor.execute("UPDATE fournisseurs SET raison_sociale=?, mobile=?, email=? WHERE id=?", (name, phone, email, self.selected_id))
                messagebox.showinfo("Succès", "Fournisseur modifié avec succès!")
            else:
                # Add new fournisseur - generate dummy MF if needed or allow NULL if not strict?
                # Schema says matricule_fiscal is NOT NULL UNIQUE.
                # This legacy form doesn't ask for MF. We must generate a temp one or ask for it.
                # To avoid breaking, I'll generate a random unique MF.
                import uuid
                dummy_mf = "TMP" + str(uuid.uuid4())[:8].upper()
                cursor.execute("INSERT INTO fournisseurs (raison_sociale, mobile, email, matricule_fiscal) VALUES (?, ?, ?, ?)", (name, phone, email, dummy_mf))
                messagebox.showinfo("Succès", "Fournisseur ajouté avec succès!")
            
            conn.commit()
            
        except sqlite3.IntegrityError:
            messagebox.showerror("Erreur", "Un fournisseur avec ce nom ou email existe peut-être déjà.")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de base de données: {e}", parent=self.frame)
            
        finally:
            conn.close()

        self.load_fournisseurs()
        self.clear_form()

    def delete_fournisseur(self):
        if not self.selected_id:
            messagebox.showerror("Erreur", "Sélectionnez un fournisseur à supprimer.", parent=self.frame)
            return
            
        conn = self.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT raison_sociale FROM fournisseurs WHERE id=?", (self.selected_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            messagebox.showerror("Erreur", "Fournisseur introuvable.", parent=self.frame)
            return
        supplier_name = row[0]
        
        cursor.execute("SELECT COUNT(*) FROM stock WHERE fournisseur=?", (supplier_name,))
        stock_count = cursor.fetchone()[0]
        
        warning = ""
        if stock_count > 0:
            warning = f"\nATTENTION: {stock_count} produits sont liés à ce fournisseur."
            
        confirm = messagebox.askyesno("Supprimer", f"Voulez-vous vraiment supprimer le fournisseur '{supplier_name}' ?{warning}", parent=self.frame)
        
        if confirm:
            try:
                cursor.execute("SELECT COALESCE(solde, 0) FROM fournisseurs WHERE id=?", (self.selected_id,))
                srow = cursor.fetchone()
                if srow and abs(float(srow[0] or 0)) > 0.001:
                    messagebox.showwarning("Suppression bloquée", f"Impossible de supprimer ce fournisseur : solde impayé ({float(srow[0]):.3f} DT).", parent=self.frame)
                    return
                cursor.execute("DELETE FROM fournisseurs WHERE id=?", (self.selected_id,))
                conn.commit()
                messagebox.showinfo("Succès", "Fournisseur supprimé avec succès!", parent=self.frame)
            except Exception as e:
                conn.rollback()
                messagebox.showerror("Erreur", f"Erreur de suppression: {e}", parent=self.frame)
            finally:
                conn.close()
                
            self.load_fournisseurs()
            self.clear_form()
            
    def print_fournisseurs(self):
        """Exports the current supplier list data to a CSV file."""
        conn = self.get_db_connection()
        cursor = conn.cursor()
        # Fetch all data, including ID
        cursor.execute("SELECT id, raison_sociale, mobile, email FROM fournisseurs ORDER BY raison_sociale")
        data = cursor.fetchall()
        conn.close()

        if not data:
            messagebox.showinfo("Imprimer Fournisseurs", "La liste des fournisseurs est vide. Rien à imprimer.")
            return

        # Define file path
        default_filename = f"Fournisseurs_Superette_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=default_filename,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Enregistrer le rapport des fournisseurs"
        )

        if not file_path:
            return # User cancelled

        # Write data to CSV
        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                # FIX: Changed delimiter from ';' to ','
                writer = csv.writer(f, delimiter=',')
                
                # Header
                header = ["ID", "Nom", "Téléphone", "Email"]
                writer.writerow(header)
                
                # Rows
                writer.writerows(data)
            
            messagebox.showinfo("Succès", f"Le rapport des fournisseurs a été enregistré dans: \n{file_path}")
        except Exception as e:
            messagebox.showerror("Erreur d'impression", f"Impossible d'enregistrer le fichier: {e}")


    def cancel_selection(self):
        self.selected_id = None
        self.clear_form()
        self.save_btn.config(text="Enregistrer")

    def on_tree_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
            
        item = self.tree.item(selected)
        # Retrieve the ID from the tags (used to identify the row in DB)
        self.selected_id = item['tags'][1]
        
        # Set the form values
        self.name_var.set(item['values'][0])
        self.phone_var.set(item['values'][1])
        self.email_var.set(item['values'][2])
        
        self.save_btn.config(text="Modifier")

    def clear_form(self):
        self.name_var.set("")
        self.phone_var.set("")
        self.email_var.set("")
        self.selected_id = None
        self.save_btn.config(text="Enregistrer")

    def show(self):
        self.frame.pack(fill="both", expand=True)
        # Reload data to ensure it's up to date
        self.load_fournisseurs()
        self.clear_form()

    def hide(self):
        self.frame.pack_forget()