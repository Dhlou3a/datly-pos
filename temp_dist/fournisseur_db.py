"""
Supplier (Fournisseur) Database Helper Functions
"""
import sqlite3
from database import DB_NAME

def add_fournisseur(data):
    """Add a new supplier to database"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO fournisseurs (
            matricule_fiscal, raison_sociale, nom_commerciale, 
            adresse, ville, mobile, tel, fax, email, solde
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get('mf', ''),
        data.get('raison', ''),
        data.get('nom_commercial', ''),
        data.get('adresse', ''),
        data.get('ville', ''),
        data.get('mobile', ''),
        data.get('tel', ''),
        data.get('fax', ''),
        data.get('email', ''),
        0.0  # Initial solde
    ))
    
    conn.commit()
    supplier_id = cursor.lastrowid
    conn.close()
    return supplier_id

def update_fournisseur(supplier_id, data):
    """Update an existing supplier"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE fournisseurs SET
            matricule_fiscal = ?,
            raison_sociale = ?,
            nom_commerciale = ?,
            adresse = ?,
            ville = ?,
            mobile = ?,
            tel = ?,
            fax = ?,
            email = ?
        WHERE id = ?
    """, (
        data.get('mf', ''),
        data.get('raison', ''),
        data.get('nom_commercial', ''),
        data.get('adresse', ''),
        data.get('ville', ''),
        data.get('mobile', ''),
        data.get('tel', ''),
        data.get('fax', ''),
        data.get('email', ''),
        supplier_id
    ))
    
    conn.commit()
    conn.close()

def delete_fournisseur(supplier_id):
    """Delete a supplier"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM fournisseurs WHERE id = ?", (supplier_id,))
    conn.commit()
    conn.close()

def get_fournisseur_by_id(supplier_id):
    """Get a single supplier by ID"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM fournisseurs WHERE id = ?", (supplier_id,))
    row = cursor.fetchone()
    conn.close()
    return row
