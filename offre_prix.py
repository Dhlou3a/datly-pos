import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from database import DB_NAME
import sqlite3

class OffrePrixWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Offre de Prix")
        self.window.geometry("1300x800")
        try:
            self.window.state("zoomed")
        except Exception:
            pass
        self.window.configure(bg="#ecf0f1")
        # Keep window on top of parent
        self.window.transient(parent)
        self.window.grab_set()
        self.window.focus_set()
        
        from table_styling import apply_global_style
        apply_global_style(self.window)
        
        # Header (Blue like screenshot)
        header = tk.Frame(self.window, bg="#0984e3", height=50)
        header.pack(fill="x")
        tk.Label(header, text="⬇ Offre de Prix", font=("Segoe UI", 16, "bold"), bg="#0984e3", fg="white").pack(side="left", padx=20)
        
        # Main Layout: Top (List + Form), Bottom (Articles + Clients)
        self.main_frame = tk.Frame(self.window, bg="#ecf0f1", padx=10, pady=10)
        self.main_frame.pack(fill="both", expand=True)
        
        # Top Section
        top_frame = tk.Frame(self.main_frame, bg="#ecf0f1")
        top_frame.pack(fill="x", pady=(0, 10))
        
        # Top Left: List of Offers
        list_frame = tk.LabelFrame(top_frame, text="LISTE DES OFFRES", bg="white", font=("Segoe UI", 9, "bold"), fg="#2980b9")
        list_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        # Print Button for Offers
        from print_utils import print_treeview
        tk.Button(list_frame, text="🖨️", command=lambda: print_treeview(self.tree_offers, "Liste des Offres Details"),
                 bg="white", bd=0, cursor="hand2").place(relx=1.0, x=-5, y=0, anchor="ne")
        
        cols = ("ID", "Libellé", "Date d'expiration", "Observation")
        self.tree_offers = ttk.Treeview(list_frame, columns=cols, show="headings", height=8)
        self.tree_offers.heading("ID", text="ID"); self.tree_offers.column("ID", width=40)
        self.tree_offers.heading("Libellé", text="Libellé"); self.tree_offers.column("Libellé", width=150)
        self.tree_offers.heading("Observation", text="Observation"); self.tree_offers.column("Observation", width=200)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_offers)
        
        self.tree_offers.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Sample Data
        self.tree_offers.insert("", "end", values=("1", "GOLD", "16/08/2021", ""))
        self.tree_offers.insert("", "end", values=("2", "SILVER", "21/08/2021", ""))
        self.tree_offers.insert("", "end", values=("3", "BRONZE", "16/08/2021", ""))

        # Top Right: Form
        form_frame = tk.Frame(top_frame, bg="white", padx=10, pady=10)
        form_frame.pack(side="right", fill="y", padx=(5, 0))
        
        
        tk.Label(form_frame, text="Libellé", bg="white").grid(row=0, column=0, sticky="w")
        self.e_lib = tk.Entry(form_frame, width=30)
        self.e_lib.grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(form_frame, text="Date d'expiration", bg="white").grid(row=1, column=0, sticky="w")
        from date_picker import DateEntry
        self.e_date = DateEntry(form_frame, width=30)
        self.e_date.grid(row=1, column=1, padx=5, pady=5)
        
        tk.Label(form_frame, text="Observation", bg="white").grid(row=2, column=0, sticky="nw")
        self.t_obs = tk.Text(form_frame, width=30, height=5)
        self.t_obs.grid(row=2, column=1, padx=5, pady=5)
        
        # Load initial data
        self.load_data()
        
        btn_frame = tk.Frame(form_frame, bg="white")
        btn_frame.grid(row=0, column=2, rowspan=3, padx=10)
        tk.Button(btn_frame, text="ENREGISTRER ✔", bg="#009432", fg="white", width=15,
                 command=self.save_offer).pack(pady=2)
        tk.Button(btn_frame, text="SUPPRIMER ✕", bg="#EA2027", fg="white", width=15,
                 command=self.delete_offer).pack(pady=2)

        self.build_bottom_section()

    def load_data(self):
        # Clear
        for item in self.tree_offers.get_children():
            self.tree_offers.delete(item)
        
        # Load
        from database import get_offers
        offers = get_offers()
        for off in offers:
            zebra_tag = "evenrow" if len(self.tree_offers.get_children()) % 2 == 0 else "oddrow"
            self.tree_offers.insert("", "end", values=off, tags=(zebra_tag,))
            
    def save_offer(self):
        lib = self.e_lib.get()
        date = self.e_date.variable.get()
        obs = self.t_obs.get("1.0", "end-1c")
        
        if not lib:
            messagebox.showwarning("Attention", "Veuillez entrer un libellé.", parent=self.window)
            return
            
        from database import create_offer
        create_offer(lib, date, obs)
        messagebox.showinfo("Succès", "Offre enregistrée avec succès!", parent=self.window)
        self.load_data()
        
        # Clear inputs
        self.e_lib.delete(0, "end")
        self.t_obs.delete("1.0", "end")

    def delete_offer(self):
        sel = self.tree_offers.selection()
        if not sel:
            messagebox.showwarning("Attention", "Veuillez sélectionner une offre à supprimer.", parent=self.window)
            return
            
        if messagebox.askyesno("Confirmation", "Voulez-vous vraiment supprimer cette offre ?", parent=self.window):
            item = sel[0]
            val = self.tree_offers.item(item, "values")
            oid = val[0]
            
            from database import delete_offer
            delete_offer(oid)
            self.load_data()

    def build_bottom_section(self):
        # Bottom Section
        bot_frame = tk.Frame(self.main_frame, bg="#ecf0f1")
        bot_frame.pack(fill="both", expand=True)

        # Bottom Left: Articles
        art_frame = tk.LabelFrame(bot_frame, text="ARTICLES D'OFFRE", bg="white", font=("Segoe UI", 9, "bold"), fg="#2980b9")
        art_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        # Print Button for Articles
        tk.Button(art_frame, text="🖨️", command=lambda: print_treeview(self.tree_art, "Articles de l'Offre"),
                 bg="white", bd=0, cursor="hand2").place(relx=1.0, x=-5, y=0, anchor="ne")
        
        # Article Entry Line
        entry_line = tk.Frame(art_frame, bg="white")
        entry_line.pack(fill="x", padx=5, pady=5)
        self.ent_art_ref = tk.Entry(entry_line, width=20); self.ent_art_ref.pack(side="left", padx=2) # Ref
        self.ent_art_des = tk.Entry(entry_line, width=40); self.ent_art_des.pack(side="left", padx=2) # Designation
        self.ent_art_prix = tk.Entry(entry_line, width=10); self.ent_art_prix.pack(side="left", padx=2) # Prix
        tk.Button(entry_line, text="➕", bg="#009432", fg="white", command=self.add_article_line).pack(side="left", padx=5)

        cols_art = ("Ref", "Désignation", "U.HTAX", "TVA", "U.TTC")
        self.tree_art = ttk.Treeview(art_frame, columns=cols_art, show="headings")
        for c in cols_art: self.tree_art.heading(c, text=c)
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_art)
        
        self.tree_art.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Bottom Right: Clients
        cli_frame = tk.LabelFrame(bot_frame, text="CLIENTS D'OFFRE", bg="white", font=("Segoe UI", 9, "bold"), fg="#2980b9", width=300)
        cli_frame.pack(side="right", fill="both", padx=(5, 0))
        
        # Print Button for Clients
        tk.Button(cli_frame, text="🖨️", command=lambda: print_treeview(self.tree_cli, "Clients de l'Offre"),
                 bg="white", bd=0, cursor="hand2").place(relx=1.0, x=-5, y=0, anchor="ne")
        
        cols_cli = ("Numero", "CLIENT")
        self.tree_cli = ttk.Treeview(cli_frame, columns=cols_cli, show="headings")
        self.tree_cli.heading("Numero", text="NUMERO"); self.tree_cli.column("Numero", width=60)
        self.tree_cli.heading("CLIENT", text="CLIENT")
        
        # Apply Global Zebra Styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree_cli)
        
        self.tree_cli.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Footer Buttons
        footer = tk.Frame(self.window, bg="#ecf0f1", height=40)
        footer.pack(fill="x", padx=10, pady=5)
        tk.Button(footer, text="Supprimer 🗑️", bg="#EA2027", fg="white", command=self.delete_selected_line).pack(side="left")
        tk.Button(footer, text="AJOUTER CLIENT ➕", bg="#006266", fg="white", command=self.add_client_to_offer).pack(side="right")
        tk.Button(footer, text="ENREGISTRER ✔", bg="#27ae60", fg="white", command=self.save_offer_quote).pack(side="right", padx=10)

    def add_article_line(self):
        ref = self.ent_art_ref.get().strip()
        des = self.ent_art_des.get().strip()
        try:
            prix = float((self.ent_art_prix.get() or "0").strip().replace(",", "."))
        except ValueError:
            prix = 0.0
        if not des and not ref:
            messagebox.showwarning("Article", "Saisissez une référence ou désignation.", parent=self.window)
            return
        tva = 19.0
        ht = prix / (1.0 + tva / 100.0) if prix else 0.0
        self.tree_art.insert("", "end", values=(ref, des, f"{ht:.3f}", f"{tva:.0f}%", f"{prix:.3f}"))
        self.ent_art_ref.delete(0, "end"); self.ent_art_des.delete(0, "end"); self.ent_art_prix.delete(0, "end")

    def delete_selected_line(self):
        for sel in self.tree_art.selection():
            self.tree_art.delete(sel)
        for sel in self.tree_cli.selection():
            self.tree_cli.delete(sel)

    def add_client_to_offer(self):
        from tkinter import simpledialog
        name = simpledialog.askstring("Ajouter Client", "Nom du client :", parent=self.window)
        if name and name.strip():
            idx = len(self.tree_cli.get_children()) + 1
            self.tree_cli.insert("", "end", values=(idx, name.strip()))

    def save_offer_quote(self):
        arts = self.tree_art.get_children()
        if not arts:
            messagebox.showwarning("Offre vide", "Ajoutez au moins un article à l'offre.", parent=self.window)
            return
        total = 0.0
        for iid in arts:
            vals = self.tree_art.item(iid, "values")
            try: total += float(str(vals[4]).replace(",", "."))
            except Exception: pass
        client_name = "Divers"
        cli_items = self.tree_cli.get_children()
        if cli_items:
            client_name = str(self.tree_cli.item(cli_items[0], "values")[1])
        conn = None
        try:
            from database import get_db_connection
            from datetime import datetime
            conn = get_db_connection()
            ref = f"OFF-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            conn.execute(
                "INSERT INTO sales_documents (doc_type, reference, date, client_name, status, total_ht, total_tva, total_ttc) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("Devis", ref, datetime.now().strftime("%Y-%m-%d"), client_name, "Validé", total / 1.19, total - total / 1.19, total)
            )
            conn.commit()
            messagebox.showinfo("Succès", f"Offre de prix {ref} enregistrée ({total:.3f} DT).", parent=self.window)
        except Exception as e:
            if conn: conn.rollback()
            messagebox.showerror("Erreur", f"Erreur enregistrement offre: {e}", parent=self.window)
        finally:
            if conn: conn.close()
