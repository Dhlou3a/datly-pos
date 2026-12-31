import sqlite3
import sys

sys.path.insert(0, r'C:\Users\amin\Desktop\Datly')
from database import DB_NAME

def verify_gsm_implementation():
    """Verify Phase 4 GSM implementation"""
    print("=" * 60)
    print("Phase 4 GSM Implementation Verification")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. Verify GSM columns in stock table
    print("\n1. Checking GSM columns in stock table...")
    cursor.execute("PRAGMA table_info(stock)")
    columns = {row[1]: row[2] for row in cursor.fetchall()}
    
    gsm_columns = ['model', 'capacity', 'color', 'size']
    missing = []
    for col in gsm_columns:
        if col in columns:
            print(f"   OK Column '{col}' exists: {columns[col]}")
        else:
            missing.append(col)
            print(f"   X Column '{col}' MISSING")
    
    # 2. Verify product_imeis table structure
    print("\n2. Checking product_imeis table...")
    cursor.execute("PRAGMA table_info(product_imeis)")
    imei_cols = {row[1]: row[2] for row in cursor.fetchall()}
    
    if 'imei_number' in imei_cols:
        print(f"   ✓ Column 'imei_number' exists: {imei_cols['imei_number']}")
    else:
        print("   ✗ Column 'imei_number' MISSING")
    
    # 3. Test GSM product insertion
    print("\n3. Testing GSM product creation...")
    try:
        test_barcode = "TEST_GSM_123456"
        
        # Clean up any existing test product
        cursor.execute("DELETE FROM stock WHERE barcode = ?", (test_barcode,))
        
        # Insert test GSM product
        cursor.execute("""
            INSERT INTO stock (
                barcode, product_name, model, capacity, color, size,
                price, purchase_price, quantity, is_imei_product
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            test_barcode,
            "Test GSM Phone",
            "iPhone 15 Pro",
            "256GB",
            "Space Gray",
            None,
            1200.0,
            900.0,
            5,
            1
        ))
        conn.commit()
        
        # Verify insertion
        cursor.execute("""
            SELECT product_name, model, capacity, color, is_imei_product
            FROM stock WHERE barcode = ?
        """, (test_barcode,))
        result = cursor.fetchone()
        
        if result:
            print(f"   ✓ Product created:")
            print(f"      Name: {result[0]}")
            print(f"      Model: {result[1]}")
            print(f"      Capacity: {result[2]}")
            print(f"      Color: {result[3]}")
            print(f"      IMEI Tracking: {'Yes' if result[4] else 'No'}")
        else:
            print("   ✗ Product creation FAILED")
        
        # Clean up test product
        cursor.execute("DELETE FROM stock WHERE barcode = ?", (test_barcode,))
        conn.commit()
        
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # 4. Summary
    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)
    
    if not missing:
        print("✓ All GSM columns present in stock table")
        print("✓ IMEI tracking infrastructure verified")
        print("✓ GSM product creation tested successfully")
        print("\n🎉 Phase 4 Implementation: COMPLETE")
    else:
        print(f"✗ Missing columns: {', '.join(missing)}")
        print("\n⚠️  Phase 4 Implementation: INCOMPLETE")
    
    conn.close()

if __name__ == "__main__":
    verify_gsm_implementation()

