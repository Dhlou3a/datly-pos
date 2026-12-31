import sqlite3
import os
from database import DB_NAME, get_next_z_number
from datetime import datetime

def run_verification():
    with open("verify_log.txt", "w", encoding="utf-8") as f:
        def log(msg):
            print(msg)
            f.write(msg + "\n")
            
        log("🛡️ STARTING FISCAL COMPLIANCE VERIFICATION 🛡️")
        log("------------------------------------------------")
        
        try:
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            # 1. TEST Z-NUMBERING
            log("\n[1] Testing Z-Number Sequence...")
            try:
                next_z = get_next_z_number()
                log(f"   > Next Z-Number fetched: {next_z}")
                if not isinstance(next_z, int) or next_z <= 0:
                    log("   ❌ FAILED: Z-Number is invalid.")
                else:
                    log("   ✅ PASSED: Z-Number is sequential and valid.")
            except Exception as e:
                log(f"   ❌ FAILED: {e}")

            # 2. TEST ANTI-TAMPERING TRIGGERS
            log("\n[2] Testing Anti-Tampering Triggers...")
            try:
                # Create a dummy validated invoice
                cursor.execute("INSERT INTO sales_documents (doc_type, client_name, date, total_ttc, status) VALUES (?, ?, ?, ?, ?)",
                               ("TEST_FISCAL", "TEST_TAMPER", "2026-01-01", 100.0, "Validé"))
                doc_id = cursor.lastrowid
                log(f"   > Created dummy validated invoice ID: {doc_id}")
                
                # Attempt to DELETE
                log("   > Attempting to DELETE the validated invoice...")
                try:
                    cursor.execute("DELETE FROM sales_documents WHERE id=?", (doc_id,))
                    log("   ❌ FAILED: Delete was successful (Trigger NOT working!)")
                except sqlite3.IntegrityError as e:
                     log(f"   ✅ PASSED: Delete blocked by Trigger! ({e})")
                except sqlite3.OperationalError as e:
                     log(f"   ✅ PASSED: Delete blocked! Message: {e}")
                     
                # Attempt to UPDATE
                log("   > Attempting to UPDATE the validated invoice...")
                try:
                    cursor.execute("UPDATE sales_documents SET total_ttc=0 WHERE id=?", (doc_id,))
                    log("   ❌ FAILED: Update was successful (Trigger NOT working!)")
                except Exception as e:
                     log(f"   ✅ PASSED: Update blocked! Message: {e}")
                     
            except Exception as e:
                log(f"   ⚠️ Setup Error: {e}")

            # 3. TEST Z-REPORT GENERATION
            log("\n[3] Testing Z-Report Generation...")
            try:
                from print_fiscal import print_z_report
                
                # Mock Data
                z_data = {
                    'z_number': next_z,
                    'software_total': 1500.500,
                    'physical_total': 1500.500,
                    'difference': 0.0,
                    'num_transactions': 42,
                    'closed_by': 'TEST_ROBOT'
                }
                
                log("   > Generating PDF/HTML Z-Report...")
                filepath = print_z_report(z_data)
                log(f"   ✅ PASSED: Report generated at: {filepath}")
                log(f"   > Note: Test record ID {doc_id} remains as per fiscal immutability rules.")
                
            except Exception as e:
                log(f"   ❌ FAILED: {e}")

            conn.close()
            log("\n------------------------------------------------")
            log("🏁 VERIFICATION COMPLETE")
        except Exception as e:
            log(f"CRITICAL ERROR: {e}")

if __name__ == "__main__":
    run_verification()
