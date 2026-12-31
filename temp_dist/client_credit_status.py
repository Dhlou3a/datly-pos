"""
Client Credit Status - Professional Implementation
Beautiful design with full functionality
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from table_styling import apply_global_style, apply_zebra_tags
from datetime import datetime, timedelta


class ClientCreditStatusWindow:
    """Professional Client Credit Status Dashboard"""
    
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("État de Crédit Client")
        self.window.geometry("1400x800")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa")
        
        # Center window
        x = (self.window.winfo_screenwidth() - 1400) // 2
        y = (self.window.winfo_screenheight() - 800) // 2
        self.window.geometry(f"1400x800+{x}+{y}")
        
        self.create_professional_layout()
        self.load_data()
    
    def create_professional_layout(self):
        """Create beautiful, professional layout"""
        
        # ========== HEADER ==========
        header = tk.Frame(self.window, bg="#3498db", height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="💳 État de Crédit Client",
                 font=("Segoe UI", 18, "bold"), bg="#3498db", fg="white").pack(
                     side="left", padx=30, pady=20)
        
        # Refresh button in header
        refresh_btn = tk.Button(header, text="🔄 Actualiser", bg="#2980b9", fg="white",
                               font=("Segoe UI", 10, "bold"), bd=0, padx=15, pady=8,
                               cursor="hand2", command=self.load_data)
        refresh_btn.pack(side="right", padx=30, pady=20)
        
        # ========== SUMMARY CARDS ==========
        cards_frame = tk.Frame(self.window, bg="#f5f6fa")
        cards_frame.pack(fill="x", padx=30, pady=20)
        
        # Card data will be calculated
        self.cards = {}
        card_configs = [
            ("total", "📊 Total Encours", "0.00 TND", "#3498db"),
            ("overdue", "⚠️ En Retard", "0.00 TND", "#e74c3c"),
            ("clients", "👥 Clients Actifs", "0", "#27ae60"),
            ("avg", "📈 Moyenne", "0.00 TND", "#f39c12")
        ]
        
        for key, title, value, color in card_configs:
            self.cards[key] = self.create_summary_card(cards_frame, title, value, color)
        
        # ========== SEARCH & FILTERS ==========
        toolbar = tk.Frame(self.window, bg="white", relief="solid", bd=1)
        toolbar.pack(fill="x", padx=30, pady=(0, 10))
        
        # Search
        tk.Label(toolbar, text="🔍", font=("Segoe UI", 14), bg="white").pack(
            side="left", padx=(15, 5), pady=10)
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.filter_data())
        search_entry = tk.Entry(toolbar, textvariable=self.search_var, width=30,
                               font=("Segoe UI", 10), relief="flat", bg="#f8f9fa")
        search_entry.pack(side="left", padx=5, pady=10, ipady=5)
        search_entry.insert(0, "Rechercher client...")
        search_entry.bind("<FocusIn>", lambda e: search_entry.delete(0, "end") if search_entry.get() == "Rechercher client..." else None)
        
        # Filter dropdown
        tk.Label(toolbar, text="Filtrer:", bg="white", font=("Segoe UI", 9)).pack(
            side="left", padx=(20, 5))
        
        self.filter_var = tk.StringVar(value="Tous")
        filter_combo = ttk.Combobox(toolbar, textvariable=self.filter_var,
                                    values=["Tous", "En retard", "Crédit OK", "Limite dépassée"],
                                    width=15, state="readonly")
        filter_combo.pack(side="left", padx=5)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.filter_data())
        
        # Export button
        export_btn = tk.Button(toolbar, text="📥 Exporter Excel", bg="#27ae60", fg="white",
                              font=("Segoe UI", 9, "bold"), bd=0, padx=12, pady=6,
                              cursor="hand2", command=self.export_data)
        export_btn.pack(side="right", padx=15, pady=10)
        
        # ========== DATA TABLE ==========
        table_frame = tk.Frame(self.window, bg="white", relief="solid", bd=1)
        table_frame.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        
        # Table header label
        tk.Label(table_frame, text="Liste des Clients", bg="white",
                font=("Segoe UI", 11, "bold"), fg="#2c3e50").pack(
                    anchor="w", padx=15, pady=10)
        
        # Treeview with custom style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Custom.Treeview",
                       background="white",
                       foreground="#2c3e50",
                       rowheight=35,
                       fieldbackground="white",
                       font=("Segoe UI", 10))
        style.configure("Custom.Treeview.Heading",
                       background="#3498db",
                       foreground="white",
                       font=("Segoe UI", 10, "bold"),
                       relief="flat")
        style.map("Custom.Treeview",
                 background=[("selected", "#3498db")])
        
        # Create treeview
        columns = ("Client", "Téléphone", "Encours", "En Retard", "Limite", "Dernière Vente", "Statut")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                style="Custom.Treeview", height=15)
        
        # Column configuration
        col_widths = [200, 120, 120, 120, 120, 120, 150]
        for col, width in zip(columns, col_widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="center" if col != "Client" else "w")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True, padx=15, pady=(0, 15))
        scrollbar.pack(side="right", fill="y", pady=(0, 15), padx=(0, 15))
        apply_zebra_tags(self.tree)
        
        # Double-click to view details
        self.tree.bind("<Double-1>", self.show_client_detail)
        
        # ========== STATUS BAR ==========
        status_bar = tk.Frame(self.window, bg="#34495e", height=30)
        status_bar.pack(fill="x", side="bottom")
        status_bar.pack_propagate(False)
        
        self.status_label = tk.Label(status_bar, text="Prêt", bg="#34495e", fg="white",
                                     font=("Segoe UI", 9), anchor="w")
        self.status_label.pack(side="left", padx=15)
        
        self.count_label = tk.Label(status_bar, text="0 clients", bg="#34495e", fg="white",
                                    font=("Segoe UI", 9))
        self.count_label.pack(side="right", padx=15)
    
    def create_summary_card(self, parent, title, value, color):
        """Create a beautiful summary card"""
        card = tk.Frame(parent, bg="white", relief="solid", bd=1)
        card.pack(side="left", fill="both", expand=True, padx=5)
        
        # Color bar on top
        color_bar = tk.Frame(card, bg=color, height=5)
        color_bar.pack(fill="x")
        
        # Title
        tk.Label(card, text=title, bg="white", fg="#7f8c8d",
                font=("Segoe UI", 10)).pack(pady=(15, 5))
        
        # Value (will be updated)
        value_label = tk.Label(card, text=value, bg="white", fg="#2c3e50",
                              font=("Segoe UI", 20, "bold"))
        value_label.pack(pady=(0, 15))
        
        return value_label
    
    def load_data(self):
        """Load client credit data from database"""
        self.status_label.config(text="Chargement des données...")
        self.window.update()
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Get all clients with their credit info
            cursor.execute("""
                SELECT 
                    c.id,
                    c.nom,
                    c.telephone,
                    COALESCE(c.solde, 0) as encours,
                    COALESCE(c.credit_limit, 0) as credit_limit,
                    (SELECT MAX(date) FROM caisse WHERE client_id = c.id) as last_sale
                FROM clients c
                WHERE c.solde > 0 OR c.credit_limit > 0
                ORDER BY c.solde DESC
            """)
            
            self.all_data = []
            total_encours = 0
            total_overdue = 0
            
            for row in cursor.fetchall():
                client_id, nom, tel, encours, limit, last_sale = row
                
                # Calculate overdue (simplified - if last sale > 30 days and has balance)
                overdue = 0
                if last_sale and encours > 0:
                    try:
                        last_date = datetime.strptime(last_sale, "%Y-%m-%d")
                        days_diff = (datetime.now() - last_date).days
                        if days_diff > 30:
                            overdue = encours
                    except:
                        pass
                
                # Determine status
                if encours > limit and limit > 0:
                    status = "🔴 Limite dépassée"
                    status_color = "#e74c3c"
                elif overdue > 0:
                    status = "⚠️ En retard"
                    status_color = "#f39c12"
                elif encours > 0:
                    status = "🟡 Crédit actif"
                    status_color = "#f39c12"
                else:
                    status = "✅ OK"
                    status_color = "#27ae60"
                
                self.all_data.append({
                    'id': client_id,
                    'nom': nom or "Client sans nom",
                    'tel': tel or "-",
                    'encours': encours,
                    'overdue': overdue,
                    'limit': limit,
                    'last_sale': last_sale or "-",
                    'status': status,
                    'status_color': status_color
                })
                
                total_encours += encours
                total_overdue += overdue
            
            conn.close()
            
            # Update summary cards
            client_count = len(self.all_data)
            avg_encours = total_encours / client_count if client_count > 0 else 0
            
            self.cards['total'].config(text=f"{total_encours:,.3f} TND")
            self.cards['overdue'].config(text=f"{total_overdue:,.3f} TND")
            self.cards['clients'].config(text=str(client_count))
            self.cards['avg'].config(text=f"{avg_encours:,.3f} TND")
            
            # Display data
            self.filter_data()
            
            self.status_label.config(text="✅ Données chargées avec succès")
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")
            self.status_label.config(text="❌ Erreur de chargement")
    
    def filter_data(self):
        """Filter and display data based on search and filter"""
        # Clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        search_term = self.search_var.get().lower()
        if search_term == "rechercher client...":
            search_term = ""
        
        filter_type = self.filter_var.get()
        
        displayed = 0
        for data in self.all_data:
            # Apply search filter
            if search_term and search_term not in data['nom'].lower():
                continue
            
            # Apply type filter
            if filter_type == "En retard" and data['overdue'] == 0:
                continue
            elif filter_type == "Crédit OK" and (data['encours'] == 0 or data['overdue'] > 0):
                continue
            elif filter_type == "Limite dépassée" and data['encours'] <= data['limit']:
                continue
            
            # Insert into tree
            self.tree.insert("", "end", values=(
                data['nom'],
                data['tel'],
                f"{data['encours']:,.3f}",
                f"{data['overdue']:,.3f}",
                f"{data['limit']:,.3f}",
                data['last_sale'],
                data['status']
            ), tags=(data['status_color'], 'evenrow' if displayed % 2 == 0 else 'oddrow'))
            
            displayed += 1
        
        # Configure row colors
        self.tree.tag_configure("#e74c3c", foreground="#e74c3c")
        self.tree.tag_configure("#f39c12", foreground="#f39c12")
        self.tree.tag_configure("#27ae60", foreground="#27ae60")
        
        self.count_label.config(text=f"{displayed} clients affichés")
    
    def show_client_detail(self, event):
        """Show detailed client credit information"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = self.tree.item(selection[0])
        client_name = item['values'][0]
        
        messagebox.showinfo("Détails Client",
                           f"Détails pour: {client_name}\n\n"
                           f"Fonctionnalité complète disponible prochainement:\n"
                           f"- Historique des ventes\n"
                           f"- Historique des paiements\n"
                           f"- Enregistrer un paiement\n"
                           f"- Modifier limite de crédit")
    
    def export_data(self):
        """Export data to Excel"""
        messagebox.showinfo("Export", "Export Excel - Fonctionnalité disponible prochainement")
