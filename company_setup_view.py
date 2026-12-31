import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import os
from database import DB_NAME, get_db_connection

class CompanyIdentityView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        # Professional Setup Wizard
        self.main_layout = tk.Frame(self.parent, bg="#f1f2f6")
        self.main_layout.pack(fill="both", expand=True, padx=40, pady=40)

        # Header
        header = tk.Frame(self.main_layout, bg="#2c3e50", height=80)
        header.pack(fill="x", pady=(0, 20))
        tk.Label(header, text="⚙️ CONFIGURATION DE L'IDENTITÉ COMMERCIALE", font=("Segoe UI", 14, "bold"), bg="#2c3e50", fg="white", pady=25).pack()

        # Content Area (2 Cols)
        content = tk.Frame(self.main_layout, bg="white", relief="solid", bd=1, padx=30, pady=30)
        content.pack(fill="both", expand=True)

        # Left: Info
        left_side = tk.Frame(content, bg="white")
        left_side.pack(side="left", fill="both", expand=True)

        self.inputs = {}
        fields = [
            ("Raison Sociale:", "company_name"),
            ("Matricule Fiscal:", "mf"),
            ("Code TVA:", "tva_code"),
            ("Adresse:", "address"),
            ("Ville / CP:", "city"),
            ("Téléphone:", "phone"),
            ("E-mail:", "email"),
            ("Site Web:", "website"),
            ("Capital Social:", "capital")
        ]

        for i, (label, key) in enumerate(fields):
            tk.Label(left_side, text=label, bg="white", font=("Segoe UI", 9, "bold")).grid(row=i, column=0, sticky="w", pady=10)
            ent = tk.Entry(left_side, width=40, relief="solid", bd=1, font=("Segoe UI", 10))
            ent.grid(row=i, column=1, padx=20, pady=10, sticky="ew")
            self.inputs[key] = ent

        # Right: Logo & Print Preview logic
        right_side = tk.Frame(content, bg="#f8f9fa", width=300, padx=20, pady=20)
        right_side.pack(side="right", fill="both")
        
        tk.Label(right_side, text="LOGO DE L'ENTREPRISE", font=("Segoe UI", 9, "bold"), bg="#f8f9fa").pack()
        self.logo_path = ""
        self._logo_photo = None
        self.logo_canvas = tk.Canvas(right_side, width=200, height=200, bg="white", relief="groove", bd=2)
        self.logo_canvas.pack(pady=10)
        self.logo_canvas.create_text(100, 100, text="Cliquez pour\nchoisir un logo", justify="center", fill="#7f8c8d")
        self.logo_canvas.bind("<Button-1>", lambda _e: self.choose_logo())
        
        tk.Button(right_side, text="📷 Choisir Logo", bg="#3498db", fg="white", command=self.choose_logo).pack(pady=5)

        # Footer
        footer = tk.Frame(self.main_layout, bg="white", pady=20)
        footer.pack(fill="x")
        
        tk.Button(footer, text="💾 SAUVEGARDER LES PARAMÈTRES", bg="#27ae60", fg="white", font=("Segoe UI", 12, "bold"), padx=40, pady=10, command=self.save_data).pack(side="right")

    def load_data(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS company_setup (
                    id INTEGER PRIMARY KEY,
                    key TEXT UNIQUE,
                    value TEXT
                )
            """)
            
            cursor.execute("SELECT key, value FROM company_setup")
            data = dict(cursor.fetchall())
            for key, ent in self.inputs.items():
                if key in data:
                    ent.insert(0, data[key])
            if data.get("logo_path") and os.path.exists(data["logo_path"]):
                self.logo_path = data["logo_path"]
                self._render_logo(self.logo_path)
            conn.close()
        except Exception as _db_err:
            print(f"[DB WARN] company_setup_view.py:85: {_db_err}")

    def choose_logo(self):
        path = filedialog.askopenfilename(
            title="Choisir le logo de l'entreprise",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp"), ("Tous les fichiers", "*.*")]
        )
        if path:
            self.logo_path = path
            self._render_logo(path)

    def _render_logo(self, path):
        try:
            from PIL import Image, ImageTk
            img = Image.open(path)
            img.thumbnail((190, 190))
            self._logo_photo = ImageTk.PhotoImage(img)
            self.logo_canvas.delete("all")
            self.logo_canvas.create_image(100, 100, image=self._logo_photo)
        except Exception:
            self.logo_canvas.delete("all")
            self.logo_canvas.create_text(100, 100, text=os.path.basename(path), width=180, justify="center", fill="#2c3e50")

    def save_data(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            for key, ent in self.inputs.items():
                val = ent.get()
                cursor.execute("INSERT OR REPLACE INTO company_setup (key, value) VALUES (?, ?)", (key, val))
            if self.logo_path:
                cursor.execute("INSERT OR REPLACE INTO company_setup (key, value) VALUES (?, ?)", ("logo_path", self.logo_path))
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", "Identité commerciale mise à jour.\nCes informations seront utilisées sur tous vos documents (Invoices, BC, etc.)")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
