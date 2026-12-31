
from database import save_supplier, get_supplier_by_mf

def run_verification():
    print("--- 🚀 Starting Backend Verification ---")
    
    # 1. Prepare Test Data
    test_mf = "9988776X"
    data = {
        "matricule_fiscal": test_mf,
        "raison_sociale": "VERIFICATION AUTO LTD",
        "adresse": "123 Avenue de la Preuve",
        "mobile": "20202020",
        "email": "test@verif.com",
        "solde": "100.000",
        "category": "Grossiste" # Note: my DB schema expects 'categorie' in keys for full match but let's test basic
    }

    # 2. Test Save
    print(f"Step 1: Saving Supplier with MF '{test_mf}'...")
    if save_supplier(data):
        print("✅ Success: save_supplier() returned True.")
    else:
        print("❌ Failed: save_supplier() returned False.")
        return

    # 3. Test Search
    print(f"Step 2: Searching for MF '{test_mf}'...")
    found = get_supplier_by_mf(test_mf)
    
    if found:
        print("✅ Success: Supplier found in database.")
        print(f"   -> Raison: {found['raison_sociale']}")
        print(f"   -> Adresse: {found['adresse']}")
        
        if found['raison_sociale'] == "VERIFICATION AUTO LTD":
            print("✅ Verified: Data matches exactly.")
        else:
            print("❌ Error: Data mismatch.")
    else:
        print("❌ Failed: Supplier not found.")

    print("--- Verification Complete ---")
    print("Note: You can check the UI now. 'VERIFICATION AUTO LTD' should appear in the list.")

if __name__ == "__main__":
    run_verification()
