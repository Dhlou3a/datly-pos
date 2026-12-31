import tkinter as tk
from tkinter import ttk
from datetime import datetime
from date_picker import DateEntry

class ClientEditorWindow:
    def __init__(self, parent, client_data=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Modifier Client" if client_data else "Nouveau Client")
        self.window.geometry("1100x700")
        self.window.state("zoomed")
        self.window.configure(bg="#ecf0f1")
        # Keep window on top
        self.window.transient(parent)
        self.window.grab_set()
        self.window.focus_set()
        
        self.client_data = client_data
        
        # Header (Blue)
        header = tk.Frame(self.window, bg="#0984e3", height=40)
        header.pack(fill="x")
        lbl_title = tk.Label(header, text="👤 " + ("Modifier Client" if client_data else "Nouveau Client"), 
                            font=("Segoe UI", 12, "bold"), bg="#0984e3", fg="white")
        lbl_title.pack(side="left", padx=10, pady=5)
        
        # Main Content Frame
        main_content = tk.Frame(self.window, bg="white", padx=10, pady=10)
        main_content.pack(fill="both", expand=True)
        
        # Top Section: Basic Info
        # Row 0: Code, Num Interne
        r0 = tk.Frame(main_content, bg="white")
        r0.pack(fill="x", pady=2)
        tk.Label(r0, text="Code Client:", bg="white", width=12, anchor="w", font=("Segoe UI", 9, "bold")).pack(side="left")
        lbl_code = tk.Label(r0, text=str(client_data[0]) if client_data else "NEW", bg="#dfe6e9", width=10)
        lbl_code.pack(side="left", padx=2)
        
        tk.Label(r0, text="Numéro Interne", bg="white", width=15, anchor="e").pack(side="left")
        tk.Entry(r0, width=15).pack(side="left", padx=2)
        
        # Row 1: Nom Complete (Large)
        r1 = tk.Frame(main_content, bg="white")
        r1.pack(fill="x", pady=5)
        tk.Label(r1, text="Nom Complete", bg="white", font=("Segoe UI", 9)).pack(anchor="w")
        e_nom = tk.Entry(r1, font=("Segoe UI", 11, "bold"), bg="#dff9fb")
        e_nom.pack(fill="x")
        if client_data: e_nom.insert(0, client_data[3])
        
        # Row 2: Categorie, Matricule, Adresse (Grid layout)
        r2 = tk.Frame(main_content, bg="white")
        r2.pack(fill="x", pady=5)
        
        # Col 1: Categorie & Matricule
        c1 = tk.Frame(r2, bg="white")
        c1.pack(side="left", fill="y")
        
        tk.Label(c1, text="Catégorie", bg="white", anchor="w").grid(row=0, column=0, sticky="w")
        tk.Label(c1, text="Matricule Fiscal", bg="white", anchor="w").grid(row=0, column=1, sticky="w", padx=10)
        
        cb_cat = ttk.Combobox(c1, values=["Par default", "VIP", "Revendeur"], width=15)
        cb_cat.grid(row=1, column=0, sticky="w")
        cb_cat.set("Par default")
        
        e_mat = tk.Entry(c1, width=25, bg="#fcfcee") # Yellowish bg like screenshot
        e_mat.grid(row=1, column=1, sticky="w", padx=10)
        
        # Col 2: Adresse
        c2 = tk.Frame(r2, bg="white")
        c2.pack(side="left", fill="both", expand=True, padx=10)
        tk.Label(c2, text="Adresse", bg="white", anchor="w").pack(anchor="w")
        e_addr = tk.Text(c2, height=3, bg="white", borderwidth=1, relief="solid")
        e_addr.pack(fill="x")
        
        # Row 3: Phones
        r3 = tk.Frame(main_content, bg="white")
        r3.pack(fill="x", pady=5)
        
        tk.Label(r3, text="Téléphone /ID TicApps Dist", bg="white").pack(side="left")
        e_tel1 = tk.Entry(r3, width=20, bg="#fcfcee"); e_tel1.pack(side="left", padx=5)
        if client_data and len(client_data) > 8: e_tel1.insert(0, client_data[8])
        
        tk.Label(r3, text="Téléphone 2", bg="white").pack(side="left", padx=10)
        tk.Entry(r3, width=20).pack(side="left", padx=5)
        
        tk.Label(r3, text="Téléphone 3", bg="white").pack(side="left", padx=10)
        tk.Entry(r3, width=20).pack(side="left", padx=5)
        
        # === SPLIT SECTION: Notebook (Left) | Green Panel (Right) ===
        split_frame = tk.Frame(main_content, bg="white")
        split_frame.pack(fill="both", expand=True, pady=10)
        
        # LEFT: Notebook
        nb = ttk.Notebook(split_frame)
        nb.pack(side="left", fill="both", expand=True)
        
        # Tabs
        tab_info = tk.Frame(nb, bg="white", padx=10, pady=10)
        nb.add(tab_info, text="Plus d'informations")
        nb.add(tk.Frame(nb), text="Carte fidélité")
        nb.add(tk.Frame(nb), text="Remise")
        nb.add(tk.Frame(nb), text="Options")
        nb.add(tk.Frame(nb), text="Multi Adresse")
        nb.add(tk.Frame(nb), text="Offre de Prix")
        nb.add(tk.Frame(nb), text="Extrait")
        
        # Info Tab Content
        # Cin, Date deliv
        f_info = tk.Frame(tab_info, bg="white")
        f_info.pack(fill="x")
        tk.Label(f_info, text="Cin", bg="white", width=15, anchor="w").grid(row=0, column=0)
        tk.Entry(f_info, width=20).grid(row=1, column=0, padx=(0, 10))
        
        tk.Label(f_info, text="Date de delivrance", bg="white", width=20, anchor="w").grid(row=0, column=1)
        DateEntry(f_info, width=15).grid(row=1, column=1)
        
        # Date insc, Inscrit par
        f_info2 = tk.Frame(tab_info, bg="white")
        f_info2.pack(fill="x", pady=10)
        tk.Label(f_info2, text="Date D'inscrire", bg="white", width=15, anchor="w").grid(row=0, column=0)
        de_insc = DateEntry(f_info2, width=20)
        de_insc.grid(row=1, column=0, padx=(0, 10))
        
        tk.Label(f_info2, text="Inscrit par:", bg="white", width=15, anchor="w").grid(row=0, column=1)
        tk.Entry(f_info2, width=20).grid(row=1, column=1)
        
        # Email, Birth
        f_info3 = tk.Frame(tab_info, bg="white")
        f_info3.pack(fill="x", pady=10)
        tk.Label(f_info3, text="Email", bg="white", width=15, anchor="w").grid(row=0, column=0)
        tk.Entry(f_info3, width=30).grid(row=1, column=0, padx=(0, 10))
        
        tk.Label(f_info3, text="Date de naissance", bg="white", width=20, anchor="w").grid(row=0, column=1)
        DateEntry(f_info3, width=15).grid(row=1, column=1)
        
        # Observation
        tk.Label(tab_info, text="Observation", bg="white", anchor="w").pack(fill="x", pady=(10, 0))
        tk.Text(tab_info, height=5, width=40, borderwidth=1, relief="solid").pack(fill="both", expand=True)

        # RIGHT: Green Panel (Region/Location)
        # Using a Canvas or Frame with header look
        right_panel = tk.Frame(split_frame, bg="#eafaf1", padx=5, pady=5, width=250)
        right_panel.pack(side="right", fill="y", padx=(10, 0))
        right_panel.pack_propagate(False)
        
        def create_green_section(parent, title):
            f = tk.Frame(parent, bg="#eafaf1", pady=5)
            f.pack(fill="x")
            tk.Label(f, text=title, bg="#eafaf1", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
            e = tk.Entry(f); e.pack(fill="x", side="left", expand=True)
            tk.Button(f, text="≡", width=3, bg="#7f8c8d", fg="white").pack(side="right")
            return e
            
        create_green_section(right_panel, "Région")
        create_green_section(right_panel, "Délégation")
        create_green_section(right_panel, "Ville/Zone")
        
        create_green_section(right_panel, "Parrain")
        
        # Checkboxes
        tk.Label(right_panel, text="Paramètre client", bg="#eafaf1", fg="#2980b9", font=("Segoe UI", 9, "bold")).pack(fill="x", pady=(20, 5))
        tk.Checkbutton(right_panel, text="Hors.Facturation", bg="#eafaf1", activebackground="#eafaf1").pack(anchor="w")
        tk.Checkbutton(right_panel, text="Non assujiter a la TVA", bg="#eafaf1", activebackground="#eafaf1").pack(anchor="w")
        tk.Checkbutton(right_panel, text="Inactif", bg="#eafaf1", activebackground="#eafaf1").pack(anchor="w")
        
        # Footer
        footer = tk.Frame(self.window, bg="#ecf0f1", height=50)
        footer.pack(fill="x", side="bottom")
        
        # Solde / Plafond
        f_nums = tk.Frame(footer, bg="white") # Actually bottom bar is white/purple in screenshot
        f_nums.pack(fill="x", side="left", expand=True)
        
        tk.Label(f_nums, text="Solde:", bg="#8e44ad", fg="white", width=10, font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Label(f_nums, text="0,000", bg="white", width=10, font=("Segoe UI", 10, "bold")).pack(side="left")
        
        tk.Label(f_nums, text="Plafond crédit:", bg="#8e44ad", fg="white", width=12, font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Label(f_nums, text="0,000", bg="white", width=10, font=("Segoe UI", 10, "bold")).pack(side="left")
        
        # Buttons
        tk.Button(footer, text="Valider ✔", bg="#74b9ff", fg="white", font=("Segoe UI", 10, "bold"), width=15).pack(side="right", padx=10, pady=5)
        tk.Button(footer, text="Fermer ✕", bg="#fad390", fg="#2d3436", font=("Segoe UI", 10), width=10, command=self.window.destroy).pack(side="right", pady=5)
