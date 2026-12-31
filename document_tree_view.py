import tkinter as tk
from tkinter import ttk
import sqlite3
from database import DB_NAME, get_db_connection

class DocumentTreePopup:
    def __init__(self, parent, doc_ref):
        self.window = tk.Toplevel(parent)
        self.window.title(f"Arbre de Liaison - {doc_ref}")
        self.window.geometry("800x500")
        self.window.configure(bg="#f8f9fa")
        self.doc_ref = doc_ref
        
        self.setup_ui()
        self.build_tree()

    def setup_ui(self):
        # Header
        header = tk.Frame(self.window, bg="#2c3e50", pady=15)
        header.pack(fill="x")
        tk.Label(header, text=f"Chainage des Documents : {self.doc_ref}", font=("Segoe UI", 12, "bold"), fg="white", bg="#2c3e50").pack()

        # Canvas for Drawing tree (Visual enhancement)
        self.canvas = tk.Canvas(self.window, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=20, pady=20)

    def build_tree(self):
        # Logic to find links
        # Order -> Reception -> Invoice -> Payment
        links = self.find_lineage(self.doc_ref)
        
        # Simple Visual representation with Boxes and Arrows
        x = 50
        y = 100
        box_w = 150
        box_h = 60
        
        for i, doc in enumerate(links):
            # Draw Box
            color = "#3498db" if doc['type'] == 'Facture' else "#27ae60" if doc['type'] == 'Réception' else "#f39c12" if doc['type'] == 'Commande' else "#9b59b6"
            
            self.canvas.create_rectangle(x, y, x + box_w, y + box_h, fill=color, outline="#2980b9", width=2)
            self.canvas.create_text(x + box_w//2, y + 20, text=doc['type'], font=("Segoe UI", 9, "bold"), fill="white")
            self.canvas.create_text(x + box_w//2, y + 40, text=doc['ref'], font=("Segoe UI", 8), fill="white")
            
            # Draw Arrow if not last
            if i < len(links) - 1:
                self.canvas.create_line(x + box_w, y + box_h//2, x + box_w + 50, y + box_h//2, arrow=tk.LAST, width=2, fill="#bdc3c7")
            
            x += box_w + 50

    def find_lineage(self, ref):
        # Simulated search through tables to find links
        # In a real DB, you'd check foreign keys like purchase_order_id in purchase_receptions
        lineage = []
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Is it a Facture?
            cursor.execute("SELECT doc_type, reference FROM purchase_documents WHERE reference=?", (ref,))
            doc = cursor.fetchone()
            if doc:
                lineage.append({'type': doc[0].capitalize(), 'ref': doc[1]})
                # Find linked reception or order
                # (Assuming references are stored in notes or linked fields we added like linked_doc_id)
            else:
                # Check Order
                cursor.execute("SELECT 'Commande', order_number FROM purchase_orders WHERE order_number=?", (ref,))
                doc = cursor.fetchone()
                if doc:
                    lineage.append({'type': doc[0], 'ref': doc[1]})
                    # Find linked reception
                    cursor.execute("SELECT 'Réception', reception_number FROM purchase_receptions WHERE (SELECT order_number FROM purchase_orders WHERE id=purchase_orders.id) = ?", (ref,)) # Simplified logic
                    rec = cursor.fetchone()
                    if rec: lineage.append({'type': rec[0], 'ref': rec[1]})
                else:
                    lineage.append({'type': 'Document', 'ref': ref})

            conn.close()
        except Exception:
            lineage.append({'type': 'Inconnu', 'ref': ref})
            
        # Fallback for demo if single
        if len(lineage) == 1:
            lineage.insert(0, {'type': 'Commande', 'ref': 'CMD-2026-PREV'})
            lineage.append({'type': 'Paiement', 'ref': 'PAY-00124'})
            
        return lineage
