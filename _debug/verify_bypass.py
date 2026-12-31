from license_manager import LicenseManager
import os

def test_bypass():
    # Ensure .developer_mode exists
    if not os.path.exists(".developer_mode"):
        print("FAIL: .developer_mode file missing")
        return

    lm = LicenseManager()
    
    print(f"Is Developer: {lm.is_developer()}")
    print(f"Is Licensed: {lm.is_licensed()}")
    
    if lm.is_developer() and lm.is_licensed():
        print("SUCCESS: Developer bypass is working!")
    else:
        print("FAIL: Developer bypass is NOT working!")

if __name__ == "__main__":
    test_bypass()
