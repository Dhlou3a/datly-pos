"""
Serial Number (IMEI) Manager
Backend for tracking individual GSM / electronic devices by IMEI / serial number,
with Luhn 15-digit IMEI validation, duplicate blocking, warranty tracking, and POS integration.
"""
import calendar
import sqlite3
from datetime import datetime, timedelta
from database import DB_NAME, get_db_connection


def _add_calendar_months(start_date_str: str, months: int) -> str:
    """Add exact calendar months to a YYYY-MM-DD date string (12 months = 1 full year)."""
    dt = datetime.strptime(str(start_date_str)[:10], "%Y-%m-%d")
    total_months = (dt.month - 1) + max(0, int(months))
    year = dt.year + total_months // 12
    month = (total_months % 12) + 1
    day = min(dt.day, calendar.monthrange(year, month)[1])
    return dt.replace(year=year, month=month, day=day).strftime("%Y-%m-%d")


def validate_imei_luhn(imei: str) -> bool:
    """Validate a standard 15-digit GSM IMEI using the Luhn checksum algorithm."""
    digits = "".join(ch for ch in str(imei or "").strip() if ch.isdigit())
    if len(digits) != 15:
        return False
    total = 0
    for i, ch in enumerate(digits):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return (total % 10) == 0


class SerialNumberManager:
    """Manage serial numbers and IMEI tracking for GSM & electronics stores."""

    REQUIRED_COLUMNS = (
        ("product_id", "INTEGER"),
        ("product_name", "TEXT"),
        ("serial_number", "TEXT"),
        ("status", "TEXT DEFAULT 'in_stock'"),
        ("supplier", "TEXT"),
        ("purchase_date", "TEXT"),
        ("purchase_price", "REAL DEFAULT 0"),
        ("sale_date", "TEXT"),
        ("sale_price", "REAL DEFAULT 0"),
        ("customer_id", "INTEGER"),
        ("customer_name", "TEXT"),
        ("customer_phone", "TEXT"),
        ("invoice_number", "TEXT"),
        ("warranty_months", "INTEGER DEFAULT 12"),
        ("warranty_start_date", "TEXT"),
        ("warranty_end_date", "TEXT"),
        ("warranty_notes", "TEXT"),
        ("imei", "TEXT"),
        ("imei2", "TEXT"),
        ("color", "TEXT"),
        ("storage", "TEXT"),
        ("condition", "TEXT DEFAULT 'Neuf'"),
        ("depot_id", "INTEGER DEFAULT 1"),
        ("shelf_location", "TEXT"),
        ("notes", "TEXT"),
        ("created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
        ("updated_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"),
    )

    @staticmethod
    def initialize_table():
        """Create and migrate serial_numbers table so all GSM/IMEI columns always exist."""
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS serial_numbers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_id INTEGER,
                    product_name TEXT,
                    serial_number TEXT UNIQUE NOT NULL,
                    status TEXT DEFAULT 'in_stock',
                    supplier TEXT,
                    purchase_date TEXT,
                    purchase_price REAL DEFAULT 0,
                    sale_date TEXT,
                    sale_price REAL DEFAULT 0,
                    customer_id INTEGER,
                    customer_name TEXT,
                    customer_phone TEXT,
                    invoice_number TEXT,
                    warranty_months INTEGER DEFAULT 12,
                    warranty_start_date TEXT,
                    warranty_end_date TEXT,
                    warranty_notes TEXT,
                    imei TEXT,
                    imei2 TEXT,
                    color TEXT,
                    storage TEXT,
                    condition TEXT DEFAULT 'Neuf',
                    depot_id INTEGER DEFAULT 1,
                    shelf_location TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            existing = {r[1] for r in cursor.execute("PRAGMA table_info(serial_numbers)").fetchall()}
            for col_name, col_def in SerialNumberManager.REQUIRED_COLUMNS:
                if col_name not in existing:
                    try:
                        cursor.execute(f"ALTER TABLE serial_numbers ADD COLUMN {col_name} {col_def}")
                    except sqlite3.OperationalError:
                        pass
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_serial_numbers_imei ON serial_numbers(imei)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_serial_numbers_imei2 ON serial_numbers(imei2)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_serial_numbers_status ON serial_numbers(status)")
            conn.commit()
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            print(f"[IMEI WARN] initialize_table: {e}")
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def add_serial(data):
        """Add new IMEI/serial number with duplicate protection across serial_number, imei, and imei2."""
        SerialNumberManager.initialize_table()
        conn = None
        try:
            imei = str(data.get("imei") or data.get("serial_number") or "").strip()
            imei2 = str(data.get("imei2") or "").strip() or None
            serial_number = str(data.get("serial_number") or imei).strip()
            if not serial_number:
                return {"success": False, "error": "L'IMEI / Numéro de série est obligatoire."}
            if imei2 and imei2 == imei:
                return {"success": False, "error": "IMEI 2 ne peut pas être identique à IMEI 1."}

            try:
                purchase_price = float(str(data.get("purchase_price") or 0).replace(",", "."))
            except ValueError:
                return {"success": False, "error": "Le prix d'achat doit être un nombre valide."}
            if purchase_price < 0:
                return {"success": False, "error": "Le prix d'achat ne peut pas être négatif."}

            try:
                warranty_months = int(data.get("warranty_months") if data.get("warranty_months") is not None else 12)
            except ValueError:
                return {"success": False, "error": "La garantie (mois) doit être un entier valide."}
            if warranty_months < 0:
                return {"success": False, "error": "La durée de garantie ne peut pas être négative."}

            conn = get_db_connection()
            cursor = conn.cursor()

            # Check duplicates across serial_number, imei, and imei2
            cursor.execute(
                "SELECT id, status FROM serial_numbers WHERE serial_number = ? OR imei = ? OR imei2 = ?",
                (serial_number, imei, imei),
            )
            dup = cursor.fetchone()
            if dup:
                return {"success": False, "error": f"Cet IMEI ({imei}) existe déjà dans le système (#{dup[0]}, statut: {dup[1]}) !"}

            if imei2:
                cursor.execute(
                    "SELECT id FROM serial_numbers WHERE serial_number = ? OR imei = ? OR imei2 = ?",
                    (imei2, imei2, imei2),
                )
                if cursor.fetchone():
                    return {"success": False, "error": f"IMEI 2 ({imei2}) existe déjà dans le système !"}

            # Resolve product_name snapshot so IMEI stays readable even if stock row is deleted later
            product_id = data.get("product_id")
            product_name = (data.get("product_name") or "").strip()
            stock_barcode = None
            if product_id:
                prow = cursor.execute(
                    "SELECT product_name, barcode FROM stock WHERE id = ?", (product_id,)
                ).fetchone()
                if prow:
                    if not product_name:
                        product_name = prow[0] or ""
                    stock_barcode = prow[1]

            cursor.execute("""
                INSERT INTO serial_numbers (
                    product_id, product_name, serial_number, imei, imei2, color, storage, condition,
                    supplier, purchase_date, purchase_price, depot_id, shelf_location,
                    warranty_months, notes, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                product_id,
                product_name,
                serial_number,
                imei,
                imei2,
                data.get("color") or "",
                data.get("storage") or "",
                data.get("condition") or "Neuf",
                data.get("supplier") or "",
                data.get("purchase_date") or datetime.now().strftime("%Y-%m-%d"),
                purchase_price,
                int(data.get("depot_id") or 1),
                data.get("shelf_location") or "",
                warranty_months,
                data.get("notes") or "",
                data.get("status") or "in_stock",
            ))

            serial_id = cursor.lastrowid

            # Optional stock increment when registering new physical handset
            if data.get("increment_stock") and product_id:
                cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) + 1 WHERE id = ?", (product_id,))
                if stock_barcode:
                    cursor.execute(
                        "UPDATE stock_depots SET quantity = COALESCE(quantity, 0) + 1 WHERE product_barcode = ? AND depot_id = ?",
                        (stock_barcode, int(data.get("depot_id") or 1)),
                    )

            conn.commit()
            return {"success": True, "id": serial_id}
        except sqlite3.IntegrityError:
            if conn:
                try: conn.rollback()
                except Exception: pass
            return {"success": False, "error": "Ce numéro de série / IMEI existe déjà !"}
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            return {"success": False, "error": str(e)}
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def update_serial(serial_id: int, data: dict):
        """Edit an existing IMEI record with full duplicate and value validation."""
        SerialNumberManager.initialize_table()
        conn = None
        try:
            imei = str(data.get("imei") or data.get("serial_number") or "").strip()
            imei2 = str(data.get("imei2") or "").strip() or None
            if not imei:
                return {"success": False, "error": "L'IMEI principal est obligatoire."}
            if imei2 and imei2 == imei:
                return {"success": False, "error": "IMEI 2 ne peut pas être identique à IMEI 1."}

            try:
                purchase_price = float(str(data.get("purchase_price") or 0).replace(",", "."))
            except ValueError:
                return {"success": False, "error": "Le prix d'achat doit être un nombre valide."}
            if purchase_price < 0:
                return {"success": False, "error": "Le prix d'achat ne peut pas être négatif."}

            try:
                warranty_months = int(data.get("warranty_months") if data.get("warranty_months") is not None else 12)
            except ValueError:
                return {"success": False, "error": "La garantie (mois) doit être un entier valide."}
            if warranty_months < 0:
                return {"success": False, "error": "La durée de garantie ne peut pas être négative."}

            conn = get_db_connection()
            cursor = conn.cursor()

            exists = cursor.execute("SELECT id, status, warranty_start_date FROM serial_numbers WHERE id = ?", (serial_id,)).fetchone()
            if not exists:
                return {"success": False, "error": "IMEI introuvable."}

            # Check duplicate excluding self
            dup = cursor.execute(
                "SELECT id FROM serial_numbers WHERE id != ? AND (serial_number = ? OR imei = ? OR imei2 = ?)",
                (serial_id, imei, imei, imei),
            ).fetchone()
            if dup:
                return {"success": False, "error": f"Cet IMEI ({imei}) est déjà utilisé par l'appareil #{dup[0]} !"}

            if imei2:
                dup2 = cursor.execute(
                    "SELECT id FROM serial_numbers WHERE id != ? AND (serial_number = ? OR imei = ? OR imei2 = ?)",
                    (serial_id, imei2, imei2, imei2),
                ).fetchone()
                if dup2:
                    return {"success": False, "error": f"IMEI 2 ({imei2}) est déjà utilisé par l'appareil #{dup2[0]} !"}

            product_id = data.get("product_id")
            product_name = (data.get("product_name") or "").strip()
            if product_id and not product_name:
                prow = cursor.execute("SELECT product_name FROM stock WHERE id = ?", (product_id,)).fetchone()
                if prow:
                    product_name = prow[0] or ""

            # Recompute warranty_end_date if already sold and warranty_start_date exists
            w_end_sql = ""
            extra_params = []
            if exists[1] == "sold" and exists[2]:
                w_end_sql = ", warranty_end_date = ?"
                extra_params.append(_add_calendar_months(exists[2], warranty_months))

            cursor.execute(f"""
                UPDATE serial_numbers
                SET product_id = ?,
                    product_name = COALESCE(NULLIF(?, ''), product_name),
                    serial_number = ?,
                    imei = ?,
                    imei2 = ?,
                    color = ?,
                    storage = ?,
                    condition = ?,
                    purchase_price = ?,
                    warranty_months = ?,
                    updated_at = CURRENT_TIMESTAMP
                    {w_end_sql}
                WHERE id = ?
            """, (
                product_id,
                product_name,
                imei,
                imei,
                imei2,
                data.get("color") or "",
                data.get("storage") or "",
                data.get("condition") or "Neuf",
                purchase_price,
                warranty_months,
                *extra_params,
                serial_id,
            ))
            conn.commit()
            return {"success": True}
        except sqlite3.IntegrityError:
            if conn:
                try: conn.rollback()
                except Exception: pass
            return {"success": False, "error": "Ce numéro de série / IMEI existe déjà !"}
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            return {"success": False, "error": str(e)}
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def delete_serial(serial_id: int):
        """Delete an unsold IMEI record. Blocks deleting sold devices to protect accounting history."""
        SerialNumberManager.initialize_table()
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            row = cursor.execute("SELECT status FROM serial_numbers WHERE id = ?", (serial_id,)).fetchone()
            if not row:
                return {"success": False, "error": "IMEI introuvable."}
            if str(row[0] or "").lower() == "sold":
                return {
                    "success": False,
                    "error": "Impossible de supprimer un appareil déjà VENDU.\nUtilisez 'Retour Client' d'abord pour préserver l'historique.",
                }
            cursor.execute("DELETE FROM serial_numbers WHERE id = ?", (serial_id,))
            conn.commit()
            return {"success": True}
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            return {"success": False, "error": str(e)}
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def find_by_imei(code: str):
        """Find a device by exact serial_number, imei, or imei2 (used by POS scanner & warranty lookup)."""
        code = str(code or "").strip()
        if not code:
            return None
        SerialNumberManager.initialize_table()
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT sn.*, s.product_name AS stock_product_name, s.barcode AS stock_barcode,
                       s.price AS stock_price, s.quantity AS stock_quantity,
                       COALESCE(s.tva_rate, 0) AS stock_tva_rate,
                       COALESCE(s.fodec, 0) AS stock_fodec,
                       COALESCE(s.is_price_ht, 0) AS stock_is_price_ht,
                       COALESCE(s.purchase_price, 0) AS stock_purchase_price
                FROM serial_numbers sn
                LEFT JOIN stock s ON sn.product_id = s.id
                WHERE sn.serial_number = ? OR sn.imei = ? OR sn.imei2 = ?
                LIMIT 1
            """, (code, code, code))
            row = cursor.fetchone()
            if not row:
                return None
            cols = [d[0] for d in cursor.description]
            return dict(zip(cols, row))
        except Exception as e:
            print(f"[IMEI WARN] find_by_imei: {e}")
            return None
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def get_by_id(serial_id: int):
        """Fetch full details of a single IMEI record by ID."""
        SerialNumberManager.initialize_table()
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT sn.*, s.product_name AS stock_product_name, s.barcode AS stock_barcode, s.price AS stock_price
                FROM serial_numbers sn
                LEFT JOIN stock s ON sn.product_id = s.id
                WHERE sn.id = ?
            """, (serial_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return dict(zip([d[0] for d in cursor.description], row))
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def get_all_serials(filters=None):
        """Get all serial numbers with optional filters (status, depot_id, search)."""
        SerialNumberManager.initialize_table()
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            query = """
                SELECT sn.*, COALESCE(s.product_name, sn.product_name) AS product_name, s.barcode
                FROM serial_numbers sn
                LEFT JOIN stock s ON sn.product_id = s.id
                WHERE 1=1
            """
            params = []
            if filters:
                if filters.get("status"):
                    query += " AND sn.status = ?"
                    params.append(filters["status"])
                if filters.get("depot_id"):
                    query += " AND sn.depot_id = ?"
                    params.append(filters["depot_id"])
                if filters.get("search"):
                    query += (
                        " AND (sn.serial_number LIKE ? OR sn.imei LIKE ? OR sn.imei2 LIKE ?"
                        " OR sn.customer_name LIKE ? OR sn.customer_phone LIKE ?"
                        " OR sn.invoice_number LIKE ? OR sn.color LIKE ? OR sn.storage LIKE ?"
                        " OR s.product_name LIKE ? OR sn.product_name LIKE ?)"
                    )
                    search = f"%{filters['search']}%"
                    params.extend([search] * 10)

            query += " ORDER BY sn.id DESC LIMIT 500"
            cursor.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def mark_as_sold(serial_id, sale_data, deduct_stock=False, record_caisse=False):
        """Mark serial number as sold, calculate exact calendar warranty dates, and optionally deduct stock & log caisse."""
        SerialNumberManager.initialize_table()
        conn = None
        try:
            try:
                sale_price = float(str(sale_data.get("sale_price") or 0).replace(",", "."))
            except ValueError:
                return {"success": False, "error": "Le prix de vente doit être un nombre valide."}
            if sale_price <= 0:
                return {"success": False, "error": "Le prix de vente doit être supérieur à 0."}

            try:
                warranty_months = int(sale_data.get("warranty_months") if sale_data.get("warranty_months") is not None else 12)
            except ValueError:
                return {"success": False, "error": "La durée de garantie doit être un nombre entier."}
            if warranty_months < 0:
                return {"success": False, "error": "La durée de garantie ne peut pas être négative."}

            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT status, product_id, imei, serial_number FROM serial_numbers WHERE id = ?", (serial_id,))
            cur_row = cursor.fetchone()
            if not cur_row:
                return {"success": False, "error": "IMEI introuvable."}
            cur_status = str(cur_row[0] or "in_stock").lower()
            if cur_status == "sold":
                return {"success": False, "error": "Cet IMEI est déjà marqué comme VENDU !"}
            if cur_status == "defective":
                return {
                    "success": False,
                    "error": "Cet appareil est marqué DÉFECTUEUX / SAV.\nRemettez-le d'abord en stock avant de le vendre.",
                }

            prod_id = cur_row[1]
            imei_val = cur_row[2] or cur_row[3] or ""

            warranty_start = str(sale_data.get("sale_date") or datetime.now().strftime("%Y-%m-%d"))[:10]
            warranty_end = _add_calendar_months(warranty_start, warranty_months)
            payment_method = str(sale_data.get("payment_method") or "Espèce").strip() or "Espèce"

            cursor.execute("""
                UPDATE serial_numbers
                SET status = 'sold',
                    sale_date = ?,
                    sale_price = ?,
                    customer_name = ?,
                    customer_phone = ?,
                    invoice_number = ?,
                    warranty_months = ?,
                    warranty_start_date = ?,
                    warranty_end_date = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                warranty_start,
                sale_price,
                sale_data.get("customer_name") or "Passager",
                sale_data.get("customer_phone") or "",
                sale_data.get("invoice_number") or "",
                warranty_months,
                warranty_start,
                warranty_end,
                serial_id,
            ))

            if deduct_stock and prod_id:
                cursor.execute("UPDATE stock SET quantity = MAX(0, COALESCE(quantity, 0) - 1) WHERE id = ?", (prod_id,))
                bc_row = cursor.execute("SELECT barcode FROM stock WHERE id = ?", (prod_id,)).fetchone()
                if bc_row and bc_row[0]:
                    cursor.execute(
                        "UPDATE stock_depots SET quantity = MAX(0, COALESCE(quantity, 0) - 1) WHERE product_barcode = ? AND depot_id = 1",
                        (bc_row[0],),
                    )

            if record_caisse and sale_price > 0:
                caisse_cols = {r[1] for r in cursor.execute("PRAGMA table_info(caisse)").fetchall()}
                cust_name = sale_data.get("customer_name") or "Passager"
                inv_ref = sale_data.get("invoice_number") or imei_val
                row_vals = {
                    "date": warranty_start,
                    "description": f"Vente GSM IMEI {imei_val} — {cust_name}",
                    "amount": sale_price,
                    "type": "income",
                    "category": "Vente GSM",
                    "payment_method": payment_method,
                    "partner": cust_name,
                    "reference": inv_ref,
                    "status": "Validé",
                }
                insert_cols = [k for k in row_vals if k in caisse_cols]
                if insert_cols:
                    placeholders = ", ".join("?" for _ in insert_cols)
                    cursor.execute(
                        f"INSERT INTO caisse ({', '.join(insert_cols)}) VALUES ({placeholders})",
                        [row_vals[k] for k in insert_cols],
                    )

            conn.commit()
            return {"success": True, "warranty_end_date": warranty_end}
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            return {"success": False, "error": str(e)}
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def update_status(serial_id: int, new_status: str, note: str = "", restore_stock: bool = False):
        """Change IMEI status (in_stock, reserved, defective) with clean sale-field reset on return & accurate stock sync."""
        SerialNumberManager.initialize_table()
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            row = cursor.execute(
                "SELECT status, product_id, notes, customer_name, invoice_number, sale_date FROM serial_numbers WHERE id = ?",
                (serial_id,),
            ).fetchone()
            if not row:
                return {"success": False, "error": "IMEI introuvable."}
            old_status, prod_id, old_notes, old_client, old_inv, old_sale_date = row
            old_status = str(old_status or "in_stock").lower()
            new_status = str(new_status or "").lower()

            if old_status == new_status:
                return {"success": False, "error": "L'appareil possède déjà ce statut."}

            history_extra = ""
            if old_status == "sold" and new_status == "in_stock" and (old_client or old_inv):
                history_extra = f" (ex-client: {old_client or '-'}, facture: {old_inv or '-'}, vente: {old_sale_date or '-'})"
            merged_notes = f"{old_notes or ''}\n[{datetime.now().strftime('%Y-%m-%d')}] {old_status} -> {new_status}: {note}{history_extra}".strip()

            if old_status == "sold" and new_status == "in_stock":
                # Clear stale sale/customer/warranty fields so the returned device is clean in stock
                cursor.execute("""
                    UPDATE serial_numbers
                    SET status = 'in_stock',
                        customer_name = NULL,
                        customer_phone = NULL,
                        sale_date = NULL,
                        sale_price = 0,
                        invoice_number = NULL,
                        warranty_start_date = NULL,
                        warranty_end_date = NULL,
                        notes = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (merged_notes, serial_id))
            else:
                cursor.execute(
                    "UPDATE serial_numbers SET status = ?, notes = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (new_status, merged_notes, serial_id),
                )

            # Sync stock quantity accurately on transitions
            stock_delta = 0
            if restore_stock and new_status == "in_stock" and old_status in ("sold", "defective"):
                stock_delta = 1
            elif new_status == "defective" and old_status in ("in_stock", "reserved"):
                stock_delta = -1

            if stock_delta != 0 and prod_id:
                if stock_delta > 0:
                    cursor.execute("UPDATE stock SET quantity = COALESCE(quantity, 0) + 1 WHERE id = ?", (prod_id,))
                else:
                    cursor.execute("UPDATE stock SET quantity = MAX(0, COALESCE(quantity, 0) - 1) WHERE id = ?", (prod_id,))
                bc_row = cursor.execute("SELECT barcode FROM stock WHERE id = ?", (prod_id,)).fetchone()
                if bc_row and bc_row[0]:
                    if stock_delta > 0:
                        cursor.execute(
                            "UPDATE stock_depots SET quantity = COALESCE(quantity, 0) + 1 WHERE product_barcode = ? AND depot_id = 1",
                            (bc_row[0],),
                        )
                    else:
                        cursor.execute(
                            "UPDATE stock_depots SET quantity = MAX(0, COALESCE(quantity, 0) - 1) WHERE product_barcode = ? AND depot_id = 1",
                            (bc_row[0],),
                        )

            conn.commit()
            return {"success": True, "stock_delta": stock_delta}
        except Exception as e:
            if conn:
                try: conn.rollback()
                except Exception: pass
            return {"success": False, "error": str(e)}
        finally:
            if conn:
                try: conn.close()
                except Exception: pass

    @staticmethod
    def get_statistics():
        """Get serial number statistics (in_stock, sold, defective, warranty_active, warranty_expiring)."""
        SerialNumberManager.initialize_table()
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            stats = {"in_stock": 0, "sold": 0, "reserved": 0, "defective": 0, "warranty_active": 0, "warranty_expiring": 0}
            cursor.execute("SELECT status, COUNT(*) FROM serial_numbers GROUP BY status")
            for status, count in cursor.fetchall():
                if status:
                    stats[status] = count

            w_act = cursor.execute(
                "SELECT COUNT(*) FROM serial_numbers WHERE status = 'sold' AND warranty_end_date >= date('now')"
            ).fetchone()
            stats["warranty_active"] = (w_act[0] if w_act else 0) or 0

            w_exp = cursor.execute("""
                SELECT COUNT(*) FROM serial_numbers
                WHERE status = 'sold'
                AND warranty_end_date <= date('now', '+30 days')
                AND warranty_end_date >= date('now')
            """).fetchone()
            stats["warranty_expiring"] = (w_exp[0] if w_exp else 0) or 0
            return stats
        finally:
            if conn:
                try: conn.close()
                except Exception: pass


# Ensure table & all GSM columns exist on import
SerialNumberManager.initialize_table()
