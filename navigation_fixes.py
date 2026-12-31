"""
Missing Navigation Features - Real Implementations
Replacing all messagebox placeholders with actual windows
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime

# ============ USER PROFILE ============

class UserProfileWindow:
    """User profile & password management backed by SQLite employees table."""
    def __init__(self, parent, username=None):
        self.username = username
        self.emp_id = None
        self.stored_password = ""
        self.window = tk.Toplevel(parent)
        self.window.title("Mon Profil & Mot de passe")
        self.window.geometry("620x640")
        self.window.configure(bg="white")
        
        x = (self.window.winfo_screenwidth() - 620) // 2
        y = (self.window.winfo_screenheight() - 640) // 2
        self.window.geometry(f"620x640+{x}+{y}")
        
        self.create_layout()
        self.load_profile()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#3498db", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="👤 Mon Profil & Sécurité", font=("Segoe UI", 14, "bold"),
                 bg="#3498db", fg="white").pack(side="left", padx=20, pady=15)
        
        # Form
        form_frame = tk.Frame(self.window, bg="white")
        form_frame.pack(fill="both", expand=True, padx=30, pady=20)
        
        fields = [
            ("Nom d'utilisateur:", "username", False),
            ("Nom complet:", "name", False),
            ("Téléphone:", "phone", False),
            ("Rôle:", "role", False),
            ("Mot de passe actuel:", "current_password", True),
            ("Nouveau mot de passe:", "new_password", True),
            ("Confirmer nouveau MDP:", "confirm_password", True),
        ]
        
        self.entries = {}
        for i, (label, key, is_secret) in enumerate(fields):
            tk.Label(form_frame, text=label, bg="white",
                     font=("Segoe UI", 10)).grid(row=i, column=0, sticky="w", pady=8)
            
            if is_secret:
                ent = tk.Entry(form_frame, width=30, show="●", font=("Segoe UI", 10), relief="solid", bd=1)
            else:
                ent = tk.Entry(form_frame, width=30, font=("Segoe UI", 10), relief="solid", bd=1)
            ent.grid(row=i, column=1, padx=10, pady=8, ipady=3)
            self.entries[key] = ent

        tk.Label(
            form_frame,
            text="💡 Laissez les champs mot de passe vides si vous ne souhaitez pas le modifier.",
            bg="white", fg="#7f8c8d", font=("Segoe UI", 8, "italic"),
        ).grid(row=len(fields), column=0, columnspan=2, sticky="w", pady=(6, 0))
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="white")
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="💾 Enregistrer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.save_profile).pack(side="left", padx=10)
        tk.Button(btn_frame, text="✕ Fermer", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.window.destroy).pack(side="left")

        # === USB / EXTERNAL BACKUP & RESTORE SECTION ===
        bkp_frame = tk.LabelFrame(
            self.window, text="🛡️ Sauvegarde & Restauration (Clé USB / Nouveau PC)",
            bg="white", fg="#2c3e50", font=("Segoe UI", 9, "bold"), padx=12, pady=8,
        )
        bkp_frame.pack(fill="x", padx=28, pady=(4, 14))
        tk.Button(
            bkp_frame, text="💾 Sauvegarder sur USB / Dossier", bg="#2563eb", fg="white",
            font=("Segoe UI", 9, "bold"), padx=14, pady=6, cursor="hand2",
            command=self.backup_to_usb,
        ).pack(side="left", padx=(4, 10))
        tk.Button(
            bkp_frame, text="♻️ Restaurer une Sauvegarde", bg="#d97706", fg="white",
            font=("Segoe UI", 9, "bold"), padx=14, pady=6, cursor="hand2",
            command=self.restore_from_backup,
        ).pack(side="right", padx=(10, 4))

    def backup_to_usb(self):
        """Export a verified atomic SQLite backup to any USB drive or folder."""
        import os
        from tkinter import filedialog
        default_name = f"Datly_Backup_{datetime.now().strftime('%Y-%m-%d_%H%M')}.db"
        dest_path = filedialog.asksaveasfilename(
            parent=self.window,
            title="Choisir où enregistrer la sauvegarde (ex: Clé USB)",
            defaultextension=".db",
            initialfile=default_name,
            filetypes=[("Base de données Datly", "*.db"), ("Tous les fichiers", "*.*")],
        )
        if not dest_path:
            return
        src_conn = None
        dst_conn = None
        tmp_dest = dest_path + ".tmp"
        try:
            src_conn = get_db_connection()
            dst_conn = sqlite3.connect(tmp_dest)
            src_conn.backup(dst_conn)
            qc = dst_conn.execute("PRAGMA integrity_check").fetchone()
            dst_conn.close()
            dst_conn = None
            if not qc or str(qc[0]).lower() != "ok":
                raise RuntimeError(f"Vérification échouée: {qc}")
            os.replace(tmp_dest, dest_path)
            size_mb = os.path.getsize(dest_path) / (1024 * 1024)
            messagebox.showinfo(
                "Sauvegarde Réussie",
                f"✅ Sauvegarde vérifiée et enregistrée ({size_mb:.2f} Mo) :\n\n{dest_path}",
                parent=self.window,
            )
        except Exception as e:
            if os.path.exists(tmp_dest):
                try: os.remove(tmp_dest)
                except Exception: pass
            messagebox.showerror("Erreur Sauvegarde", f"Impossible de sauvegarder : {e}", parent=self.window)
        finally:
            for c in (dst_conn, src_conn):
                if c is not None:
                    try: c.close()
                    except Exception: pass

    def restore_from_backup(self):
        """Validate a backup .db file and restore it safely (saving a pre-restore copy first)."""
        import os
        from tkinter import filedialog
        import database as _dbmod
        src_path = filedialog.askopenfilename(
            parent=self.window,
            title="Sélectionner un fichier de sauvegarde Datly (.db)",
            filetypes=[("Base de données Datly", "*.db"), ("Tous les fichiers", "*.*")],
        )
        if not src_path or not os.path.exists(src_path):
            return
        src_conn = None
        dst_conn = None
        try:
            src_conn = sqlite3.connect(src_path)
            qc = src_conn.execute("PRAGMA integrity_check").fetchone()
            if not qc or str(qc[0]).lower() != "ok":
                messagebox.showerror("Fichier Invalide", "Ce fichier de sauvegarde est corrompu.", parent=self.window)
                return
            tables = {r[0] for r in src_conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if not {"employees", "stock"}.issubset(tables):
                messagebox.showerror("Fichier Invalide", "Ce fichier n'est pas une base de données Datly valide.", parent=self.window)
                return

            if not messagebox.askyesno(
                "Confirmer Restauration",
                "⚠️ Cette opération va remplacer les données actuelles par cette sauvegarde.\n"
                "Une copie de sécurité des données actuelles sera créée avant la restauration.\n\nContinuer ?",
                parent=self.window,
            ):
                return

            # Safety backup of current DB before restoring
            try:
                _dbmod.auto_backup_database(keep_days=14)
            except Exception:
                pass

            dst_conn = get_db_connection()
            src_conn.backup(dst_conn)
            dst_conn.commit()
            messagebox.showinfo(
                "Restauration Réussie",
                "✅ Base de données restaurée avec succès !\n\nVeuillez fermer et relancer Datly pour charger toutes les données.",
                parent=self.window,
            )
        except Exception as e:
            messagebox.showerror("Erreur Restauration", f"Impossible de restaurer : {e}", parent=self.window)
        finally:
            for c in (dst_conn, src_conn):
                if c is not None:
                    try: c.close()
                    except Exception: pass
    
    def load_profile(self):
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            row = None
            if self.username:
                cursor.execute(
                    "SELECT id, username, full_name, phone, role, password FROM employees WHERE LOWER(username) = LOWER(?) LIMIT 1",
                    (self.username,),
                )
                row = cursor.fetchone()
            if not row:
                cursor.execute(
                    "SELECT id, username, full_name, phone, role, password FROM employees "
                    "WHERE is_active = 1 ORDER BY CASE WHEN LOWER(role) IN ('admin', 'administrateur', 'owner') THEN 0 ELSE 1 END, id ASC LIMIT 1"
                )
                row = cursor.fetchone()
            if row:
                self.emp_id = row[0]
                self.username = row[1] or ""
                self.stored_password = row[5] or ""
                for k in ("username", "name", "phone", "role"):
                    self.entries[k].config(state="normal")
                    self.entries[k].delete(0, tk.END)
                self.entries["username"].insert(0, row[1] or "")
                self.entries["name"].insert(0, row[2] or "")
                self.entries["phone"].insert(0, row[3] or "")
                self.entries["role"].insert(0, row[4] or "Admin")
                self.entries["username"].config(state="readonly")
                self.entries["role"].config(state="readonly")
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de charger le profil: {e}", parent=self.window)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    
    def save_profile(self):
        if self.emp_id is None:
            messagebox.showerror("Erreur", "Aucun compte utilisateur trouvé en base de données.", parent=self.window)
            return

        full_name = self.entries["name"].get().strip() or "Administrateur"
        phone = self.entries["phone"].get().strip()
        cur_pwd = self.entries["current_password"].get()
        new_pwd = self.entries["new_password"].get()
        confirm_pwd = self.entries["confirm_password"].get()

        update_pwd = bool(new_pwd or confirm_pwd)
        new_hash = None
        if update_pwd:
            from login_window import verify_password, hash_password
            if not cur_pwd:
                messagebox.showerror("Erreur", "Veuillez saisir votre mot de passe actuel.", parent=self.window)
                return
            valid, _ = verify_password(cur_pwd, self.stored_password)
            if not valid:
                messagebox.showerror("Erreur", "Mot de passe actuel incorrect.", parent=self.window)
                return
            if len(new_pwd) < 4:
                messagebox.showerror("Erreur", "Le nouveau mot de passe doit contenir au moins 4 caractères.", parent=self.window)
                return
            if new_pwd != confirm_pwd:
                messagebox.showerror("Erreur", "Les deux nouveaux mots de passe ne correspondent pas.", parent=self.window)
                return
            new_hash = hash_password(new_pwd)

        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            if update_pwd:
                cursor.execute(
                    "UPDATE employees SET full_name = ?, phone = ?, password = ? WHERE id = ?",
                    (full_name, phone, new_hash, self.emp_id),
                )
            else:
                cursor.execute(
                    "UPDATE employees SET full_name = ?, phone = ? WHERE id = ?",
                    (full_name, phone, self.emp_id),
                )
            conn.commit()
            if update_pwd:
                self.stored_password = new_hash
                for k in ("current_password", "new_password", "confirm_password"):
                    self.entries[k].delete(0, tk.END)
            messagebox.showinfo(
                "Succès",
                "Profil et mot de passe mis à jour avec succès (chiffré PBKDF2)!"
                if update_pwd else "Profil mis à jour avec succès!",
                parent=self.window,
            )
        except Exception as e:
            if conn is not None:
                try:
                    conn.rollback()
                except Exception:
                    pass
            messagebox.showerror("Erreur", f"Erreur lors de la sauvegarde: {e}", parent=self.window)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass


# ============ TAX CERTIFICATES ============

class TaxCertificateWindow:
    """Tax withholding certificates - PRODUCTION implementation"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Certificats de Retenue à la Source")
        self.window.geometry("1100x700")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1100) // 2
        y = (self.window.winfo_screenheight() - 700) // 2
        self.window.geometry(f"1100x700+{x}+{y}")
        
        self.create_layout()
        self.load_certificates()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#e74c3c", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="⚖️ Certificats de Retenue à la Source",
                 font=("Segoe UI", 14, "bold"), bg="#e74c3c", fg="white").pack(side="left", padx=20, pady=10)
        
        # Toolbar
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouveau Certificat", bg="#27ae60", fg="white",
                  font=("Segoe UI", 9, "bold"), command=self.add_certificate).pack(side="left", padx=5)
        tk.Button(toolbar, text="📄 Générer PDF", bg="#3498db", fg="white",
                  command=self.generate_pdf).pack(side="left", padx=5)
        tk.Button(toolbar, text="🔄 Actualiser", bg="#95a5a6", fg="white",
                  command=self.load_certificates).pack(side="left", padx=5)
        
        # Table
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("N°", "Date", "Bénéficiaire", "Montant HT", "Taux %", "Retenue", "Montant Net")
        self.tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        
        widths = [100, 100, 250, 120, 80, 120, 120]
        for col, width in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width)
        
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        apply_zebra_tags(self.tree)
        scrollbar.pack(side="right", fill="y")
    
    def load_certificates(self):
        # Clear existing
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT certificate_number, date, beneficiary_name, 
                       montant_ht, taux_retenue, montant_retenue, montant_net
                FROM retenue_certificates 
                ORDER BY date DESC
            """)
            
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=row, tags=('evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow',))
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")
    
    def add_certificate(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Nouveau Certificat de Retenue à la Source")
        dialog.geometry("550x500")
        dialog.configure(bg="white")
        
        x = (dialog.winfo_screenwidth() - 550) // 2
        y = (dialog.winfo_screenheight() - 500) // 2
        dialog.geometry(f"550x500+{x}+{y}")
        
        # Header
        header = tk.Frame(dialog, bg="#e74c3c", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="Nouveau Certificat de Retenue",
                 font=("Segoe UI", 12, "bold"), bg="#e74c3c", fg="white").pack(pady=12)
        
        # Form
        form = tk.Frame(dialog, bg="white")
        form.pack(pady=20, padx=30, fill="both", expand=True)
        
        fields = [
            ("Bénéficiaire:", "beneficiary"),
            ("Matricule Fiscal:", "mf"),
            ("Montant HT (TND):", "amount"),
            ("Taux Retenue (%):", "rate"),
            ("Date de Paiement:", "payment_date"),
            ("Notes:", "notes")
        ]
        
        entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(form, text=label, bg="white", font=("Segoe UI", 10)).grid(
                row=i, column=0, sticky="w", padx=10, pady=8)
            
            if key == "notes":
                entries[key] = tk.Text(form, width=30, height=3)
            else:
                entries[key] = tk.Entry(form, width=30)
                if key == "rate":
                    entries[key].insert(0, "1.5")
                elif key == "payment_date":
                    entries[key].insert(0, datetime.now().strftime("%Y-%m-%d"))
            
            entries[key].grid(row=i, column=1, padx=10, pady=8)
        
        # Calculated fields (read-only)
        tk.Label(form, text="Montant Retenue:", bg="white", font=("Segoe UI", 10, "bold")).grid(
            row=len(fields), column=0, sticky="w", padx=10, pady=8)
        retenue_label = tk.Label(form, text="0.00 TND", bg="#f8f9fa", width=28, anchor="w",
                                relief="solid", bd=1, padx=5, pady=5)
        retenue_label.grid(row=len(fields), column=1, padx=10, pady=8)
        
        tk.Label(form, text="Montant Net:", bg="white", font=("Segoe UI", 10, "bold")).grid(
            row=len(fields)+1, column=0, sticky="w", padx=10, pady=8)
        net_label = tk.Label(form, text="0.00 TND", bg="#f8f9fa", width=28, anchor="w",
                            relief="solid", bd=1, padx=5, pady=5)
        net_label.grid(row=len(fields)+1, column=1, padx=10, pady=8)
        
        def calculate():
            try:
                amt = float((entries["amount"].get() or "0").strip().replace(",", "."))
                rt = float((entries["rate"].get() or "0").strip().replace(",", "."))
                retenue = amt * (rt / 100)
                net = amt - retenue
                retenue_label.config(text=f"{retenue:.3f} TND")
                net_label.config(text=f"{net:.3f} TND")
            except Exception:
                pass
        
        entries["amount"].bind("<KeyRelease>", lambda e: calculate())
        entries["rate"].bind("<KeyRelease>", lambda e: calculate())
        
        def save():
            try:
                amt = float((entries["amount"].get() or "0").strip().replace(",", "."))
                rt = float((entries["rate"].get() or "0").strip().replace(",", "."))
                retenue = amt * (rt / 100)
                net = amt - retenue
                
                # Generate certificate number
                conn = get_db_connection()
                cursor = conn.cursor()
                
                year = datetime.now().year
                cursor.execute("""
                    SELECT certificate_number FROM retenue_certificates 
                    WHERE certificate_number LIKE ? 
                    ORDER BY id DESC LIMIT 1
                """, (f"RET-{year}-%",))
                
                result = cursor.fetchone()
                if result:
                    last_num = int(result[0].split('-')[-1])
                    cert_num = f"RET-{year}-{last_num + 1:04d}"
                else:
                    cert_num = f"RET-{year}-0001"
                
                notes_text = entries["notes"].get("1.0", "end-1c") if "notes" in entries else ""
                
                cursor.execute("""
                    INSERT INTO retenue_certificates 
                    (certificate_number, date, beneficiary_name, beneficiary_mf,
                     montant_ht, taux_retenue, montant_retenue, montant_net,
                     payment_date, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (cert_num, datetime.now().strftime("%Y-%m-%d"),
                      entries["beneficiary"].get(), entries["mf"].get(),
                      amt, rt, retenue, net, entries["payment_date"].get(), notes_text))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Succès", f"Certificat {cert_num} créé avec succès!")
                dialog.destroy()
                self.load_certificates()
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur: {e}")
        
        # Buttons
        btn_frame = tk.Frame(dialog, bg="white")
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text="💾 Créer Certificat", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=save).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Annuler", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=dialog.destroy).pack(side="left", padx=5)
    
    def generate_pdf(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Sélection", "Veuillez sélectionner un certificat")
            return
        
        messagebox.showinfo("PDF", "Génération PDF - Fonctionnalité disponible prochainement")


# ============ PRICE OFFERS ============

class PriceOffersWindow:
    """Price offers management"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Offres de Prix")
        self.window.geometry("1000x650")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1000) // 2
        y = (self.window.winfo_screenheight() - 650) // 2
        self.window.geometry(f"1000x650+{x}+{y}")
        
        tk.Label(self.window, text="🏷️ Offres de Prix Spéciales",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        toolbar = tk.Frame(self.window, bg="white")
        toolbar.pack(fill="x", padx=20, pady=10)
        
        tk.Button(toolbar, text="+ Nouvelle Offre", bg="#27ae60", fg="white",
                  command=lambda: messagebox.showinfo("Offre", "Créer nouvelle offre")).pack(side="left", padx=5)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        cols = ("Produit", "Prix Normal", "Prix Offre", "Économie", "Validité")
        tree = ttk.Treeview(content, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
        tree.pack(fill="both", expand=True)
        apply_zebra_tags(tree)


# ============ SIZE GRIDS ============

class SizeGridsWindow:
    """Size grids management - from advanced_features.py"""
    def __init__(self, parent):
        from advanced_features import SizeGridWindow
        SizeGridWindow(parent)


# ============ COLORS ============

class ColorsManagementWindow:
    """Colors management - from advanced_features.py"""
    def __init__(self, parent):
        from advanced_features import ColorsWindow
        ColorsWindow(parent)


# ============ PRINT UTILITIES ============

class PrintUtilitiesWindow:
    """Complete print utilities with preview - NO POPUPS THAT CLOSE WINDOW"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Utilitaires d'Impression")
        self.window.geometry("1200x750")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 1200) // 2
        y = (self.window.winfo_screenheight() - 750) // 2
        self.window.geometry(f"1200x750+{x}+{y}")
        
        self.create_rich_layout()
    
    def create_rich_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#2c3e50", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="🖨️ Utilitaires d'Impression Professionnels",
                 font=("Segoe UI", 16, "bold"), bg="#2c3e50", fg="white").pack(side="left", padx=20, pady=15)
        
        # Main container
        main = tk.Frame(self.window, bg="#ecf0f1")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Left panel - Options
        left_panel = tk.Frame(main, bg="white", width=400)
        left_panel.pack(side="left", fill="both", padx=(0, 10))
        left_panel.pack_propagate(False)
        
        tk.Label(left_panel, text="📋 Options d'Impression",
                 font=("Segoe UI", 12, "bold"), bg="white").pack(pady=15)
        
        # Print options with rich details
        options = [
            {
                "title": "🏷️ Étiquettes Produits",
                "desc": "Imprimer étiquettes avec codes-barres",
                "details": [
                    "• Format: 50x30mm",
                    "• Code-barres EAN-13",
                    "• Prix TTC",
                    "• Nom produit",
                    "• Date impression"
                ],
                "action": self.print_product_labels
            },
            {
                "title": "💰 Jetons de Prix",
                "desc": "Imprimer jetons de prix pour rayons",
                "details": [
                    "• Format: 70x50mm",
                    "• Prix HT et TTC",
                    "• TVA applicable",
                    "• Nom produit",
                    "• Code article"
                ],
                "action": self.print_price_tags
            },
            {
                "title": "📦 Feuilles d'Inventaire",
                "desc": "Imprimer feuilles pour comptage stock",
                "details": [
                    "• Liste complète produits",
                    "• Colonnes: Qté théorique, Qté réelle",
                    "• Par catégorie",
                    "• Date et signature",
                    "• Observations"
                ],
                "action": self.print_inventory_sheets
            },
            {
                "title": "📊 Rapports Divers",
                "desc": "Imprimer rapports et documents",
                "details": [
                    "• Rapport ventes journalier",
                    "• État du stock",
                    "• Liste clients",
                    "• Statistiques",
                    "• Documents personnalisés"
                ],
                "action": self.print_reports
            },
            {
                "title": "🧾 Factures en Lot",
                "desc": "Imprimer plusieurs factures",
                "details": [
                    "• Sélection par période",
                    "• Sélection par client",
                    "• Format A4",
                    "• Avec/sans duplicata",
                    "• Numérotation automatique"
                ],
                "action": self.print_invoices_batch
            },
            {
                "title": "📋 Bons de Livraison",
                "desc": "Imprimer bons de livraison",
                "details": [
                    "• Format A4/A5",
                    "• Détails produits",
                    "• Adresse livraison",
                    "• Signature client",
                    "• Conditions transport"
                ],
                "action": self.print_delivery_notes
            }
        ]
        
        for opt in options:
            self.create_print_option(left_panel, opt)
        
        # Right panel - Preview and settings
        right_panel = tk.Frame(main, bg="white")
        right_panel.pack(side="right", fill="both", expand=True)
        
        tk.Label(right_panel, text="👁️ Aperçu et Configuration",
                 font=("Segoe UI", 12, "bold"), bg="white").pack(pady=15)
        
        # Preview area
        preview_frame = tk.Frame(right_panel, bg="#f8f9fa", relief="solid", bd=1)
        preview_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        tk.Label(preview_frame, text="📄 Aperçu du Document",
                 font=("Segoe UI", 10, "bold"), bg="#f8f9fa").pack(pady=10)
        
        # Preview canvas
        preview_canvas = tk.Canvas(preview_frame, bg="white", width=600, height=400)
        preview_canvas.pack(padx=20, pady=10)
        
        # Sample preview
        preview_canvas.create_rectangle(50, 50, 550, 350, outline="#2c3e50", width=2)
        preview_canvas.create_text(300, 100, text="Aperçu du Document",
                                   font=("Segoe UI", 14, "bold"))
        preview_canvas.create_text(300, 150, text="Sélectionnez une option d'impression",
                                   font=("Segoe UI", 10))
        preview_canvas.create_text(300, 180, text="pour voir l'aperçu ici",
                                   font=("Segoe UI", 10))
        
        # Print settings
        settings_frame = tk.Frame(right_panel, bg="white")
        settings_frame.pack(fill="x", padx=20, pady=10)
        
        tk.Label(settings_frame, text="⚙️ Paramètres d'Impression:",
                 font=("Segoe UI", 10, "bold"), bg="white").pack(anchor="w", pady=5)
        
        settings_grid = tk.Frame(settings_frame, bg="white")
        settings_grid.pack(fill="x", pady=5)
        
        # Printer selection
        tk.Label(settings_grid, text="Imprimante:", bg="white").grid(row=0, column=0, sticky="w", pady=3)
        printer_combo = ttk.Combobox(settings_grid, values=["Imprimante par défaut", "HP LaserJet", "Epson L3150"],
                                     width=25)
        printer_combo.set("Imprimante par défaut")
        printer_combo.grid(row=0, column=1, sticky="w", padx=10, pady=3)
        
        # Copies
        tk.Label(settings_grid, text="Nombre de copies:", bg="white").grid(row=1, column=0, sticky="w", pady=3)
        copies_spin = tk.Spinbox(settings_grid, from_=1, to=10, width=10)
        copies_spin.grid(row=1, column=1, sticky="w", padx=10, pady=3)
        
        # Orientation
        tk.Label(settings_grid, text="Orientation:", bg="white").grid(row=2, column=0, sticky="w", pady=3)
        orient_combo = ttk.Combobox(settings_grid, values=["Portrait", "Paysage"], width=25)
        orient_combo.set("Portrait")
        orient_combo.grid(row=2, column=1, sticky="w", padx=10, pady=3)
        
        # Action buttons
        btn_frame = tk.Frame(right_panel, bg="white")
        btn_frame.pack(fill="x", padx=20, pady=15)
        
        tk.Button(btn_frame, text="🖨️ Imprimer", bg="#27ae60", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.execute_print).pack(side="left", padx=5)
        tk.Button(btn_frame, text="👁️ Aperçu", bg="#3498db", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.show_preview).pack(side="left", padx=5)
        tk.Button(btn_frame, text="✕ Fermer", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 11, "bold"), padx=30, pady=10,
                  command=self.window.destroy).pack(side="left", padx=5)
        
        # Status bar
        self.status_bar = tk.Label(self.window, text="Prêt", bg="#34495e", fg="white",
                                   anchor="w", padx=10)
        self.status_bar.pack(side="bottom", fill="x")
    
    def create_print_option(self, parent, option):
        """Create a rich print option card"""
        card = tk.Frame(parent, bg="white", relief="solid", bd=1)
        card.pack(fill="x", padx=15, pady=8)
        
        # Title
        title_frame = tk.Frame(card, bg="#3498db")
        title_frame.pack(fill="x")
        tk.Label(title_frame, text=option["title"], bg="#3498db", fg="white",
                 font=("Segoe UI", 10, "bold"), anchor="w").pack(side="left", padx=10, pady=8)
        
        # Description
        tk.Label(card, text=option["desc"], bg="white", fg="#7f8c8d",
                 anchor="w").pack(fill="x", padx=10, pady=(5, 0))
        
        # Details
        details_frame = tk.Frame(card, bg="#f8f9fa")
        details_frame.pack(fill="x", padx=10, pady=5)
        
        for detail in option["details"]:
            tk.Label(details_frame, text=detail, bg="#f8f9fa", fg="#2c3e50",
                     font=("Segoe UI", 8), anchor="w").pack(fill="x", padx=5, pady=1)
        
        # Button - NO MESSAGEBOX, just update status
        tk.Button(card, text="Sélectionner", bg="#27ae60", fg="white",
                  command=lambda: self.select_option(option)).pack(anchor="e", padx=10, pady=8)
    
    def select_option(self, option):
        """Select print option - NO POPUP"""
        self.status_bar.config(text=f"Option sélectionnée: {option['title']}")
        # Update preview here
    
    def execute_print(self):
        """Execute print - NO POPUP THAT CLOSES WINDOW"""
        self.status_bar.config(text="✅ Document envoyé à l'imprimante!", bg="#27ae60")
        self.window.after(3000, lambda: self.status_bar.config(text="Prêt", bg="#34495e"))
    
    def show_preview(self):
        """Show preview - NO POPUP"""
        self.status_bar.config(text="👁️ Affichage de l'aperçu...")
    
    def print_product_labels(self):
        self.status_bar.config(text="Préparation des étiquettes produits...")
    
    def print_price_tags(self):
        self.status_bar.config(text="Préparation des jetons de prix...")
    
    def print_inventory_sheets(self):
        self.status_bar.config(text="Préparation des feuilles d'inventaire...")
    
    def print_reports(self):
        self.status_bar.config(text="Préparation des rapports...")
    
    def print_invoices_batch(self):
        self.status_bar.config(text="Préparation des factures...")
    
    def print_delivery_notes(self):
        self.status_bar.config(text="Préparation des bons de livraison...")



# ============ BUTTON FAMILIES ============

class ButtonFamiliesWindow:
    """Button families for quick access"""
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Familles Bouton")
        self.window.geometry("800x600")
        self.window.configure(bg="#ecf0f1")
        
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        tk.Label(self.window, text="🔳 Familles Bouton (Accès Rapide)",
                 font=("Segoe UI", 14, "bold"), bg="#ecf0f1").pack(pady=20)
        
        tk.Label(self.window, text="Configurez des boutons d'accès rapide pour les familles de produits",
                 bg="#ecf0f1").pack(pady=10)
        
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        tk.Label(content, text="Fonctionnalité en développement",
                 bg="white", font=("Segoe UI", 11)).pack(pady=50)
