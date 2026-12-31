# --- Sodexo Payment Dialog ---
class SodexoDialog:
    def __init__(self, master, total_amount, callback=None):
        self.master = master
        self.total_amount = total_amount
        self.callback = callback
        self.received_amount = 0
        
        self.window = tk.Toplevel(master)
        self.window.title("Règlement par Ticket Resto")
        self.window.geometry("500x600")
        self.window.configure(bg="white")
        self.window.transient(master)
        self.window.grab_set()
        
        # Center window
        x = (self.window.winfo_screenwidth() - 500) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"500x600+{x}+{y}")
        
        self.create_layout()
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#3498db", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="Règlement par Ticket Resto", font=("Segoe UI", 16, "bold"),
                bg="#3498db", fg="white").pack(expand=True)
        
        # Main content
        content = tk.Frame(self.window, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Total à payer
        total_frame = tk.Frame(content, bg="#ecf0f1", bd=2, relief="solid")
        total_frame.pack(fill="x", pady=10)
        
        tk.Label(total_frame, text="TOTAL A PAYER", font=("Segoe UI", 12, "bold"),
                bg="#ecf0f1").pack(pady=5)
        tk.Label(total_frame, text=f"{self.total_amount:.3f}", font=("Segoe UI", 24, "bold"),
                bg="#ecf0f1", fg="#e74c3c").pack(pady=5)
        
        # Reçu
        recu_frame = tk.Frame(content, bg="#d5f4e6", bd=2, relief="solid")
        recu_frame.pack(fill="x", pady=10)
        
        tk.Label(recu_frame, text="RECU", font=("Segoe UI", 12, "bold"),
                bg="#d5f4e6").pack(pady=5)
        self.lbl_recu = tk.Label(recu_frame, text="0.000", font=("Segoe UI", 24, "bold"),
                                bg="#d5f4e6", fg="#27ae60")
        self.lbl_recu.pack(pady=5)
        
        # Fournisseur
        tk.Label(content, text="FOURNISSEUR", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 5))
        self.fournisseur_var = tk.StringVar(value="SODEXO")
        fournisseur_combo = ttk.Combobox(content, textvariable=self.fournisseur_var,
                                        values=["SODEXO", "CHÈQUE DÉJEUNER", "TICKET RESTAURANT"],
                                        font=("Segoe UI", 12), state="readonly")
        fournisseur_combo.pack(fill="x", pady=5)
        
        # Montant du ticket
        tk.Label(content, text="Montant du ticket", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 5))
        
        ticket_frame = tk.Frame(content, bg="white")
        ticket_frame.pack(fill="x", pady=5)
        
        # Ticket denomination buttons
        denominations = [50, 10, 4, 1]
        for denom in denominations:
            tk.Button(ticket_frame, text=str(denom), font=("Segoe UI", 14, "bold"),
                     bg="#3498db", fg="white", width=8,
                     command=lambda d=denom: self.add_ticket(d)).pack(side="left", padx=5)
        
        # Nombre Ticket
        tk.Label(content, text="Nombre Ticket", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 5))
        
        ticket_input_frame = tk.Frame(content, bg="white")
        ticket_input_frame.pack(fill="x", pady=5)
        
        self.ticket_entries = {}
        for denom in denominations:
            frame = tk.Frame(ticket_input_frame, bg="white")
            frame.pack(fill="x", pady=2)
            
            tk.Label(frame, text=f"{denom} TND:", font=("Segoe UI", 10),
                    bg="white", width=10, anchor="w").pack(side="left")
            
            entry = tk.Entry(frame, font=("Segoe UI", 12), width=10)
            entry.insert(0, "0")
            entry.bind('<KeyRelease>', lambda e: self.calculate_total())
            entry.pack(side="left", padx=5)
            
            self.ticket_entries[denom] = entry
        
        # Reste à payer
        reste_frame = tk.Frame(content, bg="#fff3cd", bd=2, relief="solid")
        reste_frame.pack(fill="x", pady=10)
        
        tk.Label(reste_frame, text="Reste à payer", font=("Segoe UI", 12, "bold"),
                bg="#fff3cd").pack(pady=5)
        self.lbl_reste = tk.Label(reste_frame, text=f"{self.total_amount:.3f}",
                                 font=("Segoe UI", 24, "bold"),
                                 bg="#fff3cd", fg="#ff9f43")
        self.lbl_reste.pack(pady=5)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="white")
        btn_frame.pack(fill="x", padx=20, pady=10)
        
        tk.Button(btn_frame, text="✓ Valider", font=("Segoe UI", 14, "bold"),
                 bg="#27ae60", fg="white", command=self.validate).pack(side="left", fill="both", expand=True, padx=5)
        
        tk.Button(btn_frame, text="✗ Annuler", font=("Segoe UI", 14, "bold"),
                 bg="#e74c3c", fg="white", command=self.window.destroy).pack(side="right", fill="both", expand=True, padx=5)
    
    def add_ticket(self, denomination):
        """Quick add one ticket of given denomination"""
        entry = self.ticket_entries[denomination]
        current = int(entry.get() or 0)
        entry.delete(0, tk.END)
        entry.insert(0, str(current + 1))
        self.calculate_total()
    
    def calculate_total(self):
        """Calculate total received from tickets"""
        total = 0
        for denom, entry in self.ticket_entries.items():
            try:
                count = int(entry.get() or 0)
                total += denom * count
            except ValueError:
                pass
        
        self.received_amount = total
        self.lbl_recu.config(text=f"{total:.3f}")
        
        remaining = max(0, self.total_amount - total)
        self.lbl_reste.config(text=f"{remaining:.3f}")
    
    def validate(self):
        """Validate and return Sodexo payment info"""
        if self.received_amount <= 0:
            messagebox.showwarning("Montant Invalide", "Veuillez entrer au moins un ticket.")
            return
        
        # Collect ticket details
        tickets = {}
        for denom, entry in self.ticket_entries.items():
            count = int(entry.get() or 0)
            if count > 0:
                tickets[denom] = count
        
        sodexo_info = {
            'amount': min(self.received_amount, self.total_amount),
            'fournisseur': self.fournisseur_var.get(),
            'tickets': tickets,
            'total_tickets': self.received_amount
        }
        
        if self.callback:
            self.callback(sodexo_info)
        
        self.window.destroy()


