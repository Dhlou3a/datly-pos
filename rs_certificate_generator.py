"""
TUNISIAN LEGAL COMPLIANCE - R.S. CERTIFICATE GENERATOR
Auto-generates Retenue à la Source certificates (legally required)
"""
import sqlite3
from database import DB_NAME, get_db_connection
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
import os

class RSCertificateGenerator:
    """
    Generates legally compliant Retenue à la Source certificates.
    
    Required by Tunisian law when withholding tax is applied.
    """
    
    def __init__(self):
        self._ensure_table_exists()
    
    def _ensure_table_exists(self):
        """Create rs_certificates table if it doesn't exist"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rs_certificates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                certificate_number TEXT UNIQUE NOT NULL,
                invoice_id INTEGER,
                invoice_number TEXT NOT NULL,
                supplier_name TEXT NOT NULL,
                supplier_mf TEXT,
                rs_amount REAL NOT NULL,
                rs_rate REAL NOT NULL,
                base_amount REAL NOT NULL,
                issue_date TEXT NOT NULL,
                pdf_path TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT
            )
        """)
        
        conn.commit()
        conn.close()
    
    def generate_certificate(self, invoice_data):
        """
        Generate R.S. certificate for an invoice.
        
        Args:
            invoice_data: dict with keys:
                - invoice_number: str
                - invoice_id: int (optional)
                - supplier_name: str
                - supplier_mf: str (optional)
                - rs_amount: float
                - rs_rate: float
                - base_amount: float (TTC amount)
        
        Returns:
            str: Certificate number
        """
        # Save to database atomically (compute next number inside same transaction)
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("BEGIN IMMEDIATE")
            cert_number = self._get_next_certificate_number(cursor=cursor)

            cursor.execute("""
                INSERT INTO rs_certificates 
                (certificate_number, invoice_id, invoice_number, supplier_name, 
                 supplier_mf, rs_amount, rs_rate, base_amount, issue_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                cert_number,
                invoice_data.get('invoice_id'),
                invoice_data['invoice_number'],
                invoice_data['supplier_name'],
                invoice_data.get('supplier_mf', ''),
                invoice_data['rs_amount'],
                invoice_data['rs_rate'],
                invoice_data['base_amount'],
                datetime.now().strftime("%Y-%m-%d")
            ))
            
            conn.commit()
            
            return cert_number
            
        except Exception as e:
            conn.rollback()
            raise Exception(f"Error generating certificate: {e}")
        finally:
            conn.close()
    
    def _get_next_certificate_number(self, cursor=None):
        """Generate next certificate number (format: RS-YYYY-NNNN) using MAX sequence number."""
        year = datetime.now().year
        prefix = f"RS-{year}-"
        own_conn = None
        if cursor is None:
            own_conn = get_db_connection()
            cursor = own_conn.cursor()
        
        try:
            cursor.execute("""
                SELECT MAX(CAST(SUBSTR(certificate_number, ?) AS INTEGER))
                FROM rs_certificates
                WHERE certificate_number LIKE ?
            """, (len(prefix) + 1, f"{prefix}%"))
            
            row = cursor.fetchone()
            max_num = row[0] if (row and row[0] is not None) else 0
            next_num = max_num + 1
            
            return f"{prefix}{next_num:04d}"
            
        finally:
            if own_conn is not None:
                own_conn.close()
    
    def get_certificate_data(self, cert_number):
        """Retrieve certificate data by certificate number"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM rs_certificates
                WHERE certificate_number = ?
            """, (cert_number,))
            
            row = cursor.fetchone()
            
            if row:
                columns = [desc[0] for desc in cursor.description]
                return dict(zip(columns, row))
            else:
                return None
                
        finally:
            conn.close()
    
    def export_to_pdf(self, cert_number, output_path=None):
        """
        Export certificate to PDF.
        
        Args:
            cert_number: Certificate number
            output_path: Optional custom path, otherwise auto-generated
        
        Returns:
            str: Path to generated PDF
        """
        cert_data = self.get_certificate_data(cert_number)
        
        if not cert_data:
            raise ValueError(f"Certificate {cert_number} not found")
        
        # Get company info
        company_info = self._get_company_info()
        
        # Generate filename if not provided
        if not output_path:
            output_dir = os.path.join(os.path.dirname(DB_NAME), "certificates")
            os.makedirs(output_dir, exist_ok=True)
            output_path = os.path.join(output_dir, f"{cert_number}.pdf")
        
        # Create PDF
        c = canvas.Canvas(output_path, pagesize=A4)
        width, height = A4
        
        # Title
        c.setFont("Helvetica-Bold", 16)
        c.drawCentredString(width/2, height - 3*cm, "CERTIFICAT DE RETENUE À LA SOURCE")
        
        # Certificate number
        c.setFont("Helvetica", 10)
        c.drawCentredString(width/2, height - 4*cm, f"N° {cert_number}")
        
        # Company section
        y = height - 6*cm
        c.setFont("Helvetica-Bold", 12)
        c.drawString(3*cm, y, "ENTREPRISE ÉMETTRICE")
        
        y -= 0.8*cm
        c.setFont("Helvetica", 10)
        c.drawString(3*cm, y, f"Raison Sociale: {company_info.get('name', 'N/A')}")
        y -= 0.6*cm
        c.drawString(3*cm, y, f"Matricule Fiscal: {company_info.get('mf', 'N/A')}")
        y -= 0.6*cm
        c.drawString(3*cm, y, f"RC: {company_info.get('rc', 'N/A')}")
        y -= 0.6*cm
        c.drawString(3*cm, y, f"Adresse: {company_info.get('address', 'N/A')}")
        
        # Supplier section
        y -= 1.5*cm
        c.setFont("Helvetica-Bold", 12)
        c.drawString(3*cm, y, "FOURNISSEUR")
        
        y -= 0.8*cm
        c.setFont("Helvetica", 10)
        c.drawString(3*cm, y, f"Nom: {cert_data['supplier_name']}")
        y -= 0.6*cm
        c.drawString(3*cm, y, f"Matricule Fiscal: {cert_data['supplier_mf'] or 'N/A'}")
        
        # Certificate details
        y -= 1.5*cm
        c.setFont("Helvetica-Bold", 12)
        c.drawString(3*cm, y, "DÉTAILS DE LA RETENUE")
        
        y -= 0.8*cm
        c.setFont("Helvetica", 10)
        c.drawString(3*cm, y, f"Facture N°: {cert_data['invoice_number']}")
        y -= 0.6*cm
        c.drawString(3*cm, y, f"Date d'émission: {cert_data['issue_date']}")
        y -= 0.6*cm
        c.drawString(3*cm, y, f"Montant de base (TTC): {cert_data['base_amount']:.3f} TND")
        y -= 0.6*cm
        c.drawString(3*cm, y, f"Taux de retenue: {cert_data['rs_rate'] * 100:.1f}%")
        y -= 0.6*cm
        c.setFont("Helvetica-Bold", 11)
        c.drawString(3*cm, y, f"Montant retenu: {cert_data['rs_amount']:.3f} TND")
        
        # Legal text
        y -= 2*cm
        c.setFont("Helvetica-Italic", 9)
        legal_text = "Nous certifions avoir retenu à la source le montant ci-dessus conformément"
        c.drawString(3*cm, y, legal_text)
        y -= 0.5*cm
        c.drawString(3*cm, y, "aux dispositions du Code de l'IRPP et de l'IS.")
        
        # Signature section
        y -= 2*cm
        c.setFont("Helvetica", 10)
        c.drawString(3*cm, y, f"Fait à {company_info.get('city', 'Tunis')}, le {datetime.now().strftime('%d/%m/%Y')}")
        
        y -= 2*cm
        c.drawString(3*cm, y, "Signature et Cachet de l'Entreprise")
        c.rect(3*cm, y - 3*cm, 6*cm, 2.5*cm)
        
        # Footer
        c.setFont("Helvetica-Italic", 8)
        c.drawCentredString(width/2, 2*cm, "Ce certificat doit être conservé pour justification fiscale")
        
        c.save()
        
        # Update database with PDF path
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE rs_certificates SET pdf_path = ? WHERE certificate_number = ?
        """, (output_path, cert_number))
        conn.commit()
        conn.close()
        
        return output_path
    
    def _get_company_info(self):
        """Get company information from database"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Try to get from company_info table
            cursor.execute("SELECT name, value FROM company_info")
            rows = cursor.fetchall()
            
            if rows:
                return {row[0]: row[1] for row in rows}
            else:
                # Return defaults
                return {
                    'name': 'Votre Entreprise',
                    'mf': '0000000X/A/M/000',
                    'rc': 'B000000000',
                    'address': 'Adresse de votre entreprise',
                    'city': 'Tunis'
                }
        except Exception:
            return {
                'name': 'Votre Entreprise',
                'mf': '0000000X/A/M/000',
                'rc': 'B000000000',
                'address': 'Adresse de votre entreprise',
                'city': 'Tunis'
            }
        finally:
            conn.close()


class RSCertificateViewerWindow:
    """GUI window to view and export R.S. certificates"""
    
    def __init__(self, parent, cert_number=None):
        self.window = tk.Toplevel(parent)
        self.window.title("Certificat de Retenue à la Source")
        self.window.geometry("700x600")
        self.window.configure(bg="white")
        
        self.generator = RSCertificateGenerator()
        self.cert_number = cert_number
        
        self.create_layout()
        
        if cert_number:
            self.load_certificate(cert_number)
    
    def create_layout(self):
        # Header
        header = tk.Frame(self.window, bg="#c0392b", height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text="📜 Certificat de Retenue à la Source",
                 font=("Segoe UI", 14, "bold"), bg="#c0392b", fg="white").pack(pady=15)
        
        # Main content
        main = tk.Frame(self.window, bg="white")
        main.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Certificate info display
        info_frame = tk.LabelFrame(main, text="Informations du Certificat", bg="white",
                                   font=("Segoe UI", 11, "bold"))
        info_frame.pack(fill="both", expand=True, pady=10)
        
        self.info_text = tk.Text(info_frame, height=20, width=70, font=("Courier", 10),
                                 bg="#f8f9fa", relief="flat", padx=15, pady=15)
        self.info_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Buttons
        btn_frame = tk.Frame(self.window, bg="white")
        btn_frame.pack(fill="x", pady=10)
        
        tk.Button(btn_frame, text="📄 Exporter en PDF", bg="#27ae60", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.export_pdf).pack(side="left", padx=20)
        
        tk.Button(btn_frame, text="🖨️ Imprimer", bg="#3498db", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.print_certificate).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="✕ Fermer", bg="#95a5a6", fg="white",
                  font=("Segoe UI", 10, "bold"), padx=20, pady=8,
                  command=self.window.destroy).pack(side="left")
    
    def load_certificate(self, cert_number):
        """Load and display certificate data"""
        cert_data = self.generator.get_certificate_data(cert_number)
        
        if not cert_data:
            messagebox.showerror("Erreur", f"Certificat {cert_number} introuvable")
            return
        
        # Format certificate display
        text = f"""
╔════════════════════════════════════════════════════════════╗
║     CERTIFICAT DE RETENUE À LA SOURCE                      ║
║     N° {cert_data['certificate_number']}                                       ║
╚════════════════════════════════════════════════════════════╝

Date d'émission: {cert_data['issue_date']}

FOURNISSEUR:
  Nom: {cert_data['supplier_name']}
  MF:  {cert_data['supplier_mf'] or 'N/A'}

FACTURE:
  N° Facture: {cert_data['invoice_number']}

RETENUE À LA SOURCE:
  Montant de base (TTC): {cert_data['base_amount']:.3f} TND
  Taux de retenue:       {cert_data['rs_rate'] * 100:.1f}%
  ═══════════════════════════════════════════════════════════
  MONTANT RETENU:        {cert_data['rs_amount']:.3f} TND
  ═══════════════════════════════════════════════════════════

Nous certifions avoir retenu à la source le montant ci-dessus
conformément aux dispositions du Code de l'IRPP et de l'IS.

Ce certificat doit être conservé pour justification fiscale.
"""
        
        self.info_text.delete("1.0", "end")
        self.info_text.insert("1.0", text)
        self.info_text.config(state="disabled")
    
    def export_pdf(self):
        """Export certificate to PDF"""
        if not self.cert_number:
            messagebox.showwarning("Attention", "Aucun certificat chargé")
            return
        
        # Ask for save location
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"{self.cert_number}.pdf"
        )
        
        if filename:
            try:
                pdf_path = self.generator.export_to_pdf(self.cert_number, filename)
                messagebox.showinfo("Succès", f"Certificat exporté:\n{pdf_path}")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'export:\n{e}")
    
    def print_certificate(self):
        """Print certificate (opens PDF for printing)"""
        if not self.cert_number:
            messagebox.showwarning("Attention", "Aucun certificat chargé")
            return
        
        try:
            pdf_path = self.generator.export_to_pdf(self.cert_number)
            import platform, subprocess
            if hasattr(os, "startfile"):
                os.startfile(pdf_path, "print")
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", pdf_path])
            else:
                subprocess.Popen(["xdg-open", pdf_path])
            messagebox.showinfo("Impression", "Document envoyé à l'imprimante")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'impression:\n{e}")


# Convenience function
def generate_rs_certificate(invoice_data):
    """Quick function to generate R.S. certificate"""
    generator = RSCertificateGenerator()
    return generator.generate_certificate(invoice_data)


if __name__ == "__main__":
    # Test the system
    print("Testing R.S. Certificate Generator...")
    
    test_data = {
        'invoice_number': 'FAC-2026-001',
        'invoice_id': 1,
        'supplier_name': 'Fournisseur Test SARL',
        'supplier_mf': '1234567A/A/M/000',
        'rs_amount': 45.000,
        'rs_rate': 0.015,
        'base_amount': 3000.000
    }
    
    generator = RSCertificateGenerator()
    cert_number = generator.generate_certificate(test_data)
    print(f"✅ Certificate generated: {cert_number}")
    
    # Export to PDF
    pdf_path = generator.export_to_pdf(cert_number)
    print(f"✅ PDF exported: {pdf_path}")
