"""
License Key Generator
Tool for YOU to generate license keys for clients
"""

from license_manager import LicenseManager
import sys


def generate_key_for_client(client_name):
    """Generate license key for a client"""
    lm = LicenseManager()
    license_key = lm.generate_license_key(client_name)
    
    print("\n" + "=" * 60)
    print("LICENSE KEY GENERATED")
    print("=" * 60)
    print(f"\nClient Name: {client_name}")
    print(f"License Key: {license_key}")
    print("\nGive this key to the client for activation.")
    print("=" * 60 + "\n")
    
    return license_key


if __name__ == "__main__":
    print("\nDatly License Key Generator")
    print("=" * 60)
    
    if len(sys.argv) > 1:
        # Client name provided as argument
        client_name = " ".join(sys.argv[1:])
    else:
        # Ask for client name
        client_name = input("\nEnter client name: ").strip()
    
    if not client_name:
        print("Error: Client name is required!")
        exit(1)
    
    generate_key_for_client(client_name)
