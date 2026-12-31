import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from database import DB_NAME
from datetime import datetime
import tkcalendar
from table_styling import apply_global_style, create_styled_table

class ReceptionHistoryView:
    def __init__(self, parent):
        self.parent = parent
        self.setup_ui()
        self.load_history()

    def setup_ui(self):
        # Main container
        self.main_frame = tk.Frame(self.parent, bg="white")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Header
        header = tk.Frame(self.main_frame, bg="white")
        header.pack(fill="x", pady=(0, 20))

        tk.Label(header, text="🗄️ Historique des Bons de Livraison (Achats)", 
                 font=("Segoe UI", 18, "bold"), bg="white", fg="#2c3e50").pack(side="left")

        # Search Bar
        search_frame = tk.Frame(header, bg="#f1f2f6", padx=10)
        search_frame.pack(side="right", padx=10)
        tk.Label(search_frame, text="🔍", bg="#f1f2f6", font=("Segoe UI", 12)).pack(side="left")
        
        self.entry_search = tk.Entry(search_frame, bg="#f1f2f6", font=("Segoe UI", 11), width=30, relief="flat")
        self.entry_search.pack(side="left", padx=10, pady=8)
        self.entry_search.bind("<KeyRelease>", lambda e: self.load_history())
        self.entry_search.focus_set()

        # Date Filter
        tk.Label(header, text="Date:", bg="white", font=("Segoe UI", 9)).pack(side="right", padx=(20, 5))
        self.date_filter = tkcalendar.DateEntry(header, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_filter.pack(side="right", padx=5)
        self.date_filter.bind("<<DateEntrySelected>>", lambda e: self.load_history())
        
        # Checkbox to ignore date
        self.var_use_date = tk.BooleanVar(value=False)
        tk.Checkbutton(header, text="Filtrer par date", variable=self.var_use_date, bg="white", font=("Segoe UI", 8), command=self.load_history).pack(side="right")

        # Stats Overlay (Optional - Total count)
        self.lbl_count = tk.Label(self.main_frame, text="Total: 0 documents", font=("Segoe UI", 9, "italic"), bg="white", fg="gray")
        self.lbl_count.pack(anchor="e", padx=5)

        # Table
        cols = ("Référence", "Date", "Fournisseur", "N° BL Fr", "Montant TTC", "Statut")
        widths = [150, 100, 250, 150, 120, 100]
        self.tree, vsb, hsb, container = create_styled_table(self.main_frame, cols, widths, height=20)
        container.pack(fill="both", expand=True)

        for col in ["Référence", "Date", "Montant TTC", "Statut"]:
            self.tree.column(col, anchor="center")

        self.tree.bind("<Double-1>", lambda e: self.open_selected_bl())

        apply_global_style(self.parent)

    def load_history(self):
        filter_text = self.entry_search.get()
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            query = """
                SELECT reference, doc_date, supplier_name, reference, total_ttc, status 
                FROM purchase_documents 
                WHERE doc_type = 'Bon de Réception'
            """
            params = []
            
            if filter_text:
                query += " AND (reference LIKE ? OR supplier_name LIKE ?)"
                params.extend([f"%{filter_text}%", f"%{filter_text}%"])
            
            if self.var_use_date.get():
                query += " AND doc_date = ?"
                params.append(self.date_filter.get_date().strftime("%Y-%m-%d"))
                
            query += " ORDER BY id DESC"
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            for row in rows:
                formatted_row = list(row)
                formatted_row[4] = f"{row[4]:.3f}" if row[4] else "0.000"
                self.tree.insert("", "end", values=formatted_row)
            
            self.lbl_count.config(text=f"Total: {len(rows)} document(s) trouvé(s)")
            conn.close()
        except Exception as e:
            print(f"Error loading history: {e}")

    def open_selected_bl(self):
        sel = self.tree.selection()
        if not sel: return
        ref = self.tree.item(sel[0])['values'][0]
        BonReceptionViewer(self.parent, ref)

class BonReceptionViewer:
    def __init__(self, parent, doc_ref):
        self.window = tk.Toplevel(parent)
        self.window.title(f"Détails Bon de Réception - {doc_ref}")
        self.window.geometry("1000x700")
        self.window.state("zoomed")
        self.window.configure(bg="#f5f6fa")
        self.doc_ref = doc_ref
        
        self.setup_ui()
        self.load_data()
        apply_global_style(self.window)

    def setup_ui(self):
        # Header Area
        header = tk.Frame(self.window, bg="white", relief="solid", bd=1, padx=20, pady=15)
        header.pack(fill="x", padx=10, pady=10)
        
        tk.Label(header, text=f"BON DE RÉCEPTION: {self.doc_ref}", font=("Segoe UI", 16, "bold"), bg="white", fg="#2c3e50").pack(anchor="w")
        
        self.info_grid = tk.Frame(header, bg="white", pady=10)
        self.info_grid.pack(fill="x")
        
        # Table of Lines
        container = tk.Frame(self.window, bg="white", relief="solid", bd=1)
        container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        cols = ("Ref / CB", "Désignation", "Qte Cmd", "Qte Reçue", "P.U. H.T", "Total H.T")
        widths = [120, 300, 100, 100, 100, 100]
        self.tree, vsb, hsb, table_container = create_styled_table(container, cols, widths)
        table_container.pack(fill="both", expand=True, padx=5, pady=5)
        
        for col in ["Qte Cmd", "Qte Reçue", "P.U. H.T", "Total H.T"]:
            self.tree.column(col, anchor="e")

        # Footer Actions
        footer = tk.Frame(self.window, bg="#ecf0f1", height=50)
        footer.pack(fill="x", side="bottom")
        
        tk.Button(footer, text="🖨️ Imprimer", bg="#3498db", fg="white", font=("Segoe UI", 10, "bold"), 
                  relief="flat", padx=20, pady=8, command=self.print_bl).pack(side="right", padx=10, pady=5)
        tk.Button(footer, text="Fermer", bg="#95a5a6", fg="white", font=("Segoe UI", 10), 
                  relief="flat", padx=20, pady=8, command=self.window.destroy).pack(side="right", padx=10, pady=5)

    def print_bl(self):
        from printing_bl_utils import generate_bl_pdf, open_pdf
        pdf_path = generate_bl_pdf(self.doc_ref)
        if pdf_path:
            open_pdf(pdf_path)
            messagebox.showinfo("Impression", "Document envoyé à l'imprimante.", parent=self.window)
        else:
            messagebox.showerror("Erreur", "Impossible d'imprimer ce document.", parent=self.window)

    def load_data(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # Fetch Header Detail
            cursor.execute("""
                SELECT pr.reception_date, pr.depot_name, pr.supplier_ref, f.raison_sociale, pr.total_ttc, pr.id
                FROM purchase_receptions pr
                LEFT JOIN fournisseurs f ON pr.supplier_id = f.id
                WHERE pr.reception_number = ?
            """, (self.doc_ref,))
            header = cursor.fetchone()
            
            if not header:
                # Try doc_ref as id? Or doc_ref might be the unique reference but some tables use 'reference'
                cursor.execute("""
                    SELECT doc_date, 'Dépôt Principal', reference, supplier_name, total_ttc, id
                    FROM purchase_documents
                    WHERE reference = ?
                """, (self.doc_ref,))
                header = cursor.fetchone()

            if header:
                date, depot, bl_num, supplier, total, rec_id = header
                infos = [
                    ("Fournisseur:", supplier),
                    ("Date:", date),
                    ("N° BL Fr:", bl_num),
                    ("Dépôt:", depot),
                    ("Total TTC:", f"{total:.3f} DT" if total else "0.000 DT")
                ]
                for i, (lab, val) in enumerate(infos):
                    tk.Label(self.info_grid, text=lab, bg="white", font=("Segoe UI", 9, "bold"), fg="gray").grid(row=i//3, column=(i%3)*2, sticky="w", padx=(0, 10))
                    tk.Label(self.info_grid, text=val, bg="white", font=("Segoe UI", 10)).grid(row=i//3, column=(i%3)*2+1, sticky="w", padx=(0, 30))

                # Fetch Lines
                # If we have rec_id, use purchase_reception_lines
                cursor.execute("""
                    SELECT product_ref, designation, quantity_ordered, quantity_received, unit_price_ht
                    FROM purchase_reception_lines
                    WHERE reception_id = ?
                """, (rec_id,))
                lines = cursor.fetchall()
                
                for r in lines:
                    ref, name, q_ord, q_rec, price = r
                    total_l = q_rec * price if q_rec and price else 0
                    self.tree.insert("", "end", values=(ref, name, q_ord, q_rec, f"{price:.3f}", f"{total_l:.3f}"))
            
            conn.close()
        except Exception as e:
            print(f"Error loading BL detail: {e}")
            messagebox.showerror("Erreur", f"Impossible de charger les détails: {e}")
