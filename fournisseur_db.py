"""
Supplier (Fournisseur) Database Helper Functions
"""
import sqlite3
import uuid
from database import DB_NAME, get_db_connection


def _normalize_mf(val):
    if val is not None:
        val = str(val).strip()
        if val:
            return val
    # fournisseurs.matricule_fiscal is UNIQUE NOT NULL; generate unique placeholder when omitted
    return f"SANS-MF-{uuid.uuid4().hex[:8].upper()}"


def add_fournisseur(data):
    """Add a new supplier to database"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        mf_val = data.get('mf') if data.get('mf') is not None else data.get('matricule_fiscal')
        raison_val = data.get('raison') if data.get('raison') is not None else data.get('raison_sociale', '')
        cursor.execute("""
            INSERT INTO fournisseurs (
                matricule_fiscal, raison_sociale, nom_commerciale, 
                adresse, ville, mobile, tel, fax, email, solde
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            _normalize_mf(mf_val),
            raison_val,
            data.get('nom_commercial', ''),
            data.get('adresse', ''),
            data.get('ville', ''),
            data.get('mobile', ''),
            data.get('tel', ''),
            data.get('fax', ''),
            data.get('email', ''),
            0.0  # Initial solde
        ))
        supplier_id = cursor.lastrowid
        conn.commit()
        return supplier_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_fournisseur(supplier_id, data):
    """Update an existing supplier"""
    conn = get_db_connection()
    try:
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
            _normalize_mf(data.get('mf')),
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
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_fournisseur(supplier_id):
    """Delete a supplier (blocks if supplier has unpaid balance)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(solde, 0) FROM fournisseurs WHERE id = ?", (supplier_id,))
        row = cursor.fetchone()
        if row and abs(float(row[0] or 0)) > 0.001:
            raise ValueError(f"Impossible de supprimer ce fournisseur : solde impayé ({float(row[0]):.3f} DT).")
        cursor.execute("DELETE FROM fournisseurs WHERE id = ?", (supplier_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_fournisseur_by_id(supplier_id):
    """Get a single supplier by ID"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fournisseurs WHERE id = ?", (supplier_id,))
        return cursor.fetchone()
    finally:
        conn.close()
