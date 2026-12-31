import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from database import DB_NAME, get_db_connection
from table_styling import apply_global_style, apply_zebra_tags
try:
    from caisse import ClientSearchDialog, SodexoDialog
except Exception:
    ClientSearchDialog = None
    SodexoDialog = None

def build_payment_screen(self):
    """Build the payment screen UI matching TICTAAC design"""
    # Main container
    main_container = tk.Frame(self.payment_window, bg="white")
    main_container.pack(fill="both", expand=True)
    
    apply_global_style(self.payment_window)
    
    # Apply Global Zebra Styling
    
    # ===== HEADER SECTION (Purple) =====
    header = tk.Frame(main_container, bg="#5f27cd", height=100)
    header.pack(fill="x")
    header.pack_propagate(False)
    
    # Calculate totals
    total_ht = sum(item['total'] for item in self.cart_items)
    total_tva = 0  # You can calculate TVA if needed
    total_remise = 0  # You can calculate discounts if needed
    
    # Left side of header - Totals
    left_header = tk.Frame(header, bg="#5f27cd")
    left_header.pack(side="left", fill="both", expand=True, padx=20, pady=10)
    
    tk.Label(left_header, text=f"Total HT NET", font=("Segoe UI", 10), bg="#5f27cd", fg="white").grid(row=0, column=0, sticky="w")
    tk.Label(left_header, text=f"{total_ht:.3f}", font=("Segoe UI", 10, "bold"), bg="#5f27cd", fg="white").grid(row=0, column=1, sticky="e", padx=10)
    
    tk.Label(left_header, text=f"Total Remise", font=("Segoe UI", 10), bg="#5f27cd", fg="white").grid(row=1, column=0, sticky="w")
    tk.Label(left_header, text=f"{total_remise:.3f}", font=("Segoe UI", 10, "bold"), bg="#5f27cd", fg="white").grid(row=1, column=1, sticky="e", padx=10)
    
    tk.Label(left_header, text=f"Total TVA", font=("Segoe UI", 10), bg="#5f27cd", fg="white").grid(row=2, column=0, sticky="w")
    tk.Label(left_header, text=f"{total_tva:.3f}", font=("Segoe UI", 10, "bold"), bg="#5f27cd", fg="white").grid(row=2, column=1, sticky="e", padx=10)
    
    # Center - Total amount (large)
    center_header = tk.Frame(header, bg="#5f27cd")
    center_header.pack(side="left", fill="both", padx=20)
    
    tk.Label(center_header, text="TOTAL", font=("Segoe UI", 12), bg="#5f27cd", fg="white").pack()
    self.lbl_payment_total = tk.Label(center_header, text=f"{self.total_amount:.3f}", font=("Segoe UI", 32, "bold"), bg="#5f27cd", fg="white")
    self.lbl_payment_total.pack()
    
    # Right side - A rendre (change)
    right_header = tk.Frame(header, bg="#5f27cd")
    right_header.pack(side="right", fill="both", padx=20, pady=10)
    
    tk.Label(right_header, text="A rendre:", font=("Segoe UI", 12), bg="#5f27cd", fg="white").pack()
    self.lbl_change = tk.Label(right_header, text="0.000", font=("Segoe UI", 28, "bold"), bg="#5f27cd", fg="#feca57")
    self.lbl_change.pack()
    
    # ===== PAYMENT METHODS SECTION =====
    payment_methods_frame = tk.Frame(main_container, bg="white", height=150)
    payment_methods_frame.pack(fill="x", padx=20, pady=10)
    payment_methods_frame.pack_propagate(False)
    
    # Payment method buttons (2 rows x 4 columns)
    methods = [
        ("Espèce (F11)", "#4b7bec", self.add_cash_payment),
        ("Crédit (F9)", "#fd9644", lambda: messagebox.showinfo("Crédit", "Paiement à crédit", parent=self.payment_window)),
        ("Chèque (F12)", "#4b7bec", self.add_cheque_payment),
        ("Carte Bancaire (F10)", "#a29bfe", lambda: messagebox.showinfo("Carte", "Paiement par carte", parent=self.payment_window)),
        ("Transfert Fidélité", "#4b7bec", lambda: messagebox.showinfo("Fidélité", "Transfert de points", parent=self.payment_window)),
        ("Ticket Sodexo (F7)", "#4b7bec", self.add_sodexo_payment),
        ("Réduction (F5)", "#fa8231", lambda: messagebox.showinfo("Réduction", "Appliquer une réduction", parent=self.payment_window)),
        ("Traite (F3)", "#4b7bec", lambda: messagebox.showinfo("Traite", "Paiement par traite", parent=self.payment_window))
    ]
    
    for i, (text, color, cmd) in enumerate(methods):
        row = i // 4
        col = i % 4
        btn = tk.Button(payment_methods_frame, text=text, font=("Segoe UI", 10, "bold"), 
                      bg=color, fg="white", bd=1, relief="raised", command=cmd)
        btn.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)
    
    for i in range(4):
        payment_methods_frame.columnconfigure(i, weight=1)
    for i in range(2):
        payment_methods_frame.rowconfigure(i, weight=1)
    
    # ===== PAYMENT HISTORY TABLE =====
    history_frame = tk.Frame(main_container, bg="white")
    history_frame.pack(fill="both", expand=True, padx=20, pady=10)
    
    tk.Label(history_frame, text="Règlement:", font=("Segoe UI", 12, "bold"), bg="white").pack(anchor="w")
    
    # Create treeview for payment history
    columns = ("method", "received", "remaining")
    self.payment_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=6)
    self.payment_tree.heading("method", text="Méthode")
    self.payment_tree.heading("received", text="Reçu")
    self.payment_tree.heading("remaining", text="Reste")
    
    self.payment_tree.column("method", width=200)
    self.payment_tree.column("received", width=150, anchor="e")
    self.payment_tree.column("remaining", width=150, anchor="e")
    
    self.payment_tree.pack(fill="both", expand=True)
    
    apply_zebra_tags(self.payment_tree)
    
    # Amount input (no numpad - user types directly)
    amount_frame = tk.Frame(main_container, bg="#ecf0f1", height=60)
    amount_frame.pack(fill="x", padx=20, pady=5)
    amount_frame.pack_propagate(False)
    
    tk.Label(amount_frame, text="Montant:", font=("Segoe UI", 12, "bold"), bg="#ecf0f1").pack(side="left", padx=10)
    
    self.payment_amount_var = tk.StringVar(value="0")
    amount_entry = tk.Entry(amount_frame, textvariable=self.payment_amount_var, font=("Segoe UI", 18, "bold"),
            justify="right", bd=2, relief="solid", width=15)
    amount_entry.pack(side="right", padx=10, pady=5, fill="y")
    amount_entry.focus_set()
    
    # ===== BOTTOM BUTTONS =====
    bottom_frame = tk.Frame(main_container, bg="white", height=60)
    bottom_frame.pack(fill="x", padx=20, pady=10)
    bottom_frame.pack_propagate(False)
    
    tk.Button(bottom_frame, text="✓ Terminer (F12)", font=("Segoe UI", 14, "bold"),
             bg="#27ae60", fg="white", command=self.complete_payment).pack(side="left", fill="both", expand=True, padx=5)
    
    tk.Button(bottom_frame, text="✗ Annuler (Esc)", font=("Segoe UI", 14, "bold"),
             bg="#e74c3c", fg="white", command=self.cancel_payment).pack(side="right", fill="both", expand=True, padx=5)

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
        amount = float(self.payment_amount_var.get().replace(',', '.'))
        if amount <= 0:
            messagebox.showwarning("Montant Invalide", "Veuillez entrer un montant valide.", parent=self.payment_window)
            return
        

        
        if amount > self.amount_remaining:
            # Overpayment - calculate change
            self.change_due = amount - self.amount_remaining
            amount = self.amount_remaining
        
        # Add to transactions
        self.payment_transactions.append({
            'method': 'ESPECE',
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
            messagebox.showinfo("Paiement Complet", f"Paiement terminé!\nRendu: {self.change_due:.3f} TND", parent=self.payment_window)
            
    except ValueError:
        messagebox.showerror("Erreur", "Montant invalide", parent=self.payment_window)

def add_card_payment(self):
    """Add Card (TPE) payment using calculator amount"""
    try:
        amount = float(self.payment_amount_var.get().replace(',', '.'))
        if amount <= 0:
            messagebox.showwarning("Montant Invalide", "Veuillez entrer un montant valide.", parent=self.payment_window)
            return
        

        
        if amount > self.amount_remaining:
            amount = self.amount_remaining
        
        # Add to transactions
        self.payment_transactions.append({
            'method': 'CARTE (TPE)',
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
            messagebox.showinfo("Paiement Complet", "Paiement par carte validé!", parent=self.payment_window)
            
    except ValueError:
        messagebox.showerror("Erreur", "Montant invalide", parent=self.payment_window)

def add_cheque_payment(self):
    """Add cheque payment - opens client search with amount from calculator"""
    try:
        amount = float(self.payment_amount_var.get().replace(',', '.'))
        if amount <= 0:
            messagebox.showwarning("Montant Invalide", "Veuillez entrer un montant valide.", parent=self.payment_window)
            return
        

        
        if amount > self.amount_remaining:
            messagebox.showwarning("Montant Trop Élevé", f"Le montant ne peut pas dépasser {self.amount_remaining:.3f} TND", parent=self.payment_window)
            return
        
        # Store amount for cheque dialog
        self.pending_cheque_amount = amount
        
        # Open client search
        ClientSearchDialog(self.payment_window, callback=self.on_cheque_client_selected)
        
    except ValueError:
        messagebox.showerror("Erreur", "Montant invalide", parent=self.payment_window)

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
        
        messagebox.showinfo("Chèque Ajouté", f"Paiement par chèque de {self.pending_cheque_amount:.3f} TND ajouté.", parent=self.payment_window)

def add_sodexo_payment(self):
    """Add Sodexo payment - opens Sodexo dialog"""
    try:
        amount = float(self.payment_amount_var.get().replace(',', '.'))
        if amount <= 0:
            messagebox.showwarning("Montant Invalide", "Veuillez entrer un montant valide.", parent=self.payment_window)
            return
        

        
        if amount > self.amount_remaining:
            amount = self.amount_remaining
        
        # Open Sodexo dialog
        SodexoDialog(self.payment_window, amount, callback=self.on_sodexo_validated)
        
    except ValueError:
        messagebox.showerror("Erreur", "Montant invalide", parent=self.payment_window)

def on_sodexo_validated(self, sodexo_info):
    """Handle Sodexo payment after validation"""
    if sodexo_info and isinstance(sodexo_info, dict):
        amount = sodexo_info.get('amount', 0)
        
        self.payment_transactions.append({
            'method': 'SODEXO',
            'amount': amount,
            'details': sodexo_info
        })
        
        self.amount_paid += amount
        self.amount_remaining -= amount
        
        # Update display
        self.update_payment_display()
        
        # Clear calculator
        self.payment_amount_var.set("0")
        
        messagebox.showinfo("Sodexo Ajouté", f"Paiement Sodexo de {amount:.3f} TND ajouté.", parent=self.payment_window)

def update_payment_display(self):
    """Update the payment screen display"""
    # Update change label
    self.lbl_change.config(text=f"{self.change_due:.3f}")
    
    # Clear and repopulate payment tree
    for item in self.payment_tree.get_children():
        self.payment_tree.delete(item)
    
    running_remaining = self.total_amount
    for payment in self.payment_transactions:
        running_remaining -= payment['amount']
        zebra_tag = "evenrow" if len(self.payment_tree.get_children()) % 2 == 0 else "oddrow"
        self.payment_tree.insert("", "end", values=(
            payment['method'],
            f"{payment['amount']:.3f}",
            f"{running_remaining:.3f}"
        ), tags=(zebra_tag,))

def complete_payment(self):
    """Complete the payment and process the sale"""
    if self.amount_remaining > 0:
        messagebox.showwarning("Paiement Incomplet", f"Il reste {self.amount_remaining:.3f} TND à payer.", parent=self.payment_window)
        return
    
    # Process the sale
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Record each payment
        for payment in self.payment_transactions:
            # Insert into caisse
            cursor.execute("""
                INSERT INTO caisse (date, description, amount, type)
                VALUES (?, ?, ?, 'income')
            """, (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                f"Vente ({payment['method']}) - {len(self.cart_items)} produits",
                payment['amount']
            ))
            
            # If cheque, already saved by ChequeDetailDialog
            # If Sodexo, could save to a sodexo_payments table if needed
        
        # Update stock for each item (NULL-safe)
        for item in self.cart_items:
            cursor.execute("""
                UPDATE stock 
                SET quantity = COALESCE(quantity, 0) - ? 
                WHERE barcode = ?
            """, (item['quantity'], item['barcode']))
        
        conn.commit()
        conn.close()
        
        # Show success
        messagebox.showinfo("Paiement Réussi", f"Vente terminée!\nTotal: {self.total_amount:.3f} TND\nRendu: {self.change_due:.3f} TND", parent=self.payment_window)
        
        # Close payment window and clear cart
        self.payment_window.destroy()
        self.clear_cart()
        self.in_payment_screen = False
        
    except Exception as e:
        if conn:
            try: conn.rollback()
            except Exception: pass
        messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {str(e, parent=self.payment_window)}", parent=self.payment_window)
    finally:
        if conn:
            try: conn.close()
            except Exception: pass

def cancel_payment(self):
    """Cancel the payment and close window"""
    if messagebox.askyesno("Annuler", "Voulez-vous vraiment annuler le paiement?", parent=self.payment_window):
        self.payment_window.destroy()
        self.in_payment_screen = False
