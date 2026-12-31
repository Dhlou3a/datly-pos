import sys
sys.path.insert(0, r'C:\Users\amin\Desktop\Datly')

from database import get_purchase_docs

print("Testing get_purchase_docs()...")
docs = get_purchase_docs()

print(f"\nFound {len(docs)} purchase documents")

if docs:
    print("\nFirst document structure:")
    print(f"  Columns: {len(docs[0])} columns")
    print(f"  Sample data: {docs[0]}")
    
    print("\nAll documents:")
    for i, doc in enumerate(docs[:5], 1):  # Show first 5
        print(f"  {i}. ID={doc[0]}, Num={doc[1]}, Date={doc[2]}, Supplier={doc[4]}, TTC={doc[8]}")
else:
    print("\nNO DOCUMENTS FOUND!")
    print("This explains why the pages are blank.")
    
    import sqlite3
    conn = sqlite3.connect('datly.db')
    cursor = conn.cursor()
    
    print("\nChecking if table exists...")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='purchase_documents'")
    if cursor.fetchone():
        print("  Table EXISTS")
        cursor.execute("SELECT COUNT(*) FROM purchase_documents")
        count = cursor.fetchone()[0]
        print(f"  But has {count} rows (should be 12!)")
    else:
        print("  Table DOES NOT EXIST!")
    
    conn.close()
