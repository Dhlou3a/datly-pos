import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
import os
from datetime import datetime, timedelta
import threading
import time
import uuid

# Configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "backend_server", "instance", "saas_master.db")
if not os.path.exists(DB_PATH):
    # Try alternate if we are running from elsewhere
    DB_PATH = "c:/Users/amin/Desktop/Datly/backend_server/instance/saas_master.db"

class MonitoringApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Datly - Super Admin Monitor")
        self.root.geometry("1100x750")
        self.root.configure(bg="#f8f9fa")
        
        # Colors
        self.PRIMARY_COLOR = "#0984e3"
        self.SIDEBAR_COLOR = "#101820"
        self.CARD_BG = "white"
        
        from table_styling import apply_global_style
        apply_global_style(self.root)
        
        self.create_layout()
        self.refresh_stats()
        self.refresh_clients()
        self.refresh_activities()
        
        # Auto-refresh loop
        self.start_auto_refresh()

    def create_layout(self):
        # Sidebar
        self.sidebar = tk.Frame(self.root, bg=self.SIDEBAR_COLOR, width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        
        # Sidebar Header
        header = tk.Frame(self.sidebar, bg="#0c2340", height=80)
        header.pack(fill="x")
        tk.Label(header, text="DATLY", font=("Segoe UI", 18, "bold"), bg="#0c2340", fg="white").place(relx=0.5, rely=0.3, anchor="center")
        tk.Label(header, text="SUPER ADMIN", font=("Segoe UI", 8, "bold"), bg="#0c2340", fg="#bdc3c7").place(relx=0.5, rely=0.7, anchor="center")
        
        # Sidebar Menu
        self.create_sidebar_btn("📊 Dashboard", self.show_dashboard)
        self.create_sidebar_btn("🔑 Générer Clé", self.generate_key_dialog)
        self.create_sidebar_btn("📦 Dossier Installer (.exe)", self.open_installer_folder)
        self.create_sidebar_btn("🗜️ Dossier App (ZIP)", self.open_portable_folder)
        self.create_sidebar_btn("💬 Instructions Client", self.open_client_instructions)
        self.create_sidebar_btn("🔄 Actualiser", self.manual_refresh)
        
        # Main Content
        self.content = tk.Frame(self.root, bg="#f8f9fa")
        self.content.pack(side="left", fill="both", expand=True, padx=20, pady=20)
        
        # Top Stats Cards Container
        self.stats_container = tk.Frame(self.content, bg="#f8f9fa")
        self.stats_container.pack(fill="x", pady=(0, 20))
        
        self.card_clients = self.create_stat_card(self.stats_container, "Total Clients", "0", "#0984e3", 0)
        self.card_active = self.create_stat_card(self.stats_container, "Licences Actives", "0", "#27ae60", 1)
        self.card_revenue = self.create_stat_card(self.stats_container, "Revenu Sync", "0.000 TND", "#f1c40f", 2)
        
        # Middle Section (Clients Table)
        tk.Label(self.content, text="Clients Enregistrés", font=("Segoe UI", 12, "bold"), bg="#f8f9fa", fg="#2d3436").pack(anchor="w")
        
        table_frame = tk.Frame(self.content, bg="white", bd=1, relief="solid")
        table_frame.pack(fill="x", pady=(5, 20))
        
        cols = ("ID", "Nom", "Clé", "Statut", "Dernière Sync", "Action")
        self.client_tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=6)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.client_tree)
        
        for col in cols:
            self.client_tree.heading(col, text=col)
            self.client_tree.column(col, width=150 if col == "Clé" else 100)
        
        self.client_tree.pack(fill="x")
        self.client_tree.bind("<Double-1>", self.on_client_double_click)
        
        # Bottom Section (Live Feed)
        tk.Label(self.content, text="Flux d'activité en direct", font=("Segoe UI", 12, "bold"), bg="#f8f9fa", fg="#2d3436").pack(anchor="w")
        
        self.feed_container = tk.Canvas(self.content, bg="white", bd=1, relief="solid", highlightthickness=0)
        self.feed_scroll = ttk.Scrollbar(self.content, orient="vertical", command=self.feed_container.yview)
        self.feed_inner = tk.Frame(self.feed_container, bg="white")
        
        self.feed_inner.bind("<Configure>", lambda e: self.feed_container.configure(scrollregion=self.feed_container.bbox("all")))
        self.feed_container.create_window((0, 0), window=self.feed_inner, anchor="nw", width=840) # Approximate width
        self.feed_container.configure(yscrollcommand=self.feed_scroll.set)
        
        self.feed_container.pack(side="left", fill="both", expand=True, pady=(5, 0))
        self.feed_scroll.pack(side="right", fill="y", pady=(5, 0))

    def create_sidebar_btn(self, text, command):
        btn = tk.Button(self.sidebar, text=text, font=("Segoe UI", 10), bg=self.SIDEBAR_COLOR, fg="white",
                       bd=0, activebackground="#2c3e50", activeforeground="white", cursor="hand2",
                       anchor="w", padx=20, pady=15, command=command)
        btn.pack(fill="x")

    def create_stat_card(self, parent, title, value, color, col):
        card = tk.Frame(parent, bg=self.CARD_BG, bd=0, highlightthickness=1, highlightbackground="#dcdde1")
        card.grid(row=0, column=col, padx=10, sticky="nsew")
        parent.grid_columnconfigure(col, weight=1)
        
        accent = tk.Frame(card, bg=color, width=5)
        accent.pack(side="left", fill="y")
        
        inner = tk.Frame(card, bg=self.CARD_BG, padx=15, pady=15)
        inner.pack(side="left", fill="both", expand=True)
        
        tk.Label(inner, text=title, font=("Segoe UI", 9, "bold"), bg=self.CARD_BG, fg="#7f8c8d").pack(anchor="w")
        val_label = tk.Label(inner, text=value, font=("Segoe UI", 16, "bold"), bg=self.CARD_BG, fg="#2d3436")
        val_label.pack(anchor="w")
        
        return val_label

    def refresh_stats(self):
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM client_license")
            total = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM client_license WHERE is_active = 1")
            active = cursor.fetchone()[0]
            
            cursor.execute("SELECT SUM(total_revenue) FROM daily_sales_stat")
            rev = cursor.fetchone()[0] or 0.0
            
            self.card_clients.config(text=str(total))
            self.card_active.config(text=str(active))
            self.card_revenue.config(text=f"{rev:,.3f} TND")
            
            conn.close()
        except Exception as e:
            print(f"Error stats: {e}")

    def refresh_clients(self):
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, client_name, license_key, is_active, last_sync FROM client_license")
            rows = cursor.fetchall()
            
            # Clear tree
            for item in self.client_tree.get_children():
                self.client_tree.delete(item)
                
            for i, r in enumerate(rows):
                status = "Actif" if r[3] else "Suspendu"
                last_sync = r[4][:16] if r[4] else "Jamais"
                zebra_tag = "evenrow" if i % 2 == 0 else "oddrow"
                self.client_tree.insert("", "end", values=(r[0], r[1], r[2], status, last_sync, "Clic Droit"), tags=(zebra_tag,))
                
            conn.close()
        except Exception as e:
            print(f"Error clients: {e}")

    def refresh_activities(self):
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT timestamp, client_name, action, details 
                FROM client_activity 
                JOIN client_license ON client_activity.client_id = client_license.id 
                ORDER BY timestamp DESC LIMIT 30
            """)
            rows = cursor.fetchall()
            
            # Rebuild feed if items changed
            # Simple way: Clear and rebuild for now
            for widget in self.feed_inner.winfo_children():
                widget.destroy()
                
            for r in rows:
                ts = r[0][11:19] if r[0] else "" # Time only
                date = r[0][:10] if r[0] else ""
                client = r[1]
                action = r[2]
                details = r[3]
                
                item = tk.Frame(self.feed_inner, bg="white", pady=5)
                item.pack(fill="x", padx=10)
                
                time_lbl = tk.Label(item, text=f"{ts}\n{date}", font=("Consolas", 8), bg="white", fg="#95a5a6", width=12)
                time_lbl.pack(side="left")
                
                content = tk.Frame(item, bg="white")
                content.pack(side="left", fill="both", expand=True, padx=10)
                
                header = tk.Label(content, text=f"{client} - {action}", font=("Segoe UI", 9, "bold"), bg="white", fg="#2980b9")
                header.pack(anchor="w")
                
                if details:
                    desc = tk.Label(content, text=details, font=("Segoe UI", 8), bg="white", fg="#7f8c8d")
                    desc.pack(anchor="w")
                
                tk.Frame(self.feed_inner, bg="#f1f2f6", height=1).pack(fill="x", padx=10)
                
            conn.close()
        except Exception as e:
            print(f"Error activities: {e}")

    def manual_refresh(self):
        self.refresh_stats()
        self.refresh_clients()
        self.refresh_activities()

    def start_auto_refresh(self):
        def loop():
            while True:
                time.sleep(10) # Refresh every 10 seconds
                try:
                    self.root.after(0, self.manual_refresh)
                except Exception:
                    break
        threading.Thread(target=loop, daemon=True).start()

    def _open_path(self, path):
        import platform, subprocess
        if hasattr(os, "startfile"):
            os.startfile(path)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def open_installer_folder(self):
        installer_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "installer_output")
        if os.path.exists(installer_dir):
            self._open_path(installer_dir)
        else:
            messagebox.showerror("Erreur", f"Le dossier d'installation n'existe pas encore: {installer_dir}")

    def open_portable_folder(self):
        portable_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Datly_Trial_Portable.zip")
        if os.path.exists(portable_file):
            self._open_path(os.path.dirname(portable_file))
        else:
            messagebox.showerror("Erreur", "Le fichier portable ZIP n'a pas encore été créé.")

    def open_client_instructions(self):
        instructions_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TRIAL_CLIENT_WHATSAPP.txt")
        if os.path.exists(instructions_file):
            self._open_path(instructions_file)
        else:
            messagebox.showerror("Erreur", "Le fichier d'instructions n'a pas encore été créé.")

    def generate_key_dialog(self):
        KeyGenWindow(self.root, self)

    def on_client_double_click(self, event):
        sel = self.client_tree.selection()
        if not sel:
            return
        item = sel[0]
        c_id = self.client_tree.item(item, "values")[0]
        c_name = self.client_tree.item(item, "values")[1]
        
        ClientControlPanel(self.root, c_id, c_name, self)

    def show_dashboard(self):
        self.manual_refresh()
        messagebox.showinfo("Dashboard", "Statistiques et activités actualisées.")

class KeyGenWindow:
    def __init__(self, parent, main_app):
        self.window = tk.Toplevel(parent)
        self.window.title("Générer une Licence")
        self.window.geometry("400x450")
        self.window.configure(bg="white")
        self.main_app = main_app
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        tk.Label(self.window, text="🔑 Générateur de Licence", font=("Segoe UI", 12, "bold"), bg="white").pack(pady=20)
        
        # Form
        form = tk.Frame(self.window, bg="white", padx=30)
        form.pack(fill="x")
        
        tk.Label(form, text="Nom de l'Entreprise:", bg="white", font=("Segoe UI", 9)).pack(anchor="w")
        self.ent_name = tk.Entry(form, font=("Segoe UI", 10), bd=1, relief="solid")
        self.ent_name.pack(fill="x", pady=(5, 15))
        
        tk.Label(form, text="Type de Licence:", bg="white", font=("Segoe UI", 9)).pack(anchor="w")
        self.lic_type = ttk.Combobox(form, values=["Version Complète", "Essai Gratuit (Trial)"], state="readonly")
        self.lic_type.set("Version Complète")
        self.lic_type.pack(fill="x", pady=(5, 15))
        self.lic_type.bind("<<ComboboxSelected>>", self.on_type_change)
        
        tk.Label(form, text="Durée (jours):", bg="white", font=("Segoe UI", 9)).pack(anchor="w")
        self.ent_days = tk.Entry(form, font=("Segoe UI", 10), bd=1, relief="solid")
        self.ent_days.insert(0, "365") # Default 1 year
        self.ent_days.pack(fill="x", pady=(5, 20))
        
        # Buttons
        tk.Button(self.window, text="🚀 Générer & Enregistrer", bg="#0984e3", fg="white", font=("Segoe UI", 10, "bold"),
                  padx=20, pady=10, command=self.generate).pack()

    def on_type_change(self, event):
        if self.lic_type.get() == "Essai Gratuit (Trial)":
            self.ent_days.delete(0, tk.END)
            self.ent_days.insert(0, "30") # Default trial 30 days
        else:
            self.ent_days.delete(0, tk.END)
            self.ent_days.insert(0, "365")

    def generate(self):
        name = self.ent_name.get().strip()
        days_str = self.ent_days.get().strip()
        is_trial = 1 if self.lic_type.get() == "Essai Gratuit (Trial)" else 0
        
        if not name or not days_str.isdigit():
            messagebox.showwarning("Erreur", "Veuillez remplir correctement les champs.")
            return
            
        new_key = str(uuid.uuid4()).upper()
        expiry_date = (datetime.now() + timedelta(days=int(days_str))).strftime('%Y-%m-%d')
        
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO client_license (client_name, license_key, is_trial, expiry_date, is_active) 
                VALUES (?, ?, ?, ?, ?)
            """, (name, new_key, is_trial, expiry_date, 1))
            conn.commit()
            conn.close()
            
            self.main_app.manual_refresh()
            messagebox.showinfo("Succès", f"Clé générée pour {name}:\n\n{new_key}\n\nExpire le: {expiry_date}")
            self.window.destroy()
        except Exception as e:
            messagebox.showerror("Erreur", str(e))


class ClientControlPanel:
    def __init__(self, parent, client_id, client_name, main_app):
        self.window = tk.Toplevel(parent)
        self.window.title(f"Contrôle Client: {client_name}")
        self.window.geometry("800x600")
        self.window.configure(bg="#f8f9fa")
        self.client_id = client_id
        self.client_name = client_name
        self.main_app = main_app
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        self.create_widgets()
        self.load_data()

    def create_widgets(self):
        # Header
        header = tk.Frame(self.window, bg="#101820", height=60)
        header.pack(fill="x")
        tk.Label(header, text=f"Panel de Contrôle - {self.client_name}", font=("Segoe UI", 14, "bold"), bg="#101820", fg="white").pack(pady=15)
        
        # Main Content (Tabs)
        self.tabs = ttk.Notebook(self.window)
        self.tabs.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Tab 1: Configuration & Logic
        self.tab_config = tk.Frame(self.tabs, bg="white", padx=20, pady=20)
        self.tabs.add(self.tab_config, text="⚙️ Configuration & Logic")
        
        tk.Label(self.tab_config, text="Script de Patch Remote (Python)", font=("Segoe UI", 10, "bold"), bg="white").pack(anchor="w")
        self.patch_text = tk.Text(self.tab_config, height=15, font=("Consolas", 10), bd=1, relief="solid")
        self.patch_text.pack(fill="both", expand=True, pady=(5, 15))
        
        btn_frame = tk.Frame(self.tab_config, bg="white")
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="✅ Enregistrer le Patch", bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"),
                  padx=20, pady=10, command=self.save_config).pack(side="right")
        
        tk.Button(btn_frame, text="🛑 Suspendre / Activer", bg="#f39c12", fg="white", font=("Segoe UI", 10, "bold"),
                  padx=20, pady=10, command=self.toggle_status).pack(side="left")

        tk.Button(btn_frame, text="💎 Passer en Lifetime", bg="#9b59b6", fg="white", font=("Segoe UI", 10, "bold"),
                  padx=20, pady=10, command=self.make_lifetime).pack(side="left", padx=10)

        # Tab 2: Backups
        self.tab_backups = tk.Frame(self.tabs, bg="white", padx=20, pady=20)
        self.tabs.add(self.tab_backups, text="💾 Sauvegardes DB")
        
        cols = ("ID", "Date", "Taille", "Action")
        self.backup_tree = ttk.Treeview(self.tab_backups, columns=cols, show="headings", height=10)
        for col in cols:
            self.backup_tree.heading(col, text=col)
            self.backup_tree.column(col, width=100)
        self.backup_tree.pack(fill="both", expand=True)
        
        tk.Button(self.tab_backups, text="📥 Télécharger la DB sélectionnée", bg="#0984e3", fg="white", font=("Segoe UI", 10, "bold"),
                  padx=20, pady=10, command=self.download_backup).pack(pady=15)

    def load_data(self):
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Load Config
            cursor.execute("SELECT patch_script FROM client_config WHERE client_id = ?", (self.client_id,))
            config = cursor.fetchone()
            if config:
                self.patch_text.insert("1.0", config['patch_script'] or "")
            
            # Load Backups
            cursor.execute("SELECT id, uploaded_at, file_size FROM client_backup WHERE client_id = ? ORDER BY uploaded_at DESC", (self.client_id,))
            backups = cursor.fetchall()
            for b in backups:
                size_mb = f"{b['file_size']/1024/1024:.2f} MB"
                self.backup_tree.insert("", "end", values=(b['id'], b['uploaded_at'], size_mb, "Télécharger"))
            
            conn.close()
        except Exception as e:
            messagebox.showerror("Erreur", f"Échec de chargement: {e}")

    def save_config(self):
        patch_script = self.patch_text.get("1.0", "end-1c")
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            # Use REPLACE or check existence
            cursor.execute("SELECT id FROM client_config WHERE client_id = ?", (self.client_id,))
            if cursor.fetchone():
                cursor.execute("UPDATE client_config SET patch_script = ?, last_updated = ? WHERE client_id = ?", 
                               (patch_script, datetime.now(), self.client_id))
            else:
                cursor.execute("INSERT INTO client_config (client_id, patch_script) VALUES (?, ?)", 
                               (self.client_id, patch_script))
            
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", "Config mise à jour. Le client recevra le patch au prochain sync.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def toggle_status(self):
        # Reuse logic from main_app or just implement here
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT is_active FROM client_license WHERE id = ?", (self.client_id,))
            crow = cursor.fetchone()
            if not crow:
                conn.close()
                return
            current = crow[0]
            new_status = 0 if current else 1
            cursor.execute("UPDATE client_license SET is_active = ? WHERE id = ?", (new_status, self.client_id))
            conn.commit()
            conn.close()
            self.main_app.manual_refresh()
            messagebox.showinfo("Succès", f"Statut mis à jour: {'Suspendu' if not new_status else 'Actif'}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def make_lifetime(self):
        if messagebox.askyesno("Confirmation", f"Voulez-vous passer {self.client_name} en version Lifetime (Illimitée) ?"):
            try:
                conn = sqlite3.connect(DB_PATH)
                cursor = conn.cursor()
                # Set expiry far in the future
                lifetime_date = "2099-12-31"
                cursor.execute("UPDATE client_license SET is_trial = 0, expiry_date = ?, is_active = 1 WHERE id = ?", 
                               (lifetime_date, self.client_id))
                conn.commit()
                conn.close()
                self.main_app.manual_refresh()
                messagebox.showinfo("Succès", f"{self.client_name} est maintenant en version Lifetime !")
            except Exception as e:
                messagebox.showerror("Erreur", str(e))

    def download_backup(self):
        selection = self.backup_tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Sélectionnez une sauvegarde!")
            return
            
        backup_id = self.backup_tree.item(selection[0], "values")[0]
        
        # In a real app, this would use 'requests' to call the API
        # but since we are on the developer machine, we can just copy it from instance/backups
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT filename FROM client_backup WHERE id = ?", (backup_id,))
            frow = cursor.fetchone()
            conn.close()
            if not frow or not frow[0]:
                return
            filename = frow[0]
            
            src = os.path.join(os.path.dirname(DB_PATH), 'backups', filename)
            if os.path.exists(src):
                dest = tk.filedialog.asksaveasfilename(defaultextension=".db", initialfile=f"{self.client_name}_{filename}")
                if dest:
                    import shutil
                    shutil.copy(src, dest)
                    messagebox.showinfo("Succès", f"Base de données téléchargée vers:\n{dest}")
                    # Pro-tip: Open it with sqlite browser?
                    if messagebox.askyesno("Ouvrir", "Voulez-vous ouvrir cette base de données ?"):
                        self._open_path(dest)
            else:
                messagebox.showerror("Erreur", f"Fichier source non trouvé: {src}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = MonitoringApp(root)
    root.mainloop()
