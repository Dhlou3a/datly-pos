
import tkinter as tk
from tkinter import ttk, messagebox
import re
from database import get_supplier_by_mf, save_supplier

class FournisseurForm(tk.Toplevel):
    def __init__(self, parent, data=None, on_save=None):
        super().__init__(parent)
        self.title("Fournisseur")
        self.geometry("900x600")
        self.configure(bg="#ecf0f1")
        self.resizable(False, False)
        
        self.data = data or {}
        self.on_save = on_save
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() - 900) // 2
        y = (self.winfo_screenheight() - 600) // 2
        self.geometry(f"900x600+{x}+{y}")
        
        self.create_widgets()
        if self.data:
            self.load_data()

    def create_widgets(self):
        # Main Container
        main_frame = tk.Frame(self, bg="#ecf0f1", padx=10, pady=10)
        main_frame.pack(fill="both", expand=True)

        # === Row 1: Code & Compte ===
        row1 = tk.Frame(main_frame, bg="#ecf0f1")
        row1.pack(fill="x", pady=2)
        
        tk.Label(row1, text="Code Fournisseur:", font=("Segoe UI", 9, "bold"), bg="#ecf0f1").pack(side="left")
        self.entry_code = tk.Entry(row1, width=20, font=("Segoe UI", 9))
        self.entry_code.pack(side="left", padx=5)
        
        tk.Label(row1, text="Numéro Interne :", font=("Segoe UI", 9, "bold"), bg="#ecf0f1").pack(side="left", padx=(20, 0))
        self.entry_interne = tk.Entry(row1, width=20, font=("Segoe UI", 9))
        self.entry_interne.pack(side="left", padx=5)
        
        tk.Button(row1, text="📷", bg="#bdc3c7", relief="flat", width=3).pack(side="right")

        # === Row 2: MF & Raison ===
        row2 = tk.Frame(main_frame, bg="#ecf0f1")
        row2.pack(fill="x", pady=2)
        
        # M.Fiscal
        mf_frame = tk.Frame(row2, bg="#ecf0f1")
        mf_frame.pack(side="left")
        tk.Label(mf_frame, text="M.Fiscal (Identifiant unique)", font=("Segoe UI", 8, "bold"), bg="#ecf0f1", anchor="w").pack(fill="x")
        f_mf = tk.Frame(mf_frame, bg="#ecf0f1")
        f_mf.pack(fill="x")
        self.entry_mf = tk.Entry(f_mf, width=25, font=("Segoe UI", 9))
        self.entry_mf.pack(side="left")
        self.entry_mf.bind("<FocusOut>", self.on_mf_focus_out) # Search Trigger
        self.entry_mf.bind("<Return>", self.on_mf_focus_out)
        # Bind the Yellow Button to Search as well
        self.btn_search_mf = tk.Button(f_mf, text="v", bg="#f1c40f", relief="flat", width=3, font=("Segoe UI", 6), command=self.search_mf_manual)
        self.btn_search_mf.pack(side="left", padx=1)

        # Raison Commerciale
        rc_frame = tk.Frame(row2, bg="#ecf0f1")
        rc_frame.pack(side="left", fill="x", expand=True, padx=(10, 0))
        tk.Label(rc_frame, text="Nom / Raison Sociale", font=("Segoe UI", 8, "bold"), bg="#ecf0f1", anchor="w").pack(fill="x")
        self.entry_raison = tk.Entry(rc_frame, font=("Segoe UI", 9))
        self.entry_raison.pack(fill="x")

        # === Row 3: Responsable & Mobile ===
        row3 = tk.Frame(main_frame, bg="#ecf0f1")
        row3.pack(fill="x", pady=2)
        
        # Nom Responsable
        resp_frame = tk.Frame(row3, bg="#ecf0f1")
        resp_frame.pack(side="left", fill="x", expand=True)
        tk.Label(resp_frame, text="Nom Responsable Commercial", font=("Segoe UI", 8, "bold"), bg="#ecf0f1", anchor="w").pack(fill="x")
        self.entry_resp = tk.Entry(resp_frame, font=("Segoe UI", 9))
        self.entry_resp.pack(fill="x")
        
        # Mobile
        mob_frame = tk.Frame(row3, bg="#ecf0f1")
        mob_frame.pack(side="left", fill="x", expand=True, padx=(10, 0))
        tk.Label(mob_frame, text="Mobile", font=("Segoe UI", 8, "bold"), bg="#ecf0f1", anchor="w").pack(fill="x")
        self.entry_mobile = tk.Entry(mob_frame, font=("Segoe UI", 9))
        self.entry_mobile.pack(fill="x")

        # === Row 4: Tel, Fax, SAV ===
        row4 = tk.Frame(main_frame, bg="#ecf0f1")
        row4.pack(fill="x", pady=2)
        
        for label, attr in [("Téléphone", "entry_tel"), ("Fax", "entry_fax"), ("Contact S.A.V", "entry_sav")]:
            f = tk.Frame(row4, bg="#ecf0f1")
            f.pack(side="left", fill="x", expand=True, padx=(0, 5) if label != "Contact S.A.V" else 0)
            tk.Label(f, text=label, font=("Segoe UI", 8, "bold"), bg="#ecf0f1", anchor="w").pack(fill="x")
            entry = tk.Entry(f, font=("Segoe UI", 9))
            entry.pack(fill="x")
            setattr(self, attr, entry)

        # === Row 5: Email & Adresse ===
        row5 = tk.Frame(main_frame, bg="#ecf0f1")
        row5.pack(fill="x", pady=2)
        
        # Email
        email_frame = tk.Frame(row5, bg="#ecf0f1")
        email_frame.pack(side="left", fill="x", expand=True)
        tk.Label(email_frame, text="Email", font=("Segoe UI", 8, "bold"), bg="#ecf0f1", anchor="w").pack(fill="x")
        self.entry_email = tk.Entry(email_frame, font=("Segoe UI", 9))
        self.entry_email.pack(fill="x")
        
        # Activité (Moved down in screenshot but visually parallel to address start)
        # Actually in screenshot Email is left, Adresse is Right (Large box)
        
        # We'll put Adresse to the right of Email, spanning rows? 
        # In screenshot, Email is under Tel, Adresse is under Fax/SAV and spans down.
        # Let's simple pack: Email (Left, Expand), Adresse (Right, Expand)
        
        adr_frame = tk.Frame(row5, bg="#ecf0f1")
        adr_frame.pack(side="left", fill="x", expand=True, padx=(10, 0))
        tk.Label(adr_frame, text="Adresse", font=("Segoe UI", 8, "bold"), bg="#ecf0f1", anchor="w").pack(fill="x")
        self.entry_adresse = tk.Entry(adr_frame, font=("Segoe UI", 9)) # Simplified to entry for now or Text
        self.entry_adresse.pack(fill="x")

        # === Row 6: Activité ===
        row6 = tk.Frame(main_frame, bg="#ecf0f1")
        row6.pack(fill="x", pady=2)
        
        act_frame = tk.Frame(row6, bg="#ecf0f1", width=300)
        act_frame.pack_propagate(False) # Ensure width is respected
        act_frame.pack(side="left")
        tk.Label(act_frame, text="Activité commerciale", font=("Segoe UI", 8, "bold"), bg="#ecf0f1", anchor="w").pack(fill="x")
        f_act = tk.Frame(act_frame, bg="#ecf0f1")
        f_act.pack(fill="x")
        self.combo_activite = ttk.Combobox(f_act, values=["Grossiste", "Détaillant"], font=("Segoe UI", 9))
        self.combo_activite.pack(side="left", fill="x", expand=True)
        tk.Button(f_act, text="v", bg="#f1c40f", relief="flat", width=3, font=("Segoe UI", 6)).pack(side="left", padx=1)

        # === Tabs ===
        tab_control = ttk.Notebook(main_frame)
        tab_info = tk.Frame(tab_control, bg="white", padx=10, pady=10)
        tab_cheques = tk.Frame(tab_control, bg="white")
        tab_control.add(tab_info, text="Information")
        tab_control.add(tab_cheques, text="Chèques")
        tab_control.pack(fill="both", expand=True, pady=10)

        # In Tab Info
        # Left Side
        left_info = tk.Frame(tab_info, bg="white")
        left_info.pack(side="left", fill="both", expand=True)
        
        # Checkbox Retenue
        self.var_retenue = tk.IntVar()
        tk.Checkbutton(left_info, text="RETENUE D'IMPOTS SUR LE REVENU OU D'IMPOTS SUR LES SOCIETES", 
                       variable=self.var_retenue, bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        
        # Form Grid
        grid_frame = tk.Frame(left_info, bg="white")
        grid_frame.pack(fill="x", pady=5)
        
        tk.Label(grid_frame, text="Taux de retenu:", bg="white", anchor="w").grid(row=0, column=0, sticky="w", pady=2)
        f_taux = tk.Frame(grid_frame, bg="white")
        f_taux.grid(row=0, column=1, sticky="w")
        self.entry_taux = tk.Entry(f_taux, width=20, bg="#ecf0f1")
        self.entry_taux.pack(side="left")
        tk.Label(f_taux, text="0,000%", bg="white", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)

        tk.Label(grid_frame, text="Registre de comm.", bg="white", anchor="w").grid(row=1, column=0, sticky="w", pady=2)
        self.entry_rc = tk.Entry(grid_frame, width=30, bg="#ecf0f1")
        self.entry_rc.grid(row=1, column=1, sticky="w", pady=2)

        tk.Label(grid_frame, text="Code douane:", bg="white", anchor="w").grid(row=2, column=0, sticky="w", pady=2)
        self.entry_douane = tk.Entry(grid_frame, width=30, bg="#ecf0f1")
        self.entry_douane.grid(row=2, column=1, sticky="w", pady=2)

        tk.Label(grid_frame, text="RIB:", bg="white", anchor="w").grid(row=3, column=0, sticky="w", pady=2)
        self.entry_rib = tk.Entry(grid_frame, width=30, bg="#ecf0f1")
        self.entry_rib.grid(row=3, column=1, sticky="w", pady=2)
        
        # Checkbox Société
        self.var_societe = tk.IntVar()
        tk.Checkbutton(grid_frame, text="Société (PM)", variable=self.var_societe, bg="white", font=("Segoe UI", 9, "bold")).grid(row=4, column=1, sticky="w")

        tk.Label(grid_frame, text="Mode de règlement", bg="white", anchor="w").grid(row=5, column=0, sticky="w", pady=2)
        self.combo_mode = ttk.Combobox(grid_frame, values=["Espèce", "Chèque", "Virement"], width=27)
        self.combo_mode.grid(row=5, column=1, sticky="w", pady=2)

        tk.Label(grid_frame, text="Nbr. jours (échéance)", bg="white", anchor="w").grid(row=6, column=0, sticky="w", pady=2)
        f_ech = tk.Frame(grid_frame, bg="white")
        f_ech.grid(row=6, column=1, sticky="w")
        self.entry_ech = tk.Entry(f_ech, width=25, bg="#ecf0f1")
        self.entry_ech.pack(side="left")
        tk.Button(f_ech, text="v", bg="#f1c40f", relief="flat", width=3, font=("Segoe UI", 6)).pack(side="left", padx=1)

        # Right Side (Buttons)
        right_info = tk.Frame(tab_info, bg="white")
        right_info.pack(side="right", fill="y", padx=10)
        
        tk.Checkbutton(right_info, text="Partager les ventes", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        
        tk.Button(right_info, text="Imprimer QR-Code \ud83d\udda8", bg="#b8e994", relief="flat", width=20, pady=5).pack(pady=5)
        tk.Button(right_info, text="Consultation Web \ud83c\udf10", bg="#74b9ff", relief="flat", width=20, pady=5).pack(pady=5)

        # === Footer ===
        footer = tk.Frame(self, bg="white", height=50)
        footer.pack(fill="x", side="bottom")
        
        # Solde
        f_solde = tk.Frame(footer, bg="#8e44ad", padx=10)
        f_solde.pack(side="left", fill="y")
        self.lbl_solde_txt = tk.Label(f_solde, text="Solde:", bg="#8e44ad", fg="white", font=("Segoe UI", 12, "bold"))
        self.lbl_solde_txt.pack(side="left")
        self.entry_solde_val = tk.Entry(f_solde, bg="white", font=("Segoe UI", 12, "bold"), width=15) # Using entry to match look
        self.entry_solde_val.pack(side="left", padx=10)
        self.entry_solde_val.insert(0, "0,000")
        
        # Buttons
        tk.Button(footer, text="Valider \u2713", bg="#74b9ff", fg="white", font=("Segoe UI", 10, "bold"), 
                  relief="flat", padx=20, pady=5, command=self.save).pack(side="right", padx=10, pady=10)
        tk.Button(footer, text="Annuler \u2715", bg="#fab1a0", fg="black", font=("Segoe UI", 10, "bold"), 
                  relief="flat", padx=20, pady=5, command=self.destroy).pack(side="right", padx=10, pady=10)

    def load_data(self):
        # Map dictionary keys to fields
        d = self.data
        if "code" in d: self.entry_code.insert(0, d["code"])
        if "raison" in d: self.entry_raison.insert(0, d["raison"])
        if "mf" in d: self.entry_mf.insert(0, d["mf"])
        if "mobile" in d: self.entry_mobile.insert(0, d["mobile"])
        if "tel" in d: self.entry_tel.insert(0, d["tel"])
        if "fax" in d: self.entry_fax.insert(0, d["fax"])
        if "email" in d: self.entry_email.insert(0, d["email"])
        if "adresse" in d: self.entry_adresse.insert(0, d["adresse"])
        if "solde" in d: 
            self.entry_solde_val.delete(0, tk.END)
            self.entry_solde_val.insert(0, d["solde"])

    def search_mf_manual(self):
        """Open the detailed Dossier Fiscal Search Popup"""
        # If user typed something, pass it to the popup
        initial_mf = self.entry_mf.get().strip().upper()
        # DossierFiscalPopup(self.parent, initial_mf, self.on_dossier_selected)
        pass

    def on_dossier_selected(self, data):
        """Callback when a supplier is selected/validated from the popup"""
        # Update the form with the data received
        self.entry_mf.delete(0, tk.END)
        self.entry_mf.insert(0, data.get('matricule_fiscal', ''))
        
        # Add visual feedback
        self.entry_mf.config(bg="#d5f5e3") # Light green to indicate valid link
        
        self.autofill_form(data)

    def on_mf_focus_out(self, event=None, show_error=False):
        """Validate and Search by Matricule Fiscal"""
        # Legacy auto-search on focus out
        mf = self.entry_mf.get().strip().upper()
        if not mf:
            return

        if not re.match(r"^\d{6,8}[A-Z]$", mf):
             self.entry_mf.config(bg="#ffcccc")
             return
        
        self.entry_mf.config(bg="white")
        found = get_supplier_by_mf(mf)
        if found:
            self.autofill_form(found)

    def autofill_form(self, data):
        # Clear/Set fields
        self.entry_raison.delete(0, tk.END); self.entry_raison.insert(0, data.get('raison_sociale', ''))
        self.entry_adresse.delete(0, tk.END); self.entry_adresse.insert(0, data.get('adresse', ''))
        
        # Map Code TVA / RC
        # Using entry_rc for Code TVA mapping as per prior decision or add check
        if data.get('code_tva'):
            self.entry_rc.delete(0, tk.END)
            self.entry_rc.insert(0, data.get('code_tva', ''))
            
        self.entry_mobile.delete(0, tk.END); self.entry_mobile.insert(0, data.get('mobile', ''))
        self.entry_tel.delete(0, tk.END); self.entry_tel.insert(0, data.get('tel', ''))
        self.entry_fax.delete(0, tk.END); self.entry_fax.insert(0, data.get('fax', ''))
        self.entry_email.delete(0, tk.END); self.entry_email.insert(0, data.get('email', ''))
        if data.get('categorie'): self.combo_activite.set(data.get('categorie'))

    def save(self):
        mf = self.entry_mf.get().strip().upper()
        raison_sociale = self.entry_raison.get().strip()
        
        # Validate required field (only raison sociale is required)
        if not raison_sociale:
            messagebox.showwarning("Erreur", "La Raison Sociale est obligatoire.")
            return
        
        # Validate MF format only if provided (optional field)
        if mf and not re.match(r"^\d{6,8}[A-Z]$", mf):
             messagebox.showerror("Erreur", "Format Matricule Fiscal Invalide (Ex: 1699388W)")
             return

        data = {
            "matricule_fiscal": mf,
            "raison_sociale": raison_sociale,
            "adresse": self.entry_adresse.get(),
            "code_tva": "", 
            "categorie": self.combo_activite.get(),
            "contact": self.entry_resp.get(),
            "mobile": self.entry_mobile.get(),
            "tel": self.entry_tel.get(),
            "fax": self.entry_fax.get(),
            "email": self.entry_email.get(),
            "solde": self.entry_solde_val.get().replace(" ", "").replace(",", ".")
        }
        
        success = save_supplier(data)
        if success:
             messagebox.showinfo("Succès", "Fournisseur enregistré avec succès.")
             if self.on_save:
                 self.on_save(data)
             self.destroy()
        else:
             messagebox.showerror("Erreur", "Erreur lors de l'enregistrement.")
