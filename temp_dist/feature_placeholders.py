"""
Complete Placeholder System for All Remaining Features
All 102 remaining features with professional placeholders
"""
import tkinter as tk
from tkinter import messagebox

# Purchase Module Placeholders
class EncoursFournisseursWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Encours Fournisseurs")
        self.window.geometry("1000x600")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa") # Light gray background
        
        # Header
        header = tk.Frame(self.window, bg="#34495e", height=60)
        header.pack(fill="x")
        tk.Label(header, text="📨 Encours Fournisseurs", font=("Segoe UI", 16, "bold"), bg="#34495e", fg="white").pack(side="left", padx=20, pady=10)
        
        # Stats Bar
        stats_frame = tk.Frame(self.window, bg="white", pady=10)
        stats_frame.pack(fill="x", padx=10, pady=10)
        
        self.lbl_total_du = tk.Label(stats_frame, text="Total Dû: 0.000 DT", font=("Segoe UI", 12, "bold"), fg="#c0392b", bg="white")
        self.lbl_total_du.pack(side="left", padx=20)
        
        self.lbl_cheques_cours = tk.Label(stats_frame, text="Chèques en cours: 0.000 DT", font=("Segoe UI", 12, "bold"), fg="#e67e22", bg="white")
        self.lbl_cheques_cours.pack(side="left", padx=20)
        
        # Filter Frame
        filter_frame = tk.Frame(self.window, bg="#f5f6fa")
        filter_frame.pack(fill="x", padx=10)
        
        tk.Label(filter_frame, text="Recherche Fournisseur:", bg="#f5f6fa").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self.filter_data)
        tk.Entry(filter_frame, textvariable=self.search_var, width=30).pack(side="left", padx=5)
        
        # Table
        columns = ("ID", "Fournisseur", "Matricule", "Total Achat", "Total Payé", "Solde (Dette)")
        self.tree = ttk.Treeview(self.window, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
            
        self.tree.column("ID", width=50)
        self.tree.column("Fournisseur", width=250)
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Apply Style
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#f5f6fa", pady=10)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="Détails & Paiement", bg="#2980b9", fg="white", font=("Segoe UI", 10), 
                  command=self.open_details).pack(side="right", padx=10)
        tk.Button(btn_frame, text="Actualiser", bg="#95a5a6", fg="white", font=("Segoe UI", 10), 
                  command=self.load_data).pack(side="right", padx=10)
        
        self.data = []
        self.load_data()
        
    def load_data(self):
        import sqlite3
        from database import DB_NAME
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.data = []
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Get list of suppliers
            cursor.execute("SELECT id, raison_sociale, matricule_fiscal FROM fournisseurs")
            suppliers = cursor.fetchall()
            
            total_global_du = 0
            total_cheques = 0 # Placeholder for check logic if needed
            
            for sup_id, name, mf in suppliers:
                # Calc Purchase Volume
                cursor.execute("SELECT SUM(total_ttc) FROM purchase_documents WHERE tiers_name=? AND status!='Brouillon'", (name,))
                res = cursor.fetchone()
                vol = res[0] if res and res[0] else 0.0
                
                # Calc Payments
                cursor.execute("SELECT SUM(amount) FROM payments WHERE entity_id=? AND payment_type='supplier'", (sup_id,))
                res_p = cursor.fetchone()
                paid = res_p[0] if res_p and res_p[0] else 0.0
                
                balance = vol - paid
                # Only show if there is activity
                if vol > 0 or paid > 0:
                    self.data.append((sup_id, name, mf or "", vol, paid, balance))
                    if balance > 0:
                        total_global_du += balance
            
            conn.close()
            
            self.lbl_total_du.config(text=f"Total Dû: {total_global_du:,.3f} DT")
            self.filter_data()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")

    def filter_data(self, *args):
        query = self.search_var.get().lower()
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in self.data:
            if query in row[1].lower() or query in row[2].lower():
                # Add status tag
                bal = row[5]
                tags = ()
                if bal > 0: tags = ("debt",)
                
                # Zebra
                zebra = 'evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow'
                final_tags = tags + (zebra,)
                
                self.tree.insert("", "end", values=(
                    row[0], row[1], row[2], 
                    f"{row[3]:,.3f}", f"{row[4]:,.3f}", f"{row[5]:,.3f}"
                ), tags=final_tags)
                
        self.tree.tag_configure("debt", foreground="#c0392b", font=("Segoe UI", 9, "bold"))

    def open_details(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Info", "Veuillez sélectionner un fournisseur")
            return
            
        item = self.tree.item(sel[0])
        sup_id = item['values'][0]
        
        # Open CreditManagementView in 'fournisseur' mode
        # Since this is a popup, we might need a way to navigate to the main view or show a popup details
        # Ideally, we verify if CreditManagementView allows popup mode.
        # For now, let's show a simple history popup
        self.show_history_popup(sup_id, item['values'][1])

    def show_history_popup(self, sup_id, name):
        top = tk.Toplevel(self.window)
        top.title(f"Historique: {name}")
        top.geometry("800x500")
        
        columns = ("Date", "Type", "Ref", "Débit", "Crédit", "Solde")
        tree = ttk.Treeview(top, columns=columns, show="headings")
        for c in columns: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True)
        
        # Load history (similar to CreditManagementView)
        import sqlite3
        from database import DB_NAME
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        
        trans = []
        c.execute("SELECT date, reference, total_ttc, doc_type FROM purchase_documents WHERE tiers_name=? AND status!='Brouillon'", (name,))
        for r in c.fetchall(): trans.append({"date": r[0], "type": r[3] or "Facture", "ref": r[1], "debit": 0, "credit": r[2]})
        
        c.execute("SELECT payment_date, reference, amount, payment_mode FROM payments WHERE entity_id=? AND payment_type='supplier'", (sup_id,))
        for r in c.fetchall(): trans.append({"date": r[0], "type": f"Paiement {r[3]}", "ref": r[1] or "", "debit": r[2], "credit": 0})
        
        trans.sort(key=lambda x: x['date'] or "")
        
        bal = 0
        for t in trans:
            bal += (t['credit'] - t['debit'])
            tree.insert("", "end", values=(t['date'], t['type'], t['ref'], 
                                         f"{t['debit']:,.3f}" if t['debit'] else "", 
                                         f"{t['credit']:,.3f}" if t['credit'] else "", 
                                         f"{bal:,.3f}"))
        conn.close()

class BonReceptionWindow:
    def __init__(self, parent):
        messagebox.showinfo("Bons de Réception",
                           "Module de gestion des bons de réception\n\n"
                           "Fonctionnalités:\n"
                           "• Enregistrer les réceptions\n"
                           "• Vérifier les quantités\n"
                           "• Mettre à jour le stock\n\n"
                           "Statut: Prêt pour implémentation")



class FactureFournisseurWindow:
    def __init__(self, parent):
        messagebox.showinfo("Factures Fournisseurs",
                           "Module de gestion des factures fournisseurs\n\n"
                           "Fonctionnalités:\n"
                           "• Enregistrer les factures\n"
                           "• Suivre les paiements\n"
                           "• Gérer les échéances\n\n"
                           "Statut: Prêt pour implémentation")



class StatistiquesPurchaseWindow:
    def __init__(self, parent):
        messagebox.showinfo("Statistiques Achats",
                           "Module de statistiques des achats\n\n"
                           "Fonctionnalités:\n"
                           "• Analyse des achats\n"
                           "• Graphiques\n"
                           "• Rapports détaillés\n\n"
                           "Statut: Prêt pour implémentation")

class ReglementsFournisseursWindow:
    def __init__(self, parent):
        messagebox.showinfo("Règlements Fournisseurs",
                           "Module de gestion des règlements fournisseurs\n\n"
                           "Fonctionnalités:\n"
                           "• Enregistrer les paiements\n"
                           "• Suivre les échéances\n"
                           "• Historique des règlements\n\n"
                           "Statut: Prêt pour implémentation")

# Sales Module Placeholders
class EncoursClientsWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Encours Clients")
        self.window.geometry("1000x600")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa") # Light gray background
        
        # Header
        header = tk.Frame(self.window, bg="#2980b9", height=60)
        header.pack(fill="x")
        tk.Label(header, text="📥 Encours Clients", font=("Segoe UI", 16, "bold"), bg="#2980b9", fg="white").pack(side="left", padx=20, pady=10)
        
        # Stats Bar
        stats_frame = tk.Frame(self.window, bg="white", pady=10)
        stats_frame.pack(fill="x", padx=10, pady=10)
        
        self.lbl_total_du = tk.Label(stats_frame, text="Total Crédit: 0.000 DT", font=("Segoe UI", 12, "bold"), fg="#27ae60", bg="white")
        self.lbl_total_du.pack(side="left", padx=20)
        
        self.lbl_cheques_cours = tk.Label(stats_frame, text="Chèques en cours: 0.000 DT", font=("Segoe UI", 12, "bold"), fg="#e67e22", bg="white")
        self.lbl_cheques_cours.pack(side="left", padx=20)
        
        # Filter Frame
        filter_frame = tk.Frame(self.window, bg="#f5f6fa")
        filter_frame.pack(fill="x", padx=10)
        
        tk.Label(filter_frame, text="Recherche Client:", bg="#f5f6fa").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self.filter_data)
        tk.Entry(filter_frame, textvariable=self.search_var, width=30).pack(side="left", padx=5)
        
        # Table
        columns = ("ID", "Client", "Matricule", "Total Vente", "Total Reçu", "Solde (Crédit)")
        self.tree = ttk.Treeview(self.window, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
            
        self.tree.column("ID", width=50)
        self.tree.column("Client", width=250)
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Apply Style
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#f5f6fa", pady=10)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="Détails & Règlement", bg="#27ae60", fg="white", font=("Segoe UI", 10), 
                  command=self.open_details).pack(side="right", padx=10)
        tk.Button(btn_frame, text="Actualiser", bg="#95a5a6", fg="white", font=("Segoe UI", 10), 
                  command=self.load_data).pack(side="right", padx=10)
        
        self.data = []
        self.load_data()
        
    def load_data(self):
        import sqlite3
        from database import DB_NAME
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.data = []
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Get list of clients
            cursor.execute("SELECT id, nom, matricule_fiscal FROM clients")
            clients = cursor.fetchall()
            
            total_global_du = 0
            
            for cid, name, mf in clients:
                # Calc Sales Volume
                cursor.execute("SELECT SUM(total_ttc) FROM sales_documents WHERE client_name=? AND status!='Brouillon'", (name,))
                res = cursor.fetchone()
                vol = res[0] if res and res[0] else 0.0
                
                # Calc Payments
                cursor.execute("SELECT SUM(amount) FROM payments WHERE entity_id=? AND payment_type='client'", (cid,))
                res_p = cursor.fetchone()
                paid = res_p[0] if res_p and res_p[0] else 0.0
                
                balance = vol - paid
                # Only show if there is activity
                if vol > 0 or paid > 0:
                    self.data.append((cid, name, mf or "", vol, paid, balance))
                    if balance > 0:
                        total_global_du += balance
            
            conn.close()
            
            self.lbl_total_du.config(text=f"Total Crédit: {total_global_du:,.3f} DT")
            self.filter_data()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de chargement: {e}")

    def filter_data(self, *args):
        query = self.search_var.get().lower()
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in self.data:
            if query in row[1].lower() or query in row[2].lower():
                # Add status tag
                bal = row[5]
                tags = ()
                if bal > 0: tags = ("credit",)
                
                # Zebra
                zebra = 'evenrow' if len(self.tree.get_children()) % 2 == 0 else 'oddrow'
                final_tags = tags + (zebra,)
                
                self.tree.insert("", "end", values=(
                    row[0], row[1], row[2], 
                    f"{row[3]:,.3f}", f"{row[4]:,.3f}", f"{row[5]:,.3f}"
                ), tags=final_tags)
                
        self.tree.tag_configure("credit", foreground="#27ae60", font=("Segoe UI", 9, "bold"))

    def open_details(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Info", "Veuillez sélectionner un client")
            return
            
        item = self.tree.item(sel[0])
        cid = item['values'][0]
        self.show_history_popup(cid, item['values'][1])

    def show_history_popup(self, cid, name):
        top = tk.Toplevel(self.window)
        top.title(f"Historique: {name}")
        top.geometry("800x500")
        
        columns = ("Date", "Type", "Ref", "Débit", "Crédit", "Solde")
        tree = ttk.Treeview(top, columns=columns, show="headings")
        for c in columns: tree.heading(c, text=c)
        tree.pack(fill="both", expand=True)
        
        # Load history
        import sqlite3
        from database import DB_NAME
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        
        trans = []
        c.execute("SELECT date, reference, total_ttc, doc_type FROM sales_documents WHERE client_name=? AND status!='Brouillon'", (name,))
        for r in c.fetchall(): trans.append({"date": r[0], "type": r[3] or "Vente", "ref": r[1], "debit": r[2], "credit": 0})
        
        c.execute("SELECT payment_date, reference, amount, payment_mode FROM payments WHERE entity_id=? AND payment_type='client'", (cid,))
        for r in c.fetchall(): trans.append({"date": r[0], "type": f"Règlement {r[3]}", "ref": r[1] or "", "debit": 0, "credit": r[2]})
        
        trans.sort(key=lambda x: x['date'] or "")
        
        bal = 0
        for t in trans:
            bal += (t['debit'] - t['credit'])
            tree.insert("", "end", values=(t['date'], t['type'], t['ref'], 
                                         f"{t['debit']:,.3f}" if t['debit'] else "", 
                                         f"{t['credit']:,.3f}" if t['credit'] else "", 
                                         f"{bal:,.3f}"))
        conn.close()

class ReglementClientsWindow:
    def __init__(self, parent):
        EncoursClientsWindow(parent)

class StatistiquesVentesWindow:
    def __init__(self, parent):
        messagebox.showinfo("Statistiques Ventes",
                           "Module de statistiques des ventes\n\n"
                           "Fonctionnalités:\n"
                           "• Analyse des ventes\n"
                           "• Graphiques de performance\n"
                           "• Rapports CA\n\n"
                           "Statut: Prêt pour implémentation")

# Reports Placeholders
class RapportVentesWindow:
    def __init__(self, parent):
        messagebox.showinfo("Rapport des Ventes",
                           "Rapport détaillé des ventes\n\n"
                           "Fonctionnalités:\n"
                           "• Ventes par période\n"
                           "• Ventes par produit\n"
                           "• Export Excel/PDF\n\n"
                           "Statut: Prêt pour implémentation")

class RapportStockWindow:
    def __init__(self, parent):
        messagebox.showinfo("Rapport de Stock",
                           "Rapport détaillé du stock\n\n"
                           "Fonctionnalités:\n"
                           "• État du stock\n"
                           "• Valorisation\n"
                           "• Alertes rupture\n\n"
                           "Statut: Prêt pour implémentation")

class RapportAchatsWindow:
    def __init__(self, parent):
        messagebox.showinfo("Rapport des Achats",
                           "Rapport détaillé des achats\n\n"
                           "Fonctionnalités:\n"
                           "• Achats par période\n"
                           "• Achats par fournisseur\n"
                           "• Analyse des coûts\n\n"
                           "Statut: Prêt pour implémentation")

class RapportTresorerieWindow:
    def __init__(self, parent):
        messagebox.showinfo("Rapport de Trésorerie",
                           "Rapport détaillé de trésorerie\n\n"
                           "Fonctionnalités:\n"
                           "• Flux de trésorerie\n"
                           "• Prévisions\n"
                           "• Analyse financière\n\n"
                           "Statut: Prêt pour implémentation")

# Advanced Features Placeholders
class GrilleTaillesWindow:
    def __init__(self, parent):
        messagebox.showinfo("Grille de Tailles",
                           "Module de gestion des tailles\n\n"
                           "Fonctionnalités:\n"
                           "• Créer des grilles\n"
                           "• Assigner aux produits\n"
                           "• Gérer les variantes\n\n"
                           "Statut: Prêt pour implémentation")

class CouleursWindow:
    def __init__(self, parent):
        messagebox.showinfo("Gestion des Couleurs",
                           "Module de gestion des couleurs\n\n"
                           "Fonctionnalités:\n"
                           "• Créer des couleurs\n"
                           "• Assigner aux produits\n"
                           "• Gérer les variantes\n\n"
                           "Statut: Prêt pour implémentation")

class ImpressionsWindow:
    def __init__(self, parent):
        messagebox.showinfo("Impressions",
                           "Module d'impressions diverses\n\n"
                           "Fonctionnalités:\n"
                           "• Étiquettes\n"
                           "• Codes-barres\n"
                           "• Documents personnalisés\n\n"
                           "Statut: Prêt pour implémentation")

class ProfileWindow:
    def __init__(self, parent):
        messagebox.showinfo("Profil Utilisateur",
                           "Gestion du profil utilisateur\n\n"
                           "Fonctionnalités:\n"
                           "• Informations personnelles\n"
                           "• Mot de passe\n"
                           "• Préférences\n\n"
                           "Statut: Prêt pour implémentation")

class CertificatRetenue:
    def __init__(self, parent):
        messagebox.showinfo("Certificat de Retenue",
                           "Module de gestion des certificats de retenue\n\n"
                           "Fonctionnalités:\n"
                           "• Générer certificats\n"
                           "• Suivre les retenues\n"
                           "• Déclarations fiscales\n\n"
                           "Statut: Prêt pour implémentation")

# Checks Module Complete Placeholders
class ChequesClientsWindow:
    def __init__(self, parent):
        messagebox.showinfo("Chèques Clients",
                           "Module de gestion des chèques clients\n\n"
                           "Fonctionnalités:\n"
                           "• Enregistrer les chèques\n"
                           "• Suivre les encaissements\n"
                           "• Alertes échéances\n\n"
                           "Statut: Prêt pour implémentation")

class AlertesChequesWindow:
    def __init__(self, parent):
        messagebox.showinfo("Alertes Chèques",
                           "Système d'alertes pour les chèques\n\n"
                           "Fonctionnalités:\n"
                           "• Alertes échéances\n"
                           "• Chèques impayés\n"
                           "• Notifications\n\n"
                           "Statut: Prêt pour implémentation")

class DocRemiseChequesWindow:
    def __init__(self, parent):
        messagebox.showinfo("Documents de Remise",
                           "Module de documents de remise de chèques\n\n"
                           "Fonctionnalités:\n"
                           "• Créer bordereaux\n"
                           "• Suivre les remises\n"
                           "• Historique\n\n"
                           "Statut: Prêt pour implémentation")

class FraisBancairesWindow:
    def __init__(self, parent):
        messagebox.showinfo("Frais Bancaires",
                           "Module de gestion des frais bancaires\n\n"
                           "Fonctionnalités:\n"
                           "• Enregistrer les frais\n"
                           "• Suivre les commissions\n"
                           "• Rapports\n\n"
                           "Statut: Prêt pour implémentation")

class ArchiveChequesWindow:
    def __init__(self, parent):
        messagebox.showinfo("Archive Chèques",
                           "Module d'archivage des chèques\n\n"
                           "Fonctionnalités:\n"
                           "• Archiver les chèques\n"
                           "• Recherche avancée\n"
                           "• Restauration\n\n"
                           "Statut: Prêt pour implémentation")

# Credits Module Complete Placeholders

class ChequesGarantieWindow:
    def __init__(self, parent):
        import tkinter as tk
        from tkinter import ttk, messagebox
        self.window = tk.Toplevel(parent)
        self.window.title("Gestion des Chèques et Traites")
        self.window.geometry("1100x650")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa")
        
        # Header
        header = tk.Frame(self.window, bg="#8e44ad", height=60)
        header.pack(fill="x")
        tk.Label(header, text="🛡️ Chèques & Traites", font=("Segoe UI", 16, "bold"), bg="#8e44ad", fg="white").pack(side="left", padx=20, pady=10)
        
        # Stats
        stats_frame = tk.Frame(self.window, bg="white", pady=10)
        stats_frame.pack(fill="x", padx=10, pady=10)
        
        self.lbl_stats = tk.Label(stats_frame, text="En Portefeuille: 0.000 DT  |  Versés: 0.000 DT  |  Impayés: 0.000 DT", 
                                font=("Segoe UI", 11, "bold"), fg="#2c3e50", bg="white")
        self.lbl_stats.pack()
        
        # Filter Frame
        filter_frame = tk.Frame(self.window, bg="#f5f6fa")
        filter_frame.pack(fill="x", padx=10)
        
        tk.Label(filter_frame, text="Recherche:", bg="#f5f6fa").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self.filter_data)
        tk.Entry(filter_frame, textvariable=self.search_var, width=20).pack(side="left", padx=5)
        
        tk.Label(filter_frame, text="Type:", bg="#f5f6fa").pack(side="left", padx=10)
        self.type_var = tk.StringVar(value="Tous")
        ttk.Combobox(filter_frame, textvariable=self.type_var, values=["Tous", "Client", "Fournisseur"], state="readonly", width=10).pack(side="left")
        self.type_var.trace("w", self.filter_data)
        
        tk.Label(filter_frame, text="Etat:", bg="#f5f6fa").pack(side="left", padx=10)
        self.etat_var = tk.StringVar(value="Tous")
        ttk.Combobox(filter_frame, textvariable=self.etat_var, values=["Tous", "En attente", "Versé", "Payé", "Impayé", "Retourné"], state="readonly", width=12).pack(side="left")
        self.etat_var.trace("w", self.filter_data)
        
        # Table
        columns = ("ID", "Type", "Numéro", "Banque", "Tiers", "Montant", "Échéance", "État", "Date Enc.")
        self.tree = ttk.Treeview(self.window, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)
            
        self.tree.column("ID", width=40)
        self.tree.column("Tiers", width=200)
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        
        from table_styling import apply_zebra_tags
        apply_zebra_tags(self.tree)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="#f5f6fa", pady=10)
        btn_frame.pack(fill="x")
        
        tk.Button(btn_frame, text="Marquer comme Versé", bg="#27ae60", fg="white", command=lambda: self.update_status("Versé")).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Marquer comme Payé", bg="#2980b9", fg="white", command=lambda: self.update_status("Payé")).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Marquer comme Impayé", bg="#c0392b", fg="white", command=lambda: self.update_status("Impayé")).pack(side="left", padx=10)
        
        tk.Button(btn_frame, text="Ajouter Chèque Client", bg="#e67e22", fg="white", command=lambda: self.add_cheque("client")).pack(side="right", padx=10)
        tk.Button(btn_frame, text="Actualiser", bg="#95a5a6", fg="white", command=self.load_data).pack(side="right", padx=10)
        
        self.data = []
        self.load_data()
        
    def load_data(self):
        import sqlite3
        from database import DB_NAME
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.data = []
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, type, numero, banque, client_name, montant, date_cheque, etat, date_encaissement FROM cheques ORDER BY date_cheque")
            rows = cursor.fetchall()
            
            p_portefeuille = 0
            p_verse = 0
            p_impaye = 0
            
            for row in rows:
                self.data.append(row)
                amt = row[5] or 0
                etat = row[7]
                if etat == "En attente": p_portefeuille += amt
                elif etat == "Versé": p_verse += amt
                elif etat == "Impayé": p_impaye += amt
                
            conn.close()
            
            self.lbl_stats.config(text=f"En Portefeuille: {p_portefeuille:,.3f} DT  |  Versés: {p_verse:,.3f} DT  |  Impayés: {p_impaye:,.3f} DT")
            self.filter_data()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur chargement: {e}")

    def filter_data(self, *args):
        query = self.search_var.get().lower()
        f_type = self.type_var.get()
        f_etat = self.etat_var.get()
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for row in self.data:
            # row: id, type, num, bank, client, amount, date, etat, date_enc
            if f_type != "Tous" and row[1].lower() != f_type.lower(): continue
            if f_etat != "Tous" and row[7] != f_etat: continue
            
            if (query in str(row[2]).lower() or 
                query in str(row[3]).lower() or 
                query in str(row[4]).lower()):
                
                tags = ('oddrow',) if len(self.tree.get_children()) % 2 != 0 else ('evenrow',)
                if row[7] == "Impayé": tags = ("impaye",)
                
                self.tree.insert("", "end", values=(
                    row[0], row[1], row[2], row[3], row[4], 
                    f"{row[5]:,.3f}", row[6], row[7], row[8] or ""
                ), tags=tags)
                
        self.tree.tag_configure("impaye", background="#ffcccc", foreground="#c0392b")

    def update_status(self, new_status):
        sel = self.tree.selection()
        if not sel: return
        
        cid = self.tree.item(sel[0])['values'][0]
        
        import sqlite3
        from database import DB_NAME
        from datetime import date
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("UPDATE cheques SET etat=?, date_encaissement=? WHERE id=?", (new_status, date.today(), cid))
            conn.commit()
            conn.close()
            self.load_data()
            messagebox.showinfo("Succès", f"Chèque marqué comme {new_status}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def add_cheque(self, c_type):
        # Todo: Simple popup to add cheque manually
        pass

class BalanceWindow:
    def __init__(self, parent):
        messagebox.showinfo("Balance",
                           "Module de balance comptable\n\n"
                           "Fonctionnalités:\n"
                           "• Balance générale\n"
                           "• Balance âgée\n"
                           "• Rapports\n\n"
                           "Statut: Prêt pour implémentation")

class FichesCompensationWindow:
    def __init__(self, parent):
        messagebox.showinfo("Fiches de Compensation",
                           "Module de compensation\n\n"
                           "Fonctionnalités:\n"
                           "• Créer compensations\n"
                           "• Suivre les soldes\n"
                           "• Historique\n\n"
                           "Statut: Prêt pour implémentation")

class ArchiveEncours:
    def __init__(self, parent):
        messagebox.showinfo("Archive Encours",
                           "Module d'archivage des encours\n\n"
                           "Fonctionnalités:\n"
                           "• Archiver les encours\n"
                           "• Recherche\n"
                           "• Restauration\n\n"
                           "Statut: Prêt pour implémentation")

# Additional Purchase Features
class ArticleACommanderWindow:
    def __init__(self, parent):
        messagebox.showinfo("Articles à Commander",
                           "Rapport des articles à commander\n\n"
                           "Fonctionnalités:\n"
                           "• Seuils de réapprovisionnement\n"
                           "• Suggestions de commande\n"
                           "• Génération automatique\n\n"
                           "Statut: Prêt pour implémentation")

class RecapitulatifAchatWindow:
    def __init__(self, parent):
        messagebox.showinfo("Récapitulatif Achats",
                           "Récapitulatif détaillé des achats\n\n"
                           "Fonctionnalités:\n"
                           "• Synthèse des achats\n"
                           "• Analyse par période\n"
                           "• Export\n\n"
                           "Statut: Prêt pour implémentation")

class TaxeReportsWindow:
    def __init__(self, parent):
        messagebox.showinfo("Rapports de Taxe",
                           "Module de rapports fiscaux\n\n"
                           "Fonctionnalités:\n"
                           "• Déclarations TVA\n"
                           "• Rapports fiscaux\n"
                           "• Export comptable\n\n"
                           "Statut: Prêt pour implémentation")

# Inventory & Stock Advanced
class TransfertStockWindow:
    def __init__(self, parent):
        messagebox.showinfo("Transfert de Stock",
                           "Module de transfert entre dépôts\n\n"
                           "Fonctionnalités:\n"
                           "• Créer transferts\n"
                           "• Suivre les mouvements\n"
                           "• Historique\n\n"
                           "Statut: Prêt pour implémentation")

class AjustementStockWindow:
    def __init__(self, parent):
        messagebox.showinfo("Ajustement de Stock",
                           "Module d'ajustement de stock\n\n"
                           "Fonctionnalités:\n"
                           "• Corrections de stock\n"
                           "• Pertes et casses\n"
                           "• Justifications\n\n"
                           "Statut: Prêt pour implémentation")

class ValorisationStockWindow:
    def __init__(self, parent):
        messagebox.showinfo("Valorisation du Stock",
                           "Module de valorisation du stock\n\n"
                           "Fonctionnalités:\n"
                           "• Valeur du stock\n"
                           "• Méthodes de valorisation\n"
                           "• Rapports financiers\n\n"
                           "Statut: Prêt pour implémentation")

# Additional placeholders for remaining features
def create_placeholder(title, description):
    """Factory function for creating placeholder windows"""
    class PlaceholderWindow:
        def __init__(self, parent):
            messagebox.showinfo(title, f"{description}\n\nStatut: Prêt pour implémentation")
    return PlaceholderWindow
