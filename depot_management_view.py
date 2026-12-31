import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags

class DepotManagementView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f5f6fa")
        self.pack(fill="both", expand=True)
        
        self.selected_depot_id = None
        
        self.create_layout()
        self.load_data()

    def create_layout(self):
        # Split: Left (List) vs Right (Detail)
        self.paned = tk.PanedWindow(self, orient=tk.HORIZONTAL, bg="#f5f6fa", sashwidth=4)
        self.paned.pack(fill="both", expand=True, padx=10, pady=10)
        
        # === LEFT: GRID ===
        self.frame_list = tk.Frame(self.paned, bg="white")
        self.paned.add(self.frame_list, minsize=400)
        
        # Header for List
        header_list = tk.Frame(self.frame_list, bg="#34495e", height=40)
        header_list.pack(fill="x")
        tk.Label(header_list, text="🏢 Répertoire Dépôts", font=("Segoe UI", 11, "bold"), fg="white", bg="#34495e").pack(side="left", padx=10)
        tk.Button(header_list, text="➕ Nouveau", bg="#27ae60", fg="white", relief="flat", 
                  command=self.new_depot).pack(side="right", padx=5, pady=2)

        # Treeview
        columns = ("code", "name", "type", "manager", "status", "capacity")
        self.tree = ttk.Treeview(self.frame_list, columns=columns, show="headings")
        
        self.tree.heading("code", text="Code")
        self.tree.heading("name", text="Nom du Dépôt")
        self.tree.heading("type", text="Type")
        self.tree.heading("manager", text="Responsable")
        self.tree.heading("status", text="État")
        self.tree.heading("capacity", text="Capacité")
        
        self.tree.column("code", width=60)
        self.tree.column("name", width=150)
        self.tree.column("type", width=80)
        self.tree.column("manager", width=80)
        self.tree.column("status", width=60)
        self.tree.column("capacity", width=60)
        
        self.tree.pack(fill="both", expand=True, padx=5, pady=5)
        apply_zebra_tags(self.tree)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # === RIGHT: DETAIL ===
        self.frame_detail = tk.Frame(self.paned, bg="white", padx=20, pady=20)
        self.paned.add(self.frame_detail, minsize=350)
        
        # Detail Header
        self.lbl_title = tk.Label(self.frame_detail, text="Détails Dépôt", font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50")
        self.lbl_title.pack(anchor="w", pady=(0, 20))
        
        # Form Fields
        self.form_entries = {}
        
        # Identity
        self.add_section("Identité")
        self.add_entry("Nom du Dépôt:", "name")
        self.add_entry("Code (ID Court):", "code")
        self.add_combo("Type:", "type", ["Comptoir Vente", "Magasin Stock", "Entrepôt Central", "Réserve", "Véhicule"])
        self.add_entry("Responsable:", "manager")
        
        # Contact
        self.add_section("Coordonnées")
        self.add_entry("Adresse:", "address")
        self.add_entry("Téléphone:", "phone")
        
        # Metadata
        self.add_section("Paramètres & Location")
        self.add_entry("Capacité (Vol/Kg):", "capacity")
        self.add_entry("GPS Lat:", "latitude")
        self.add_entry("GPS Long:", "longitude")
        
        # Checkboxes
        self.var_active = tk.BooleanVar(value=True)
        tk.Checkbutton(self.frame_detail, text="Dépôt Actif (Visible)", variable=self.var_active, bg="white", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=5)
        
        self.var_negative = tk.BooleanVar(value=False)
        tk.Checkbutton(self.frame_detail, text="Autoriser stock négatif", variable=self.var_negative, bg="white").pack(anchor="w")

        # Buttons
        btn_frame = tk.Frame(self.frame_detail, bg="white", pady=20)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="💾 Enregistrer", bg="#3498db", fg="white", font=("Segoe UI", 10, "bold"), 
                  width=15, command=self.save).pack(side="right")
        
        tk.Button(btn_frame, text="🗑️ Archiver", bg="#e74c3c", fg="white", 
                  command=self.archive).pack(side="left")

    def add_section(self, title):
        tk.Label(self.frame_detail, text=title, font=("Segoe UI", 9, "bold", "underline"), bg="white", fg="#7f8c8d").pack(anchor="w", pady=(10, 5))

    def add_entry(self, label, key):
        frame = tk.Frame(self.frame_detail, bg="white")
        frame.pack(fill="x", pady=2)
        tk.Label(frame, text=label, width=15, anchor="w", bg="white").pack(side="left")
        entry = tk.Entry(frame, bg="#ecf0f1", bd=0, highlightthickness=1)
        entry.pack(side="left", fill="x", expand=True)
        self.form_entries[key] = entry
        
    def add_combo(self, label, key, values):
        frame = tk.Frame(self.frame_detail, bg="white")
        frame.pack(fill="x", pady=2)
        tk.Label(frame, text=label, width=15, anchor="w", bg="white").pack(side="left")
        combo = ttk.Combobox(frame, values=values, state="readonly")
        combo.pack(side="left", fill="x", expand=True)
        self.form_entries[key] = combo

    def new_depot(self):
        self.selected_depot_id = None
        self.lbl_title.config(text="Nouveau Dépôt")
        
        # Clear fields
        for e in self.form_entries.values():
            if isinstance(e, ttk.Combobox):
                e.set("")
            else:
                e.delete(0, 'end')
        
        self.var_active.set(True)
        self.var_negative.set(False)

    def load_data(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Fetch extended columns
        # Note: We rely on the patch having added these columns. If not, this might fail unless we select explicitly.
        # Safe select
        cursor.execute("SELECT id, code, name, type, manager, status, capacity FROM depots")
        rows = cursor.fetchall()
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in rows:
            self.tree.insert("", "end", values=(
                row[1] or "", # Code
                row[2],       # Name
                row[3],       # Type
                row[4],       # Manager
                row[5],       # Status
                row[6]        # Capacity
            ), tags=(str(row[0]), 'evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow'))
            
        conn.close()

    def on_select(self, event):
        sel = self.tree.selection()
        if not sel: return
        
        # Get ID from tag (safe way)
        item = self.tree.item(sel[0])
        depot_id = int(item['tags'][0])
        self.selected_depot_id = depot_id
        
        self.load_detail(depot_id)

    def load_detail(self, depot_id):
        conn = get_db_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM depots WHERE id=?", (depot_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row: return
        
        self.lbl_title.config(text=f"Edit: {row['name']}")
        
        # Populate fields safely
        def set_val(key, val):
            widget = self.form_entries.get(key)
            if widget:
                if isinstance(widget, ttk.Combobox):
                    widget.set(val or "")
                else:
                    widget.delete(0, 'end')
                    if val is not None: widget.insert(0, str(val))

        set_val("name", row['name'])
        set_val("code", row['code'])
        set_val("type", row['type'])
        set_val("manager", row['manager'])
        set_val("address", row['address'])
        set_val("phone", row['phone'])
        set_val("capacity", row['capacity'])
        set_val("latitude", row['latitude'])
        set_val("longitude", row['longitude'])
        
        self.var_active.set(row['status'] == 'Actif')
        self.var_negative.set(bool(row['allow_negative_stock']))

    def save(self):
        data = {k: v.get() for k, v in self.form_entries.items()}
        
        if not data['name']:
            messagebox.showwarning("Erreur", "Le nom du dépôt est obligatoire.")
            return

        status = "Actif" if self.var_active.get() else "Inactif"
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            if self.selected_depot_id:
                # Update
                cursor.execute("""
                    UPDATE depots SET 
                        name=?, code=?, type=?, manager=?, address=?, phone=?,
                        capacity=?, latitude=?, longitude=?, status=?, allow_negative_stock=?
                    WHERE id=?
                """, (data['name'], data['code'], data['type'], data['manager'], data['address'], data['phone'],
                      data['capacity'], data['latitude'], data['longitude'], status, self.var_negative.get(),
                      self.selected_depot_id))
            else:
                # Insert
                cursor.execute("""
                    INSERT INTO depots (name, code, type, manager, address, phone, capacity, latitude, longitude, status, allow_negative_stock)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (data['name'], data['code'], data['type'], data['manager'], data['address'], data['phone'],
                      data['capacity'], data['latitude'], data['longitude'], status, self.var_negative.get()))
            
            conn.commit()
            conn.close()
            messagebox.showinfo("Succès", "Dépôt enregistré.")
            self.load_data()
            self.new_depot()
            
        except sqlite3.IntegrityError:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", "Un dépôt avec ce nom existe déjà.")
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            messagebox.showerror("Erreur", str(e))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    def archive(self):
        if not self.selected_depot_id: return
        
        # Check Stock Safety Lock
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT SUM(quantity) FROM stock_depots WHERE depot_id=? AND quantity > 0", (self.selected_depot_id,))
        total_stock = cursor.fetchone()[0] or 0
        conn.close()
        
        if total_stock > 0:
            messagebox.showerror("Action Refusée", f"Impossible d'archiver ce dépôt.\nIl contient encore {total_stock:.3f} unités en stock.\nVeuillez d'abord transférer ou sortir le stock.")
            return
            
        if messagebox.askyesno("Confirmation", "Voulez-vous vraiment archiver ce dépôt ?"):
            # We don't delete, we just set status to Archived
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE depots SET status='Archivé' WHERE id=?", (self.selected_depot_id,))
            conn.commit()
            conn.close()
            self.load_data()
            self.new_depot()
