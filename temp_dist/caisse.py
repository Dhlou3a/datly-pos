import tkinter as tk
from tkinter import ttk, simpledialog
# Import professional dialogs instead of basic messagebox
import pro_dialog as messagebox
import sqlite3
import socket
from datetime import datetime, timedelta
from database import DB_NAME
from date_picker import DateEntry
from activity_logger import log_activity
from scale_driver import get_scale_driver

# Define a simple, modern color palette
COLOR_PRIMARY = "#3498db"   # Blue
COLOR_ACCENT = "#2c3e50"    # Dark Gray/Navy
COLOR_SUCCESS = "#27ae60"   # Green
COLOR_DANGER = "#e74c3c"    # Red
COLOR_BACKGROUND = "#f5f7fa" # Light Background
COLOR_WHITE = "#ffffff"     # White

# --- Custom Dialog Class for Product Selection ---
class CustomSelectionDialog:
    def __init__(self, master, products, is_return=False):
        self.master = master
        self.products = products
        self.is_return = is_return
        self.selected_product = None
        
        # Setup Toplevel Window
        self.dialog = tk.Toplevel(master)
        self.dialog.title("Sélectionner un Produit")
        self.dialog.geometry("600x400")
        self.dialog.configure(bg=COLOR_BACKGROUND)
        self.dialog.transient(master)
        self.dialog.grab_set()
        
        # Header
        title = "Sélectionner le Produit pour la Vente" if not is_return else "Sélectionner le Produit pour le Retour"
        header_bg = COLOR_PRIMARY if not is_return else COLOR_DANGER
        
        header_frame = tk.Frame(self.dialog, bg=header_bg, height=50)
        header_frame.pack(fill="x")
        tk.Label(header_frame, text=title, font=("Segoe UI", 16, "bold"), 
                 bg=header_bg, fg=COLOR_WHITE).pack(expand=True)
                 
        # Instructions
        tk.Label(self.dialog, text="Veuillez double-cliquer sur la ligne ou utiliser le bouton 'Sélectionner'.", 
                 font=("Segoe UI", 10), bg=COLOR_BACKGROUND, fg="#7f8c8d").pack(pady=(10, 5))
        
        # Table Frame
        table_frame = tk.Frame(self.dialog, bg=COLOR_WHITE, bd=1, relief="solid")
        table_frame.pack(fill="both", expand=True, padx=15, pady=10)
        
        columns = ("Nom", "Code Barre", "Prix")
        if not self.is_return:
            columns += ("Stock",)
            
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=10)
        
        # Configure column widths
        self.tree.column("Nom", width=200, anchor="w")
        self.tree.column("Code Barre", width=150, anchor="center")
        self.tree.column("Prix", width=100, anchor="e")
        if not self.is_return:
            self.tree.column("Stock", width=100, anchor="center")

        for col in columns:
            self.tree.heading(col, text=col)
        
        # Populate table
        from table_styling import apply_zebra_tags, add_placeholder_rows
        apply_zebra_tags(self.tree)
        
        for i, product in enumerate(products):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.tree.insert("", "end", values=product, tags=(tag,))
        
        if not products:
            add_placeholder_rows(self.tree, 8)
        
        self.tree.pack(fill="both", expand=True, side="left")
        self.tree.bind("<Double-1>", lambda e: self.on_select())
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        
        # Button Frame
        btn_frame = tk.Frame(self.dialog, bg=COLOR_BACKGROUND)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="Sélectionner", command=self.on_select, 
                  bg=COLOR_SUCCESS, fg=COLOR_WHITE, font=("Segoe UI", 11, "bold"), width=15).pack(side="left", padx=10)
        
        tk.Button(btn_frame, text="Annuler", command=self.dialog.destroy, 
                  bg=COLOR_DANGER, fg=COLOR_WHITE, font=("Segoe UI", 11, "bold"), width=15).pack(side="left", padx=10)
                  
        self.dialog.protocol("WM_DELETE_WINDOW", self.dialog.destroy)
        master.wait_window(self.dialog)

    def on_select(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Veuillez sélectionner une ligne.", parent=self.dialog)
            return
            
        item = self.tree.item(selected)
        self.dialog.destroy()


# --- Client Search Dialog for Payment ---
class ClientSearchDialog:
    def __init__(self, master, callback=None, amount=None, payment_type="selection"):
        self.master = master
        self.callback = callback
        self.cheque_amount = amount  # Amount for the payment
        self.payment_type = payment_type # "cheque" or "traite"
        self.selected_client = None
        
        self.window = tk.Toplevel(master)
        
        title = "Rechercher Client (Chèque)" if payment_type == "cheque" else "Rechercher Client (Traite)"
        self.window.title(title)
        
        self.window.configure(bg="#f5f6fa")
        self.window.transient(master)
        
        try:
            self.window.grab_set()
        except:
            pass
            
        self.window.update_idletasks()
        w, h = 1000, 580
        x = (self.window.winfo_screenwidth() - w) // 2
        y = max(10, (self.window.winfo_screenheight() - h) // 2 - 30)
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        # Touch Optimization
        self.btn_font = ("Segoe UI", 11, "bold")
        self.entry_font = ("Segoe UI", 12)
        
        self.create_layout()
        self.load_clients()

    def create_layout(self):
        # Header (Blue)
        header = tk.Frame(self.window, bg="#1e3799", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="👤 Rechercher Client", font=("Segoe UI", 14, "bold"),
                 bg="#1e3799", fg="white").pack(side="left", padx=20)
        
        # Top Buttons (Close) 
        tk.Button(header, text="✕", bg="#e74c3c", fg="white", bd=0, relief="flat",
                  command=self.window.destroy, width=4).pack(side="right")
        
        # Tabs Frame — only real filters
        tabs_frame = tk.Frame(self.window, bg="#f5f6fa")
        tabs_frame.pack(fill="x", padx=10, pady=(10, 0))
        
        self.active_tab = tk.StringVar(value="Par Nom")
        self.tab_buttons = {}
        
        for tab in ["Par Nom", "Par Téléphone", "Par Adresse"]:
            btn = tk.Button(tabs_frame, text=tab, font=("Segoe UI", 10),
                           bg="white" if tab == "Par Nom" else "#ecf0f1",
                           relief="flat", padx=20, pady=8,
                           command=lambda t=tab: self.switch_tab(t))
            btn.pack(side="left", padx=1)
            self.tab_buttons[tab] = btn
            
        # Search Entry Row
        search_row = tk.Frame(self.window, bg="white", height=30)
        search_row.pack(fill="x", padx=10, pady=(0, 10))
        
        self.search_var = tk.StringVar(self.window)
        self.search_entry = tk.Entry(search_row, textvariable=self.search_var, font=("Segoe UI", 14), bd=1, relief="solid")
        self.search_entry.pack(fill="x", side="left", expand=True, padx=5, pady=5)
        self.search_entry.bind("<KeyRelease>", lambda e: self.load_clients())
        
        # BOTTOM BUTTONS — packed BEFORE the table so they're always visible
        bottom_frame = tk.Frame(self.window, bg="#ecf0f1", height=70)
        bottom_frame.pack(fill="x", side="bottom", padx=10, pady=5)
        bottom_frame.pack_propagate(False)
        
        tk.Button(bottom_frame, text="➕ Nouveau", font=("Segoe UI", 11, "bold"),
                  bg="#2ecc71", fg="white", relief="solid", bd=1, height=2, width=14,
                  command=self.open_new_client).pack(side="left", padx=3)
        
        tk.Button(bottom_frame, text="✏️ Modifier", font=("Segoe UI", 11, "bold"),
                  bg="#3498db", fg="white", relief="solid", bd=1, height=2, width=14,
                  command=self.edit_client).pack(side="left", padx=3)
        
        tk.Button(bottom_frame, text="🗑️ Supprimer", font=("Segoe UI", 11, "bold"),
                  bg="#e74c3c", fg="white", relief="solid", bd=1, height=2, width=14,
                  command=self.delete_client).pack(side="left", padx=3)
                  
        tk.Button(bottom_frame, text="✓ Valider", font=("Segoe UI", 12, "bold"),
                  bg="#27ae60", fg="white", relief="solid", bd=1, height=2, width=18,
                  command=self.validate).pack(side="right", padx=5)
        
        # THE TABLE — packed AFTER bottom buttons
        table_frame = tk.Frame(self.window, bg="white", bd=1, relief="solid")
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        columns = ("N°", "Nom", "Téléphone", "Solde", "Adresse")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        self.tree.column("N°", width=60, anchor="center")
        self.tree.column("Nom", width=250)
        self.tree.column("Téléphone", width=150)
        self.tree.column("Solde", width=120, anchor="e")
        self.tree.column("Adresse", width=250)
        
        for col in columns:
            self.tree.heading(col, text=col)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<Double-1>", lambda e: self.validate())

    def switch_tab(self, tab_name):
        """Switch the active search filter tab"""
        self.active_tab.set(tab_name)
        for name, btn in self.tab_buttons.items():
            btn.config(bg="white" if name == tab_name else "#ecf0f1")
        self.load_clients()

    def load_clients(self):
        # Clear existing
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        try:
            import sqlite3
            from database import DB_NAME
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            search = f"%{self.search_var.get()}%"
            tab = self.active_tab.get()
            
            # Filter by the selected tab
            if tab == "Par Téléphone":
                cursor.execute("""
                    SELECT id, nom, telephone, solde, adresse
                    FROM clients WHERE telephone LIKE ?
                    ORDER BY nom
                """, (search,))
            elif tab == "Par Adresse":
                cursor.execute("""
                    SELECT id, nom, telephone, solde, adresse
                    FROM clients WHERE adresse LIKE ?
                    ORDER BY nom
                """, (search,))
            else:  # Par Nom (default)
                cursor.execute("""
                    SELECT id, nom, telephone, solde, adresse
                    FROM clients WHERE nom LIKE ?
                    ORDER BY nom
                """, (search,))
            
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=(row[0], row[1] or "", row[2] or "", f"{row[3]:.3f}", row[4] or ""))
                
            conn.close()
        except:
            pass

    def validate(self):
        try:
            selected = self.tree.selection()
            if not selected:
                self.window.grab_release()
                messagebox.showwarning("Attention", "Veuillez sélectionner un client avant de valider.", parent=self.window)
                self.window.grab_set()
                return
                
            client_data = self.tree.item(selected[0])['values']
            
            # If we are in Traite mode, we might want to skip ChequeDetailDialog 
            # and go straight to TraiteManagementDialog via callback.
            if self.payment_type == "traite":
                print(f"DEBUG: Validating for Traite. Client Data: {client_data}")
                if self.callback:
                    print(f"DEBUG: Triggering Traite callback...")
                    try:
                        self.callback(client_data) 
                        print(f"DEBUG: Callback executed successfully.")
                    except Exception as e:
                        print(f"DEBUG: Callback FAILED: {e}")
                        import traceback
                        traceback.print_exc()
                        raise e
                self.window.destroy()
                return

            # IF JUST SELECTING A CLIENT (For Credit POS or just tagging a ticket)
            if self.payment_type == "selection":
                if self.callback:
                    # Map list to dict for compatibility with Caisse logic
                    # Table columns: N°, Nom, Téléphone, Solde, Adresse
                    client_info = {
                        'id': client_data[0],
                        'code': client_data[0],
                        'nom': client_data[1],
                        'telephone': client_data[2],
                        'solde': client_data[3],
                        'adresse': client_data[4]
                    }
                    self.callback(client_info)
                self.window.destroy()
                return

            # Default: Open the details window for cheques
            ChequeDetailDialog(self.window, client_data, callback=self.on_details_validated, 
                               amount=self.cheque_amount, payment_type=self.payment_type)
        except Exception as e:
            self.window.grab_release()
            messagebox.showerror("Erreur", f"Une erreur est survenue lors de la validation: {str(e)}", parent=self.window)
            self.window.grab_set()

    def on_details_validated(self, cheque_info):
        """Final validation after cheque details are entered"""
        try:
            if self.callback:
                self.callback(cheque_info)
        except Exception as e:
            print(f"Error in client selection callback: {e}")
        finally:
            self.window.destroy()

    def open_new_client(self):
        try:
            from complete_client_form import AddClientWindow
            AddClientWindow(self.window, callback=self.load_clients)
        except Exception as e:
            print(f"Error opening client form: {e}")

    def edit_client(self):
        """Open selected client for editing"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Veuillez sélectionner un client à modifier.", parent=self.window)
            return
        client_data = self.tree.item(selected[0])['values']
        client_id = client_data[0]
        try:
            from complete_client_form import AddClientWindow
            AddClientWindow(self.window, client_id=client_id, callback=self.load_clients)
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de modifier: {e}", parent=self.window)

    def delete_client(self):
        """Delete the selected client after confirmation"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Attention", "Veuillez sélectionner un client à supprimer.", parent=self.window)
            return
        client_data = self.tree.item(selected[0])['values']
        client_id = client_data[0]
        client_name = client_data[1]
        
        confirm = messagebox.askyesno("Confirmer", 
            f"Êtes-vous sûr de vouloir supprimer le client:\n\n{client_name} ?\n\nCette action est irréversible.",
            parent=self.window)
        if confirm:
            try:
                import sqlite3
                from database import DB_NAME
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM clients WHERE id = ?", (client_id,))
                conn.commit()
                conn.close()
                messagebox.showinfo("Succès", f"Client '{client_name}' supprimé.", parent=self.window)
                self.load_clients()
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de supprimer: {e}", parent=self.window)

    def print_client_list(self):
        """Export client list to a text file and open it"""
        try:
            import sqlite3, os
            from database import DB_NAME
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT id, nom, telephone, solde, adresse FROM clients ORDER BY nom")
            rows = cursor.fetchall()
            conn.close()
            
            filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "liste_clients.txt")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write("=" * 80 + "\n")
                f.write("                    LISTE DES CLIENTS - DATLY SUPERMARKET\n")
                f.write("=" * 80 + "\n\n")
                f.write(f"{'N°':<6}{'Nom':<30}{'Téléphone':<18}{'Solde':>12}  {'Adresse'}\n")
                f.write("-" * 80 + "\n")
                for row in rows:
                    f.write(f"{row[0]:<6}{(row[1] or ''):<30}{(row[2] or ''):<18}{row[3]:>12.3f}  {(row[4] or '')}\n")
                f.write("-" * 80 + "\n")
                f.write(f"\nTotal clients: {len(rows)}\n")
            
            os.startfile(filepath)
            messagebox.showinfo("Imprimer", f"Liste exportée: {filepath}", parent=self.window)
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur d'impression: {e}", parent=self.window)

# --- Cheque Details Dialog with Visual Keyboard ---
class ChequeDetailDialog:
    def __init__(self, master, client_data, callback=None, amount=None, payment_type="cheque"):
        self.master = master
        self.client_data = client_data
        self.callback = callback
        self.preset_amount = amount
        self.payment_type = payment_type # "cheque" or "traite"
        
        self.window = tk.Toplevel(master)
        title = "Règlement par chèque" if payment_type == "cheque" else "Règlement par traite"
        self.window.title(title)
        self.window.geometry("800x600")
        self.window.configure(bg="white")
        self.window.transient(master)
        
        # Center window
        self.window.update_idletasks()
        w, h = 800, 600
        x = (self.window.winfo_screenwidth() - 800) // 2
        y = (self.window.winfo_screenheight() - 600) // 2
        self.window.geometry(f"800x600+{x}+{y}")
        
        self.window.grab_set()
        
        self.create_layout()
        
    def create_layout(self):
        # Header (Blue)
        header = tk.Frame(self.window, bg="#1e3799", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="DÉTAILS DU CHÈQUE" if self.payment_type == "cheque" else "DÉTAILS DE LA TRAITE",
                 font=("Segoe UI", 14, "bold"), bg="#1e3799", fg="white").pack(side="left", padx=20)
        
        # --- FORM FIELDS ---
        form_frame = tk.Frame(self.window, bg="white", pady=15, padx=20)
        form_frame.pack(fill="x")
        
        # Row 1: Numéro and Banque
        tk.Label(form_frame, text="Numéro", font=("Segoe UI", 9, "bold"), bg="white", fg="#4b6584").grid(row=0, column=0, sticky="w")
        self.num_entry = tk.Entry(form_frame, font=("Segoe UI", 12), bd=1, relief="solid")
        self.num_entry.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(0, 10))
        self.num_entry.focus_set()
        
        tk.Label(form_frame, text="Banque", font=("Segoe UI", 9, "bold"), bg="white", fg="#4b6584").grid(row=0, column=1, sticky="w")
        bank_frame = tk.Frame(form_frame, bg="white")
        bank_frame.grid(row=1, column=1, sticky="ew", pady=(0, 10))
        
        self.bank_var = tk.StringVar(self.window)
        self.bank_combo = ttk.Combobox(bank_frame, textvariable=self.bank_var, font=("Segoe UI", 12), state="readonly")
        self.bank_combo['values'] = ["ATB", "BIAT", "BNA", "STB", "BH", "UIB", "Amen Bank", "Attijari Bank", "Zitouna Bank"]
        self.bank_combo.pack(side="left", fill="x", expand=True)
        
        tk.Button(bank_frame, text="≡", bg="#4834d4", fg="white", bd=0, relief="flat", padx=10).pack(side="left", padx=5)
        
        # Row 2: Date
        tk.Label(form_frame, text="Le", font=("Segoe UI", 9, "bold"), bg="white", fg="#4b6584").grid(row=2, column=0, sticky="w")
        from date_picker import DateEntry
        self.date_entry = DateEntry(form_frame, font=("Segoe UI", 12), width=15)
        self.date_entry.grid(row=3, column=0, sticky="w", pady=(0, 10))
        # Set default date
        from datetime import datetime
        self.date_entry.variable.set(datetime.now().strftime("%d/%m/%Y"))
        
        # Row 2.5: Montant (Amount)
        tk.Label(form_frame, text="Montant (TND)", font=("Segoe UI", 9, "bold"), bg="white", fg="#4b6584").grid(row=2, column=1, sticky="w")
        self.montant_entry = tk.Entry(form_frame, font=("Segoe UI", 12), bd=1, relief="solid")
        self.montant_entry.grid(row=3, column=1, sticky="ew", pady=(0, 10))
        # Pre-fill amount if provided from calculator
        if self.preset_amount:
            self.montant_entry.insert(0, f"{self.preset_amount:.3f}")
        else:
            self.montant_entry.insert(0, "0.00")
        
        # Row 3: Client Name (Replaces Youssef)
        tk.Label(form_frame, text="Pour nom", font=("Segoe UI", 9, "bold"), bg="white", fg="#4b6584").grid(row=4, column=0, sticky="w")
        self.client_name_text = tk.Text(form_frame, height=3, font=("Segoe UI", 11), bd=1, relief="solid")
        self.client_name_text.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        
        # Fill client name from selection
        client_name = self.client_data[2] # Client name is index 2 in our tuple
        self.client_name_text.insert("1.0", str(client_name).upper())
        self.client_name_text.config(state="disabled") # Make it read-only
        
        form_frame.columnconfigure(0, weight=1)
        form_frame.columnconfigure(1, weight=1)
        
        # --- VISUAL KEYBOARD ---
        kb_container = tk.Frame(self.window, bg="#f5f6fa", pady=10)
        kb_container.pack(fill="both", expand=True)
        
        # Left side: Letters
        kb_left = tk.Frame(kb_container, bg="#f5f6fa")
        kb_left.pack(side="left", fill="both", expand=True, padx=5)
        
        # Keyboard colors from screenshot
        KB_BLUE = "#0984e3"
        KB_WHITE = "white"
        KB_TEXT = "#0984e3"
        KB_ORANGE = "#f39c12"
        KB_LIGHT_BLUE = "#74b9ff"
        FNT_KB = ("Segoe UI", 12, "bold")
        
        # Row 1: A Z E R T Y U I O P
        row1 = tk.Frame(kb_left, bg="#f5f6fa")
        row1.pack(fill="x")
        for char in "AZERTYUIOP":
            tk.Button(row1, text=char, font=FNT_KB, bg=KB_WHITE, fg=KB_TEXT, bd=0, relief="flat", width=4, height=2,
                      command=lambda c=char: self.insert_char(c)).pack(side="left", padx=2, pady=2, expand=True, fill="both")
                      
        # Row 2: Q S D F G H J K L M
        row2 = tk.Frame(kb_left, bg="#f5f6fa")
        row2.pack(fill="x")
        for char in "QSDFGHJKLM":
            tk.Button(row2, text=char, font=FNT_KB, bg=KB_WHITE, fg=KB_TEXT, bd=0, relief="flat", width=4, height=2,
                      command=lambda c=char: self.insert_char(c)).pack(side="left", padx=2, pady=2, expand=True, fill="both")
        
        # Row 3: Lock | W X C V B N | Espace
        row3 = tk.Frame(kb_left, bg="#f5f6fa")
        row3.pack(fill="x")
        tk.Button(row3, text="🔒", font=FNT_KB, bg=KB_BLUE, fg="white", bd=0, relief="flat", width=6, height=2).pack(side="left", padx=2, pady=2)
        for char in "WXCVBN":
            tk.Button(row3, text=char, font=FNT_KB, bg=KB_WHITE, fg=KB_TEXT, bd=0, relief="flat", width=4, height=2,
                      command=lambda c=char: self.insert_char(c)).pack(side="left", padx=2, pady=2, expand=True, fill="both")
        tk.Button(row3, text="Espace", font=FNT_KB, bg=KB_WHITE, fg=KB_TEXT, bd=0, relief="flat", width=12, height=2,
                  command=lambda: self.insert_char(" ")).pack(side="left", padx=2, pady=2, expand=True, fill="both")
                  
        # Row 4: Orange X | Blue Check (Action Row)
        # Removed the old buttons from here and added new ones at the bottom of the window
        
        # Right side: Numeric Pad
        kb_right = tk.Frame(kb_container, bg=KB_BLUE, padx=5, pady=5)
        kb_right.pack(side="right", fill="y", padx=5)
        
        num_grid = tk.Frame(kb_right, bg=KB_BLUE)
        num_grid.pack()
        
        nums = [
            ('7', 0, 0), ('8', 0, 1), ('9', 0, 2),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2),
            ('1', 2, 0), ('2', 2, 1), ('3', 2, 2),
            ('0', 3, 0), ('←', 3, 1), ('C', 3, 2)
        ]
        
        for num, r, c in nums:
            cmd = None
            if num == '←': cmd = self.backspace
            elif num == 'C': cmd = self.clear_entry
            else: cmd = lambda n=num: self.insert_char(n)
            
            # Numeric keys are WHITE with BLUE text
            btn_bg = KB_WHITE
            btn_fg = KB_TEXT
            
            # Backspace and Clear might be different
            if num in ['←', 'C']:
                btn_bg = KB_ORANGE
                btn_fg = "white"
                
            tk.Button(num_grid, text=num, font=FNT_KB, bg=btn_bg, fg=btn_fg, bd=0, relief="flat", width=5, height=2,
                      command=cmd).grid(row=r, column=c, padx=2, pady=2, sticky="nsew")

        # Button Frame at the bottom of the dialog
        btn_frame = tk.Frame(self.window, bg="#f5f6fa", pady=10)
        btn_frame.pack(fill="x", side="bottom")
        
        tk.Button(btn_frame, text="💾 Enregistrer", font=("Segoe UI", 11, "bold"),
                  bg="#27ae60", fg="white", padx=30, pady=10, command=self.validate).pack(side="left", padx=20)
        
        tk.Button(btn_frame, text="✕ Annuler", font=("Segoe UI", 11, "bold"),
                  bg="#e74c3c", fg="white", padx=30, pady=10, command=self.window.destroy).pack(side="left")

    def insert_char(self, char):
        # Insert into focused widget or default to num_entry
        focus = self.window.focus_get()
        if isinstance(focus, tk.Entry):
            focus.insert(tk.INSERT, char)
        else:
            self.num_entry.insert(tk.INSERT, char)
            self.num_entry.focus_set()

    def backspace(self):
        focus = self.window.focus_get()
        if isinstance(focus, tk.Entry):
            current = focus.get()
            if current:
                pos = focus.index(tk.INSERT)
                if pos > 0:
                    focus.delete(pos-1, pos)
        else:
            current = self.num_entry.get()
            if current:
                self.num_entry.delete(len(current)-1, tk.END)
                self.num_entry.focus_set()

    def clear_entry(self):
        self.num_entry.delete(0, tk.END)
        self.num_entry.focus_set()

    def validate(self):
        print("DEBUG: validate() called")  # Debug
        cheque_num = self.num_entry.get()
        bank = self.bank_var.get()
        date = self.date_entry.variable.get()
        montant_str = self.montant_entry.get()
        
        # Validate amount
        try:
            montant = float(montant_str.replace(',', '.'))
        except ValueError:
            self.window.grab_release()
            messagebox.showwarning("Attention", "Veuillez entrer un montant valide.", parent=self.window)
            self.window.grab_set()
            return
        
        print(f"DEBUG: cheque_num={cheque_num}, bank={bank}, date={date}, montant={montant}")  # Debug
        
        if not cheque_num or not bank:
            # Temporarily release grab to show messagebox safely
            self.window.grab_release()
            messagebox.showwarning("Attention", "Veuillez remplir le numéro et la banque.", parent=self.window)
            # Restore grab after messagebox closes
            self.window.grab_set()
            return
        
        if montant <= 0:
            self.window.grab_release()
            messagebox.showwarning("Attention", "Le montant doit être supérieur à zéro.", parent=self.window)
            self.window.grab_set()
            return
            
        cheque_info = {
            "client_name": self.client_data[2],
            "numero": cheque_num,
            "banque": bank,
            "date_cheque": date,
            "montant": montant,
            "type": "client"
        }
        
        # Save to database
        from database import save_cheque
        cheque_id = save_cheque(cheque_info)
        
        if cheque_id:
            print(f"DEBUG: Cheque saved with ID: {cheque_id}")  # Debug
        else:
            print("DEBUG: Failed to save cheque")  # Debug
        
        print(f"DEBUG: cheque_info={cheque_info}")  # Debug
        print(f"DEBUG: callback={self.callback}")  # Debug
        
        if self.callback:
            print("DEBUG: Calling callback")  # Debug
            self.callback(cheque_info)
            
        self.window.destroy()

# --- Advanced Traite Management Dialog (EXACT MATCH TO SCREENSHOT) ---
# --- Advanced Traite Management View (EMBEDDED IN MAIN SCREEN) ---
class TraiteManagementView(tk.Frame):
    def __init__(self, master, client_data, total_remaining, callback=None, cancel_callback=None):
        super().__init__(master, bg="white")
        self.client_data = client_data
        self.total_remaining = float(total_remaining)
        self.callback = callback
        self.cancel_callback = cancel_callback
        self.installment_list = []
        
        self.create_layout()
        
    def create_layout(self):
        # 1. TOP HEADER (Blue Bar with Client Info)
        header = tk.Frame(self, bg="#1e3799", height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        client_name = str(self.client_data[2]).upper()
        client_id = self.client_data[0]
        
        tk.Label(header, text=f"Client : {client_name}", font=("Segoe UI", 18, "bold"), 
                 bg="#1e3799", fg="white").place(x=20, y=10)
        tk.Label(header, text=f"N° : {client_id}", font=("Segoe UI", 14), 
                 bg="#1e3799", fg="white").place(x=20, y=45)
        
        # Totals at the right of header
        totals_frame = tk.Frame(header, bg="#1e3799")
        totals_frame.place(relx=0.95, y=5, anchor="ne")
        
        def h_total(lbl, val, row):
            tk.Label(totals_frame, text=lbl, font=("Segoe UI", 9), bg="#1e3799", fg="white").grid(row=row, column=0, sticky="e")
            tk.Label(totals_frame, text=f"{val:.3f}", font=("Segoe UI", 11, "bold"), bg="#1e3799", fg="white").grid(row=row, column=1, padx=(10, 5), sticky="e")

        h_total("Total HT Net", self.total_remaining, 0)
        h_total("Total Remise", 0.0, 1)
        h_total("Total TTC", self.total_remaining, 2)

        # 2. CONFIGURATION BAR (Orange/Blue elements)
        config_bar = tk.Frame(self, bg="#1e3799", height=40)
        config_bar.pack(fill="x", pady=2)
        config_bar.pack_propagate(False)
        
        # Client name highlight
        tk.Label(config_bar, text=f" {client_name}", font=("Segoe UI", 10, "bold"), 
                 bg="#0984e3", fg="white", padx=10).pack(side="left", fill="y")
        
        # Remaining amount highlight
        self.lbl_big_remaining = tk.Label(config_bar, text=f"{self.total_remaining:.3f} ", font=("Segoe UI", 16, "bold"), 
                                         bg="#fa8231", fg="white", padx=20)
        self.lbl_big_remaining.pack(side="right", fill="y")

        # 3. SETTINGS FORM (Two Rows as per user screenshot)
        settings_container = tk.Frame(self, bg="white", pady=10)
        settings_container.pack(fill="x")
        
        def create_field(parent, label, width=15):
            f = tk.Frame(parent, bg="white")
            f.pack(side="left", padx=10)
            tk.Label(f, text=label, font=("Segoe UI", 10, "bold"), bg="white", fg="#4b6584").pack(anchor="w")
            ent = tk.Entry(f, font=("Segoe UI", 12), width=width, bd=1, relief="solid")
            ent.pack(pady=2)
            return ent

        # ROW 1
        row1 = tk.Frame(settings_container, bg="white")
        row1.pack(fill="x", pady=5)
        
        self.ent_solde_globale = create_field(row1, "Solde Globale")
        self.ent_solde_globale.insert(0, f"{self.total_remaining:.3f}")
        self.ent_solde_globale.config(state="readonly")
        
        self.ent_acompte = create_field(row1, "Accompte")
        self.ent_acompte.insert(0, "0.000")
        
        f_date_vente = tk.Frame(row1, bg="white")
        f_date_vente.pack(side="left", padx=10)
        tk.Label(f_date_vente, text="Date Vente", font=("Segoe UI", 9, "bold"), bg="white", fg="#4b6584").pack(anchor="w")
        self.ent_date_vente = DateEntry(f_date_vente, font=("Segoe UI", 10), width=12)
        self.ent_date_vente.pack(pady=2)
        self.ent_date_vente.variable.set(datetime.now().strftime("%d/%m/%Y"))

        # ROW 2
        row2 = tk.Frame(settings_container, bg="white")
        row2.pack(fill="x", pady=5)
        
        f_date_premier = tk.Frame(row2, bg="white")
        f_date_premier.pack(side="left", padx=10)
        tk.Label(f_date_premier, text="Premier Paiement", font=("Segoe UI", 9, "bold"), bg="white", fg="#4b6584").pack(anchor="w")
        self.ent_date_premier = DateEntry(f_date_premier, font=("Segoe UI", 10), width=12)
        self.ent_date_premier.pack(pady=2)
        # Default next month
        next_month = datetime.now() + timedelta(days=30)
        self.ent_date_premier.variable.set(next_month.strftime("%d/%m/%Y"))
        
        self.ent_count = create_field(row2, "Nombre de traite", width=8)
        self.ent_count.insert(0, "1")
        
        self.ent_amount_per = create_field(row2, "Par montant")
        self.ent_amount_per.insert(0, f"{self.total_remaining:.3f}")
        
        self.ent_numero = create_field(row2, "Numero", width=12)
        self.ent_numero.insert(0, "1")
        
        # Calculate Button (Créer +)
        btn_calc = tk.Button(row2, text="Créer +", font=("Segoe UI", 11, "bold"), 
                            bg="#0984e3", fg="white", bd=0, padx=20, height=1, command=self.generate_installments)
        btn_calc.pack(side="left", padx=20, pady=(15, 0))

        # 4. INSTALLMENTS LIST
        list_frame = tk.Frame(self, bg="white")
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        columns = ("Ordre", "Date Vente", "Date d'échéance", "Montant", "Numéro")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)
        
        # Apply professional styling
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        self.tree.column("Ordre", width=50, anchor="center")
        self.tree.column("Date Vente", width=120, anchor="center")
        self.tree.column("Date d'échéance", width=150, anchor="center")
        self.tree.column("Montant", width=120, anchor="e")
        self.tree.column("Numéro", width=120, anchor="center")
        
        for col in columns:
            self.tree.heading(col, text=col)
        
        self.tree.pack(side="left", fill="both", expand=True)
        
        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=sb.set)
        sb.pack(side="right", fill="y")
        
        # 5. BOTTOM COMMANDS
        bottom_frame = tk.Frame(self, bg="#f5f6fa", height=50)
        bottom_frame.pack(fill="x", side="bottom")
        
        cancel_btn = tk.Button(bottom_frame, text="Annuler", bg="#e74c3c", fg="white", font=("Segoe UI", 9, "bold"),
                  command=self.cancel_callback if self.cancel_callback else self.master.destroy, width=20, height=2)
        cancel_btn.place(x=10, y=5)
        
        self.btn_validate = tk.Button(bottom_frame, text="✓ Valider (Entrée)", font=("Segoe UI", 12, "bold"), 
                                     bg="#20bf6b", fg="white", bd=0, padx=30, height=2, command=self.validate)
        self.btn_validate.pack(side="right", padx=10, pady=5, fill="y")

    def generate_installments(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        self.installment_list = []
        try:
            acompte = float(self.ent_acompte.get().replace(',', '.'))
            count = int(self.ent_count.get())
            total_to_split = self.total_remaining - acompte
            if count <= 0: count = 1
            amount_per = total_to_split / count
            
            # Use string for Numero as it might be a long ID
            num_val = self.ent_numero.get()
            
            # Start date from "Premier Paiement"
            premier_p_str = self.ent_date_premier.variable.get()
            venta_date = self.ent_date_vente.variable.get()
            
            try: dt_cursor = datetime.strptime(premier_p_str, "%d/%m/%Y")
            except: dt_cursor = datetime.now()
            
            def add_months(sourcedate, months):
                import calendar
                month = sourcedate.month - 1 + months
                year = sourcedate.year + month // 12
                month = month % 12 + 1
                day = min(sourcedate.day, calendar.monthrange(year, month)[1])
                return datetime(year, month, day)

            for i in range(count):
                due_date = add_months(dt_cursor, i)
                due_date_str = due_date.strftime("%d/%m/%Y")
                
                # Ordre format: "1/3" as per screenshot
                ordre_str = f"{i+1}/{count}"
                
                row = (ordre_str, venta_date, due_date_str, f"{amount_per:.3f}", num_val)
                self.tree.insert("", "end", values=row)
                self.installment_list.append({
                    'ordre': ordre_str, 
                    'date_vente': venta_date, 
                    'date_echeance': due_date_str, 
                    'montant': amount_per, 
                    'numero': num_val
                })
        except Exception as e: messagebox.showerror("Erreur", f"Erreur de calcul : {e}", parent=self.get_msg_parent())

    def validate(self):
        if not self.installment_list:
            try:
                acompte = float(self.ent_acompte.get().replace(',', '.'))
                if acompte > 0:
                    self.installment_list = [{'ordre': 1, 'date_vente': datetime.now().strftime("%d/%m/%Y"), 'date_echeance': datetime.now().strftime("%d/%m/%Y"), 'montant': acompte, 'numero': 'CASH'}]
            except: pass
        if not self.installment_list:
            messagebox.showwarning("Attention", "Veuillez calculer les traites avant de valider.", parent=self.get_msg_parent())
            return
        if self.callback:
            self.callback({'client_data': self.client_data, 'installments': self.installment_list, 'total': self.total_remaining})




# --- Sodexo Payment Dialog Redesigned (EXACT MATCH TO SCREENSHOT) ---
# --- Sodexo Payment Dialog Redesigned (EXACT MATCH TO SCREENSHOT) ---
class SodexoDialog:
    def __init__(self, master, total_amount, callback=None):
        self.master = master
        self.total_amount = float(total_amount)
        self.callback = callback
        self.received_amount = 0.0
        
        self.window = tk.Toplevel(master)
        self.window.title("Règlement par Ticket Resto")
        self.window.geometry("650x420")
        self.window.configure(bg="white")
        self.window.transient(master)
        self.window.resizable(False, False)
        
        try:
            self.window.grab_set()
        except:
            pass
            
        # Center window
        self.window.update_idletasks()
        w, h = 650, 420
        x = (self.window.winfo_screenwidth() - w) // 2
        y = (self.window.winfo_screenheight() - h) // 2
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        
        # State variables
        self.montant_var = tk.StringVar(value="0")
        self.percent_var = tk.StringVar(value="0")
        self.count_var = tk.StringVar(value="0")
        self.fournisseur_var = tk.StringVar(value="SODEXO")
        
        # Add traces for instant updates
        self.montant_var.trace_add("write", self.calculate_total)
        self.percent_var.trace_add("write", self.calculate_total)
        self.count_var.trace_add("write", self.calculate_total)
        
        self.create_layout()
        
    def create_layout(self):
        # Main container
        main_body = tk.Frame(self.window, bg="white", padx=10, pady=5)
        main_body.pack(fill="both", expand=True)
        
        # LEFT COLUMN
        left_panel = tk.Frame(main_body, bg="white")
        left_panel.place(relx=0, rely=0, relwidth=0.48, relheight=1)
        
        # TOTAL A PAYER
        tk.Label(left_panel, text="TOTAL A PAYER", font=("Arial", 10, "bold"), bg="white", fg="#333").pack(anchor="nw")
        total_f = tk.Frame(left_panel, bg="#f1f2f6", bd=1, relief="solid")
        total_f.pack(fill="x", pady=(2, 10))
        tk.Label(total_f, text=f"{self.total_amount:.3f}".replace('.', ','), 
                 font=("Arial", 24, "bold"), bg="#f1f2f6", fg="#333", pady=8).pack()
        
        # Keypad Grid
        kp_container = tk.Frame(left_panel, bg="white")
        kp_container.pack(fill="both", expand=True)
        for i in range(4): kp_container.rowconfigure(i, weight=1)
        for i in range(3): kp_container.columnconfigure(i, weight=1)
        
        KP_FNT = ("Arial", 18, "bold")
        btn_cfg = {"bg": "white", "fg": "#0984e3", "bd": 1, "relief": "ridge", "font": KP_FNT}
        
        keys = [('7',0,0), ('8',0,1), ('9',0,2), 
                ('4',1,0), ('5',1,1), ('6',1,2), 
                ('1',2,0), ('2',2,1), ('3',2,2), 
                ('0',3,0), ('.',3,1)]
        
        for text, r, c in keys:
            tk.Button(kp_container, text=text, **btn_cfg, 
                      command=lambda x=text: self.kp_press(x)).grid(row=r, column=c, sticky="nsew", padx=1, pady=1)
            
        tk.Button(kp_container, text="C", font=KP_FNT, bg="#f39c12", fg="white", 
                  bd=1, relief="ridge", command=lambda: self.kp_press('C')).grid(row=3, column=2, sticky="nsew", padx=1, pady=1)
                  
        # Button Frame for Valider/Annuler
        btn_frame = tk.Frame(left_panel, bg="white")
        btn_frame.pack(fill="x", pady=(10, 0))
        
        tk.Button(btn_frame, text="Valider", font=("Segoe UI", 12, "bold"),
                  bg="#2ecc71", fg="white", width=15, pady=10, command=self.validate).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Annuler", font=("Segoe UI", 12, "bold"),
                  bg="#e74c3c", fg="white", width=15, pady=10, command=self.window.destroy).pack(side="left", padx=10)
        
        # RIGHT COLUMN
        right_panel = tk.Frame(main_body, bg="white")
        right_panel.place(relx=0.52, rely=0, relwidth=0.48, relheight=1)
        
        def create_box(parent, label, var=None, is_input=False, val="0,000", is_combo=False):
            tk.Label(parent, text=label, font=("Arial", 9, "bold"), bg="white", fg="#333").pack(anchor="nw", pady=(0, 2))
            if is_input:
                if is_combo:
                    cb = ttk.Combobox(parent, textvariable=self.fournisseur_var, values=["SODEXO", "CHEQUE DEJEUNER"], 
                                      font=("Arial", 12), state="readonly")
                    cb.pack(fill="x", pady=(0, 8))
                    return cb
                else:
                    ent = tk.Entry(parent, textvariable=var, font=("Arial", 14, "bold"), 
                                   bg="white", bd=1, relief="solid", justify="center")
                    ent.pack(fill="x", pady=(0, 8))
                    ent.bind("<KeyRelease>", lambda e: self.calculate_total())
                    return ent
            else:
                f = tk.Frame(parent, bg="#f1f2f6", bd=1, relief="solid")
                f.pack(fill="x", pady=(0, 8))
                lbl = tk.Label(f, text=val, font=("Arial", 16, "bold"), bg="#f1f2f6", fg="#333", pady=3)
                lbl.pack()
                return lbl

        self.lbl_recu_box = create_box(right_panel, "RECU", val="0,000")
        self.cb_fournisseur = create_box(right_panel, "FOURNISSEUR", is_input=True, is_combo=True)
        self.ent_montant = create_box(right_panel, "Montant de ticket", var=self.montant_var, is_input=True)
        self.ent_percent = create_box(right_panel, "La valeur retirée %", var=self.percent_var, is_input=True)
        self.ent_count = create_box(right_panel, "Nombre Ticket", var=self.count_var, is_input=True)
        self.lbl_reste_box = create_box(right_panel, "Reste à payer", val="0,000")
        
        self.ent_montant.focus_set()
        self.calculate_total()

    def kp_press(self, key):
        focus = self.window.focus_get()
        if focus not in [self.ent_montant, self.ent_percent, self.ent_count]:
            focus = self.ent_montant
            
        current = focus.get()
        if key == 'C':
            focus.delete(0, tk.END)
            focus.insert(0, "0")
        elif key == '.':
            if '.' not in current:
                focus.insert(tk.END, '.')
        else:
            if current == "0" or current == "0,000":
                focus.delete(0, tk.END)
            focus.insert(tk.END, key)
        
        # Explicit call after keypad press
        self.calculate_total()

    def calculate_total(self, *args):
        """Perform the subtotal - percentage deduction calculation live"""
        try:
            def to_float(val):
                if not val: return 0.0
                try:
                    # Replace comma with dot, remove spaces/TND
                    s = str(val).replace(',', '.').replace('TND', '').replace(' ', '').strip()
                    return float(s)
                except:
                    return 0.0

            # Get values from Entry objects directly as well as StringVars for safety
            m = to_float(self.ent_montant.get())
            p = to_float(self.ent_percent.get())
            n = to_float(self.ent_count.get())
            
            # Logic: (Montant de ticket * Nombre) - (Percentage deduction)
            subtotal = m * n
            deduction_amount = subtotal * (p / 100.0)
            recu = subtotal - deduction_amount
            
            # Update state
            self.received_amount = round(recu, 3)
            
            # Update UI Labels
            self.lbl_recu_box.config(text=f"{self.received_amount:.3f}".replace('.', ','))
            
            reste = max(0.0, self.total_amount - self.received_amount)
            self.lbl_reste_box.config(text=f"{reste:.3f}".replace('.', ','))
            
            pass
            
        except Exception as e:
            print(f"EXCEPTION in calculate_total: {e}")

    def validate(self):
        # Final calculation before closing
        self.calculate_total()
        
        # Check if amount is valid
        if self.received_amount <= 0.0001:
            # Maybe they just want to pay without the formula? No, normally it should have a value.
            messagebox.showwarning("Invalide", "Veuillez entrer un montant de ticket valide.", parent=self.window)
            return
            
        sodexo_info = {
            'amount': min(self.received_amount, self.total_amount),
            'fournisseur': self.fournisseur_var.get(),
            'total_received': self.received_amount,
            'reste': max(0.0, self.total_amount - self.received_amount)
        }
        
        if self.callback:
            self.callback(sodexo_info)
        self.window.destroy()

class DiscountDialog:
    def __init__(self, parent, current_total, callback):
        self.window = tk.Toplevel(parent)
        self.window.title("Réduction Globale")
        self.window.geometry("600x650") # Increased size for keypad
        self.window.configure(bg="#f8f9fa")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.current_total = float(current_total)
        self.callback = callback
        
        self.mode = tk.StringVar(value="fixed") # "fixed" or "percent"
        self.discount_val_str = tk.StringVar(value="") # Empty by default as requested
        
        self.create_widgets()
        self.window.bind("<Escape>", lambda e: self.window.destroy())
        self.window.bind("<Return>", lambda e: self.validate())

    def create_widgets(self):
        # Header
        header = tk.Frame(self.window, bg="#1e3799", height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="Appliquer une Réduction", font=("Segoe UI", 18, "bold"), bg="#1e3799", fg="white").pack(pady=15)
        
        # Main content
        content = tk.Frame(self.window, bg="#f8f9fa", padx=20, pady=10)
        content.pack(fill="both", expand=True)
        
        # Left Panel (Input + Preview)
        left_p = tk.Frame(content, bg="#f8f9fa")
        left_p.pack(side="left", fill="both", expand=True)

        # Mode Selection
        mode_frame = tk.Frame(left_p, bg="#f8f9fa")
        mode_frame.pack(fill="x", pady=(0, 10))
        
        self.btn_fixed = tk.Button(mode_frame, text="Montant (TND)", font=("Segoe UI", 12, "bold"),
                                  bg="#1e3799", fg="white", height=2, command=lambda: self.set_mode("fixed"))
        self.btn_fixed.pack(side="left", expand=True, fill="x", padx=2)
        
        self.btn_percent = tk.Button(mode_frame, text="Pourcentage (%)", font=("Segoe UI", 12, "bold"),
                                    bg="#ecf0f1", fg="#2c3e50", height=2, command=lambda: self.set_mode("percent"))
        self.btn_percent.pack(side="left", expand=True, fill="x", padx=2)
        
        # Input Field
        tk.Label(left_p, text="Valeur de la réduction:", font=("Segoe UI", 11), bg="#f8f9fa", fg="#34495e").pack(anchor="w")
        self.ent_value = tk.Entry(left_p, textvariable=self.discount_val_str, font=("Segoe UI", 28, "bold"), justify="center", bd=2, relief="solid")
        self.ent_value.pack(fill="x", pady=10)
        self.ent_value.focus_set()
        self.ent_value.bind("<KeyRelease>", lambda e: self.update_preview())
        
        # Quick Percentage Buttons
        quick_frame = tk.Frame(left_p, bg="#f8f9fa")
        quick_frame.pack(fill="x", pady=5)
        
        for p in [5, 10, 15, 20]:
            btn = tk.Button(quick_frame, text=f"-{p}%", font=("Segoe UI", 12, "bold"), bg="white", height=2,
                           command=lambda val=p: self.apply_quick_percent(val))
            btn.pack(side="left", expand=True, fill="x", padx=2)
            
        # Preview Area
        preview_frame = tk.Frame(left_p, bg="#ecf0f1", pady=15, padx=20)
        preview_frame.pack(fill="x", pady=10)
        
        self.lbl_orig = tk.Label(preview_frame, text=f"Initial: {self.current_total:.3f} TND", font=("Segoe UI", 11), bg="#ecf0f1", fg="#7f8c8d")
        self.lbl_orig.pack(anchor="w")
        
        self.lbl_new = tk.Label(preview_frame, text=f"Nouveau Total: {self.current_total:.3f} TND", font=("Segoe UI", 16, "bold"), bg="#ecf0f1", fg="#2c3e50")
        self.lbl_new.pack(anchor="w")

        # Right Panel (Numeric Keypad)
        kp_frame = tk.Frame(content, bg="#f8f9fa", padx=10)
        kp_frame.pack(side="right", fill="both")

        for i in range(4): kp_frame.rowconfigure(i, weight=1)
        for i in range(3): kp_frame.columnconfigure(i, weight=1)

        kp_btns = [
            ('7', 0, 0), ('8', 0, 1), ('9', 0, 2),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2),
            ('1', 2, 0), ('2', 2, 1), ('3', 2, 2),
            ('0', 3, 0), ('.', 3, 1), ('⌫', 3, 2),
        ]

        for text, r, c in kp_btns:
            btn = tk.Button(kp_frame, text=text, font=("Segoe UI", 16, "bold"), width=4, height=2,
                           bg="white", fg="#2c3e50", relief="raised", bd=2,
                           command=lambda t=text: self.kp_press(t))
            btn.grid(row=r, column=c, padx=3, pady=3, sticky="nsew")
        
        # Bottom Buttons (ENLARGED)
        btn_frame = tk.Frame(self.window, bg="white", height=100, pady=15)
        btn_frame.pack(fill="x", side="bottom")
        
        self.btn_cancel = tk.Button(btn_frame, text="ANNULER ✕", font=("Segoe UI", 14, "bold"), bg="#e74c3c", fg="white", 
                                   height=2, width=15, relief="flat", command=self.window.destroy)
        self.btn_cancel.pack(side="left", padx=30, expand=True, fill="x")
        
        self.btn_validate = tk.Button(btn_frame, text="VALIDER ✓", font=("Segoe UI", 14, "bold"), bg="#27ae60", fg="white", 
                                     height=2, width=15, relief="flat", command=self.validate)
        self.btn_validate.pack(side="right", padx=30, expand=True, fill="x")

    def kp_press(self, char):
        current = self.discount_val_str.get()
        if char == '⌫':
            self.discount_val_str.set(current[:-1])
        elif char == '.':
            if '.' not in current:
                self.discount_val_str.set(current + '.')
        else:
            self.discount_val_str.set(current + char)
        self.update_preview()

    def set_mode(self, mode):
        self.mode.set(mode)
        if mode == "fixed":
            self.btn_fixed.config(bg="#1e3799", fg="white")
            self.btn_percent.config(bg="#ecf0f1", fg="#2c3e50")
        else:
            self.btn_percent.config(bg="#1e3799", fg="white")
            self.btn_fixed.config(bg="#ecf0f1", fg="#2c3e50")
        self.update_preview()

    def apply_quick_percent(self, p):
        self.mode.set("percent")
        self.discount_val_str.set(str(p))
        self.set_mode("percent")
        self.update_preview()

    def update_preview(self):
        try:
            val_str = self.discount_val_str.get().replace(',', '.')
            val = float(val_str) if val_str else 0.0
            if self.mode.get() == "percent":
                discount_amt = (val / 100.0) * self.current_total
            else:
                discount_amt = val
            
            new_total = max(0, self.current_total - discount_amt)
            self.lbl_new.config(text=f"Nouveau Total: {new_total:.3f} TND")
        except:
            pass

    def validate(self):
        try:
            val_str = self.discount_val_str.get().replace(',', '.')
            val = float(val_str) if val_str else 0.0
            if self.mode.get() == "percent":
                discount_amt = (val / 100.0) * self.current_total
            else:
                discount_amt = val
            
            if discount_amt >= self.current_total:
                 messagebox.showerror("Erreur", "La remise ne peut pas être égale ou supérieure au total.", parent=self.window)
                 return
            
            if self.callback:
                self.callback(discount_amt)
            self.window.destroy()
        except ValueError:
            messagebox.showerror("Erreur", "Veuillez entrer une valeur valide.", parent=self.window)

# --- END SODEXO DIALOG ---


class CaisseTab:
    def __init__(self, master, locked_depot_id=None):
        self.master = master
        self.locked_depot_id = locked_depot_id # Phase 6: User-Depot Binding
        self.frame = tk.Frame(master, bg="#ecf0f1")
        self.cart_items = []
        self.current_product = None
        
        # Track calculator state
        self.is_new_entry = True
        self.operation = None
        self.first_number = 0
        self.payment_mode = False  # Track if we are in "Plus de règlement" mode
        
        # Payment tracking for multi-payment transactions
        self.payment_transactions = []  # List of {method, amount, details}
        self.total_amount = 0  # Total cart value
        self.amount_paid = 0  # Sum of all payments
        self.amount_remaining = 0  # Balance to pay
        self.change_due = 0  # If overpaid
        self.in_payment_screen = False  # Track if payment screen is active
        
        # Advanced State
        self.suspended_sales = []
        self.lock_cart = False # Transaction lock
        self.current_depot_id = tk.StringVar(value="Dépôt Principal")
        self.terminal_id = socket.gethostname() # Multi-POS terminal identification
        self.selected_client_data = None # Persistent client selection (Passager by default)
        
        # Build the TICTAAC-style layout directly (no tabs)
        self.build_tictaac_layout()
        
        # Bind keyboard shortcuts
        self.bind_shortcuts()

    def show(self):
        """Show the caisse tab"""
        self.frame.pack(fill="both", expand=True)

    def hide(self):
        """Hide the caisse tab"""
        self.frame.pack_forget()

    def build_tictaac_layout(self):
        """EXACT layout restoration matching the TICTAAC design from screenshot"""
        from datetime import datetime
        
        # Main background
        self.frame.config(bg="white")
        
        # === TOP LEVEL CONTAINER ===
        container = tk.Frame(self.frame, bg="white")
        container.pack(fill="both", expand=True)
        
        # --- LEFT COLUMN (WIDTH ~280 for ultra-compact layout) ---
        left_col = tk.Frame(container, bg="white", width=280, bd=1, relief="solid")
        left_col.pack(side="left", fill="both", expand=False)
        
        # Left Column: Header (Logo, Time) - COMPACT
        l_head = tk.Frame(left_col, bg="white", height=38)
        l_head.pack(fill="x", side="top")
        l_head.pack_propagate(False)
        
        tk.Label(l_head, text="DATLY SUPERMARKET", font=("Segoe UI", 7, "bold"), fg="#1e3799", bg="white").place(x=5, y=2)
        self.lbl_time_display = tk.Label(l_head, text=datetime.now().strftime("%H:%M:%S"), font=("Segoe UI", 10, "bold"), bg="white")
        self.lbl_time_display.place(x=60, y=14)
        tk.Label(l_head, text="ADMIN", font=("Segoe UI", 6), bg="white").place(x=5, y=18)
        tk.Label(l_head, text="Bon N°: 0000000004", font=("Segoe UI", 7), bg="white").place(x=70, y=25)
        
        # Header buttons (Repositioned for 280px width)
        tk.Button(l_head, text="👤", bg="white", bd=0, command=self.open_client_search, font=("Segoe UI", 10)).place(x=180, y=2)
        tk.Button(l_head, text="📊", bg="white", bd=0, command=self.show_historique_menu, font=("Segoe UI", 10)).place(x=210, y=2)
        tk.Button(l_head, text="⚙️", bg="white", bd=0, command=self.open_parametres, font=("Segoe UI", 10)).place(x=240, y=2)
        
        # Left Column: Cart Tree - COMPACT
        cart_tree_frame = tk.Frame(left_col, bg="white")
        cart_tree_frame.pack(fill="x", padx=2, pady=(3, 0))
        
        self.cart_tree = ttk.Treeview(cart_tree_frame, columns=("Item", "Total"), show="headings", height=6)
        self.cart_tree.heading("Item", text="Désignation", anchor="w")
        self.cart_tree.heading("Total", text="Total", anchor="e")
        self.cart_tree.pack(fill="x", side="left", expand=True)
        
        self.btn_del_cart = tk.Button(cart_tree_frame, text="✖", bg="#c0392b", fg="white", font=("Segoe UI", 9, "bold"), 
                                     command=self.remove_from_cart, width=3, relief="flat")
        self.btn_del_cart.pack(side="right", padx=2, fill="y")

        # Left Column: Payments Tree - COMPACT
        pay_frame = tk.Frame(left_col, bg="white")
        pay_frame.pack(fill="x", padx=2, pady=3)
        
        tk.Label(pay_frame, text="Règlement:", font=("Segoe UI", 7, "bold"), bg="white", fg="#2c3e50").pack(side="top", anchor="w")
        
        self.payment_tree_main = ttk.Treeview(pay_frame, columns=("Method", "Amount"), show="headings", height=2)
        self.payment_tree_main.heading("Method", text="Mode", anchor="w")
        self.payment_tree_main.heading("Amount", text="Montant", anchor="e")
        self.payment_tree_main.column("Method", width=180)
        self.payment_tree_main.column("Amount", width=100)
        self.payment_tree_main.pack(fill="x", side="left", expand=True)
        
        from table_styling import apply_zebra_tags, add_placeholder_rows
        apply_zebra_tags(self.cart_tree)
        apply_zebra_tags(self.payment_tree_main)
        
        # Initial placeholders for cart
        add_placeholder_rows(self.cart_tree, 6)
        add_placeholder_rows(self.payment_tree_main, 2)
        
        # Smart Interaction: Double-click to edit quantity
        self.cart_tree.bind("<Double-1>", self.on_cart_double_click)
        
        # Left Column: Search Bar (Barcode/Command)

        self.btn_del_pay = tk.Button(pay_frame, text="✖", bg="#c0392b", fg="white", font=("Segoe UI", 9, "bold"), 
                                    command=self.remove_selected_payment, width=3, relief="flat")
        self.btn_del_pay.pack(side="right", padx=2, fill="y")
        
        # Left Column: Bottom Section (REDESIGNED - Matching HTML/CSS)
        l_bottom = tk.Frame(left_col, bg="#e8e6d1")
        l_bottom.pack(fill="both", expand=True, side="bottom")

        # 1. HEADER ROW - COMPACT
        header_row = tk.Frame(l_bottom, bg="#e8e6d1", height=20)
        header_row.pack(fill="x", padx=5, pady=(3, 2))
        header_row.pack_propagate(False)
        
        tk.Label(header_row, text="Ctrl+Code à barre/Commande:", font=("Arial", 8), 
                bg="#e8e6d1", fg="#2c3e50").pack(side="left")
        tk.Label(header_row, text="Qté", font=("Arial", 8, "bold"), 
                bg="#e8e6d1", fg="#2980b9").pack(side="left", padx=5)
        
        self.lbl_line_count = tk.Label(header_row, text="0 Ligne(s), 0 pièce(s)", 
                                      font=("Arial", 8), bg="#e8e6d1", fg="#2c3e50")
        self.lbl_line_count.pack(side="right")

        # 2. INPUT DISPLAY ROW - REDUCED HEIGHT
        input_row = tk.Frame(l_bottom, bg="#e8e6d1", height=30)
        input_row.pack(fill="x", padx=5, pady=1)
        input_row.pack_propagate(False)
        
        # Main input field
        self.barcode_var = tk.StringVar(self.master)
        self.barcode_ent = tk.Entry(input_row, textvariable=self.barcode_var, 
                                    font=("Arial", 11), bd=1, relief="solid", bg="white")
        self.barcode_ent.pack(side="left", fill="both", expand=True, padx=(0, 2))
        self.barcode_ent.bind("\u003cReturn\u003e", lambda e: self.search_product_by_barcode())
        
        # Quantity box with quick actions
        qty_box = tk.Frame(input_row, bg="white", bd=1, relief="solid")
        qty_box.pack(side="left", fill="y")
        
        self.qty_display_var = tk.StringVar(self.master, value="1,000")
        tk.Label(qty_box, textvariable=self.qty_display_var, font=("Arial", 10, "bold"), 
                bg="white", fg="#2c3e50", padx=8).pack(side="left")
        
        # Scale Button (⚖️) - New integrated hardware button
        tk.Button(qty_box, text="⚖️", bg="#ffffff", fg="#27ae60", font=("Segoe UI Emoji", 10),
                  bd=0, cursor="hand2", command=self.capture_weight_from_scale).pack(side="left", padx=2)

        # Quick action buttons (↵, P, M)
        quick_actions = tk.Frame(qty_box, bg="white")
        quick_actions.pack(side="left", fill="y")
        
        tk.Button(quick_actions, text="↵", bg="#4dbd91", fg="white", font=("Arial", 10, "bold"), 
                 bd=0, width=2, command=self.search_product_by_barcode).pack(side="left", fill="y")
        tk.Button(quick_actions, text="P", bg="#3498db", fg="white", font=("Arial", 10, "bold"), 
                 bd=0, width=2, command=self.search_product_by_name).pack(side="left", fill="y")
        tk.Button(quick_actions, text="M", bg="#4dbd91", fg="white", font=("Arial", 10, "bold"), 
                 bd=0, width=2).pack(side="left", fill="y")

        # 3. GRID LAYOUT (Numpad + Actions) - OPTIMIZED SIZING
        grid_container = tk.Frame(l_bottom, bg="#e8e6d1")
        grid_container.pack(fill="both", expand=True, padx=5, pady=3)
        
        # Configure grid: 6 columns total (3 for numpad, 3 for actions)
        for i in range(6):
            grid_container.columnconfigure(i, weight=1, uniform="col", minsize=38)
        for i in range(5):
            grid_container.rowconfigure(i, weight=1, uniform="row", minsize=35)

        # NUMPAD SECTION (Columns 0-2, Rows 0-4)
        numpad_buttons = [
            ('7', 0, 0), ('8', 0, 1), ('9', 0, 2),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2),
            ('1', 2, 0), ('2', 2, 1), ('3', 2, 2),
            ('0', 3, 0), ('.', 3, 1), ('C', 3, 2),
        ]
        
        for text, row, col in numpad_buttons:
            if text == 'C':
                bg, fg = "#f39c12", "white"
            else:
                bg, fg = "#f0f0f0", "#2980b9"
            
            btn = tk.Button(grid_container, text=text, font=("Segoe UI", 12, "bold"),
                          bg=bg, fg=fg, bd=1, relief="raised",
                          command=lambda t=text: self.calculator_button_pressed(t))
            btn.grid(row=row, column=col, sticky="nsew", padx=1, pady=1)
        
        # Bottom row of numpad (Qté, +, ✓)
        tk.Button(grid_container, text="Qté", font=("Segoe UI", 10, "bold"), bg="#3498db", fg="white",
                 bd=1, relief="raised", command=lambda: self.qty_display_var.set("1")).grid(
                 row=4, column=0, sticky="nsew", padx=1, pady=1)
        tk.Button(grid_container, text="+", font=("Segoe UI", 14, "bold"), bg="#3498db", fg="white",
                 bd=1, relief="raised", command=lambda: self.adjust_qty(1)).grid(
                 row=4, column=1, sticky="nsew", padx=1, pady=1)
        tk.Button(grid_container, text="✓", font=("Segoe UI", 14, "bold"), bg="#3498db", fg="white",
                 bd=1, relief="raised", command=self.add_to_cart).grid(
                 row=4, column=2, sticky="nsew", padx=1, pady=1)

        # ACTIONS SECTION (Columns 3-5, Rows 0-4) — Simplified for supermarket
        # Row 0: Supprimer + Espèce (F11)
        tk.Button(grid_container, text="Supprimer 🗑️", font=("Segoe UI", 10, "bold"), bg="#ee5253", fg="white",
                 bd=1, relief="raised", command=self.remove_from_cart).grid(row=0, column=3, sticky="nsew", padx=2, pady=2)
        tk.Button(grid_container, text="Espèce (F11)", font=("Segoe UI", 10, "bold"), 
                 bg="#4dbd91", fg="white", bd=1, relief="raised",
                 command=self.espece_payment).grid(
                 row=0, column=4, columnspan=2, sticky="nsew", padx=2, pady=2)
        
        # Row 1: Recherche produit
        tk.Button(grid_container, text="🔍 Règlement (F12)", font=("Segoe UI", 11, "bold"),
                 bg="#3498db", fg="white", bd=1, relief="raised",
                 command=lambda: self.open_payment_screen(0)).grid(
                 row=1, column=3, columnspan=2, sticky="nsew", padx=2, pady=2)
        
        tk.Button(grid_container, text="🏷️", font=("Segoe UI", 14, "bold"),
                 bg="#a29bfe", fg="white", bd=1, relief="raised",
                 command=self.open_labels_for_cart).grid(
                 row=1, column=5, sticky="nsew", padx=2, pady=2)
        
        # Row 2: Remise Globale (useful for supermarket)
        tk.Button(grid_container, text="Remise % 💲", font=("Segoe UI", 10, "bold"), bg="#4dbd91", fg="white",
                 bd=1, relief="raised", command=self.apply_global_remise).grid(
                 row=2, column=3, columnspan=3, sticky="nsew", padx=2, pady=2)
        
        # Row 3: Livre de Caisse
        tk.Button(grid_container, text="📒 Livre de Caisse", font=("Segoe UI", 10, "bold"), bg="#f39c12", fg="white",
                 bd=1, relief="raised", command=self.open_livre_de_caisse).grid(
                 row=3, column=3, columnspan=3, sticky="nsew", padx=2, pady=2)
        
        # Row 4: Client + Versement (credit repayment)
        tk.Button(grid_container, text="Client 👤", font=("Segoe UI", 10, "bold"), bg="#a29bfe", fg="white",
                 bd=1, relief="raised", command=self.open_client_search).grid(
                 row=4, column=3, columnspan=2, sticky="nsew", padx=2, pady=2)
        tk.Button(grid_container, text="Versement 💰", font=("Segoe UI", 10, "bold"), bg="#00b894", fg="white",
                 bd=1, relief="raised", command=self.open_credit_repayment).grid(
                 row=4, column=5, sticky="nsew", padx=2, pady=2)
        
        # --- MIDDLE BELT (VERTICAL ICONS ~60) ---
        mid_belt = tk.Frame(container, bg="#4834d4", width=65)
        mid_belt.pack(side="left", fill="y")
        mid_belt.pack_propagate(False)
        
        # Simplified belt for supermarket — only essential buttons
        belt_icons = [
            ("-",  "#ee5253", lambda: self.safe_belt_command(lambda: self.adjust_qty(-1))), 
            ("+",  "#54a0ff", lambda: self.safe_belt_command(lambda: self.adjust_qty(1))), 
            ("✓",  "#10ac84", lambda: self.safe_belt_command(self.finalize_sale_shortcut)),
            ("🖨️", "#20bf6b", lambda: self.safe_belt_command(self.print_thermal_receipt)), 
            ("📋", "#4834d4", lambda: self.safe_belt_command(self.show_historique_menu)), 
        ]
        for i, (icon, color, cmd) in enumerate(belt_icons):
            btn = tk.Button(mid_belt, text=icon, font=("Segoe UI", 16),
                           bg=color, fg="white", bd=0, relief="flat", command=cmd)
            btn.pack(fill="both", expand=True, pady=1)
            
            # Add notification badge for the '📋' icon (suspended sales)
            if icon == "📋":
                self.suspended_badge = tk.Label(btn, text="0", font=("Segoe UI", 7, "bold"), bg="#ee5253", fg="white", width=2)
                self.suspended_badge.place(relx=0.7, rely=0.1, anchor="center")
        
        # --- RIGHT COLUMN (MAIN AREA) ---
        right_col = tk.Frame(container, bg="white")
        right_col.pack(side="left", fill="both", expand=True)
        
        # Status Bar Area (Top of Right Column)
        status_bar = tk.Frame(right_col, bg="white", height=60)
        status_bar.pack(fill="x", side="top", padx=5, pady=5)
        status_bar.pack_propagate(False)
        
        # Totals Panel (Blue)
        totals_panel = tk.Frame(status_bar, bg="#1e3799", width=200)
        totals_panel.pack(side="left", fill="both")
        totals_panel.pack_propagate(False)
        
        tk.Label(totals_panel, text="Totaux:", font=("Segoe UI", 9), bg="#1e3799", fg="white").place(x=5, y=2)
        self.lbl_header_total = tk.Label(totals_panel, text="0,000", font=("Segoe UI", 20, "bold"), bg="#1e3799", fg="white")
        self.lbl_header_total.place(relx=0.5, rely=0.5, anchor="center")
        
        # A Rendre Panel (Purple)
        rendre_panel = tk.Frame(status_bar, bg="#5f27cd", width=250)
        rendre_panel.pack(side="left", fill="both", padx=(5, 0))
        rendre_panel.pack_propagate(False)
        
        tk.Label(rendre_panel, text="A rendre:", font=("Segoe UI", 9), bg="#5f27cd", fg="white").place(x=5, y=2)
        self.lbl_rendre = tk.Label(rendre_panel, text="0,000", font=("Segoe UI", 24, "bold"), bg="#5f27cd", fg="#feca57")
        self.lbl_rendre.place(relx=0.5, rely=0.5, anchor="center")
        
        # Right Side of Status Bar (Small Stats & Client Name)
        stats_f = tk.Frame(status_bar, bg="white")
        stats_f.pack(side="right", fill="both", expand=True, padx=5)
        
        # Client Display - PROMINENT
        self.lbl_selected_client = tk.Label(stats_f, text="Client: Achat Comptoir", font=("Segoe UI", 10, "bold"), 
                                           bg="white", fg="#2c3e50")
        self.lbl_selected_client.pack(side="top", anchor="e")
        
        self.lbl_ht_net = tk.Label(stats_f, text="HT: 0,000", font=("Segoe UI", 8), bg="white", fg="#2c3e50")
        self.lbl_ht_net.pack(side="top", anchor="e")
        self.lbl_remise = tk.Label(stats_f, text="Remise: 0,000", font=("Segoe UI", 8), bg="white", fg="#2c3e50")
        self.lbl_remise.pack(side="top", anchor="e")
        self.lbl_tax = tk.Label(stats_f, text="Tax: 0,000", font=("Segoe UI", 8), bg="white", fg="#2c3e50")
        self.lbl_tax.pack(side="top", anchor="e")

        # Product Banner (Cyan) - MOVED BELOW
        self.banner_f = tk.Frame(right_col, bg="#54a0ff", height=40)
        self.banner_f.pack(fill="x", padx=5, pady=(0, 5))
        self.banner_f.pack_propagate(False)
        self.lbl_banner_product = tk.Label(self.banner_f, text="", font=("Segoe UI", 16, "bold"), bg="#54a0ff", fg="white")
        self.lbl_banner_product.pack(expand=True)
        
        # --- MAIN DISPLAY AREA (The "White Space") ---
        # This frame will hold either the products grid (if added back) or specialized views like Traite
        self.main_display_frame = tk.Frame(right_col, bg="white")
        self.main_display_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.show_default_right_view()

        # Initialize missing vars to prevent breakages
        self.scanned_product_label = tk.Label(self.frame)
        self.product_name_var = tk.StringVar(self.master)
        self.product_price_var = tk.StringVar(self.master)
        self.product_stock_var = tk.StringVar(self.master)
        self.product_code_var = tk.StringVar(self.master)
        self.name_search_var = tk.StringVar(self.master)
        self.add_to_cart_btn = tk.Button(self.frame)
        self.time_label = tk.Label(self.frame) # Not used in header but kept for background logic
        
        self.clear_product_info()
        self.barcode_ent.focus_set()
        
        # Start clock
        self.update_time()
    
    
    def on_cart_double_click(self, event):
        """Quickly edit item quantity on double click in cart"""
        selection = self.cart_tree.selection()
        if not selection:
            return
            
        index = self.cart_tree.index(selection[0])
        if 0 <= index < len(self.cart_items):
            item = self.cart_items[index]
            
            # Touch Friendly Quantity Edit
            from pro_dialog import ProQuantityDialog
            try:
                # Attempt to use a more professional, larger dialog if it exists in the project
                # If not, we'll fall back to styling the simpledialog (or just use it with parent)
                from tkinter import simpledialog
                new_qty = simpledialog.askfloat("Modifier Quantité", 
                                              f"Nouvelle quantité pour {item['name']}:", 
                                              initialvalue=item['quantity'],
                                              parent=self.get_msg_parent())
            except ImportError:
                # Fallback to standard
                from tkinter import simpledialog
                new_qty = simpledialog.askfloat("Modifier Quantité", 
                                              f"Entrez la quantité:", 
                                              initialvalue=item['quantity'],
                                              parent=self.get_msg_parent())
            
            if new_qty is not None and new_qty > 0:
                # Check stock (optional but safer)
                item['quantity'] = new_qty
                self.update_cart_display()

    def update_cart_display(self):
        """Update the cart display and ALL total labels with real-time tax calculations"""
        # Clear existing cart display
        for widget in self.cart_tree.get_children():
            self.cart_tree.delete(widget)
        
        # Add all cart items
        total_ht = 0
        total_tva = 0
        total_fodec = 0
        total_ttc = 0
        total_remise = 0 # Placeholder for now
        
        for i, item in enumerate(self.cart_items):
            qty = item['quantity']
            raw_price = item['price'] # This is raw price from DB (either HT or TTC)
            tva_rate = item.get('tva_rate', 0.0)
            has_fodec = item.get('fodec', 0)
            is_ht = item.get('is_price_ht', 1)
            
            # 1. Calculate Unit HT
            if is_ht:
                ht_unit = raw_price
            else:
                # Reverse calc: TTC = HT * 1.01 * (1 + rate/100) if fodec, else HT * (1 + rate/100)
                fodec_factor = 1.01 if has_fodec else 1.0
                ht_unit = raw_price / (fodec_factor * (1 + tva_rate/100))
            
            # 2. Calculate Components
            fodec_unit = ht_unit * 0.01 if has_fodec else 0
            tva_unit = (ht_unit + fodec_unit) * (tva_rate / 100)
            ttc_unit = ht_unit + fodec_unit + tva_unit
            
            # 3. Store in item for processing in complete_payment
            item['ht_unit'] = ht_unit
            item['tva_unit'] = tva_unit
            item['fodec_unit'] = fodec_unit
            item['ttc_unit'] = ttc_unit
            item['line_ttc'] = ttc_unit * qty
            item['line_ht'] = ht_unit * qty
            item['line_tva'] = tva_unit * qty
            item['line_fodec'] = fodec_unit * qty
            
            # 4. Total Accumulation
            total_ht += item['line_ht']
            total_tva += item['line_tva']
            total_fodec += item['line_fodec']
            total_ttc += item['line_ttc']
            
            # Format and Display
            qty_text = f"{qty:.0f}" if qty.is_integer() else f"{qty:.3f}"
            item_text = f"{item['name']} ({qty_text} x {ttc_unit:.3f})"
            
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.cart_tree.insert("", "end", values=(
                item_text,
                f"{item['line_ttc']:.3f}"
            ), tags=(tag,))
        
        # 1. Update Top Blue Total Label (TTC)
        self.lbl_header_total.config(text=f"{total_ttc:.3f}")
        
        # 2. Update Right Stats Labels
        if hasattr(self, 'lbl_ht_net'):
            self.lbl_ht_net.config(text=f"HT Net: {total_ht:.3f}")
        if hasattr(self, 'lbl_remise'):
            self.lbl_remise.config(text=f"Remise: {total_remise:.3f}")
        if hasattr(self, 'lbl_tax'):
            # Combined Tax (TVA + FODEC)
            total_taxes = total_tva + total_fodec
            self.lbl_tax.config(text=f"TVA+FODEC: {total_taxes:.3f}")

        # Update Rendre label if cart is empty/reset
        if total_ttc == 0:
            if hasattr(self, 'lbl_rendre'):
                self.lbl_rendre.config(text="0,000", fg="#feca57")
            if hasattr(self, 'payment_tree_main'):
                self.payment_tree_main.delete(*self.payment_tree_main.get_children())
            self.amount_paid = 0
            self.amount_remaining = 0
            self.payment_transactions = []
        else:
            # Update Rendre label based on total_ttc
            if hasattr(self, 'lbl_rendre'):
                remaining = total_ttc - self.amount_paid
                if remaining > 0.001:
                    self.lbl_rendre.config(text=f"-{remaining:.3f}", fg="#feca57")
                elif remaining < -0.001:
                    self.lbl_rendre.config(text=f"{abs(remaining):.3f}", fg="#1dd1a1")
                else:
                    self.lbl_rendre.config(text="0,000", fg="#feca57")

        print(f"DEBUG: Cart updated. Total TTC: {total_ttc:.3f} (HT: {total_ht:.3f}, Taxes: {total_tva+total_fodec:.3f})")
        
        # Update line count in header
        if hasattr(self, 'lbl_line_count'):
            total_pieces = sum(item['quantity'] for item in self.cart_items)
            self.lbl_line_count.config(text=f"{len(self.cart_items)} Ligne(s), {total_pieces:.0f} pièce(s)")
    
    def show_default_right_view(self):
        """Show the default view in the main display area (right column)"""
        # Clear any existing widgets in the main display frame
        for widget in self.main_display_frame.winfo_children():
            widget.destroy()
        
        # Add a welcome message with better visibility
        welcome_frame = tk.Frame(self.main_display_frame, bg="#f8f9fa")
        welcome_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        # Icon
        icon_label = tk.Label(welcome_frame, text="🛒", font=("Segoe UI", 64), bg="#f8f9fa")
        icon_label.pack(pady=20)
        
        # Title
        title_label = tk.Label(welcome_frame, text="Caisse / Vente", 
                              font=("Segoe UI", 28, "bold"), bg="#f8f9fa", fg="#1e3799")
        title_label.pack(pady=10)
        
        # Subtitle
        subtitle_label = tk.Label(welcome_frame, 
                                 text="Scannez un produit ou utilisez la recherche", 
                                 font=("Segoe UI", 14), bg="#f8f9fa", fg="#7f8c8d")
        subtitle_label.pack(pady=5)
        
        # Instructions
        instructions_frame = tk.Frame(welcome_frame, bg="#f8f9fa")
        instructions_frame.pack(pady=20)
        
        instructions = [
            "📱 Scannez le code-barres",
            "🔍 Appuyez sur 'P' pour rechercher",
            "⌨️ Utilisez le pavé numérique",
            "✓ Validez avec le bouton vert"
        ]
        
        for inst in instructions:
            tk.Label(instructions_frame, text=inst, font=("Segoe UI", 11), 
                    bg="#f8f9fa", fg="#2c3e50", anchor="w").pack(anchor="w", pady=3)
    
    def draw_keypad_actions(self):
        """Draw the action buttons on the right side of the keypad"""
        # This method is now deprecated as actions are built inline in build_tictaac_layout
        # Kept for compatibility with any legacy calls
        pass
    
    def clear_product_info(self):
        """Clear the product information display"""
        if hasattr(self, 'lbl_banner_product'):
            self.lbl_banner_product.config(text="")
        if hasattr(self, 'product_name_var'):
            self.product_name_var.set("")
        if hasattr(self, 'product_price_var'):
            self.product_price_var.set("")
        if hasattr(self, 'product_stock_var'):
            self.product_stock_var.set("")
        if hasattr(self, 'product_code_var'):
            self.product_code_var.set("")
        self.name_search_var.set("")
        self.current_product = None



    def capture_weight_from_scale(self):
        """Hardware Integration: Read live weight from the electronic balance"""
        try:
            driver = get_scale_driver()
            weight = driver.get_weight()
            
            if weight > 0:
                # Update the display (convert to string with 3 decimals as per supermarket standard)
                weight_str = f"{weight:.3f}".replace('.', ',')
                self.qty_display_var.set(weight_str)
                
                # Proactive UX: If a product is already selected, adjust its quantity immediately
                selection = self.cart_tree.selection()
                if selection:
                    item_idx = self.cart_tree.index(selection[0])
                    if 0 <= item_idx < len(self.cart_items):
                        self.cart_items[item_idx]['quantity'] = weight
                        self.update_cart_display()
                        # Re-highlight
                        self.cart_tree.selection_set(self.cart_tree.get_children()[item_idx])
                
                print(f"[SCALE] Weight captured: {weight} kg")
            else:
                messagebox.showwarning("Balance", "Aucun poids détecté sur la balance. Veuillez vérifier la connexion ou l'objet.", parent=self.get_msg_parent())
        except Exception as e:
            messagebox.showerror("Erreur Balance", f"Impossible de lire la balance: {e}", parent=self.get_msg_parent())

    def adjust_qty(self, delta):
        """Quickly adjust the quantity from the belt icons or on current selection"""
        try:
            # If an item is selected in the cart, modify it directly
            selection = self.cart_tree.selection()
            if selection:
                item_idx = self.cart_tree.index(selection[0])
                if 0 <= item_idx < len(self.cart_items):
                    current_item = self.cart_items[item_idx]
                    new_qty = max(1.0, current_item['quantity'] + delta)
                    current_item['quantity'] = new_qty
                    self.update_cart_display()
                    # Re-select the item
                    new_selection = self.cart_tree.get_children()[item_idx]
                    self.cart_tree.selection_set(new_selection)
                    return

            # Otherwise just adjust the next-entry display
            current = float(self.qty_display_var.get().replace(',', '.'))
            new_val = max(1.0, current + delta)
            if new_val == int(new_val):
                self.qty_display_var.set(str(int(new_val)))
            else:
                self.qty_display_var.set(f"{new_val:.2f}")
            self.is_new_entry = False
        except Exception as e:
            print(f"Error in adjust_qty: {e}")
            self.qty_display_var.set("1")

    def safe_belt_command(self, cmd):
        """Wrapper to prevent crashes in belt icon buttons from locking UI"""
        try:
            cmd()
        except Exception as e:
            print(f"CRITICAL: Belt Command Error: {e}")
            messagebox.showerror("Erreur", f"Erreur lors de l'action: {e}", parent=self.get_msg_parent())

    def update_time(self):
        try:
            if hasattr(self, 'frame') and self.frame.winfo_exists():
                from datetime import datetime
                if hasattr(self, 'lbl_time_display') and self.lbl_time_display.winfo_exists():
                    self.lbl_time_display.config(text=datetime.now().strftime("%H:%M:%S"))
                    # Store the after ID so we can cancel it later
                    self._time_update_id = self.frame.after(1000, self.update_time)
        except (tk.TclError, RuntimeError, AttributeError):
            # Widget was destroyed, stop the timer
            pass
    
    def hide(self):
        # Cancel the time update when hiding
        if hasattr(self, '_time_update_id'):
            try:
                self.frame.after_cancel(self._time_update_id)
            except:
                pass
        self.frame.pack_forget()
    def print_fiscal_ticket(self, doc_id):
        """Fetch sale document details from database and print a fiscal ticket."""
        try:
            from print_fiscal import print_fiscal_ticket
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # 1. Fetch sales document header
            cursor.execute("SELECT reference, total_ttc, client_name FROM sales_documents WHERE id = ?", (doc_id,))
            doc = cursor.fetchone()
            if not doc:
                conn.close()
                return

            ref, total, client_name = doc
            
            # 2. Fetch sales lines
            cursor.execute("""
                SELECT designation, quantity, price_unit, tva_rate, fodec_rate, product_ref
                FROM sales_lines WHERE doc_id = ?
            """, (doc_id,))
            lines = cursor.fetchall()
            
            conn.close()
            
            # 3. Determine payment method (Use current session if available)
            pay_method = "ESPÈCE"
            if hasattr(self, 'payment_transactions') and self.payment_transactions:
                pay_method = "/".join(set(p['method'] for p in self.payment_transactions))
            
            # Map database lines to the cart format expected by the print function
            cart_items = []
            for name, qty, pu, tva, fodec, p_ref in lines:
                # Restore TTC price for the receipt
                t_r = tva if tva is not None else 19.0
                f_r = fodec if fodec is not None else 0.0
                price_ttc = pu * (1 + t_r/100) * (1 + f_r/100)
                cart_items.append({
                    'name': name,
                    'barcode': p_ref,
                    'quantity': qty,
                    'price': round(price_ttc, 3), # PU TTC
                    'line_ttc': round(qty * price_ttc, 3)
                })
            
            # Retrieve change due (usually stored in the class during current transaction)
            change = getattr(self, 'change_due', 0)
            
            # Use the external print function
            print_fiscal_ticket(
                sale_ref=ref,
                cart_items=cart_items,
                total_amount=total,
                payment_method=pay_method,
                change_due=change,
                client_info=self.selected_client_data
            )
        except Exception as e:
            print(f"Printing Error: {e}")
            messagebox.showerror("Erreur Impression", f"Impossible d'imprimer le ticket: {e}", parent=self.get_msg_parent())

    def reset_cart(self):
        """Reset the cart and its state."""
        self.clear_cart(force=True)

    def open_parametres(self):
        """Open system settings window"""
        from settings_features import SystemSettingsWindow
        SystemSettingsWindow(self.master)
    
    def show_historique_menu(self):
        """Show historical menu popup"""
        print("Historique menu button clicked!")  # Debug
        
        try:
            parent = self.frame.winfo_toplevel()
            menu_window = tk.Toplevel(parent)
            menu_window.title("Historiques article sélectionné")
            menu_window.geometry("400x550")
            menu_window.configure(bg="white")
            menu_window.transient(parent)
            
            # Center the window
            menu_window.update_idletasks()
            x = parent.winfo_x() + 200
            y = parent.winfo_y() + 100
            menu_window.geometry(f"400x550+{x}+{y}")
            
            # Header
            header = tk.Frame(menu_window, bg="#3498db", height=40)
            header.pack(fill="x")
            header.pack_propagate(False)
            
            tk.Label(header, text="Historiques article sélectionné", 
                    font=("Segoe UI", 11, "bold"), bg="#3498db", fg="white").pack(expand=True)
            
            # Tabs (removed Print and tick icons)
            tabs_frame = tk.Frame(menu_window, bg="white")
            tabs_frame.pack(fill="x", pady=5)
            
            tk.Button(tabs_frame, text="Achats (F1)", font=("Segoe UI", 9), 
                     bg="#ecf0f1", relief="flat", padx=20, pady=5).pack(side="left", padx=2)
            tk.Button(tabs_frame, text="Client (F7)", font=("Segoe UI", 9), 
                     bg="#ecf0f1", relief="flat", padx=20, pady=5).pack(side="left", padx=2)
            
            # Menu items - some are headers, some are clickable
            menu_items = [
                ("Impression TICKET Comme", "#e8f5e9", None, True),  # Header
                ("Imprimer Étiquette (F5)", "#fff9e6", "🏷️", False),
                ("Achats", "#e8f5e9", None, True),  # Header
                ("Gestion d'achat", "#e8f5e9", "🛒", False),
                ("Retour Client / Échange (F7)", "#fff3e0", "↩️", False),
                ("Gestion de chèques", "#f3e5f5", "💳", False),
                ("Autre(s)", "#fce4ec", None, True),  # Header
                ("Commandes Ticket (F6)", "#fff9e6", "📋", False),
                ("Fermer (Echap)", "#ffebee", "✕", False),
            ]
            
            def make_cmd(text, win):
                if text == "Gestion d'achat":
                    return lambda: self.open_gestion_achats(win)
                elif text == "Retour Client / Échange (F7)":
                    return lambda: self.open_retour_client(win)
                elif text == "Gestion de chèques":
                    return lambda: self.open_gestion_cheques(win)
                elif text == "Imprimer Étiquette (F5)":
                    def _open_etiquette(w=win):
                        w.destroy()
                        from stock_labels_gui import StockLabelsWindow
                        StockLabelsWindow(parent)
                    return _open_etiquette
                elif text == "Commandes Ticket (F6)":
                    def _open_suspended(w=win):
                        w.destroy()
                        self.show_suspended_sales_modal()
                    return _open_suspended
                elif text == "Fermer (Echap)":
                    return lambda: win.destroy()
                return None

            for item_text, bg_color, icon, is_header in menu_items:
                item_frame = tk.Frame(menu_window, bg=bg_color, relief="solid", bd=1)
                item_frame.pack(fill="x", padx=10, pady=2)
                
                font_style = ("Segoe UI", 10, "bold") if is_header else ("Segoe UI", 10)
                cmd = make_cmd(item_text, menu_window)
                
                if not is_header and cmd:
                    btn = tk.Button(item_frame, text=item_text, font=font_style,
                                    bg=bg_color, anchor="w", relief="flat", bd=0,
                                    activebackground="#dfe6e9", cursor="hand2",
                                    command=cmd)
                    btn.pack(side="left", padx=10, pady=8, fill="x", expand=True)
                    btn.bind("<Enter>", lambda e, b=btn, bg=bg_color: b.config(bg="#dfe6e9"))
                    btn.bind("<Leave>", lambda e, b=btn, bg=bg_color: b.config(bg=bg))
                else:
                    tk.Label(item_frame, text=item_text, font=font_style,
                             bg=bg_color, anchor="w").pack(side="left", padx=10, pady=8, fill="x", expand=True)
                
                if icon and not is_header:
                    tk.Label(item_frame, text=icon, font=("Segoe UI", 12),
                             bg=bg_color).pack(side="right", padx=10)
            
            print("Menu window created successfully!")  # Debug
            
        except Exception as e:
            print(f"Error creating menu: {e}")  # Debug
            import traceback
            traceback.print_exc()
    
    def open_sodexo_direct(self):
        """Open Sodexo dialog with Intelligence and Remaining Balance"""
        # Calculate current remaining balance
        total_cart = sum(item['price'] * item['quantity'] for item in self.cart_items)
        remaining = total_cart - self.amount_paid
        
        if remaining <= 0.001 and total_cart > 0:
            messagebox.showinfo("Déjà payé", "Le total est déjà réglé.", parent=self.get_msg_parent())
            return

        # If total is 0 (empty cart), ask for amount
        if total_cart <= 0:
            try:
                amount_str = simpledialog.askstring("Montant", "Entrez le montant à payer:", parent=self.frame)
                if amount_str:
                    remaining = float(amount_str.replace(',', '.'))
                else:
                    return
            except:
                return

        try:
            # Open the REDESIGNED Sodexo dialog
            SodexoDialog(self.frame, remaining, callback=self.on_sodexo_direct_validated)
        except Exception as e:
            import traceback
            print(f"FAILED TO OPEN SODEXO: {traceback.format_exc()}")
            messagebox.showerror("Erreur", f"Erreur lors de l'ouverture du dialogue: {str(e)}", parent=self.get_msg_parent())

    def on_sodexo_direct_validated(self, sodexo_info):
        """Handle Sodexo payment from main keypad - Integrated into seamless flow"""
        if sodexo_info and isinstance(sodexo_info, dict):
            amount = sodexo_info.get('amount', 0)
            fournisseur = sodexo_info.get('fournisseur', 'SODEXO')
            
            # Add to accumulated payments
            self.amount_paid += amount
            total_cart = sum(item['price'] * item['quantity'] for item in self.cart_items)
            self.amount_remaining = max(0, total_cart - self.amount_paid)
            
            # Add to list and tree
            payment = {'method': f"TICKET ({fournisseur})", 'amount': amount}
            self.payment_transactions.append(payment)
            self.payment_tree_main.insert("", "end", values=(payment['method'], f"{payment['amount']:.3f}"))
            
            # Update the purple "A rendre" label
            if self.amount_remaining > 0.001:
                self.lbl_rendre.config(text=f"-{self.amount_remaining:.3f}")
            else:
                # Total reached! Finalize the sale
                self.process_payment("ticket", received_amount=self.amount_paid)
                # Reset UI
                self.payment_tree_main.delete(*self.payment_tree_main.get_children())

    def draw_keypad_actions(self):
        """Draw the correct buttons in the calculator action section based on mode"""
        for widget in self.action_container.winfo_children():
            widget.destroy()
            
        BTN_FNT_MD = ("Segoe UI", 18, "bold")
        BTN_FNT_SM = ("Segoe UI", 16, "bold")
        
        if not self.payment_mode:
            # --- STANDARD MODE ---
            # Row 0: Espèce
            tk.Button(self.action_container, text="Espèce (F11)  👍", font=BTN_FNT_MD, bg="#10ac84", fg="white", bd=1, relief="ridge", command=self.espece_payment).grid(row=0, column=0, columnspan=3, sticky="nsew", padx=1, pady=1)
            # Row 1: Plus de Règlement
            tk.Button(self.action_container, text="Plus de Règlement (F12) 🔍", font=BTN_FNT_MD, bg="#0984e3", fg="white", bd=1, relief="ridge", command=self.toggle_payment_view).grid(row=1, column=0, columnspan=3, sticky="nsew", padx=1, pady=1)
            # Row 2: R.Mnt, R.Pt, M.Prix
            tk.Button(self.action_container, text="R.Mnt -", font=BTN_FNT_SM, bg="#10ac84", fg="white", bd=1, relief="ridge", command=self.apply_remise_montant).grid(row=2, column=0, sticky="nsew", padx=1, pady=1)
            tk.Button(self.action_container, text="R.Pt %", font=BTN_FNT_SM, bg="#10ac84", fg="white", bd=1, relief="ridge", command=self.apply_remise_percent).grid(row=2, column=1, sticky="nsew", padx=1, pady=1)
            tk.Button(self.action_container, text="M.Prix ✎", font=BTN_FNT_SM, bg="#ff9f43", fg="white", bd=1, relief="ridge", command=self.modify_price_manually).grid(row=2, column=2, sticky="nsew", padx=1, pady=1)
            # Row 3: Mise en Attente, Packs
            tk.Button(self.action_container, text="Mise en Attente", font=BTN_FNT_SM, bg="#9b59b6", fg="white", bd=1, relief="ridge", command=self.suspend_current_sale).grid(row=3, column=0, sticky="nsew", padx=1, pady=1)
            tk.Button(self.action_container, text="Packs (F8) 📂", font=BTN_FNT_SM, bg="#0984e3", fg="white", bd=1, relief="ridge").grid(row=3, column=1, columnspan=2, sticky="nsew", padx=1, pady=1)
        else:
            # --- PAYMENT MODE (Matching User Screenshot) ---
            C_BLUE = "#4b7bec"
            C_ORANGE = "#fd9644"
            C_PURPLE = "#a29bfe"
            C_GREEN = "#20bf6b"
            C_RED = "#fa8231" 
            C_GREY = "#7f8c8d" 
            
            def pbtn(text, bg, row, col, span=1, rspan=1, cmd=None, fnt=None):
                f = fnt if fnt else ("Segoe UI", 18, "bold")
                tk.Button(self.action_container, text=text, font=f, bg=bg, fg="white", bd=1, relief="ridge", command=cmd).grid(row=row, column=col, columnspan=span, rowspan=rspan, sticky="nsew", padx=1, pady=1)

            # Row 0: Espèce (2) | Crédit (1)
            pbtn("Espèce (F11)  👤", C_BLUE, 0, 0, 2, 1, self.espece_payment)
            pbtn("Crédit (F9)  🕒", C_ORANGE, 0, 2, 1)
            
            # Row 1: Chèque (2) | Carte (1)
            pbtn("Chèque (F12)  ≡", C_BLUE, 1, 0, 2, 1, self.open_client_search)
            pbtn("Carte\nBancaire (F10) 💳", C_PURPLE, 1, 2)
            
            # Row 2: Fid (2) | Sodexo (1)
            pbtn("Transfert des\npoints Fid.  🤝", C_BLUE, 2, 0, 2)
            pbtn("Ticket Sodexo\nResto... (F7) 🎫", C_BLUE, 2, 2, cmd=self.open_sodexo_direct)
            
            # Row 3: Réduction (2) | Traite (1)
            pbtn("Réduction(F5) 👎", C_ORANGE, 3, 0, 2)
            pbtn("Traite (F3)  📖", C_BLUE, 3, 2, cmd=self.open_traite_direct)
            
            # Row 4: Bon d'achat (3)
            pbtn("Bon d'achat  🎫", C_GREEN, 4, 0, 3, fnt=("Segoe UI", 10, "bold"))
            
            # Grey Back button
            tk.Button(self.action_container, text="← Retour", font=("Segoe UI", 7, "bold"), bg=C_GREY, fg="white", bd=1, relief="ridge", command=self.toggle_payment_view).place(x=0, y=0, width=55, height=22)

    def toggle_payment_view(self):
        """Switch between standard actions and payment actions"""
        self.payment_mode = not self.payment_mode
        self.draw_keypad_actions()

    def open_client_search(self):
        ClientSearchDialog(self.frame, callback=self.on_client_selected, payment_type="selection")

    def on_client_selected(self, client_info):
        """Handle client selection (either finalized cheque OR just selecting client)"""
        if client_info and isinstance(client_info, dict):
            # Store client data for Crédit / Fidélité
            self.selected_client_data = client_info
            
            # If it comes from a specific payment context (cheque/traite), it might have 'montant'
            if 'banque' in client_info: # It's a finalized cheque
                self.process_payment("cheque")
                msg = f"Paiement par chèque enregistré!\nClient: {client_info.get('client_name')}\nMontant: {client_info.get('montant')} TND"
                messagebox.showinfo("Succès", msg, parent=self.get_msg_parent())
            elif 'traite_info' in client_info: # It's a traite series
                 # This would be handled by TraiteManagementView callback
                 pass
            else:
                # Just a client selection (from F9 or 👤 icon)
                client_name = client_info.get('nom') or client_info.get('client_name')
                
                # Update main UI display
                if hasattr(self, 'lbl_selected_client'):
                    self.lbl_selected_client.config(text=f"Client: {client_name}")
                
                # Update the blue product banner with the client name
                if hasattr(self, 'lbl_banner_product'):
                    self.lbl_banner_product.config(text=f"👤 Client: {client_name}")

    def open_new_client_main(self):
        """Open client creation directly from main page"""
        try:
            from complete_client_form import AddClientWindow
            AddClientWindow(self.frame, callback=self.on_client_added_main)
        except Exception as e:
            print(f"Error opening client form: {e}")

    def on_client_added_main(self):
        """Refresh after addition if needed"""
        pass

    def open_credit_repayment(self):
        """Open client search to select a client for credit repayment"""
        ClientSearchDialog(self.frame, callback=self.on_credit_repayment_client_selected, payment_type="selection")

    def on_credit_repayment_client_selected(self, client_info):
        """After selecting a client, show repayment popup"""
        if not client_info or not isinstance(client_info, dict):
            return
        
        client_name = client_info.get('nom') or client_info.get('client_name', 'Client')
        client_id = client_info.get('id', 0)
        
        # Get current balance
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT solde FROM clients WHERE id = ?", (client_id,))
            row = cursor.fetchone()
            conn.close()
            current_solde = row[0] if row else 0.0
        except:
            current_solde = float(client_info.get('solde', 0))
        
        if current_solde <= 0:
            messagebox.showinfo("Aucun Crédit", f"Le client '{client_name}' n'a aucun crédit en cours.\n\nSolde: {current_solde:.3f} TND", parent=self.get_msg_parent())
            return
        
        # Create repayment popup
        popup = tk.Toplevel(self.frame)
        popup.title("Versement Client")
        popup.geometry("450x350")
        popup.configure(bg="white")
        popup.resizable(False, False)
        popup.transient(self.frame)
        popup.grab_set()
        
        # Header
        header = tk.Frame(popup, bg="#00b894", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="💰 Versement Client", font=("Segoe UI", 16, "bold"), bg="#00b894", fg="white").pack(expand=True)
        
        # Client info
        info_frame = tk.Frame(popup, bg="white", pady=15)
        info_frame.pack(fill="x", padx=20)
        
        tk.Label(info_frame, text=f"👤 Client: {client_name}", font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50").pack(anchor="w")
        tk.Label(info_frame, text=f"💳 Crédit en cours: {current_solde:.3f} TND", font=("Segoe UI", 13), bg="white", fg="#e74c3c").pack(anchor="w", pady=(5, 0))
        
        # Amount entry
        amount_frame = tk.Frame(popup, bg="white", pady=5)
        amount_frame.pack(fill="x", padx=20)
        
        tk.Label(amount_frame, text="Montant du versement:", font=("Segoe UI", 11), bg="white", fg="#2c3e50").pack(anchor="w")
        amount_var = tk.StringVar(value=f"{current_solde:.3f}")
        amount_entry = tk.Entry(amount_frame, textvariable=amount_var, font=("Segoe UI", 16, "bold"), justify="center", bd=1, relief="solid")
        amount_entry.pack(fill="x", pady=2)
        amount_entry.select_range(0, tk.END)
        amount_entry.focus_set()

        # Payment Mode selection
        mode_frame = tk.Frame(popup, bg="white", pady=5)
        mode_frame.pack(fill="x", padx=20)
        
        tk.Label(mode_frame, text="Mode de paiement:", font=("Segoe UI", 11), bg="white", fg="#2c3e50").pack(anchor="w")
        mode_var = tk.StringVar(value="Espèce")
        mode_cb = ttk.Combobox(mode_frame, textvariable=mode_var, values=["Espèce", "Carte", "Chèque", "Virement"], font=("Segoe UI", 11), state="readonly")
        mode_cb.pack(fill="x", pady=2)
        
        # Buttons
        btn_frame = tk.Frame(popup, bg="white", pady=10)
        btn_frame.pack(fill="x", padx=20)
        
        def confirm_repayment():
            try:
                amount = float(amount_var.get().replace(',', '.'))
                selected_mode = mode_var.get()
                
                if amount <= 0:
                    messagebox.showwarning("Erreur", "Le montant doit être supérieur à 0.", parent=popup)
                    return
                if amount > current_solde + 0.001: # Small epsilon for precision
                    messagebox.showwarning("Erreur", f"Le montant ne peut pas dépasser le crédit en cours ({current_solde:.3f} TND).", parent=popup)
                    return
                
                confirm = messagebox.askyesno("Confirmer", 
                    f"Confirmer le versement?\n\n"
                    f"👤 Client: {client_name}\n"
                    f"💰 Montant: {amount:.3f} TND\n"
                    f"💳 Mode: {selected_mode}\n\n"
                    f"Le crédit passera de {current_solde:.3f} à {current_solde - amount:.3f} TND",
                    parent=popup)
                if not confirm:
                    return
                
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                today_str = datetime.now().strftime("%Y-%m-%d")
                ref = f"VERS-{datetime.now().strftime('%y%m%d%H%M%S')}"

                # 1. Reduce client's solde and record in DB
                conn = sqlite3.connect(DB_NAME, timeout=10)
                cursor = conn.cursor()
                
                try:
                    cursor.execute("UPDATE clients SET solde = solde - ? WHERE id = ?", (amount, client_id))
                    
                    # 2. Record as income in caisse
                    cursor.execute("""
                        INSERT INTO caisse (date, description, amount, type, client_id, payment_method, reference, status)
                        VALUES (?, ?, ?, 'income', ?, ?, ?, 'Validé')
                    """, (
                        now_str,
                        f"Versement Crédit - Client: {client_name}",
                        amount,
                        client_id,
                        selected_mode,
                        ref
                    ))
                    
                    # 3. Record in payments table (so Encours page picks it up)
                    cursor.execute("""
                        INSERT INTO payments (payment_type, entity_id, amount, payment_mode, payment_date, reference, notes)
                        VALUES ('client', ?, ?, ?, ?, ?, ?)
                    """, (
                        client_id,
                        amount,
                        selected_mode,
                        today_str,
                        ref,
                        f"Versement crédit client {client_name}"
                    ))
                    
                    # 4. Automated Bank Sync for Card/Transfer
                    if selected_mode in ["Carte", "Virement"]:
                        cursor.execute("SELECT value FROM settings WHERE key = 'default_bank_account_id'")
                        row = cursor.fetchone()
                        if row:
                            acc_id = row[0]
                            cursor.execute("UPDATE comptes_bancaires SET solde = solde + ? WHERE id = ?", (amount, acc_id))
                            print(f"[SYNC] Updated bank account {acc_id} balance by +{amount} TND")
                    
                    # 5. Handle Check special registration
                    elif selected_mode == "Chèque":
                        cursor.execute("""
                            INSERT INTO cheques (type, numero, banque, client_name, montant, date_cheque, etat, detail_etat)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, ("client", f"CHK-{ref}", "A préciser", client_name, amount, today_str, "En attente", f"Ref Versement: {ref}"))

                    conn.commit()
                    print(f"[REPAYMENT] Successfully recorded {amount} TND via {selected_mode} for client {client_id}")
                except Exception as e:
                    conn.rollback()
                    raise e
                finally:
                    conn.close()
                
                popup.destroy()
                
                # Update banner
                if hasattr(self, 'lbl_banner_product'):
                    self.lbl_banner_product.config(text=f"✅ Versement {amount:.3f} TND reçu de {client_name} ({selected_mode})")
                
                messagebox.showinfo("Versement Réussi", 
                    f"✅ Versement enregistré!\n\n"
                    f"👤 Client: {client_name}\n"
                    f"💳 Mode: {selected_mode}\n"
                    f"💰 Montant reçu: {amount:.3f} TND\n"
                    f"📉 Nouveau solde: {current_solde - amount:.3f} TND",
                    parent=self.get_msg_parent())
                
            except ValueError:
                messagebox.showwarning("Erreur", "Veuillez entrer un montant valide.", parent=popup)
            except Exception as e:
                messagebox.showerror("Erreur", f"Une erreur est survenue lors de l'enregistrement: {e}", parent=popup)
        
        tk.Button(btn_frame, text="✓ Confirmer le versement", font=("Segoe UI", 24, "bold"),
                 bg="#00b894", fg="white", bd=0, command=confirm_repayment).pack(fill="x", pady=5, ipady=30)
        tk.Button(btn_frame, text="✗ Annuler", font=("Segoe UI", 18, "bold"),
                 bg="#e74c3c", fg="white", bd=0, command=popup.destroy).pack(fill="x", pady=5, ipady=15)
        
        # Bind Enter key
        popup.bind("<Return>", lambda e: confirm_repayment())

    def open_gestion_achats(self, popup_window):
        """Open Gestion d'achats window"""
        try:
            popup_window.destroy()  # Close the popup
            from gestion_achats import GestionAchatsWindow
            GestionAchatsWindow(self.master)
        except Exception as e:
            print(f"Error opening Gestion d'achats: {e}")
    
    def open_retour_client(self, popup_window=None):
        """Final Redesign: Dual-Treeview layout with editable quantity column (Double-click)."""
        import sqlite3
        if popup_window:
            try: popup_window.destroy()
            except: pass

        modal = tk.Toplevel(self.master)
        modal.title("↩️ Retour Client")
        modal.configure(bg="#f1f2f6")
        modal.geometry("1100x750")
        modal.state("zoomed")
        modal.grab_set()

        # ── Header ──────────────────────────────────────────────────
        hdr = tk.Frame(modal, bg="#2c3e50", height=45)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="RETOUR CLIENT", font=("Segoe UI", 11, "bold"), bg="#2c3e50", fg="white").pack(side="left", padx=20)
        tk.Label(hdr, text="Double-cliquez pour ajouter ou modifier la quantité", font=("Segoe UI", 9), bg="#2c3e50", fg="#bdc3c7").pack(side="left")

        # ── Footer (Pack this before main_pane so it's always at bottom) ─────
        footer = tk.Frame(modal, bg="white", height=80, relief="flat")
        # Add a subtle top border
        line = tk.Frame(footer, bg="#dcdde1", height=1)
        line.pack(fill="x", side="top")
        
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)

        lbl_total = tk.Label(footer, text="TOTAL : 0.000 DT", font=("Segoe UI", 14, "bold"), bg="white", fg="#2c3e50")
        lbl_total.pack(side="left", padx=40, pady=(15, 0))

        # ── Main Content Container ──────────────────────────────────
        main_pane = tk.Frame(modal, bg="#f1f2f6")
        main_pane.pack(fill="both", expand=True, padx=15, pady=5)

        # Left Column: Stock Search
        left_col = tk.Frame(main_pane, bg="white", relief="solid", bd=1)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(left_col, text="🔍 PRODUITS EN STOCK", font=("Segoe UI", 9, "bold"), bg="white", pady=10).pack()
        
        search_f = tk.Frame(left_col, bg="white", pady=5)
        search_f.pack(fill="x", padx=10)
        ent_search = tk.Entry(search_f, font=("Segoe UI", 11), relief="solid", bd=1)
        ent_search.pack(fill="x", ipady=4)
        ent_search.focus_set()

        from tkinter import ttk
        tree_stock = ttk.Treeview(left_col, columns=("BC", "Name", "Price"), show="headings", height=15)
        tree_stock.heading("BC", text="Barcode")
        tree_stock.heading("Name", text="Désignation")
        tree_stock.heading("Price", text="Prix")
        tree_stock.column("BC", width=120)
        tree_stock.column("Name", width=250)
        tree_stock.column("Price", width=80, anchor="e")
        tree_stock.pack(fill="both", expand=True, padx=10, pady=10)

        # Right Column: Return List
        right_col = tk.Frame(main_pane, bg="white", relief="solid", bd=1)
        right_col.pack(side="left", fill="both", expand=True)

        tk.Label(right_col, text="🛒 LISTE À RETOURNER", font=("Segoe UI", 9, "bold"), bg="white", pady=10).pack()

        return_tree_frame = tk.Frame(right_col, bg="white")
        return_tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

        tree_return = ttk.Treeview(return_tree_frame, columns=("BC", "Name", "Qty", "Total"), show="headings", height=15)
        tree_return.heading("BC", text="Barcode")
        tree_return.heading("Name", text="Désignation")
        tree_return.heading("Qty", text="Qté")
        tree_return.heading("Total", text="Total")
        tree_return.column("BC", width=120)
        tree_return.column("Name", width=250)
        tree_return.column("Qty", width=60, anchor="center")
        tree_return.column("Total", width=100, anchor="e")
        tree_return.pack(fill="both", side="left", expand=True)

        def delete_return_item():
            sel = tree_return.selection()
            if not sel: return
            vals = tree_return.item(sel[0], "values")
            if messagebox.askyesno("Supprimer", f"Voulez-vous supprimer '{vals[1]}' de la liste de retour?", parent=modal):
                tree_return.delete(sel[0])
                update_grand_total()

        btn_del_return = tk.Button(return_tree_frame, text="✖", bg="#c0392b", fg="white", font=("Segoe UI", 12, "bold"), 
                                  command=delete_return_item, width=3, relief="flat")
        btn_del_return.pack(side="right", fill="y", padx=(5, 0))

        from table_styling import apply_zebra_tags
        apply_zebra_tags(tree_stock)
        apply_zebra_tags(tree_return)

        # ── Logic ───────────────────────────────────────────────────

        def update_grand_total():
            total = 0.0
            for child in tree_return.get_children():
                vals = tree_return.item(child, "values")
                total += float(vals[3])
            lbl_total.config(text=f"TOTAL : {total:.3f} DT")

        def add_item(event=None):
            sel = tree_stock.selection()
            if not sel: return
            bc, name, pr_str = tree_stock.item(sel[0], "values")
            pr = float(pr_str.replace(" DT", ""))

            # Check duplication
            for child in tree_return.get_children():
                if tree_return.item(child, "values")[0] == bc:
                    # Just select it
                    tree_return.selection_set(child)
                    tree_return.see(child)
                    edit_qty()
                    return

            # Add new
            tree_return.insert("", "end", values=(bc, name, "1", f"{pr:.3f}"), tags=("oddrow",))
            update_grand_total()

        def edit_qty(event=None):
            sel = tree_return.selection()
            if not sel: return
            bc, name, old_qty, total_str = tree_return.item(sel[0], "values")
            pr = float(total_str) / float(old_qty)

            new_qty = simpledialog.askfloat("Quantité", f"Quantité pour {name} :", initialvalue=float(old_qty), parent=modal)
            if new_qty is not None and new_qty > 0:
                tree_return.item(sel[0], values=(bc, name, str(new_qty), f"{new_qty * pr:.3f}"))
                update_grand_total()
            elif new_qty == 0:
                tree_return.delete(sel[0])
                update_grand_total()

        tree_stock.bind("<Double-1>", add_item)
        tree_return.bind("<Double-1>", edit_qty)

        def search(event=None):
            term = ent_search.get().strip()
            if not term: return
            for row in tree_stock.get_children(): tree_stock.delete(row)
            try:
                conn = sqlite3.connect(DB_NAME)
                cur = conn.cursor()
                cur.execute("SELECT barcode, product_name, price FROM stock WHERE barcode=? OR product_name LIKE ? LIMIT 30", (term, f"%{term}%"))
                for i, r in enumerate(cur.fetchall()):
                    tag = "evenrow" if i % 2 == 0 else "oddrow"
                    tree_stock.insert("", "end", values=(r[0], r[1], f"{float(r[2] or 0):.3f} DT"), tags=(tag,))
                conn.close()
            except Exception as e: print(f"Search error: {e}")

        ent_search.bind("<Return>", search)

        def validate_all():
            items = tree_return.get_children()
            if not items:
                messagebox.showwarning("Vide", "La liste est vide.", parent=modal)
                return

            grand_total = float(lbl_total.cget("text").split(" : ")[1].replace(" DT", ""))
            if not messagebox.askyesno("Confirmer", f"Valider le retour de {len(items)} produits ?\n\nTotal : {grand_total:.3f} DT", parent=modal):
                return

            try:
                conn = sqlite3.connect(DB_NAME)
                cur = conn.cursor()
                
                # Create a unique reference for the return
                ret_ref = f"RET-{datetime.now().strftime('%Y%m%d%H%M%S')}"
                
                # 1. Insert into returns_header
                cur.execute("""
                    INSERT INTO returns_header (reference, date, type, total_ttc, status, created_by)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (ret_ref, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "Retour Client", grand_total, "Validé", "Caisse"))
                
                return_id = cur.lastrowid
                
                for child in items:
                    bc, name, qty, total = tree_return.item(child, "values")
                    qty_f = float(qty)
                    total_f = float(total)
                    unit_p = total_f / qty_f if qty_f != 0 else 0
                    
                    # Fetch current purchase price to "freeze" it in return lines
                    cur.execute("SELECT purchase_price FROM stock WHERE barcode=?", (bc,))
                    pp_res = cur.fetchone()
                    pur_p = pp_res[0] if pp_res else 0
                    
                    # 2. Insert into returns_lines
                    cur.execute("""
                        INSERT INTO returns_lines (return_id, product_ref, designation, quantity, price_unit, purchase_unit, total_ttc)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (return_id, bc, name, qty_f, unit_p, pur_p, total_f))
                    
                    # 3. Update stock and logs
                    cur.execute("UPDATE stock SET quantity = quantity + ? WHERE barcode=?", (qty_f, bc))
                    cur.execute("INSERT INTO stock_logs (product_barcode, product_name, action_type, quantity_change, user, reason) VALUES (?,?,?,?,?,?)",
                                (bc, name, "Retour Client", qty_f, "Caisse", f"Retour {ret_ref}"))
                
                # --- Financial Integration ---
                cur.execute("""
                    INSERT INTO caisse (date, description, amount, type, category, payment_method, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 
                      f"Remboursement Client {ret_ref} ({len(items)} art.)", 
                      grand_total, 
                      "expense", 
                      "Retour Client", 
                      "Espèces", 
                      "Validé"))
                
                conn.commit()
                conn.close()
                messagebox.showinfo("Succès", f"Retours validés avec succès.\n\nMontant remboursé : {grand_total:.3f} DT", parent=modal)
                modal.destroy()
            except Exception as e:
                messagebox.showerror("Erreur", str(e), parent=modal)

        tk.Button(footer, text="✅ VALIDER LE RETOUR", bg="#1e3799", fg="white", font=("Segoe UI", 10, "bold"), 
                  relief="flat", padx=30, pady=10, command=validate_all, cursor="hand2").pack(side="right", padx=30)
        
        tk.Button(footer, text="Annuler", bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 10), 
                  relief="flat", padx=20, pady=10, command=modal.destroy, cursor="hand2").pack(side="right")


    
    def open_gestion_cheques(self, popup_window):
        """Open Gestion de chèques (Gestion de comptes) page"""
        try:
            popup_window.destroy()  # Close the popup
            from gestion_cheques import GestionChequesWindow
            GestionChequesWindow(self.master)
        except Exception as e:
            print(f"Error opening Gestion de chèques: {e}")

    def open_gestion_achats(self, popup_window):
        """Open Gestion d'achats page"""
        try:
            popup_window.destroy()
            from gestion_achats import GestionAchatsWindow
            GestionAchatsWindow(self.master)
        except Exception as e:
            print(f"Error opening Gestion d'achats: {e}")


    def open_livre_de_caisse(self):
        """Open a big fullscreen Livre de Caisse popup with CaisseLedgerView embedded."""
        try:
            parent = self.frame.winfo_toplevel()
            win = tk.Toplevel(parent)
            win.title("📒 Livre de Caisse")
            win.state("zoomed")
            win.configure(bg="white")
            win.transient(parent)

            # Header bar
            header = tk.Frame(win, bg="#1e3799", height=45)
            header.pack(fill="x")
            header.pack_propagate(False)
            tk.Label(header, text="📒  Livre de Caisse", font=("Segoe UI", 14, "bold"),
                     bg="#1e3799", fg="white").pack(side="left", padx=15, pady=8)
            tk.Button(header, text="✕  Fermer", font=("Segoe UI", 10, "bold"),
                      bg="#e74c3c", fg="white", bd=0, relief="flat", padx=15,
                      command=win.destroy).pack(side="right", padx=10, pady=5)

            # Embed the ledger view
            content = tk.Frame(win, bg="white")
            content.pack(fill="both", expand=True)

            from caisse_ledger_view import CaisseLedgerView
            CaisseLedgerView(content)

        except Exception as e:
            import traceback
            traceback.print_exc()
            messagebox.showerror("Erreur", f"Impossible d'ouvrir le livre de caisse:\n{e}",
                                 parent=self.frame.winfo_toplevel())
    
    def espece_payment(self):
        """Handle cash payment directly on main screen (Seamless Flow)"""
        if self.lock_cart: return
        if not self.cart_items:
            messagebox.showwarning("Panier Vide", "Veuillez ajouter des produits avant de procéder au paiement.", parent=self.get_msg_parent())
            return
        
        # Calculate total
        total = sum(item['price'] * item['quantity'] for item in self.cart_items)
        
        # Get amount entered in barcode field
        barcode_val = self.barcode_var.get().strip().replace(',', '.')
        
        # 1. EMPTY/TOTAL -> Treat as paying the remaining balance
        if not barcode_val:
            received = total - self.amount_paid
        else:
            try:
                received = float(barcode_val)
            except ValueError:
                # Not a number (likely a barcode scan), fall back to standard flow
                # If it's a barcode, we should check if they want to pay total
                received = total - self.amount_paid

        # 2. Add to accumulated payments
        self.amount_paid += received
        self.amount_remaining = total - self.amount_paid
        
        # 3. Update the purple "A rendre" label
        if self.amount_remaining > 0.001: 
            # Add to list and tree
            payment = {'method': 'ESPÈCE', 'amount': received}
            self.payment_transactions.append(payment)
            self.payment_tree_main.insert("", "end", values=(payment['method'], f"{payment['amount']:.3f}"))
            
            # Sync with multi-payment internal state if needed
            self.amount_remaining = total - self.amount_paid
            self.lbl_rendre.config(text=f"-{self.amount_remaining:.3f}")
            self.barcode_var.set("")
        else:
            # Finalize the sale
            self.process_payment("cash", received_amount=self.amount_paid)
            # Reset UI
            self.payment_tree_main.delete(*self.payment_tree_main.get_children())
            self.barcode_var.set("")

    def show_default_right_view(self):
        """Restore the default white space/grid in the right column"""
        for widget in self.main_display_frame.winfo_children():
            widget.destroy()
        
        # Placeholder for products grid if needed in the future
        tk.Label(self.main_display_frame, text="Espace de travail", font=("Segoe UI", 12), 
                 bg="white", fg="#bdc3c7").pack(expand=True)

    def show_traite_management_view(self, client_data):
        """Swap default view with Traite management view"""
        print(f"DEBUG: show_traite_management_view starting...")
        for widget in self.main_display_frame.winfo_children():
            widget.destroy()
            
        total = sum(item['price'] * item['quantity'] for item in self.cart_items)
        remaining = total - self.amount_paid
        print(f"DEBUG: Cart Total={total}, Paid={self.amount_paid}, Remaining={remaining}")
        
        try:
            print(f"DEBUG: Creating TraiteManagementView...")
            traite_view = TraiteManagementView(
                self.main_display_frame, 
                client_data, 
                remaining, 
                callback=self.on_traites_validated,
                cancel_callback=self.show_default_right_view
            )
            traite_view.pack(fill="both", expand=True)
            print(f"DEBUG: TraiteManagementView packed successfully.")
        except Exception as e:
            print(f"DEBUG: FAILED TO CREATE TraiteManagementView: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Erreur UI", f"Impossible d'afficher l'interface des traites: {e}", parent=self.get_msg_parent())

    def open_traite_direct(self):
        """Open Traite client search"""
        if not self.cart_items:
            messagebox.showwarning("Panier Vide", "Veuillez ajouter des produits avant de procéder au règlement.", parent=self.get_msg_parent())
            return

        total = sum(item['price'] * item['quantity'] for item in self.cart_items)
        remaining = total - self.amount_paid
        
        if remaining <= 0:
            messagebox.showinfo("Complet", "Le solde est déjà réglé.", parent=self.get_msg_parent())
            return

        # Open Client Search for Traite
        ClientSearchDialog(self.frame, callback=self.on_traite_client_selected, 
                           amount=remaining, payment_type="traite")

    def on_traite_client_selected(self, client_data):
        """After selecting client, embed the installment management UI in the main screen"""
        print(f"DEBUG: on_traite_client_selected called with: {client_data}")
        self.show_traite_management_view(client_data)

    def on_traites_validated(self, traite_meta):
        """Handle finalized installments and return to default view"""
        if traite_meta and 'installments' in traite_meta:
            installments = traite_meta['installments']
            client_name = traite_meta['client_data'][2]
            total_traite = sum(inst['montant'] for inst in installments)
            
            self.payment_transactions.append({
                'method': 'TRAITE',
                'amount': total_traite,
                'details': traite_meta
            })
            
            self.amount_paid += total_traite
            total = sum(item['price'] * item['quantity'] for item in self.cart_items)
            self.amount_remaining = total - self.amount_paid
            
            self.payment_tree_main.insert("", "end", values=("TRAITE", f"{total_traite:.3f}"))
            
            if self.amount_remaining > 0.001:
                self.lbl_rendre.config(text=f"-{self.amount_remaining:.3f}")
            else:
                self.process_payment("traite", received_amount=self.amount_paid)
                self.payment_tree_main.delete(*self.payment_tree_main.get_children())
            
            messagebox.showinfo("Succès", f"Plan de {len(installments)} traites enregistré pour {client_name}.", parent=self.get_msg_parent())
            self.show_default_right_view()

    def remove_selected_payment(self):
        """Remove a specific partial payment if client changes their mind"""
        selected = self.payment_tree_main.selection()
        if not selected:
            return
            
        # Get first selected payment info for prompt
        vals = self.payment_tree_main.item(selected[0], "values")
        if not messagebox.askyesno("Supprimer Règlement", f"Voulez-vous supprimer le règlement '{vals[0]}' de {vals[1]} TND?", parent=self.get_msg_parent()):
            return
            
        for item in selected:
            values = self.payment_tree_main.item(item, "values")
            idx = self.payment_tree_main.index(item)
            
            # Remove from list
            if 0 <= idx < len(self.payment_transactions):
                removed = self.payment_transactions.pop(idx)
                self.amount_paid -= removed['amount']
            
            # Remove from tree
            self.payment_tree_main.delete(item)
            
        # Update Balance / UI
        total = sum(i['price'] * i['quantity'] for i in self.cart_items)
        self.amount_remaining = total - self.amount_paid
        
        if self.amount_paid > 0:
            self.lbl_rendre.config(text=f"-{self.amount_remaining:.3f}")
        else:
            self.lbl_rendre.config(text="0,000")
    
    def open_payment_screen(self, initial_cash_amount=0):
        """Open the advanced payment screen with multi-payment support"""
        # Calculate cart total
        self.total_amount = sum(item['price'] * item['quantity'] for item in self.cart_items)
        
        # Preserve existing payments if any, otherwise reset
        if not self.payment_transactions:
            self.amount_paid = 0
            self.payment_transactions = []
        else:
            self.amount_paid = sum(p['amount'] for p in self.payment_transactions)
            
        self.amount_remaining = self.total_amount - self.amount_paid
        self.change_due = 0
        self.in_payment_screen = True
        
        try:
            self.payment_window = tk.Toplevel(self.frame)
            self.payment_window.title("Règlement")
            self.payment_window.geometry("900x720")
            self.payment_window.configure(bg="white")
            self.payment_window.transient(self.frame.winfo_toplevel())
            
            # Center window
            self.payment_window.update_idletasks()
            x = (self.payment_window.winfo_screenwidth() - 900) // 2
            y = (self.payment_window.winfo_screenheight() - 720) // 2
            self.payment_window.geometry(f"900x720+{x}+{y}")
            
            # Only grab_set if we successfully initialize
            self.payment_window.grab_set()
            
            self.build_payment_screen()
            
            # Add protocol to handle 'X' close button correctly
            self.payment_window.protocol("WM_DELETE_WINDOW", self.cancel_payment)
        except Exception as e:
            print(f"CRITICAL ERROR in open_payment_screen: {e}")
            if hasattr(self, 'payment_window'):
                self.payment_window.destroy()
            messagebox.showerror("Erreur", f"Impossible d'ouvrir le règlement: {e}", parent=self.get_msg_parent())
        
        # --- HANDLE INITIAL PARTIAL PAYMENT ---
        if initial_cash_amount > 0:
            if hasattr(self, 'payment_amount_var'):
                self.payment_amount_var.set(f"{initial_cash_amount}")
                self.add_cash_payment()

    def build_payment_screen(self):
        """Build the payment screen UI matching TICTAAC design"""
        # Main container
        main_container = tk.Frame(self.payment_window, bg="white")
        main_container.pack(fill="both", expand=True)
        
        # ===== HEADER SECTION (Purple) =====
        header = tk.Frame(main_container, bg="#5f27cd", height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        # Calculate totals
        total_ttc = sum(item.get('line_ttc', item['price'] * item['quantity']) for item in self.cart_items)
        total_ht = sum(item.get('line_ht', item['price'] * item['quantity']) for item in self.cart_items)
        total_tva = 0  # You can calculate TVA if needed
        total_remise = 0  # You can calculate discounts if needed
        
        # Center - Total amount (large)
        center_header = tk.Frame(header, bg="#5f27cd")
        center_header.pack(side="left", fill="both", expand=True)
        
        tk.Label(center_header, text="TOTAL", font=("Segoe UI", 11), bg="#5f27cd", fg="white").pack(pady=(10,0))
        self.lbl_payment_total = tk.Label(center_header, text=f"{self.total_amount:.3f}", font=("Segoe UI", 32, "bold"), bg="#5f27cd", fg="white")
        self.lbl_payment_total.pack()
        
        # Right side - A rendre (change)
        right_header = tk.Frame(header, bg="#5f27cd")
        right_header.pack(side="right", fill="both", padx=40, pady=10)
        
        tk.Label(right_header, text="A rendre:", font=("Segoe UI", 12), bg="#5f27cd", fg="white").pack()
        self.lbl_change = tk.Label(right_header, text="0.000", font=("Segoe UI", 28, "bold"), bg="#5f27cd", fg="#feca57")
        self.lbl_change.pack()
        
        # ===== PAYMENT METHODS SECTION =====
        payment_methods_frame = tk.Frame(main_container, bg="white", height=110)
        payment_methods_frame.pack(fill="x", padx=20, pady=5)
        payment_methods_frame.pack_propagate(False)
        
        # Payment method buttons
        methods = [
            ("Espèce (F11)", "#10ac84", self.add_cash_payment),
            ("Crédit (F9)", "#fd9644", self.add_credit_payment),
            ("Chèque (F12)", "#4b7bec", self.add_cheque_payment),
            ("Carte Bancaire (F10)", "#a29bfe", self.add_card_payment),
            ("Étiquettes (F8)", "#a29bfe", self.open_labels_for_cart),
            ("Ticket Sodexo (F7)", "#4b7bec", self.add_sodexo_payment),
            ("Traite (F3)", "#4b7bec", self.add_traite_payment)
        ]
        
        # Mapping hotkeys for the payment window
        self.payment_window.bind("<F11>", lambda e: self.add_cash_payment())
        self.payment_window.bind("<F9>", lambda e: self.add_credit_payment())
        self.payment_window.bind("<F12>", lambda e: self.add_cheque_payment())
        self.payment_window.bind("<F10>", lambda e: self.add_card_payment())
        self.payment_window.bind("<F7>", lambda e: self.add_sodexo_payment())
        self.payment_window.bind("<F3>", lambda e: self.add_traite_payment())
        self.payment_window.bind("<Escape>", lambda e: self.cancel_payment())
        self.payment_window.bind("<Return>", lambda e: self.complete_payment() if self.amount_remaining <= 0.001 else None)
        
        for i, (text, color, cmd) in enumerate(methods):
            row = i // 3
            col = i % 3
            btn = tk.Button(payment_methods_frame, text=text, font=("Segoe UI", 12, "bold"), 
                          bg=color, fg="white", bd=1, relief="raised", command=cmd)
            btn.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)
        
        for i in range(3):
            payment_methods_frame.columnconfigure(i, weight=1)
        for i in range(2):
            payment_methods_frame.rowconfigure(i, weight=1)
        
        # ===== PAYMENT HISTORY TABLE =====
        history_frame = tk.Frame(main_container, bg="white")
        history_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        tk.Label(history_frame, text="Règlement:", font=("Segoe UI", 12, "bold"), bg="white").pack(anchor="w")
        
        # Create treeview for payment history - REDUCED HEIGHT
        columns = ("method", "received", "remaining")
        
        hist_table_frame = tk.Frame(history_frame, bg="white")
        hist_table_frame.pack(fill="both", expand=True)
        
        self.payment_modal_tree = ttk.Treeview(hist_table_frame, columns=columns, show="headings", height=3)
        self.payment_modal_tree.heading("method", text="Méthode")
        self.payment_modal_tree.heading("received", text="Reçu")
        self.payment_modal_tree.heading("remaining", text="Reste")
        
        self.payment_modal_tree.column("method", width=200)
        self.payment_modal_tree.column("received", width=150, anchor="e")
        self.payment_modal_tree.column("remaining", width=150, anchor="e")
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.payment_modal_tree)
        
        self.payment_modal_tree.pack(fill="both", side="left", expand=True)
        
        def remove_modal_payment():
            selected = self.payment_modal_tree.selection()
            if not selected: return
            
            vals = self.payment_modal_tree.item(selected[0], "values")
            if not messagebox.askyesno("Supprimer", f"Supprimer le règlement {vals[0]} de {vals[1]} TND?", parent=self.payment_window):
                return
            
            for item in selected:
                idx = self.payment_modal_tree.index(item)
                if 0 <= idx < len(self.payment_transactions):
                    removed = self.payment_transactions.pop(idx)
                    self.amount_paid -= removed['amount']
                self.payment_modal_tree.delete(item)
            
            self.update_payment_display()

        btn_del_pay_modal = tk.Button(hist_table_frame, text="✖", bg="#c0392b", fg="white", font=("Segoe UI", 12, "bold"), 
                                     command=remove_modal_payment, width=3, relief="flat")
        btn_del_pay_modal.pack(side="right", fill="y", padx=(5, 0))
        
        # ===== BOTTOM BUTTONS — packed BEFORE calculator so they're always visible =====
        bottom_frame = tk.Frame(main_container, bg="white", height=60)
        bottom_frame.pack(fill="x", side="bottom", padx=20, pady=5)
        bottom_frame.pack_propagate(False)
        
        tk.Button(bottom_frame, text="✓ Terminer", font=("Segoe UI", 14, "bold"),
                 bg="#27ae60", fg="white", command=self.complete_payment).pack(side="left", fill="both", expand=True, padx=5, pady=2)
        self.btn_complete_payment = bottom_frame.winfo_children()[-1]
        
        tk.Button(bottom_frame, text="✗ Annuler", font=("Segoe UI", 14, "bold"),
                 bg="#e74c3c", fg="white", command=self.cancel_payment).pack(side="right", fill="both", expand=True, padx=5)
        
        # ===== CALCULATOR SECTION =====
        calc_frame = tk.Frame(main_container, bg="#f5f6fa", height=320)
        calc_frame.pack(fill="x", padx=20, pady=5)
        calc_frame.pack_propagate(False)
        
        # Amount display
        display_frame = tk.Frame(calc_frame, bg="white", height=50)
        display_frame.pack(fill="x", padx=5, pady=5)
        display_frame.pack_propagate(False)
        
        self.payment_amount_var = tk.StringVar(value="0")
        tk.Entry(display_frame, textvariable=self.payment_amount_var, font=("Segoe UI", 24, "bold"), 
                justify="right", bd=2, relief="solid").pack(fill="both", expand=True, padx=5, pady=5)
        
        # Keypad
        keypad_frame = tk.Frame(calc_frame, bg="#f5f6fa")
        keypad_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Configure grid
        for i in range(4):
            keypad_frame.rowconfigure(i, weight=1)
        for i in range(3):
            keypad_frame.columnconfigure(i, weight=1)
        
        # Number buttons
        buttons = [
            ('7', 0, 0), ('8', 0, 1), ('9', 0, 2),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2),
            ('1', 2, 0), ('2', 2, 1), ('3', 2, 2),
            ('0', 3, 0), ('.', 3, 1), ('C', 3, 2)
        ]
        
        for (text, row, col) in buttons:
            if text == 'C':
                bg_color = "#e74c3c"
            else:
                bg_color = "white"
            
            btn = tk.Button(keypad_frame, text=text, font=("Segoe UI", 24, "bold"),
                          bg=bg_color, fg="#2c3e50" if text != 'C' else "white",
                          bd=1, relief="raised",
                          command=lambda t=text: self.payment_calc_press(t))
            btn.grid(row=row, column=col, sticky="nsew", padx=2, pady=2)
        
        # Initial lock check
        self.update_payment_display()
    
    def payment_calc_press(self, key):
        """Handle calculator button presses in payment screen"""
        current = self.payment_amount_var.get()
        
        if key == 'C':
            self.payment_amount_var.set("0")
        elif key == '.':
            if '.' not in current:
                self.payment_amount_var.set(current + '.')
        else:  # Number
            if current == "0":
                self.payment_amount_var.set(key)
            else:
                self.payment_amount_var.set(current + key)
    
    def add_cash_payment(self):
        """Add cash payment using calculator amount"""
        try:
            amount = float(self.payment_amount_var.get())
            if amount <= 0:
                messagebox.showwarning("Montant Invalide", "Veuillez entrer un montant valide.", parent=self.get_msg_parent())
                return
            
            if amount > self.amount_remaining:
                # Overpayment - calculate change
                self.change_due = amount - self.amount_remaining
                amount = self.amount_remaining
            
            # Add to transactions
            self.payment_transactions.append({
                'method': 'ESPÈCE',
                'amount': amount,
                'details': {}
            })
            
            self.amount_paid += amount
            self.amount_remaining -= amount
            
            # Update display
            self.update_payment_display()
            
            # Clear calculator
            self.payment_amount_var.set("0")
            
            # If fully paid, can complete
            if self.amount_remaining <= 0:
                messagebox.showinfo("Paiement Complet", f"Paiement terminé!\nRendu: {self.change_due:.3f} TND", parent=self.get_msg_parent())
                
        except ValueError:
            messagebox.showerror("Erreur", "Montant invalide", parent=self.get_msg_parent())
    
    def add_cheque_payment(self):
        """Add cheque payment - opens client search with amount from calculator"""
        try:
            amount = float(self.payment_amount_var.get())
            if amount <= 0:
                amount = self.amount_remaining # Hint for user
            
            if amount > self.amount_remaining + 0.001:
                messagebox.showwarning("Montant Trop Élevé", f"Le montant ne peut pas dépasser {self.amount_remaining:.3f} TND", parent=self.get_msg_parent())
                return
            
            # Store amount for cheque dialog
            self.pending_cheque_amount = amount
            
            # OPTIMIZATION: If client already selected, skip search
            if self.selected_client_data:
                client_tuple = (
                    self.selected_client_data.get('id'),
                    self.selected_client_data.get('code'),
                    self.selected_client_data.get('nom'),
                    self.selected_client_data.get('telephone'),
                    self.selected_client_data.get('solde'),
                    self.selected_client_data.get('adresse')
                )
                ChequeDetailDialog(self.payment_window, client_tuple, callback=self.on_cheque_client_selected, 
                                 amount=amount, payment_type="cheque")
                return

            # Open client search with amount and correct type
            ClientSearchDialog(self.payment_window, callback=self.on_cheque_client_selected, 
                             amount=amount, payment_type="cheque")
            
        except ValueError:
            messagebox.showerror("Erreur", "Montant invalide", parent=self.get_msg_parent())
    
    def on_cheque_client_selected(self, cheque_info):
        """Handle cheque payment after client selection"""
        if cheque_info and isinstance(cheque_info, dict):
            # Add to transactions
            self.payment_transactions.append({
                'method': 'CHEQUE',
                'amount': self.pending_cheque_amount,
                'details': cheque_info
            })
            
            self.amount_paid += self.pending_cheque_amount
            self.amount_remaining -= self.pending_cheque_amount
            
            # Update display
            self.update_payment_display()
            
            # Clear calculator
            self.payment_amount_var.set("0")
            
            messagebox.showinfo("Chèque Ajouté", f"Paiement par chèque de {self.pending_cheque_amount:.3f} TND ajouté.", parent=self.get_msg_parent())
    
    def add_sodexo_payment(self):
        """Add Sodexo payment - opens Sodexo dialog"""
        try:
            amount_input = self.payment_amount_var.get().replace(',', '.')
            amount = float(amount_input)
            if amount <= 0:
                # If calculator is 0, use total remaining as hint
                amount = self.amount_remaining
            
            SodexoDialog(self.payment_window, amount, callback=self.on_sodexo_validated)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {str(e)}", parent=self.get_msg_parent())
    
    def on_sodexo_validated(self, sodexo_info):
        """Handle Sodexo payment after validation. Auto-prompt for balance if exists."""
        if sodexo_info and isinstance(sodexo_info, dict):
            amount = sodexo_info.get('amount', 0)
            
            self.payment_transactions.append({
                'method': 'SODEXO',
                'amount': amount,
                'details': sodexo_info
            })
            
            self.amount_paid += amount
            self.amount_remaining = self.total_amount - self.amount_paid
            
            self.update_payment_display()
            self.payment_amount_var.set("0")
            
            # Feature: Auto-prompt for remaining balance in Espèce if Sodexo didn't cover all
            if self.amount_remaining > 0.001:
                if messagebox.askyesno("Reliquat", f"Il reste {self.amount_remaining:.3f} TND. Payer le reste en Espèce?", parent=self.get_msg_parent()):
                    self.payment_amount_var.set(f"{self.amount_remaining:.3f}")
                    self.add_cash_payment()
            else:
                messagebox.showinfo("Sodexo Ajouté", f"Paiement Sodexo de {amount:.3f} TND ajouté.", parent=self.get_msg_parent())

    def add_card_payment(self):
        """Add Credit Card payment"""
        try:
            amount = float(self.payment_amount_var.get().replace(',', '.'))
            if amount <= 0: amount = self.amount_remaining
            
            self.payment_transactions.append({
                'method': 'CARTE',
                'amount': amount,
                'details': {}
            })
            self.amount_paid += amount
            self.amount_remaining = self.total_amount - self.amount_paid
            self.update_payment_display()
            self.payment_amount_var.set("0")
        except: pass

    def add_credit_payment(self):
        """Logic for Crédit (F9). Only works if a Client is selected."""
        # Check 1: Client must be selected
        if not self.selected_client_data:
            messagebox.showwarning(
                "Client Requis", 
                "⚠️ Paiement à Crédit nécessite un client.\n\n"
                "Le paiement à crédit n'est disponible que pour les clients enregistrés.\n\n"
                "💡 Astuce: Sélectionnez un client pour continuer.",
                parent=self.get_msg_parent()
            )
            self.open_client_search()
            return

        client_name = self.selected_client_data.get('nom') or self.selected_client_data.get('client_name')
        
        # Check 2: "Passager" cannot use credit
        if client_name == "Passager":
            messagebox.showwarning(
                "Crédit Non Disponible", 
                "❌ Le client 'Passager' ne peut pas bénéficier de crédit.\n\n"
                "Le paiement à crédit est réservé aux clients enregistrés avec un compte.\n\n"
                "💡 Astuce: Sélectionnez un client enregistré ou créez un nouveau client.",
                parent=self.get_msg_parent()
            )
            return

        amount = self.amount_remaining
        if amount <= 0: return
        
        # Ask for confirmation BEFORE applying credit
        confirm = messagebox.askyesno(
            "Confirmer Crédit", 
            f"Voulez-vous ajouter un paiement à crédit?\n\n"
            f"👤 Client: {client_name}\n"
            f"💰 Montant: {amount:.3f} TND\n\n"
            f"Le montant sera ajouté au solde du client.",
            parent=self.get_msg_parent()
        )
        if not confirm:
            return
        
        # Add credit payment
        self.payment_transactions.append({
            'method': 'CRÉDIT',
            'amount': amount,
            'details': {'client': client_name}
        })
        self.amount_paid += amount
        self.amount_remaining = self.total_amount - self.amount_paid
        self.update_payment_display()


    def apply_global_discount(self):
        """Logic for Réduction (F5). Manual global discount."""
        def on_discount_applied(amt):
            self.total_amount -= amt
            self.amount_remaining = self.total_amount - self.amount_paid
            
            # Log this as a special transaction type if needed, but for now we adjust the ticket total
            # We add a virtual 'REMISE' line in transactions to track it
            self.payment_transactions.append({
                'method': 'RÉDUCTION',
                'amount': 0, # It's a reduction, not a payment received
                'details': {'discount_value': amt}
            })
            
            self.lbl_payment_total.config(text=f"{self.total_amount:.3f}")
            self.update_payment_display()
            messagebox.showinfo("Réduction", f"Remise de {amt:.3f} TND appliquée au ticket.", parent=self.get_msg_parent())

        DiscountDialog(self.payment_window, self.total_amount, on_discount_applied)

    def add_loyalty_payment(self):
        """Logic: Calculate the current TND value of the customer's loyalty points."""
        # Check 1: Client must be selected
        if not self.selected_client_data:
            messagebox.showwarning(
                "Client Requis", 
                "⚠️ Paiement par Fidélité nécessite un client.\n\n"
                "Veuillez sélectionner un client pour utiliser ses points fidélité.\n\n"
                "💡 Astuce: Cliquez sur 'Rechercher Client' pour sélectionner un client.",
                parent=self.get_msg_parent()
            )
            self.open_client_search()
            return

        client_name = self.selected_client_data.get('nom') or self.selected_client_data.get('client_name')
        
        # Check 2: "Passager" cannot use loyalty points
        if client_name and client_name.upper() == "PASSAGER":
            messagebox.showinfo(
                "Fidélité Non Disponible", 
                "❌ Le client 'Passager' ne peut pas utiliser de points fidélité.\n\n"
                "Les points fidélité sont réservés aux clients enregistrés.\n\n"
                "💡 Astuce: Sélectionnez un client enregistré ou créez un nouveau client.",
                parent=self.get_msg_parent()
            )
            return
        
        # Calculate loyalty points: 1 DT spent = 1 point, 100 points = 5 DT remise
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT SUM(total_ttc) FROM sales_documents WHERE client_name = ?", (client_name,))
            total_spent = cursor.fetchone()[0] or 0.0
            conn.close()
            
            points = int(total_spent)
            tnd_value = (points / 100.0) * 5.0
            
            # Check 3: Client must have enough points
            if tnd_value < 0.001:
                messagebox.showinfo(
                    "Points Insuffisants", 
                    f"❌ Le client '{client_name}' n'a pas assez de points.\n\n"
                    f"📊 Points actuels: {points} points\n"
                    f"💰 Valeur: {tnd_value:.3f} TND\n\n"
                    f"ℹ️ Règle de fidélité:\n"
                    f"   • 1 DT dépensé = 1 point\n"
                    f"   • 100 points = 5 DT de remise\n\n"
                    f"💡 Le client doit effectuer des achats pour accumuler des points.",
                    parent=self.get_msg_parent()
                )
                return

            use_amt = min(tnd_value, self.amount_remaining)
            
            # Show confirmation with detailed information
            if messagebox.askyesno(
                "Confirmer Paiement Fidélité", 
                f"✅ Points Fidélité Disponibles\n\n"
                f"👤 Client: {client_name}\n"
                f"📊 Points: {points} points\n"
                f"💰 Valeur totale: {tnd_value:.3f} TND\n"
                f"💳 Montant à utiliser: {use_amt:.3f} TND\n\n"
                f"Confirmer l'utilisation des points?",
                parent=self.get_msg_parent()
            ):
                self.payment_transactions.append({
                    'method': 'FIDÉLITÉ',
                    'amount': use_amt,
                    'details': {'points_used': int(use_amt * 20)} # Approx conversion back
                })
                self.amount_paid += use_amt
                self.amount_remaining = self.total_amount - self.amount_paid
                self.update_payment_display()
                
                # Show success message
                messagebox.showinfo(
                    "Paiement Ajouté", 
                    f"✅ Paiement par fidélité ajouté!\n\n"
                    f"💰 Montant: {use_amt:.3f} TND\n"
                    f"📊 Points utilisés: ~{int(use_amt * 20)} points",
                    parent=self.get_msg_parent()
                )
                
        except Exception as e:
            messagebox.showerror(
                "Erreur Base de Données", 
                f"❌ Impossible de récupérer les points fidélité.\n\n"
                f"Détails de l'erreur:\n{str(e)}\n\n"
                f"💡 Vérifiez que:\n"
                f"   • La base de données est accessible\n"
                f"   • La table 'sales_documents' existe\n"
                f"   • Le client est correctement enregistré",
                parent=self.get_msg_parent()
            )

    def add_traite_payment(self):
        """Logic for Traite (F3). Opens Traite view inside payment modal."""
        if not self.selected_client_data:
             messagebox.showwarning("Client Requis", "Veuillez sélectionner un client pour les traites.", parent=self.get_msg_parent())
             ClientSearchDialog(self.payment_window, callback=self.on_traite_client_selected, payment_type="traite")
             return
        
        # Open Traite View
        self.open_traite_for_client(self.selected_client_data)

    def open_loyalty_management(self):
        """Open specialized loyalty points management window"""
        if not self.selected_client_data:
            messagebox.showwarning("Client Requis", "Veuillez sélectionner un client pour gérer la fidélité.", parent=self.get_msg_parent())
            self.open_client_search()
            return
            
        client_name = self.selected_client_data.get('nom') or self.selected_client_data.get('client_name')
        messagebox.showinfo("Fidélité", f"Gestion des points fidélité pour: {client_name}\n\n"
                                        "Cette fonctionnalité permet de consulter les historiques de points et d'appliquer des remises fidélité.")

    def on_traite_client_selected(self, client_data):
        self.selected_client_data = {'id': client_data[0], 'nom': client_data[2]}
        self.open_traite_for_client(self.selected_client_data)

    def open_traite_for_client(self, client_data):
        # We replace the keypad with the traite view or open as a separate modal
        # For this requirement, we'll open as a modal sub-dialog
        traite_modal = tk.Toplevel(self.payment_window)
        traite_modal.title("Gestion des Traites")
        traite_modal.geometry("900x600")
        traite_modal.configure(bg="white")
        traite_modal.grab_set()
        
        view = TraiteManagementView(traite_modal, 
                                   [client_data.get('id'), '', client_data.get('nom')], 
                                   self.amount_remaining, 
                                   callback=lambda d: self.on_traites_validated(d, traite_modal),
                                   cancel_callback=traite_modal.destroy)
        view.pack(fill="both", expand=True)

    def on_traites_validated(self, data, modal):
        total_traites = sum(t['montant'] for t in data['installments'])
        
        self.payment_transactions.append({
            'method': 'TRAITE',
            'amount': total_traites,
            'details': data
        })
        self.amount_paid += total_traites
        self.amount_remaining = self.total_amount - self.amount_paid
        self.update_payment_display()
        modal.destroy()
        messagebox.showinfo("Traites", f"Paiement par {len(data['installments'])} traites ({total_traites:.3f} TND) ajouté.", parent=self.get_msg_parent())

    def update_payment_display(self):
        """Update the payment screen display with real-time 'A Rendre' logic"""
        # Calculate Remaining
        self.amount_remaining = self.total_amount - self.amount_paid
        
        # Update change label (Purple box) - only if payment modal is open
        if hasattr(self, 'lbl_change'):
            try:
                if self.amount_remaining > 0.001:
                    self.lbl_change.config(text=f"-{self.amount_remaining:.3f}", fg="#feca57")
                elif self.amount_remaining < -0.001:
                    self.lbl_change.config(text=f"{abs(self.amount_remaining):.3f}", fg="#1dd1a1")
                else:
                    self.lbl_change.config(text="0.000", fg="#feca57")
            except Exception:
                pass
        
        # Validation Lock: Only enable if remaining is <= 0
        if hasattr(self, 'btn_complete_payment'):
            if self.amount_remaining <= 0.001:
                self.btn_complete_payment.config(state="normal", bg="#27ae60")
            else:
                self.btn_complete_payment.config(state="disabled", bg="#bdc3c7")
        
        # 1. Update Payment Modal Tree (if it exists)
        if hasattr(self, 'payment_modal_tree') and self.payment_modal_tree.winfo_exists():
            for item in self.payment_modal_tree.get_children():
                self.payment_modal_tree.delete(item)
            
            running_remaining = self.total_amount
            for payment in self.payment_transactions:
                running_val = payment['amount']
                running_remaining -= running_val
                self.payment_modal_tree.insert("", "end", values=(
                    payment['method'],
                    f"{running_val:.3f}",
                    f"{max(0, running_remaining):.3f}"
                ))

        # 2. Sync Main POS screen payment tree
        if hasattr(self, 'payment_tree_main') and self.payment_tree_main.winfo_exists():
            for item in self.payment_tree_main.get_children():
                self.payment_tree_main.delete(item)
            for payment in self.payment_transactions:
                self.payment_tree_main.insert("", "end", values=(
                    payment['method'],
                    f"{payment['amount']:.3f}"
                ))
    
    def cancel_payment(self):
        """Abort the current multi-payment transaction"""
        # Only ask if there are actual payments entered
        if self.payment_transactions:
            if not messagebox.askyesno("Annuler", "Voulez-vous vraiment annuler tous les paiements saisis?", parent=self.get_msg_parent()):
                return
        
        # Reset state
        self.payment_transactions = []
        self.amount_paid = 0
        self.amount_remaining = self.total_amount
        self.selected_client_data = None
        self.in_payment_screen = False
        
        # Robustly close the window
        if hasattr(self, 'payment_window') and self.payment_window is not None:
            try:
                if self.payment_window.winfo_exists():
                    self.payment_window.grab_release()
                    self.payment_window.destroy()
                self.payment_window = None
            except Exception as e:
                print(f"Error closing payment window: {e}")
        
        self.update_payment_display()

    def complete_payment(self):
        """Complete the payment and process the sale"""
        if self.amount_remaining > 0.001:
            messagebox.showwarning("Paiement Incomplet", 
                                 f"Il reste {self.amount_remaining:.3f} TND à payer.", parent=self.get_msg_parent())
            return
        
        # Process the sale
        try:
            # --- BRIDGE INTEGRATION: formalized sales_documents ---
            from database import create_sales_doc, add_sales_line, record_document_payment
            
            client_name = "Passager"
            client_id = 0
            if self.selected_client_data:
                client_name = self.selected_client_data.get('nom') or "Client"
                client_id = self.selected_client_data.get('id') or 0

            # Calculate Sale Totals
            doc_total_ttc = sum(item.get('line_ttc', item['price'] * item['quantity']) for item in self.cart_items)
            doc_total_ht = sum(item.get('line_ht', item['price'] * item['quantity']) for item in self.cart_items)
            doc_total_tva = sum(item.get('line_tva', 0) for item in self.cart_items)
            doc_total_fodec = sum(item.get('line_fodec', 0) for item in self.cart_items)

            # 1. Create the Sale Document
            doc_date = datetime.now().strftime("%Y-%m-%d")
            doc_ref = f"POS-{datetime.now().strftime('%y%m%d%H%M%S')}"
            sales_doc_id = create_sales_doc("ticket", client_name, doc_date, doc_ref, 0)
            
            # Add items to the formalized sale
            for item in self.cart_items:
                ht_p = item.get('ht_unit', item['price'])
                tva_r = item.get('tva_rate', 19.0)
                fodec_r = 1.0 if item.get('fodec', 0) else 0.0
                add_sales_line(sales_doc_id, item.get('barcode', 'REF'), item['name'], 
                               item['quantity'], ht_p, tva_r, 0, fodec_r, item.get('purchase_unit', 0))
            
            # Record Payments
            m_map = {'ESPECE': 'Espèce', 'CHEQUE': 'Chèque', 'CRÉDIT': 'Crédit', 'CREDIT': 'Crédit', 'CARTE': 'Carte'}
            for payment in self.payment_transactions:
                rec_method = m_map.get(payment['method'], 'Espèce')
                record_document_payment(sales_doc_id, "Ticket POS", client_name, payment['amount'], rec_method, doc_date)

            # --- Update Stock & Caisse (Manual SQL) ---
            conn = sqlite3.connect(DB_NAME, timeout=10)
            cursor = conn.cursor()
            
            # Update stock
            for item in self.cart_items:
                cursor.execute("""
                    UPDATE stock 
                    SET quantity = quantity - ? 
                    WHERE (barcode = ? OR product_name = ?)
                """, (item['quantity'], item.get('barcode', ''), item['name']))
            
            # Record first payment in caisse ledger for display
            if self.payment_transactions:
                p = self.payment_transactions[0]
                cursor.execute("""
                    INSERT INTO caisse (date, description, amount, type, client_id, reference)
                    VALUES (?, ?, ?, 'income', ?, ?)
                """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), f"Vente POS {doc_ref}", p['amount'], client_id if client_id > 0 else None, doc_ref))
            
            cursor.execute("UPDATE sales_documents SET status = 'Payé' WHERE id = ?", (sales_doc_id,))
            conn.commit()
            conn.close()
            
            # --- PRINTING ---
            self.print_fiscal_ticket(sales_doc_id)
            
            # --- OPTIONAL LABELS ---
            if messagebox.askyesno("Étiquettes", "Voulez-vous imprimer les étiquettes de ces articles ?", parent=self.get_msg_parent()):
                self.open_labels_for_cart()
            
            # Show success
            messagebox.showinfo("Paiement Réussi", 
                               f"Vente terminée!\nTotal: {doc_total_ttc:.3f} TND\nRendu: {self.change_due:.3f} TND", parent=self.get_msg_parent())

            # Reset UI
            self.reset_cart()
            if hasattr(self, 'payment_window') and self.payment_window:
                self.payment_window.destroy()
                self.payment_window = None
            self.in_payment_screen = False
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la finalisation: {str(e)}", parent=self.get_msg_parent())

    def open_labels_for_cart(self):
        """Open labels generator for current cart items."""
        items = []
        source = self.cart_items if self.cart_items else []
        for item in source:
             items.append({
                 'id': 0,
                 'name': item['name'],
                 'barcode': item.get('barcode', ''),
                 'price': item['price'],
                 'qty': int(item['quantity'])
             })
        
        if not items: return
            
        from stock_labels_gui import StockLabelsWindow
        StockLabelsWindow(self.frame, initial_items=items)
            


    def init_paiement_tab(self):
        # Header for paiement tab
        header_frame = tk.Frame(self.paiement_frame, bg=COLOR_ACCENT, height=60)
        header_frame.pack(fill="x", pady=(0, 10))
        header_frame.pack_propagate(False)
        tk.Label(header_frame, text="GESTION DES PAIEMENTS", font=("Segoe UI", 18, "bold"), 
                 bg=COLOR_ACCENT, fg=COLOR_WHITE).pack(expand=True)
        
        # Main content frame for paiement
        main_content = tk.Frame(self.paiement_frame, bg=COLOR_BACKGROUND)
        main_content.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Left side - Payment form with color
        left_frame = tk.Frame(main_content, bg=COLOR_BACKGROUND)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Form Frame with color
        form_frame = tk.Frame(left_frame, bg=COLOR_WHITE, bd=2, relief="groove", padx=20, pady=20)
        form_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        tk.Label(form_frame, text="NOUVEAU PAIEMENT", font=("Segoe UI", 16, "bold"), 
                 bg=COLOR_WHITE, fg=COLOR_ACCENT).pack(anchor="w", pady=(0, 15))
        
        # Create a grid frame inside the form frame to use grid layout
        grid_frame = tk.Frame(form_frame, bg=COLOR_WHITE)
        grid_frame.pack(fill="x")
        
        # Type of payment
        tk.Label(grid_frame, text="Type:", font=("Segoe UI", 10, "bold"), bg=COLOR_WHITE, fg=COLOR_ACCENT).grid(row=0, column=0, sticky="w", pady=5)
        self.payment_type_var = tk.StringVar(value="fournisseur")
        payment_types = ["fournisseur", "loyer", "autre"]
        type_combo = ttk.Combobox(grid_frame, textvariable=self.payment_type_var, values=payment_types, 
                                  width=28, font=("Segoe UI", 10), state="readonly")
        type_combo.grid(row=0, column=1, pady=5, padx=10, sticky="w")
        
        # Amount
        tk.Label(grid_frame, text="Montant (TND):", font=("Segoe UI", 10, "bold"), bg=COLOR_WHITE, fg=COLOR_ACCENT).grid(row=1, column=0, sticky="w", pady=5)
        self.payment_amount_var = tk.StringVar(self.frame)
        vcmd = (grid_frame.register(self.validate_number), '%P')
        amount_entry = tk.Entry(grid_frame, textvariable=self.payment_amount_var, width=30, font=("Segoe UI", 10),
                                validate="key", validatecommand=vcmd)
        amount_entry.grid(row=1, column=1, pady=5, padx=10, sticky="w")
        
        # Description
        tk.Label(grid_frame, text="Description:", font=("Segoe UI", 10, "bold"), bg=COLOR_WHITE, fg=COLOR_ACCENT).grid(row=2, column=0, sticky="w", pady=5)
        self.payment_desc_var = tk.StringVar(self.frame)
        desc_entry = tk.Entry(grid_frame, textvariable=self.payment_desc_var, width=30, font=("Segoe UI", 10))
        desc_entry.grid(row=2, column=1, pady=5, padx=10, sticky="w")
        
        # Buttons frame (packed, not gridded)
        btn_frame = tk.Frame(form_frame, bg=COLOR_WHITE, height=60)
        btn_frame.pack(fill="x", pady=10)
        btn_frame.pack_propagate(False)
        
        # Make buttons larger
        tk.Button(btn_frame, text="ENREGISTRER PAIEMENT", command=self.record_payment, 
                  bg=COLOR_SUCCESS, fg=COLOR_WHITE, font=("Segoe UI", 14, "bold"), height=2).pack(side="left", padx=5, fill="both", expand=True)
        
        tk.Button(btn_frame, text="EFFACER", command=self.clear_payment_form, 
                  bg="#7f8c8d", fg=COLOR_WHITE, font=("Segoe UI", 14, "bold"), height=2).pack(side="left", padx=5, fill="both", expand=True)
        
        # Right side - Payment history
        right_frame = tk.Frame(main_content, bg=COLOR_BACKGROUND, width=400)
        right_frame.pack(side="right", fill="both", padx=(10, 0))
        
        # Payment history header
        history_header = tk.Frame(right_frame, bg=COLOR_PRIMARY, height=40)
        history_header.pack(fill="x", pady=(0, 10))
        history_header.pack_propagate(False)
        tk.Label(history_header, text="HISTORIQUE DES PAIEMENTS", font=("Segoe UI", 14, "bold"), 
                 bg=COLOR_PRIMARY, fg=COLOR_WHITE).pack(expand=True)
        
        # Payment history frame
        history_frame = tk.Frame(right_frame, bg=COLOR_WHITE, bd=2, relief="groove")
        history_frame.pack(fill="both", expand=True)
        
        # Payment history table
        columns = ("Date", "Type", "Montant", "Description")
        self.payment_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=15)
        for col in columns:
            self.payment_tree.heading(col, text=col)
            self.payment_tree.column(col, width=100)
        
        # Scrollbar for payment history
        scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=self.payment_tree.yview)
        self.payment_tree.configure(yscroll=scrollbar.set)
        
        self.payment_tree.pack(side="left", fill="both", expand=True, padx=10, pady=(0, 10))
        scrollbar.pack(side="right", fill="y")
        
        # Load payment history
        self.load_payment_history()



    def clear_payment_form(self):
        """Clear the payment form fields"""
        self.payment_type_var.set("fournisseur")
        self.payment_amount_var.set("")
        self.payment_desc_var.set("")

    def validate_number(self, value):
        """Validate that the input is a number (including empty string for backspace)"""
        if value == "" or value.isdigit():
            return True
        try:
            float(value)
            return True
        except ValueError:
            return False

    def load_depots(self):
        """Fetch available depots from the database and populate combobox."""
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Phase 6: Safety Lock
            if self.locked_depot_id:
                # If user is bound to a depot, ONLY fetch that one or just force it
                cursor.execute("SELECT name FROM depots WHERE id = ?", (self.locked_depot_id,))
                d_row = cursor.fetchone()
                if d_row:
                    depot_name = d_row[0]
                    self.depot_cb['values'] = [depot_name]
                    self.current_depot_id.set(depot_name)
                    self.depot_cb.configure(state="disabled") # LOCK UI
                    conn.close()
                    return

            cursor.execute("SELECT name FROM depots WHERE status = 'Actif'")
            depots = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            if depots:
                self.depot_cb['values'] = depots
                if self.current_depot_id.get() not in depots:
                    self.current_depot_id.set(depots[0])
            else:
                self.depot_cb['values'] = ["Dépôt Principal"]
                self.current_depot_id.set("Dépôt Principal")
        except Exception as e:
            print(f"Error loading depots: {e}")
            self.depot_cb['values'] = ["Dépôt Principal"]
            self.current_depot_id.set("Dépôt Principal")

    def connect_db(self):
        from database import get_db_connection
        return get_db_connection()

    def search_product_by_barcode(self):
        """Robust Smart Search: Tries Scale Barcode -> Exact Barcode -> Partial Match"""
        raw_input = self.barcode_var.get().strip()
        if not raw_input:
            return

        # --- ⚖️ SMART SCALE DETECTOR (Balance Électrique) ---
        # Pattern: PP IIIII WWWWW C
        # P = Prefix (20 to 29), I = Internal PLU, W = Weight (grams), C = Checksum
        forced_qty = None
        query_val = raw_input

        if len(raw_input) == 13 and raw_input[:2] in ['20', '21', '22', '23', '24', '25', '26', '27', '28', '29']:
            plu_segment = raw_input[2:7] # Often digits 3 to 7
            weight_segment = raw_input[7:12] # Often digits 8 to 12
            
            try:
                # Try to find a product with the extracted PLU
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT product_name, barcode, price, quantity, tva_rate, fodec, is_price_ht, purchase_price
                    FROM stock 
                    WHERE barcode = ? OR barcode = ?
                """, (plu_segment, plu_segment.lstrip('0'))) # Match '00123' or '123'
                product = cursor.fetchone()
                conn.close()

                if product:
                    # Found as a scaled item!
                    query_val = product[1] # Set query to the actual barcode found
                    forced_qty = float(weight_segment) / 1000.0 # Grams to Kg
                    # We will continue with the 'product' already fetched
                else:
                    # Not found as PLU, maybe it's a standard barcode that happens to start with 20?
                    # We fall through to standard search
                    pass
            except:
                pass

        # Support Multiplier Syntax: Qty*Barcode (e.g., 5*123456)
        if '*' in query_val and forced_qty is None:
            parts = query_val.split('*', 1)
            try:
                forced_qty = float(parts[0].replace(',', '.'))
                query_val = parts[1]
            except:
                pass
        
        try:
            # If we already found the product during scale detection, we skip the search
            if 'product' not in locals() or not product:
                conn = self.connect_db()
                cursor = conn.cursor()
                
                # 1. Exact Barcode Match
                cursor.execute("""
                    SELECT product_name, barcode, price, quantity, tva_rate, fodec, is_price_ht, purchase_price
                    FROM stock 
                    WHERE barcode = ?
                """, (query_val,))
                product = cursor.fetchone()
                
                # 2. If not found, try partial barcode or name match
                if not product:
                    cursor.execute("""
                        SELECT product_name, barcode, price, quantity, tva_rate, fodec, is_price_ht, purchase_price
                        FROM stock 
                        WHERE barcode LIKE ? OR product_name LIKE ?
                    """, (f"%{query_val}%", f"%{query_val}%"))
                    results = cursor.fetchall()
                    
                    if not results:
                        conn.close()
                        messagebox.showinfo("Introuvable", f"Aucun produit trouvé pour '{query_val}'", parent=self.get_msg_parent())
                        self.barcode_var.set("")
                        self.barcode_ent.focus_set()
                        return
                    
                    if len(results) > 1:
                        conn.close()
                        formatted_results = [(r[0], r[1], r[2], r[3]) for r in results]
                        self.show_product_selection_dialog(formatted_results)
                        self.barcode_var.set("") 
                        return
                    else:
                        product = results[0]

                conn.close()
            
            # 3. Process the found product
            if product:
                self.current_product = {
                    'name': product[0],
                    'barcode': product[1],
                    'price': product[2],
                    'stock': product[3],
                    'tva_rate': product[4] if (len(product) > 4 and product[4] is not None) else 19.0,
                    'fodec': product[5] if (len(product) > 5 and product[5] is not None) else 0.0,
                    'is_price_ht': product[6] if (len(product) > 6 and product[6] is not None) else 1,
                    'purchase_price': product[7] if (len(product) > 7 and product[7] is not None) else 0.0
                }

                self.display_product_info()
                
                # Auto-add to cart logic
                try:
                    target_qty = 1.0
                    if forced_qty is not None:
                        target_qty = forced_qty
                    else:
                        qty_str = self.qty_display_var.get().replace(',', '.')
                        if qty_str and float(qty_str) != 1.0:
                             target_qty = float(qty_str)
                    
                    orig_display = self.qty_display_var.get()
                    self.qty_display_var.set(str(target_qty))
                    self.add_to_cart()
                    self.qty_display_var.set(orig_display)
                except Exception as e:
                    print(f"Error in auto-add: {e}")
                    self.add_to_cart()
                
                self.barcode_var.set("")
                self.barcode_ent.focus_set()

        except sqlite3.Error as e:
            print(f"DATABASE ERROR in search_product_by_barcode: {e}")
            messagebox.showerror("Erreur Base de Données", f"Impossible d'accéder au stock: {e}", parent=self.get_msg_parent())
            self.barcode_var.set("")
        except Exception as e:
            print(f"GENERAL ERROR: {e}")
            self.barcode_var.set("")


    def search_product_by_name(self):
        name = self.barcode_var.get().strip() # Use the barcode field for search too
        if not name:
            messagebox.showwarning("Recherche", "Veuillez entrer un nom ou code barre dans le champ de saisie.", parent=self.get_msg_parent())
            return
            
        conn = self.connect_db()
        cursor = conn.cursor()
        
        # Search by product name
        cursor.execute("""
            SELECT product_name, barcode, price, quantity, purchase_price, tva_rate, fodec, is_price_ht
            FROM stock 
            WHERE product_name LIKE ?
        """, (f"%{name}%",))
        
        products = cursor.fetchall()
        conn.close()
        
        if products:
            if len(products) == 1:
                # Only one product found
                product = products[0]
                self.current_product = {
                    'name': product[0],
                    'barcode': product[1],
                    'price': product[2],
                    'stock': product[3],
                    'purchase_price': product[4] if len(product) > 4 else 0,
                    'tva_rate': product[5] if len(product) > 5 else 19.0,
                    'fodec': product[6] if len(product) > 6 else 0,
                    'is_price_ht': product[7] if len(product) > 7 else 1
                }
                self.display_product_info()
                self.add_to_cart_btn.config(state="normal")
                # Fill barcode field
                self.barcode_var.set(product[1])
                
                # Reset quantity state
                self.qty_display_var.set("1")
                self.is_new_entry = True
                self.operation = None
                
                # Focus on calculator for quantity input
                self.master.focus()
            else:
                # Multiple products found - show custom selection dialog
                self.show_product_selection_dialog(products)
        else:
            messagebox.showerror("Produit Introuvable", "Aucun produit trouvé avec ce nom.", parent=self.get_msg_parent())
            self.clear_product_info()

    def show_product_selection_dialog(self, products_data):
        """Show a custom dialog to select a product for VENTE."""
        
        # Create list of (name, barcode, price, stock, purchase_price, tva, fodec, is_ht)
        products = [(p[0], p[1], f"{p[2]:.2f} TND", p[3], p[4], 
                     p[5] if len(p)>5 else 19.0, p[6] if len(p)>6 else 0, p[7] if len(p)>7 else 1) for p in products_data]
        
        dialog_handler = CustomSelectionDialog(self.master, products, is_return=False)
        selected_product_raw = dialog_handler.selected_product

        if selected_product_raw:
            # selected_product_raw is (Name, Barcode, Price, Stock)
            self.current_product = {
                'name': selected_product_raw[0],
                'barcode': selected_product_raw[1],
                'price': float(selected_product_raw[2].split()[0]), # Extract number from "X.XX TND"
                'stock': int(selected_product_raw[3]),
                'purchase_price': selected_product_raw[4] if len(selected_product_raw) > 4 else 0,
                'tva_rate': selected_product_raw[5] if len(selected_product_raw) > 5 else 19.0,
                'fodec': selected_product_raw[6] if len(selected_product_raw) > 6 else 0,
                'is_price_ht': selected_product_raw[7] if len(selected_product_raw) > 7 else 1
            }
            self.display_product_info()
            self.add_to_cart_btn.config(state="normal")
            self.barcode_var.set(selected_product_raw[1])
            self.qty_display_var.set("1")
            self.is_new_entry = True
            self.master.focus()
            
        else:
             self.clear_product_info()
             
    def display_product_info(self):
        if self.current_product:
            self.product_name_var.set(self.current_product['name'])
            # Ensure price shows clearly
            price_text = f"{self.current_product['price']:.3f}"
            self.product_price_var.set(f"{price_text} TND")
            self.product_stock_var.set(str(self.current_product['stock']))
            self.product_code_var.set(self.current_product['barcode'])
            
            # Update new UI banner with Name, Price and Stock
            if hasattr(self, 'lbl_banner_product'):
                banner_text = f"{self.current_product['name']} - {price_text} TND ( Stock: {int(self.current_product['stock'])} )"
                self.lbl_banner_product.config(text=banner_text)
            
            # Update small label below cart
            if hasattr(self, 'scanned_product_label'):
                self.scanned_product_label.config(text=f"Dernier article: {self.current_product['name']} - {price_text} TND")

    def clear_product_info(self):
        self.current_product = None
        self.product_name_var.set("")
        self.product_price_var.set("")
        self.product_stock_var.set("")
        self.product_code_var.set("")
        self.add_to_cart_btn.config(state="disabled")
        self.qty_display_var.set("1")
        self.is_new_entry = True
        self.operation = None
        self.first_number = 0

    def calculator_button_pressed(self, button_text):
        current_value = self.qty_display_var.get()
        
        if button_text.isdigit():
            # Digit pressed
            if self.is_new_entry or current_value == "1" or current_value == "0":
                self.qty_display_var.set(button_text)
                self.is_new_entry = False
            else:
                self.qty_display_var.set(current_value + button_text)
        
        elif button_text == '.':
            # Decimal point pressed
            if self.is_new_entry or self.operation:
                self.qty_display_var.set("0.")
                self.is_new_entry = False
            elif '.' not in current_value:
                self.qty_display_var.set(current_value + ".")
        
        elif button_text == 'C':
            # Clear calculator, reset state
            self.qty_display_var.set("1")
            self.is_new_entry = True
            self.operation = None
            self.first_number = 0
            
        elif button_text == '⌫':
            # Backspace
            if self.is_new_entry:
                return
            if len(current_value) > 1 and current_value != "1":
                new_value = current_value[:-1]
                self.qty_display_var.set(new_value if new_value and new_value != '0' else "1")
                self.is_new_entry = (self.qty_display_var.get() == "1")
            else:
                self.qty_display_var.set("1")
                self.is_new_entry = True
                
        elif button_text == '*':
            # Multiplication (Store first number and prepare for the second)
            try:
                self.first_number = float(current_value)
                self.operation = '*'
                self.is_new_entry = True
            except ValueError:
                messagebox.showerror("Erreur", "Valeur invalide pour la multiplication.", parent=self.get_msg_parent())
                self.qty_display_var.set("1")
                self.is_new_entry = True
            
        elif button_text == 'Ent':
            # Enter - Process the quantity or the calculation
            if self.operation == '*':
                try:
                    second_number = float(current_value)
                    result = self.first_number * second_number
                    self.qty_display_var.set(str(round(result, 2)))
                    self.operation = None
                    self.first_number = 0
                    self.is_new_entry = True
                    # If calculation is done, automatically add to cart
                    self.add_to_cart()
                except ValueError:
                    messagebox.showerror("Erreur", "Calcul invalide.", parent=self.get_msg_parent())
                    self.qty_display_var.set("1")
                    self.is_new_entry = True
            else:
                # If no operation, just add current quantity to cart
                self.add_to_cart()
        
    def add_to_cart(self):
        if not self.current_product:
            messagebox.showwarning("Aucun Produit", "Veuillez d'abord sélectionner un produit.", parent=self.get_msg_parent())
            return
            
        try:
            # Ensure quantity is parsed correctly
            qty_str = self.qty_display_var.get().replace(',', '.')
            quantity = float(qty_str)
            if quantity <= 0:
                messagebox.showerror("Erreur", "La quantité doit être supérieure à 0.", parent=self.get_msg_parent())
                return
                
            # Real-time Stock Check
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT quantity FROM stock WHERE barcode = ?", (self.current_product['barcode'],))
            res = cursor.fetchone()
            conn.close()
            
            stock_available = res[0] if res else 0
            if quantity > stock_available:
                messagebox.showerror("Stock Insuffisant", 
                                     f"Produit: {self.current_product['name']}\nStock disponible: {stock_available}", parent=self.get_msg_parent())
                return
                
            # Check if product already in cart
            found = False
            for i, item in enumerate(self.cart_items):
                if item['barcode'] == self.current_product['barcode']:
                    # Business Rule: Duplicate scan -> Increment Qté by 1
                    # Note: If they used a multiplier, quantity is already > 1
                    add_qty = quantity
                    new_qty = item['quantity'] + add_qty
                    
                    if new_qty > stock_available:
                        messagebox.showerror("Stock Insuffisant", 
                                             f"Quantité totale demandée dépasse le stock disponible: {stock_available}", parent=self.get_msg_parent())
                        return
                    
                    self.cart_items[i]['quantity'] = new_qty
                    found = True
                    break
            
            if not found:
                # Add new item to cart
                self.cart_items.insert(0, { # Add to top
                    'name': self.current_product['name'],
                    'barcode': self.current_product['barcode'],
                    'price': self.current_product['price'], 
                    'purchase_unit': self.current_product.get('purchase_price', 0),
                    'quantity': quantity,
                    'tva_rate': self.current_product.get('tva_rate', 19.0),
                    'fodec': self.current_product.get('fodec', 0),
                    'is_price_ht': self.current_product.get('is_price_ht', 1)
                })
            
            self.update_cart_display()
            # Reset quantity state
            self.qty_display_var.set("1")
            self.is_new_entry = True
            self.operation = None
            
        except ValueError:
            messagebox.showerror("Erreur", "Veuillez entrer une quantité valide.", parent=self.get_msg_parent())


    def get_msg_parent(self):
        """Returns the appropriate parent for messageboxes (modal or main frame)"""
        if hasattr(self, 'payment_window') and self.payment_window.winfo_exists():
            return self.payment_window
        return self.frame

    def bind_shortcuts(self):
        """Map keyboard shortcuts for high-speed use"""
        parent = self.frame.winfo_toplevel()
        parent.bind("<F11>", lambda e: self.espece_payment())
        parent.bind("<F12>", lambda e: self.toggle_payment_view()) # Multi-payment trigger
        parent.bind("<F8>", lambda e: self.show_packs_dialog())
        parent.bind("<Control-o>", lambda e: self.show_historique_menu())
        parent.bind("<Control-O>", lambda e: self.show_historique_menu())
        # Escape to cancel/close
        parent.bind("<Escape>", lambda e: self.clear_product_info())
        # Cart management
        parent.bind("<Delete>", self.remove_from_cart)
        parent.bind("<Control-Delete>", lambda e: self.clear_cart())

    def suspend_current_sale(self):
        """Put current cart on hold"""
        if not self.cart_items:
            messagebox.showwarning("Attente", "Panier vide.", parent=self.get_msg_parent())
            return
            
        sale_data = {
            'items': list(self.cart_items),
            'payments': list(self.payment_transactions),
            'amount_paid': self.amount_paid,
            'time': datetime.now().strftime("%H:%M:%S")
        }
        self.suspended_sales.append(sale_data)
        
        # Clear UI
        self.cart_items = []
        self.payment_transactions = []
        self.amount_paid = 0
        self.amount_remaining = 0
        self.update_cart_display()
        self.update_suspended_badge()
        messagebox.showinfo("En attente", f"Vente mise en attente. ({len(self.suspended_sales)})", parent=self.get_msg_parent())

    def resume_sale(self, index):
        """Restore a suspended sale"""
        if 0 <= index < len(self.suspended_sales):
            if self.cart_items:
                 if not messagebox.askyesno("Etes-vous sûr?", "Écraser le panier actuel?"):
                     return

            sale = self.suspended_sales.pop(index)
            self.cart_items = sale['items']
            self.payment_transactions = sale['payments']
            self.amount_paid = sale['amount_paid']
            
            self.update_cart_display()
            self.update_suspended_badge()
            
            # Repopulate payment tree if items were there
            if hasattr(self, 'payment_tree_main'):
                self.payment_tree_main.delete(*self.payment_tree_main.get_children())
                for p in self.payment_transactions:
                    self.payment_tree_main.insert("", "end", values=(p['method'], f"{p['amount']:.3f}"))

    def update_suspended_badge(self):
        if hasattr(self, 'suspended_badge'):
            self.suspended_badge.config(text=str(len(self.suspended_sales)))

    def show_suspended_sales_modal(self):
        """Modal to pick a sale to resume"""
        if not self.suspended_sales:
            messagebox.showinfo("Attente", "Aucune vente en attente.", parent=self.get_msg_parent())
            return
            
        try:
            modal = tk.Toplevel(self.frame)
            modal.title("Ventes en Attente")
            modal.geometry("400x350")
            modal.transient(self.frame.winfo_toplevel())
            modal.attributes("-topmost", True)
            modal.grab_set()
        except Exception as e:
            print(f"Error opening suspended sales modal: {e}")
            return
        
        tk.Label(modal, text="Sélectionnez une vente à reprendre", font=("Segoe UI", 10, "bold"), pady=10).pack()
        
        listbox = tk.Listbox(modal, font=("Segoe UI", 10))
        listbox.pack(fill="both", expand=True, padx=10, pady=5)
        
        for i, sale in enumerate(self.suspended_sales):
            total = sum(item['price'] * item['quantity'] for item in sale['items'])
            listbox.insert("end", f"Vente {i+1} - {sale['time']} - {total:.3f} TND ({len(sale['items'])} art.)")
            
        def select():
            idx = listbox.curselection()
            if idx:
                self.resume_sale(idx[0])
                modal.destroy()
        
        tk.Button(modal, text="Reprendre", bg="#2ecc71", fg="white", font=("Segoe UI", 10, "bold"), command=select, pady=5).pack(fill="x", padx=10, pady=10)

    def finalize_sale_shortcut(self):
        """Open the cash drawer (tiroir caisse électrique)."""
        try:
            from print_fiscal import open_cash_drawer
            open_cash_drawer()
        except Exception as e:
            print(f"Cash drawer error: {e}")

    def test_print_ticket(self):
        """Send a test ticket to the printer (or open in browser) + test the drawer."""
        try:
            from print_fiscal import print_fiscal_ticket, open_cash_drawer
            dummy_cart = [
                {'name': 'ARTICLE TEST 1', 'barcode': '0000001', 'quantity': 2, 'price': 5.500,
                 'line_ht': 9.244, 'line_tva': 1.756, 'line_fodec': 0, 'ht_unit': 4.622, 'tva_rate': 19.0},
                {'name': 'ARTICLE TEST 2', 'barcode': '0000002', 'quantity': 1, 'price': 12.000,
                 'line_ht': 10.084, 'line_tva': 1.916, 'line_fodec': 0, 'ht_unit': 10.084, 'tva_rate': 19.0},
            ]
            print_fiscal_ticket(
                sale_ref='TEST-000000',
                cart_items=dummy_cart,
                total_amount=23.000,
                payment_method='ESPECE',
                change_due=2.000,
            )
            # Also test cash drawer
            open_cash_drawer()
        except Exception as e:
            messagebox.showerror("Erreur Test", f"Erreur imprimante:\n{e}", parent=self.get_msg_parent())

    def print_thermal_receipt(self):
        """Generate high-speed thermal print layout (Proforma) in background"""
        if not self.cart_items:
            messagebox.showwarning("Impression", "Le panier est vide.", parent=self.get_msg_parent())
            return
            
        def run_printing():
            try:
                from print_fiscal import print_fiscal_ticket
                # Calculate total for proforma
                total_amount = sum(item.get('line_ttc', item['price'] * item['quantity']) for item in self.cart_items)
                
                # Use direct mode for high-speed silent printing
                print_fiscal_ticket(
                    sale_ref="PROFORMA",
                    cart_items=self.cart_items,
                    total_amount=total_amount,
                    payment_method="PROFORMA",
                    change_due=0,
                    mode="direct",
                    client_info=self.selected_client_data
                )
            except Exception as e:
                print(f"Background Printing Error: {e}")
        
        # Run in a daemon thread so it doesn't block the UI
        import threading
        threading.Thread(target=run_printing, daemon=True).start()
        messagebox.showinfo("Impression", "Impression en cours...", parent=self.get_msg_parent())

    def open_loyalty_management(self):
        """Open loyalty rewards modal"""
        from loyalty_management_view import LoyaltyManagementView
        # Assuming we need a popup
        popup = tk.Toplevel(self.frame)
        popup.title("Fidélité / Cadeaux")
        popup.geometry("800x500")
        view = LoyaltyManagementView(popup)
        view.pack(fill="both", expand=True)

    def apply_remise_montant(self):
        """Apply a flat amount discount (R.Mnt -). Tax-aware."""
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("Remise", "Veuillez sélectionner une ligne.", parent=self.get_msg_parent())
            return

        idx = self.cart_tree.index(selected[0])
        item = self.cart_items[idx]
        ttc_l = item.get('line_ttc', item['price'] * item['quantity'])

        amt = simpledialog.askfloat("Remise (TND)", f"Montant à déduire du total TTC ({ttc_l:.3f}):", parent=self.frame)
        if amt is not None:
            if amt >= ttc_l:
                 messagebox.showerror("Erreur", "Remise excessive.", parent=self.get_msg_parent())
                 return
            
            # New Line TTC -> New Unit Price (preserved as raw price)
            new_line_ttc = ttc_l - amt
            item['price'] = round(new_line_ttc / item['quantity'], 3)
            # update_cart_display will re-derive HT/TVA from this new price
            self.update_cart_display()

    def apply_remise_percent(self):
        """Apply percentage discount (R.Pr %). Tax-aware."""
        selected = self.cart_tree.selection()
        pct = simpledialog.askfloat("Remise %", "Pourcentage de remise (%):", parent=self.frame)
        if pct is None: return
        
        targets = selected if selected else self.cart_tree.get_children()
        for sel in targets:
            idx = self.cart_tree.index(sel)
            item = self.cart_items[idx]
            item['price'] = round(item['price'] * (1 - pct/100), 3)

        self.update_cart_display()

    def apply_global_remise(self):
        """Apply discount to entire cart using premium DiscountDialog"""
        if not self.cart_items:
            messagebox.showwarning("Vente Vide", "Veuillez ajouter des produits avant d'appliquer une remise.", parent=self.frame)
            return

        current_total = sum(item['price'] * item.get('quantity', 1) for item in self.cart_items)

        def on_discount_applied(amt):
            if amt <= 0: return
            
            # Calculate equivalent percentage to distribute across items
            pct = (amt / current_total) * 100
            
            for item in self.cart_items:
                # Reduce unit price proportionally
                item['price'] = round(item['price'] * (1 - pct/100), 3)
                
            self.update_cart_display()
            messagebox.showinfo("Remise Appliquée", f"Une remise de {amt:.3f} TND ({pct:.1f}%) a été appliquée sur tous les articles.", parent=self.frame)

        DiscountDialog(self.frame, current_total, on_discount_applied)

    def modify_price_manually(self):
        """Update P.U_TTC (M.Prix). Triggers margin tracking relative to PUMP."""
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("Modification", "Sélectionnez un article.", parent=self.get_msg_parent())
            return
            
        idx = self.cart_tree.index(selected[0])
        item = self.cart_items[idx]
        
        new_price = simpledialog.askfloat("Nouveau Prix", f"Prix Unitaire TTC (Actuel: {item['price']:.3f}):", parent=self.frame)
        if new_price is not None:
            # Track margin diff if cost (PUMP) is available
            # We'll log this in activity logs or a specific table if requested
            self.cart_items[idx]['price'] = round(new_price, 3)
            self.update_cart_display()
            
            # Logging margin tracking logic (placeholder for PUMP diff)
            # log_margin_change(item['barcode'], item['price'], new_price)

    def show_packs_dialog(self):
        """Logic for Packs (F8). Checks availability of every component in Depot."""
        depot = self.current_depot_id.get()
        try:
            modal = tk.Toplevel(self.frame)
            modal.title(f"Choix des Packs - {depot}")
            modal.geometry("500x400")
            modal.transient(self.frame.winfo_toplevel())
            modal.attributes("-topmost", True)
            modal.grab_set()
        except Exception as e:
            print(f"Error opening packs dialog: {e}")
            return
        
        tk.Label(modal, text="SÉLECTION DE PACKS", font=("Segoe UI", 12, "bold"), pady=10).pack()
        
        container = tk.Frame(modal)
        container.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Load Packs from DB
        conn = self.connect_db()
        cursor = conn.cursor()
        
        # We assume products with specific category 'Pack' or similar
        # For this requirement, let's fetch products and their components
        cursor.execute("""
            SELECT s.product_name, s.barcode, s.price 
            FROM stock s 
            WHERE s.category = 'Pack'
        """)
        packs = cursor.fetchall()
        
        if not packs:
            tk.Label(container, text="Aucun pack configuré.", fg="gray").pack()
        
        for name, barcode, price in packs:
            # Check components availability
            cursor.execute("""
                SELECT c.product_name, pc.quantity, c.quantity as stock_qty
                FROM product_components pc
                JOIN stock c ON pc.component_barcode = c.barcode
                WHERE pc.pack_barcode = ?
            """, (barcode,))
            components = cursor.fetchall()
            
            can_sell = True
            missing_info = []
            for c_name, req_qty, stock_qty in components:
                if stock_qty < req_qty:
                    can_sell = False
                    missing_info.append(f"{c_name} ({int(stock_qty)}/{int(req_qty)})")
            
            state = "normal" if can_sell else "disabled"
            color = "#27ae60" if can_sell else "#bdc3c7"
            text = f"{name} ({price:.3f} TND)"
            if not can_sell:
                text += f" - RUPTURE ({', '.join(missing_info)})"
            
            btn = tk.Button(container, text=text, bg=color, fg="white", font=("Segoe UI", 9, "bold"), 
                            state=state, pady=8, command=lambda b=barcode: self.add_pack_to_cart(b, modal))
            btn.pack(fill="x", pady=2)
            
        conn.close()

    def add_pack_to_cart(self, barcode, modal):
        self.barcode_var.set(barcode)
        self.search_product_by_barcode()
        modal.destroy()
        selected = self.cart_tree.selection()
        if not selected:
            return
            
        # Remove selected item from cart
        for item in selected:
            index = self.cart_tree.index(item)
            if 0 <= index < len(self.cart_items):
                self.cart_items.pop(index)
        
        self.update_cart_display()

    def remove_from_cart(self, event=None):
        """Remove selected item from cart with confirmation"""
        selection = self.cart_tree.selection()
        if selection:
            idx = self.cart_tree.index(selection[0])
            if 0 <= idx < len(self.cart_items):
                item_name = self.cart_items[idx]['name']
                if not messagebox.askyesno("Supprimer", f"Voulez-vous supprimer l'article '{item_name}' du panier ?", parent=self.get_msg_parent()):
                    return
                    
                self.cart_items.pop(idx)
                self.update_cart_display()

    def clear_cart(self, force=False):
        if not self.cart_items:
            # Still clear client data if it exists
            self.selected_client_data = None
            if hasattr(self, 'lbl_client_name'):
                self.lbl_client_name.config(text="👤 Passager")
            return
            
        if not force:
            confirm = messagebox.askyesno("Vider Panier", "Voulez-vous vraiment vider le panier?", parent=self.get_msg_parent())
            if not confirm:
                return

        self.cart_items = []
        self.amount_paid = 0
        self.amount_remaining = 0
        self.selected_client_data = None
        self.payment_transactions = []
        
        if hasattr(self, 'lbl_client_name'):
            self.lbl_client_name.config(text="👤 Passager")
            
        self.update_cart_display()
        self.clear_product_info()
        if hasattr(self, 'lbl_rendre'):
            self.lbl_rendre.config(text="0,000")

    def process_payment(self, payment_method, received_amount=None):
        if self.lock_cart: return
        if not self.cart_items:
            messagebox.showwarning("Panier Vide", "Le panier est vide.", parent=self.get_msg_parent())
            return
            
        # Zero Price Check
        zero_items = [i['name'] for i in self.cart_items if i['price'] <= 0]
        if zero_items:
            # Note: We should highlight red here (not implemented yet in treeview)
            messagebox.showerror("Prix Invalide", f"Articles avec prix à 0:\n" + "\n".join(zero_items), parent=self.get_msg_parent())
            return

        # Transaction Lock
        self.lock_cart = True
        
        total = sum(item['price'] * item['quantity'] for item in self.cart_items)
        depot = self.current_depot_id.get()
        
        # Update stock in database
        conn = self.connect_db()
        cursor = conn.cursor()
        
        try:
            # 1. Get Depot ID
            cursor.execute("SELECT id FROM depots WHERE name = ?", (depot,))
            depot_row = cursor.fetchone()
            depot_id = depot_row[0] if depot_row else None

            # 1. Create a unique reference for the ticket
            ticket_ref = f"TICK-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            sale_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # 2. Insert into sales_documents (The Header)
            cursor.execute("""
                INSERT INTO sales_documents (doc_type, reference, date, status, total_ttc, mode_reglement, created_by, terminal_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, ("ticket", ticket_ref, sale_date, "Validé", total, payment_method, "CAISSE", self.terminal_id))
            doc_id = cursor.lastrowid

            for item in self.cart_items:
                # 3. Insert into sales_lines (FREEZING THE PRICE AND COST)
                cursor.execute("""
                    INSERT INTO sales_lines (doc_id, product_ref, designation, quantity, price_unit, purchase_unit, total_line)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (doc_id, item['barcode'], item['name'], item['quantity'], item['price'], item.get('purchase_unit', 0), item['price'] * item['quantity']))

                # CHECK IF ITEM IS A PACK
                cursor.execute("SELECT component_barcode, quantity FROM product_components WHERE pack_barcode = ?", (item['barcode'],))
                pack_comps = cursor.fetchall()
                
                if pack_comps:
                    # IT IS A PACK: Deduct Components
                    for comp_barcode, comp_qty in pack_comps:
                        deduct_qty = item['quantity'] * comp_qty
                        
                        # 1. Global Stock
                        cursor.execute("UPDATE stock SET quantity = quantity - ? WHERE barcode = ?", (deduct_qty, comp_barcode))
                        
                        # 2. Depot Stock
                        if depot_id:
                            cursor.execute("""
                                INSERT INTO stock_depots (product_barcode, depot_id, quantity)
                                VALUES (?, ?, -?)
                                ON CONFLICT(product_barcode, depot_id) 
                                DO UPDATE SET quantity = quantity - EXCLUDED.quantity
                            """, (comp_barcode, depot_id, deduct_qty))
                else:
                    # IT IS A STANDARD PRODUCT
                    # Global Stock Deduction
                    cursor.execute("""
                        UPDATE stock 
                        SET quantity = quantity - ? 
                        WHERE (barcode = ? OR product_name = ?)
                    """, (item['quantity'], item['barcode'], item['name']))
                    
                    # Depot-Specific Stock Deduction
                    if depot_id:
                        cursor.execute("""
                            INSERT INTO stock_depots (product_barcode, depot_id, quantity)
                            VALUES (?, ?, -?)
                            ON CONFLICT(product_barcode, depot_id) 
                            DO UPDATE SET quantity = quantity - EXCLUDED.quantity
                        """, (item['barcode'], depot_id, item['quantity']))
            
            # Record sale in sales table (legacy compatibility)
            for item in self.cart_items:
                cursor.execute("""
                    INSERT INTO sales (product_barcode, quantity, sale_date, terminal_id)
                    VALUES (?, ?, ?, ?)
                """, (item['barcode'], item['quantity'], sale_date, self.terminal_id))
            
            # Record transaction (with Depot tag and Terminal ID)
            cursor.execute("""
                INSERT INTO caisse (date, description, amount, type, terminal_id, status)
                VALUES (?, ?, ?, 'income', ?, 'Validé')
            """, (sale_date, 
                  f"Vente {ticket_ref} [{depot}] ({payment_method.capitalize()}) - {len(self.cart_items)} produits", 
                  total, self.terminal_id))
            
            conn.commit()
            log_activity("Vente Réalisée", f"Vente {ticket_ref} de {total:.3f} TND via {payment_method} depuis {depot} (Terminal: {self.terminal_id}).")
            
            # Show success inline (no popup to avoid losing focus)
            change_due = 0
            if payment_method == "cash" and received_amount is not None:
                change_due = max(0, received_amount - total)
                if hasattr(self, 'lbl_rendre'):
                    self.lbl_rendre.config(text=f"{change_due:.3f}", fg="#1dd1a1")
            
            # Flash a success banner instead of a blocking dialog
            if hasattr(self, 'lbl_banner_product'):
                banner_msg = f"✅ Vente réussie! {total:.3f} TND"
                if change_due > 0:
                    banner_msg += f"  |  À rendre: {change_due:.3f} TND"
                self.lbl_banner_product.config(text=banner_msg, fg="#1dd1a1")
                # Reset after 3 seconds
                self.frame.after(3000, lambda: self.lbl_banner_product.config(text="", fg="white") if hasattr(self, 'lbl_banner_product') else None)

            # Reset UI after successful transaction
            self.cart_items = []
            self.payment_transactions = []
            self.amount_paid = 0
            self.amount_remaining = 0
            self.selected_client_data = None
            self.update_cart_display()
            # Only update payment modal display if it's still open
            if hasattr(self, 'payment_window'):
                try:
                    if self.payment_window.winfo_exists():
                        self.update_payment_display()
                except Exception:
                    pass
            self.clear_product_info()
            self.barcode_var.set("")
            
            # Close payment window after success
            if hasattr(self, 'payment_window') and self.payment_window.winfo_exists():
                self.payment_window.destroy()
            
            # Reset the main "A Rendre" label
            if hasattr(self, 'lbl_rendre'):
                self.lbl_rendre.config(text="0,000", fg="#feca57")
            
        except Exception as e:
            if conn: conn.rollback()
            messagebox.showerror("Erreur", f"Erreur lors du paiement: {str(e)}", parent=self.get_msg_parent())
            
        finally:
            self.lock_cart = False
            if conn: conn.close()


    def record_payment(self):
        """Record a new payment in the database"""
        payment_type = self.payment_type_var.get()
        amount = self.payment_amount_var.get()
        description = self.payment_desc_var.get()
        
        if not amount:
            amount = "0"
            # messagebox.showerror("Erreur", "Montant est obligatoire.", parent=self.get_msg_parent())
            # return
            
        try:
            amount = float(amount)
            if amount <= 0:
                messagebox.showerror("Erreur", "Le montant doit être supérieur à 0.", parent=self.get_msg_parent())
                return
                
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Record payment as expense (deduct from caisse)
            cursor.execute("""
                INSERT INTO caisse (date, description, amount, type)
                VALUES (?, ?, ?, 'expense')
            """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 
                  f"{payment_type.capitalize()} - {description}", -amount))
            
            conn.commit()
            conn.close()
            
            # Show success message
            messagebox.showinfo("Succès", f"Paiement de {amount:.2f} TND enregistré avec succès!", parent=self.get_msg_parent())
            self.clear_payment_form()
            self.load_payment_history()
            
        except ValueError:
            messagebox.showerror("Erreur", "Veuillez entrer un montant valide.", parent=self.get_msg_parent())
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {str(e)}", parent=self.get_msg_parent())

    def load_payment_history(self):
        """Load payment history from database"""
        # Clear existing data
        for item in self.payment_tree.get_children():
            self.payment_tree.delete(item)
            
        conn = self.connect_db()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT date, description, amount 
                FROM caisse 
                WHERE type = 'expense'
                ORDER BY date DESC
                LIMIT 50
            """)
            
            payments = cursor.fetchall()
            
            for payment in payments:
                date, description, amount = payment
                
                # Parse description to extract type
                parts = description.split(" - ")
                if len(parts) >= 1:
                    payment_type = parts[0].lower()
                    desc = " - ".join(parts[1:]) if len(parts) > 1 else description
                else:
                    payment_type = "autre"
                    desc = description
                
                self.payment_tree.insert("", "end", values=(
                    date, 
                    payment_type.capitalize(), 
                    f"{-amount:.2f} TND", 
                    desc
                ))
                
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du chargement de l'historique: {str(e)}", parent=self.get_msg_parent())
            
        finally:
            conn.close()
