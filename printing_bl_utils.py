import sqlite3
import os
import re
import platform
import subprocess
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors
from database import DB_NAME, get_db_connection

def generate_bl_pdf(doc_ref):
    """
    Generates a professional PDF for a Bon de Livraison (BL).
    Returns the path to the generated PDF.
    """
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Fetch Header Info
        from_purchase_doc = False
        cursor.execute("""
            SELECT pr.reception_date, pr.depot_name, pr.supplier_ref, f.raison_sociale, f.matricule_fiscal, pr.total_ttc, pr.id, pr.notes
            FROM purchase_receptions pr
            LEFT JOIN fournisseurs f ON pr.supplier_id = f.id
            WHERE pr.reception_number = ?
        """, (doc_ref,))
        header = cursor.fetchone()
        
        if not header:
            # Try purchase_documents
            cursor.execute("""
                SELECT doc_date, 'Dépôt Principal', reference, supplier_name, '', total_ttc, id, notes
                FROM purchase_documents
                WHERE reference = ?
            """, (doc_ref,))
            header = cursor.fetchone()
            from_purchase_doc = True
            
        if not header:
            raise ValueError(f"Document {doc_ref} not found.")

        date, depot, bl_fr, supplier, supplier_mf, total_ttc, rec_id, notes = header
        
        # 2. Fetch Lines from the matching parent table
        if from_purchase_doc:
            cursor.execute("""
                SELECT product_ref, designation, quantity, price_ht
                FROM purchase_document_lines
                WHERE doc_id = ?
            """, (rec_id,))
        else:
            cursor.execute("""
                SELECT product_ref, designation, quantity_received, unit_price_ht
                FROM purchase_reception_lines
                WHERE reception_id = ?
            """, (rec_id,))
        lines = cursor.fetchall()
        
        # 3. Create PDF with path-traversal protection
        output_dir = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports", "bl"))
        os.makedirs(output_dir, exist_ok=True)
        safe_ref = re.sub(r'[^A-Za-z0-9._-]', '_', str(doc_ref)).strip('._') or "document"
        pdf_path = os.path.realpath(os.path.join(output_dir, f"BL_{safe_ref}.pdf"))
        if not pdf_path.startswith(output_dir + os.sep):
            raise ValueError("Invalid document reference path.")
        
        c = canvas.Canvas(pdf_path, pagesize=A4)
        width, height = A4
        
        # Header Styling
        c.setFont("Helvetica-Bold", 16)
        c.drawCentredString(width/2, height - 2*cm, "BON DE RÉCEPTION (B.L)")
        
        c.setFont("Helvetica", 10)
        c.drawCentredString(width/2, height - 2.6*cm, f"Référence Interne: {doc_ref}")
        
        # Company Info (Left) - Placeholder or from DB if available
        # we can fetch company_info like R.S. generator does
        c.setFont("Helvetica-Bold", 10)
        c.drawString(2*cm, height - 4*cm, "DESTINATAIRE (Dépôt):")
        c.setFont("Helvetica", 10)
        c.drawString(2*cm, height - 4.5*cm, f"Datly Supermarket")
        c.drawString(2*cm, height - 5.0*cm, f"Dépôt: {depot or 'Principal'}")
        
        # Supplier Info (Right)
        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(width - 2*cm, height - 4*cm, "FOURNISSEUR:")
        c.setFont("Helvetica", 10)
        c.drawRightString(width - 2*cm, height - 4.5*cm, f"{supplier}")
        c.drawRightString(width - 2*cm, height - 5.0*cm, f"MF: {supplier_mf or 'Non spécifié'}")
        c.drawRightString(width - 2*cm, height - 5.5*cm, f"B.L Fournisseur: {bl_fr or 'N/A'}")
        
        # Date
        c.drawRightString(width - 2*cm, height - 6.5*cm, f"Date: {date}")
        
        # Table Header
        y = height - 8*cm
        c.setFillColor(colors.lightgrey)
        c.rect(2*cm, y, width - 4*cm, 0.7*cm, fill=1)
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 9)
        
        c.drawString(2.2*cm, y + 0.2*cm, "REF / C.B")
        c.drawString(5*cm, y + 0.2*cm, "DÉSIGNATION")
        c.drawRightString(14*cm, y + 0.2*cm, "QTÉ REÇUE")
        c.drawRightString(16.5*cm, y + 0.2*cm, "P.U. H.T")
        c.drawRightString(19*cm, y + 0.2*cm, "TOTAL H.T")
        
        y -= 0.5*cm
        c.setFont("Helvetica", 9)
        
        total_ht = 0
        for line in lines:
            if y < 3*cm: # New page
                c.showPage()
                y = height - 2*cm
                c.setFont("Helvetica", 9)
            
            ref, name, q_rec, price = line
            price = price or 0
            q_rec = q_rec or 0
            line_total = q_rec * price
            total_ht += line_total
            
            c.drawString(2.2*cm, y, str(ref))
            # Truncate designation if too long
            disp_name = (name[:45] + '..') if len(name) > 45 else name
            c.drawString(5*cm, y, disp_name)
            c.drawRightString(14*cm, y, f"{q_rec:g}")
            c.drawRightString(16.5*cm, y, f"{price:.3f}")
            c.drawRightString(19*cm, y, f"{line_total:.3f}")
            
            y -= 0.6*cm
            c.line(2*cm, y + 0.1*cm, width - 2*cm, y + 0.1*cm)
            y -= 0.2*cm

        # Footer / Totals
        if y < 5*cm:
            c.showPage()
            y = height - 2*cm

        y -= 1*cm
        c.setFont("Helvetica-Bold", 11)
        c.drawRightString(width - 2*cm, y, f"TOTAL NET H.T: {total_ht:.3f} DT")
        y -= 0.6*cm
        c.drawRightString(width - 2*cm, y, f"TVA & TAXES: ESTIMÉ")
        y -= 0.6*cm
        c.setFont("Helvetica-Bold", 14)
        c.drawRightString(width - 2*cm, y, f"TOTAL T.T.C: {total_ttc:.3f} DT")
        
        # Notes
        if notes:
            y -= 2*cm
            c.setFont("Helvetica-Bold", 10)
            c.drawString(2*cm, y, "Notes:")
            c.setFont("Helvetica", 9)
            c.drawString(2*cm, y - 0.5*cm, notes[:100])

        c.setFont("Helvetica-Oblique", 8)
        c.drawCentredString(width/2, 1.5*cm, "Document généré par Datly Supermarket. Merci pour votre confiance.")
        
        c.save()
        return pdf_path
    except Exception as e:
        print(f"Error generating BL PDF: {e}")
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

def open_pdf(pdf_path):
    """Opens the PDF file using the default system viewer across OSes."""
    if pdf_path and os.path.exists(pdf_path):
        sys_name = platform.system()
        if sys_name == "Windows":
            os.startfile(pdf_path)
        elif sys_name == "Darwin":
            subprocess.Popen(["open", pdf_path])
        else:
            subprocess.Popen(["xdg-open", pdf_path])
    else:
        print(f"Warning: PDF file not found at {pdf_path}")
