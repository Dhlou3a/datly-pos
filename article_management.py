"""
Article Management Module - Brands, Categories, Departments
"""
import tkinter as tk
from tkinter import ttk
import pro_dialog as messagebox
import sqlite3
from database import DB_NAME, get_db_connection

class ManageMarquesWindow:
    """Manage product brands with DB integration"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Marques")
        self.window.geometry("700x550")
        self.window.configure(bg="#f5f6fa") # Light gray modern bg
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 550) // 2
        self.window.geometry(f"700x550+{x}+{y}")
        
        from table_styling import apply_global_style, apply_zebra_tags
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_brands()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="white", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        # Shadow effect
        tk.Frame(self.window, bg="#bdc3c7", height=1).pack(fill="x")
        
        tk.Label(header, text="🏛 Gestion des Marques", font=("Segoe UI", 16, "bold"),
                 bg="white", fg="#2c3e50").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="#f5f6fa", padx=20, pady=20)
        content.pack(fill="both", expand=True)
        
        # Add brand section (Card)
        card_add = tk.Frame(content, bg="white", padx=15, pady=15)
        card_add.pack(fill="x", pady=(0, 20))
        
        tk.Label(card_add, text="Ajouter une marque", font=("Segoe UI", 11, "bold"), 
                 bg="white", fg="#2980b9").pack(anchor="w", pady=(0, 10))
        
        f_add_inner = tk.Frame(card_add, bg="white")
        f_add_inner.pack(fill="x")
        
        tk.Label(f_add_inner, text="Nom de la marque:", bg="white",
                 font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        
        self.brand_var = tk.StringVar()
        entry = tk.Entry(f_add_inner, textvariable=self.brand_var, width=40,
                 font=("Segoe UI", 10), relief="solid", bd=1)
        entry.pack(side="left", padx=(0, 10))
        entry.bind("<Return>", lambda e: self.add_brand())
        
        tk.Button(f_add_inner, text="+ Ajouter", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=20, pady=2,
                  command=self.add_brand).pack(side="left")
        
        # Brands list (Card)
        card_list = tk.Frame(content, bg="white", padx=15, pady=15)
        card_list.pack(fill="both", expand=True)
        
        tk.Label(card_list, text="Liste des marques existantes", bg="white", fg="#7f8c8d",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
        
        # Table Frame
        t_frame = tk.Frame(card_list, bg="white")
        t_frame.pack(fill="both", expand=True)
        
        cols = ("ID", "Nom")
        self.tree = ttk.Treeview(t_frame, columns=cols, show="headings", height=12)
        
        self.tree.heading("ID", text="ID")
        self.tree.heading("Nom", text="Nom de la marque")
        
        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("Nom", width=400)
        
        scrollbar = ttk.Scrollbar(t_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        from table_styling import add_placeholder_rows
        add_placeholder_rows(self.tree, 10)

        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons Footer inside card
        button_frame = tk.Frame(card_list, bg="white", pady=10)
        button_frame.pack(fill="x")
        
        tk.Button(button_frame, text="🗑️ Supprimer la sélection", bg="#e74c3c", fg="white",
                  font=("Segoe UI", 9), relief="flat", padx=15, pady=5,
                  command=self.delete_brand).pack(side="right")

        # Status Bar
        self.statusbar = tk.Label(self.window, text="", bd=1, relief=tk.SUNKEN, anchor="w", bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 9))
        self.statusbar.pack(side="bottom", fill="x")

    def show_inline_message(self, message, is_error=True):
        if not hasattr(self, 'statusbar'):
            self.statusbar = tk.Label(self.window, text="", bd=1, relief=tk.SUNKEN, anchor="w", bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 9))
            self.statusbar.pack(side="bottom", fill="x")
        color = "#e74c3c" if is_error else "#27ae60"
        self.statusbar.config(text=message, fg=color)
        self.window.after(3000, lambda: self.statusbar.config(text="") if self.statusbar.winfo_exists() else None)
    
    def load_brands(self):
        """Load brands from real database"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Ensure table exists (double safety)
            cursor.execute("CREATE TABLE IF NOT EXISTS brands (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
            
            cursor.execute("SELECT id, name FROM brands ORDER BY name")
            rows = cursor.fetchall()
            conn.close()
            
            from table_styling import apply_zebra_tags
            
            for i, row in enumerate(rows):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(zebra_tag,))
            
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, 10)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            self.show_inline_message(f"Erreur chargement: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def add_brand(self):
        """Add new brand to DB"""
        name = self.brand_var.get().strip()
        if not name:
            self.show_inline_message("⚠️ Veuillez entrer un nom de marque")
            return
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO brands (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            
            self.brand_var.set("")
            self.load_brands()
            self.show_inline_message("✅ Marque ajoutée avec succès!", is_error=False)
        except sqlite3.IntegrityError:
             if conn:
                 try: conn.rollback()
                 except Exception: pass
             self.show_inline_message("⚠️ Cette marque existe déjà")
        except Exception as e:
             if conn:
                 try: conn.rollback()
                 except Exception: pass
             self.show_inline_message(f"Erreur base de données: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def delete_brand(self):
        """Delete selected brand from DB with safety check"""
        selected = self.tree.selection()
        if not selected:
            self.show_inline_message("⚠️ Veuillez sélectionner une marque")
            return
        
        item = self.tree.item(selected[0])
        bid = item['values'][0]
        bname = item['values'][1]
        
        if messagebox.askyesno("Confirmation", f"Supprimer la marque '{bname}' ?", parent=self.window):
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Safety Check: Is this brand used in stock?
                cursor.execute("SELECT COUNT(*) FROM stock WHERE marque=?", (bname,))
                count = cursor.fetchone()[0]
                
                if count > 0:
                    conn.close()
                    messagebox.showerror("Action Impossible", f"Cette marque est utilisée par {count} articles.\nImpossible de la supprimer.", parent=self.window)
                    return
                
                cursor.execute("DELETE FROM brands WHERE id=?", (bid,))
                conn.commit()
                conn.close()
                self.load_brands()
                self.show_inline_message("✅ Marque supprimée", is_error=False)
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                self.show_inline_message(f"Erreur suppression: {e}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass


class ManageFamillesWindow:
    """Manage product families/categories with DB integration"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Familles")
        self.window.geometry("700x550")
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 550) // 2
        self.window.geometry(f"700x550+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_categories()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="white", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Frame(self.window, bg="#bdc3c7", height=1).pack(fill="x")
        
        tk.Label(header, text="📚 Gestion des Familles", font=("Segoe UI", 16, "bold"),
                 bg="white", fg="#3498db").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="#f5f6fa", padx=20, pady=20)
        content.pack(fill="both", expand=True)
        
        # Add category section (Card)
        card_add = tk.Frame(content, bg="white", padx=15, pady=15)
        card_add.pack(fill="x", pady=(0, 20))
        
        tk.Label(card_add, text="Ajouter une famille", font=("Segoe UI", 11, "bold"), 
                 bg="white", fg="#3498db").pack(anchor="w", pady=(0, 10))
        
        f_inner = tk.Frame(card_add, bg="white")
        f_inner.pack(fill="x")
        
        tk.Label(f_inner, text="Nom de la famille:", bg="white",
                 font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        
        self.category_var = tk.StringVar()
        entry = tk.Entry(f_inner, textvariable=self.category_var, width=40,
                 font=("Segoe UI", 10), relief="solid", bd=1)
        entry.pack(side="left", padx=(0, 10))
        entry.bind("<Return>", lambda e: self.add_category())
        
        tk.Button(f_inner, text="+ Ajouter", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=20, pady=2,
                  command=self.add_category).pack(side="left")
        
        # Categories list (Card)
        card_list = tk.Frame(content, bg="white", padx=15, pady=15)
        card_list.pack(fill="both", expand=True)
        
        tk.Label(card_list, text="Liste des familles", bg="white", fg="#7f8c8d",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
        
        # Table
        t_frame = tk.Frame(card_list, bg="white")
        t_frame.pack(fill="both", expand=True)
        
        cols = ("ID", "Nom")
        self.tree = ttk.Treeview(t_frame, columns=cols, show="headings", height=12)
        
        self.tree.heading("ID", text="ID")
        self.tree.heading("Nom", text="Nom de la famille")
        
        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("Nom", width=400)
        
        scrollbar = ttk.Scrollbar(t_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        from table_styling import add_placeholder_rows
        add_placeholder_rows(self.tree, 10)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons
        button_frame = tk.Frame(card_list, bg="white", pady=10)
        button_frame.pack(fill="x")
        
        tk.Button(button_frame, text="🗑️ Supprimer sélection", bg="#e74c3c", fg="white",
                  font=("Segoe UI", 9), relief="flat", padx=15, pady=5,
                  command=self.delete_category).pack(side="right")
                  
    def delete_category(self):
        """Delete selected category with safety check"""
        selected = self.tree.selection()
        if not selected:
            self.show_inline_message("⚠️ Sélectionnez une famille")
            return
            
        item = self.tree.item(selected[0])
        cid = item['values'][0]
        cname = item['values'][1]
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Audit Fix: strict dependency check
            cursor.execute("SELECT COUNT(*) FROM stock WHERE category=?", (cname,))
            count = cursor.fetchone()[0]
            
            if count > 0:
                conn.close()
                messagebox.showerror("Action Impossible", f"Cette famille est utilisée par {count} articles.\nImpossible de la supprimer.", parent=self.window)
                return

            if messagebox.askyesno("Confirmation", f"Supprimer la famille '{cname}' ?", parent=self.window):
                cursor.execute("DELETE FROM families WHERE id=?", (cid,))
                conn.commit()
                self.load_categories()
                self.show_inline_message("✅ Famille supprimée", is_error=False)
            
            conn.close()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            self.show_inline_message(f"Erreur: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

        # Ensure statusbar exists (Safety for initialization order)
        if not hasattr(self, 'statusbar'):
            self.statusbar = tk.Label(self.window, text="", bd=1, relief=tk.SUNKEN, anchor="w", bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 9))
            self.statusbar.pack(side="bottom", fill="x")

    def show_inline_message(self, message, is_error=True):
        if not hasattr(self, 'statusbar'):
            self.statusbar = tk.Label(self.window, text="", bd=1, relief=tk.SUNKEN, anchor="w", bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 9))
            self.statusbar.pack(side="bottom", fill="x")
        color = "#e74c3c" if is_error else "#27ae60"
        self.statusbar.config(text=message, fg=color)
        self.window.after(3000, lambda: self.statusbar.config(text="") if self.statusbar.winfo_exists() else None)
    
    def load_categories(self):
        """Load categories from database"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE IF NOT EXISTS families (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
            cursor.execute("SELECT id, name FROM families ORDER BY name")
            rows = cursor.fetchall()
            conn.close()
            
            from table_styling import apply_zebra_tags
            for i, row in enumerate(rows):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(zebra_tag,))
            
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, 10)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            self.show_inline_message(f"Erreur chargement: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def add_category(self):
        """Add new category"""
        name = self.category_var.get().strip()
        if not name:
            self.show_inline_message("⚠️ Veuillez entrer un nom de famille")
            return
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO families (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            self.category_var.set("")
            self.load_categories()
            self.show_inline_message("✅ Famille ajoutée!", is_error=False)
        except sqlite3.IntegrityError:
             if conn:
                 try: conn.rollback()
                 except Exception: pass
             self.show_inline_message("⚠️ Cette famille existe déjà")
        except Exception as e:
             if conn:
                 try: conn.rollback()
                 except Exception: pass
             self.show_inline_message(f"Erreur: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    


class ManageRayonsWindow:
    """Manage departments/sections with DB integration"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Rayons")
        self.window.geometry("700x550")
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 550) // 2
        self.window.geometry(f"700x550+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_departments()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="white", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Frame(self.window, bg="#bdc3c7", height=1).pack(fill="x")
        
        tk.Label(header, text="🏛️ Gestion des Rayons", font=("Segoe UI", 16, "bold"),
                 bg="white", fg="#e67e22").pack(side="left", padx=20, pady=10)
        
        # Main content
        content = tk.Frame(self.window, bg="#f5f6fa", padx=20, pady=20)
        content.pack(fill="both", expand=True)
        
        # Add dept section (Card)
        card_add = tk.Frame(content, bg="white", padx=15, pady=15)
        card_add.pack(fill="x", pady=(0, 20))
        
        tk.Label(card_add, text="Ajouter un rayon", font=("Segoe UI", 11, "bold"), 
                 bg="white", fg="#e67e22").pack(anchor="w", pady=(0, 10))
        
        f_inner = tk.Frame(card_add, bg="white")
        f_inner.pack(fill="x")
        
        tk.Label(f_inner, text="Nom du rayon:", bg="white",
                 font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        
        self.dept_var = tk.StringVar()
        entry = tk.Entry(f_inner, textvariable=self.dept_var, width=40,
                 font=("Segoe UI", 10), relief="solid", bd=1)
        entry.pack(side="left", padx=(0, 10))
        entry.bind("<Return>", lambda e: self.add_department())
        
        tk.Button(f_inner, text="+ Ajouter", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=20, pady=2,
                  command=self.add_department).pack(side="left")
        
        # List (Card)
        card_list = tk.Frame(content, bg="white", padx=15, pady=15)
        card_list.pack(fill="both", expand=True)
        
        tk.Label(card_list, text="Liste des rayons", bg="white", fg="#7f8c8d",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
        
        # Table
        t_frame = tk.Frame(card_list, bg="white")
        t_frame.pack(fill="both", expand=True)
        
        cols = ("ID", "Nom")
        self.tree = ttk.Treeview(t_frame, columns=cols, show="headings", height=12)
        
        self.tree.heading("ID", text="ID")
        self.tree.heading("Nom", text="Nom du rayon")
        
        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("Nom", width=400)
        
        scrollbar = ttk.Scrollbar(t_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        from table_styling import add_placeholder_rows
        add_placeholder_rows(self.tree, 10)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons
        button_frame = tk.Frame(card_list, bg="white", pady=10)
        button_frame.pack(fill="x")
        
        tk.Button(button_frame, text="🗑️ Supprimer sélection", bg="#e74c3c", fg="white",
                  font=("Segoe UI", 9), relief="flat", padx=15, pady=5,
                  command=self.delete_department).pack(side="right")

        # Status Bar
        self.statusbar = tk.Label(self.window, text="", bd=1, relief=tk.SUNKEN, anchor="w", bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 9))
        self.statusbar.pack(side="bottom", fill="x")
    
    def show_inline_message(self, message, is_error=True):
        if not hasattr(self, 'statusbar'):
            self.statusbar = tk.Label(self.window, text="", bd=1, relief=tk.SUNKEN, anchor="w", bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 9))
            self.statusbar.pack(side="bottom", fill="x")
        color = "#e74c3c" if is_error else "#27ae60"
        self.statusbar.config(text=message, fg=color)
        self.window.after(3000, lambda: self.statusbar.config(text="") if self.statusbar.winfo_exists() else None)

    def load_departments(self):
        """Load from real DB"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE IF NOT EXISTS shelves (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
            cursor.execute("SELECT id, name FROM shelves ORDER BY name")
            rows = cursor.fetchall()
            conn.close()
            
            from table_styling import apply_zebra_tags
            for i, row in enumerate(rows):
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(zebra_tag,))
            
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, 10)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            self.show_inline_message(f"Erreur chargement: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def add_department(self):
        """Add new rayon"""
        name = self.dept_var.get().strip()
        if not name:
            self.show_inline_message("⚠️ Veuillez entrer un nom de rayon")
            return
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO shelves (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            self.dept_var.set("")
            self.load_departments()
            self.show_inline_message("✅ Rayon ajouté!", is_error=False)
        except sqlite3.IntegrityError:
             if conn:
                 try: conn.rollback()
                 except Exception: pass
             self.show_inline_message("⚠️ Ce rayon existe déjà")
        except Exception as e:
             if conn:
                 try: conn.rollback()
                 except Exception: pass
             self.show_inline_message(f"Erreur: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
    
    def delete_department(self):
        """Delete selected rayon"""
        selected = self.tree.selection()
        if not selected:
            self.show_inline_message("⚠️ Veuillez sélectionner un rayon")
            return
        
        item = self.tree.item(selected[0])
        rid = item['values'][0]
        rname = item['values'][1]
        
        if messagebox.askyesno("Confirmation", f"Supprimer le rayon '{rname}' ?", parent=self.window):
            conn = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Safety Check: Are there products using this rayon?
                cursor.execute("SELECT COUNT(*) FROM stock WHERE rayon=?", (rname,))
                count = cursor.fetchone()[0]
                if count > 0:
                    conn.close()
                    messagebox.showerror("Erreur", f"Impossible de supprimer ce rayon: {count} produit(s) y sont encore affectés.", parent=self.window)
                    return

                cursor.execute("DELETE FROM shelves WHERE id=?", (rid,))
                conn.commit()
                conn.close()
                self.load_departments()
                self.show_inline_message("✅ Rayon supprimé", is_error=False)
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                self.show_inline_message(f"Erreur: {e}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass


class ManageSubFamiliesWindow:
    """Manage sub-families with Parent Family selection"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Sous-Familles")
        self.window.geometry("800x600")
        self.window.configure(bg="#f5f6fa")
        
        # Center
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_data()
        
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="white", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(self.window, bg="#bdc3c7", height=1).pack(fill="x")
        
        tk.Label(header, text="📑 Gestion des Sous-Familles", font=("Segoe UI", 16, "bold"),
                 bg="white", fg="#8e44ad").pack(side="left", padx=20, pady=10)
                 
        content = tk.Frame(self.window, bg="#f5f6fa", padx=20, pady=20)
        content.pack(fill="both", expand=True)
        
        # Add Card
        card_add = tk.Frame(content, bg="white", padx=15, pady=15)
        card_add.pack(fill="x", pady=(0, 20))
        
        tk.Label(card_add, text="Ajouter une sous-famille", font=("Segoe UI", 11, "bold"), 
                 bg="white", fg="#8e44ad").pack(anchor="w", pady=(0, 10))
                 
        f_inner = tk.Frame(card_add, bg="white")
        f_inner.pack(fill="x")
        
        # Name
        tk.Label(f_inner, text="Nom:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        self.sf_var = tk.StringVar()
        tk.Entry(f_inner, textvariable=self.sf_var, width=25, font=("Segoe UI", 10), relief="solid", bd=1).pack(side="left", padx=(0, 15))
        
        # Family Select
        tk.Label(f_inner, text="Famille Parente:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        self.fam_combo = ttk.Combobox(f_inner, width=25, state="readonly", font=("Segoe UI", 9))
        self.fam_combo.pack(side="left", padx=(0, 15))
        
        tk.Button(f_inner, text="+ Ajouter", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", padx=15, pady=2, command=self.add_sub_family).pack(side="left")

        # List Card
        card_list = tk.Frame(content, bg="white", padx=15, pady=15)
        card_list.pack(fill="both", expand=True)
        
        tk.Label(card_list, text="Liste des sous-familles", bg="white", fg="#7f8c8d",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
                 
        t_frame = tk.Frame(card_list, bg="white")
        t_frame.pack(fill="both", expand=True)
        
        cols = ("ID", "Nom", "Famille Parente")
        self.tree = ttk.Treeview(t_frame, columns=cols, show="headings", height=12)
        
        self.tree.heading("ID", text="ID")
        self.tree.heading("Nom", text="Nom Sous-Famille")
        self.tree.heading("Famille Parente", text="Famille")
        
        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("Nom", width=250)
        self.tree.column("Famille Parente", width=250)
        
        scrollbar = ttk.Scrollbar(t_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons
        btn_frame = tk.Frame(card_list, bg="white", pady=10)
        btn_frame.pack(fill="x")
        tk.Button(btn_frame, text="🗑️ Supprimer sélection", bg="#e74c3c", fg="white", font=("Segoe UI", 9),
                  relief="flat", padx=15, pady=5, command=self.delete_item).pack(side="right")

    def load_data(self):
        # 1. Load Families for Combo
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM families ORDER BY name")
            self.families = cursor.fetchall() # list of (id, name)
            self.fam_combo['values'] = [f[1] for f in self.families]
            
            # 2. Load Table
            for item in self.tree.get_children(): self.tree.delete(item)
            
            # Join with families to get parent name
            cursor.execute("""
                SELECT sf.id, sf.name, f.name 
                FROM sub_families sf 
                LEFT JOIN families f ON sf.family_id = f.id 
                ORDER BY sf.name
            """)
            rows = cursor.fetchall()
            conn.close()
            
            for i, row in enumerate(rows):
                # row: id, sf_name, f_name
                tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=(row[0], row[1], row[2] or "-"), tags=(tag,))
                
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, 10)
                
        except Exception as e:
            # print(f"Error loading SF: {e}")
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] article_management.py:706: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def add_sub_family(self):
        name = self.sf_var.get().strip()
        fam_name = self.fam_combo.get()
        
        if not name:
            messagebox.showwarning("Attention", "Nom requis.", parent=self.window)
            return
            
        # Find family ID
        fid = None
        for f in self.families:
            if f[1] == fam_name:
                fid = f[0]
                break
        
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO sub_families (name, family_id) VALUES (?, ?)", (name, fid))
            conn.commit()
            conn.close()
            self.sf_var.set("")
            self.load_data()
            messagebox.showinfo("Succès", "Sous-famille ajoutée.", parent=self.window)
        except sqlite3.IntegrityError:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", "Existe déjà.", parent=self.window)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", f"{e}", parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def delete_item(self):
        sel = self.tree.selection()
        if not sel: return
        item = self.tree.item(sel[0])
        val = item['values']
        if messagebox.askyesno("Confirmer", f"Supprimer '{val[1]}' ?", parent=self.window):
            conn = None
            try:
                conn = get_db_connection()
                conn = get_db_connection() # Fix variable shadow
                conn.execute("DELETE FROM sub_families WHERE id=?", (val[0],))
                conn.commit()
                conn.close()
                self.load_data()
            except Exception as e:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                messagebox.showerror("Erreur", f"{e}", parent=self.window)
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass


class ManageGammesWindow:
    """Manage Gammes"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Gammes")
        self.window.geometry("700x550")
        self.window.configure(bg="#f5f6fa")
        
        # Center
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() - 700) // 2
        y = (self.window.winfo_screenheight() - 550) // 2
        self.window.geometry(f"700x550+{x}+{y}")
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_layout()
        self.load_data()
        
    def create_layout(self):
        header = tk.Frame(self.window, bg="white", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(self.window, bg="#bdc3c7", height=1).pack(fill="x")
        
        tk.Label(header, text="🎨 Gestion des Gammes", font=("Segoe UI", 16, "bold"),
                 bg="white", fg="#d35400").pack(side="left", padx=20, pady=10)
                 
        content = tk.Frame(self.window, bg="#f5f6fa", padx=20, pady=20)
        content.pack(fill="both", expand=True)
        
        # Add
        card_add = tk.Frame(content, bg="white", padx=15, pady=15)
        card_add.pack(fill="x", pady=(0, 20))
        
        tk.Label(card_add, text="Ajouter une gamme", font=("Segoe UI", 11, "bold"), 
                 bg="white", fg="#d35400").pack(anchor="w", pady=(0, 10))
        
        f_inner = tk.Frame(card_add, bg="white")
        f_inner.pack(fill="x")
        
        tk.Label(f_inner, text="Nom:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        self.g_var = tk.StringVar()
        entry = tk.Entry(f_inner, textvariable=self.g_var, width=40, font=("Segoe UI", 10), relief="solid", bd=1)
        entry.pack(side="left", padx=(0, 10))
        entry.bind("<Return>", lambda e: self.add_item())
        
        tk.Button(f_inner, text="+ Ajouter", bg="#27ae60", fg="white", font=("Segoe UI", 9, "bold"), 
                  relief="flat", padx=20, pady=2, command=self.add_item).pack(side="left")
                  
        # List
        card_list = tk.Frame(content, bg="white", padx=15, pady=15)
        card_list.pack(fill="both", expand=True)
        
        t_frame = tk.Frame(card_list, bg="white")
        t_frame.pack(fill="both", expand=True)
        
        cols = ("ID", "Nom")
        self.tree = ttk.Treeview(t_frame, columns=cols, show="headings", height=12)
        self.tree.heading("ID", text="ID")
        self.tree.heading("Nom", text="Nom de la gamme")
        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("Nom", width=400)
        
        scrollbar = ttk.Scrollbar(t_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        btn_frame = tk.Frame(card_list, bg="white", pady=10)
        btn_frame.pack(fill="x")
        tk.Button(btn_frame, text="🗑️ Supprimer sélection", bg="#e74c3c", fg="white", font=("Segoe UI", 9),
                  relief="flat", padx=15, pady=5, command=self.delete_item).pack(side="right")

    def load_data(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM gammes ORDER BY name")
            rows = cursor.fetchall()
            conn.close()
            
            for i, row in enumerate(rows):
                tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.tree.insert("", "end", values=row, tags=(tag,))
                
            if not rows:
                from table_styling import add_placeholder_rows
                add_placeholder_rows(self.tree, 10)
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[DB WARN] article_management.py:850: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def add_item(self):
        name = self.g_var.get().strip()
        if not name: return
        conn = None
        try:
            conn = get_db_connection()
            conn.execute("INSERT INTO gammes (name) VALUES (?)", (name,))
            conn.commit()
            conn.close()
            self.g_var.set("")
            self.load_data()
            messagebox.showinfo("Succès", "Gamme ajoutée.", parent=self.window)
        except sqlite3.IntegrityError:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", "Existe déjà.", parent=self.window)
        finally:
            if conn:
                try: conn.close()
                except Exception: pass
            
    def delete_item(self):
        sel = self.tree.selection()
        if not sel: return
        item = self.tree.item(sel[0])
        val = item['values']
        if messagebox.askyesno("Confirmer", f"Supprimer '{val[1]}' ?", parent=self.window):
            conn = None
            try:
                conn = get_db_connection()
                conn.execute("DELETE FROM gammes WHERE id=?", (val[0],))
                conn.commit()
                conn.close()
                self.load_data()
            except Exception as _db_err:
                if conn:
                    try: conn.rollback()
                    except Exception: pass
                print(f"[DB WARN] article_management.py:879: {_db_err}")
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass


# ---------------------------------------------------------------------------
# Add "Modifier" + photo support to every classification page (Marques, Familles,
# Rayons, Sous-familles, Gammes).  See classification_extras.py.
# ---------------------------------------------------------------------------
def _install_classification_extras():
    from classification_extras import attach_extras
    specs = (
        (ManageMarquesWindow, "brands", ("marque",)),
        (ManageFamillesWindow, "families", ("category", "famille")),
        (ManageRayonsWindow, "shelves", ("rayon",)),
        (ManageSubFamiliesWindow, "sub_families", ("sous_famille",)),
        (ManageGammesWindow, "gammes", ("gamme",)),
    )
    for cls, table, cols in specs:
        original_init = cls.__init__

        def make(orig, table=table, cols=cols):
            def patched(self, *a, **kw):
                orig(self, *a, **kw)
                attach_extras(self, table, cols)
            return patched

        cls.__init__ = make(original_init)


_install_classification_extras()
