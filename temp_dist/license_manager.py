"""
License Manager
Handles license validation, activation, and verification
"""

import json
import os
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
import hashlib
from hardware_fingerprint import get_hardware_fingerprint


LICENSE_FILE = "license.dat"
LICENSE_KEY_FILE = ".license_key"


class LicenseManager:
    """Manage software licensing"""
    
    def __init__(self):
        self.encryption_key = self._get_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        self.MASTER_SECRET = "DATLY-2026-SUPERMARKET-KEY" # Keep this secret!
    
    def _get_encryption_key(self):
        """Get or create encryption key"""
        key_file = ".encryption_key"
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            return key
    
    def is_developer(self):
        """Check if running in developer mode"""
        return os.path.exists(".developer_mode")
    
    def is_licensed(self):
        """Check if software is licensed"""
        # Developer bypass
        if self.is_developer():
            return True
            
        if not os.path.exists(LICENSE_FILE):
            return False
        
        try:
            license_data = self.load_license()
            
            # Check hardware fingerprint
            current_fingerprint = get_hardware_fingerprint()
            if license_data.get('hardware_id') != current_fingerprint:
                return False
            
            # Check expiry
            if 'expires' in license_data:
                expiry = datetime.fromisoformat(license_data['expires'])
                if datetime.now() > expiry:
                    return False
            
            # Check if active
            if not license_data.get('is_active', True):
                return False
            
            return True
            
        except Exception as e:
            print(f"License validation error: {e}")
            return False
    
    def activate_license(self, license_key, client_name):
        """
        Activate license with given key
        In production, this would contact YOUR server
        For now, we'll create a local license
        """
        hardware_id = get_hardware_fingerprint()
        
        # Set expiry based on license type
        # Key Prefix determines duration:
        # TRIAL-XXXX -> 7 days
        # MON-XXXX -> 30 days
        # YEAR-XXXX -> 365 days
        # PERP-XXXX -> 99 years (Perpetual)
        
        if license_key.startswith("TRIAL-"):
            expiry_days = 7
            lic_type = "Trial"
        elif license_key.startswith("MON-"):
            expiry_days = 30
            lic_type = "Monthly"
        elif license_key.startswith("YEAR-"):
            expiry_days = 365
            lic_type = "Yearly"
        elif license_key.startswith("PERP-"):
            expiry_days = 36500 # ~100 years
            lic_type = "Perpetual"
        else:
            # Default fallback for simple keys
            expiry_days = 365
            lic_type = "Standard"
        
        # Create license data
        license_data = {
            'license_key': license_key,
            'client_name': client_name,
            'lic_type': lic_type,
            'hardware_id': hardware_id,
            'activation_date': datetime.now().isoformat(),
            'expires': (datetime.now() + timedelta(days=expiry_days)).isoformat(),
            'is_active': True,
            'is_trial': (lic_type == "Trial"),
            'max_employees': 99 if lic_type != "Trial" else 5
        }
        
        # Save license
        self.save_license(license_data)
        
        # Save license key separately
        with open(LICENSE_KEY_FILE, 'w') as f:
            f.write(license_key)
        
        return True
    
    def save_license(self, license_data):
        """Save encrypted license file"""
        # Convert to JSON
        json_data = json.dumps(license_data)
        
        # Encrypt
        encrypted_data = self.cipher.encrypt(json_data.encode())
        
        # Save to file
        with open(LICENSE_FILE, 'wb') as f:
            f.write(encrypted_data)
    
    def load_license(self):
        """Load and decrypt license file"""
        if not os.path.exists(LICENSE_FILE):
            return None
        
        try:
            # Read encrypted file
            with open(LICENSE_FILE, 'rb') as f:
                encrypted_data = f.read()
            
            # Decrypt
            decrypted_data = self.cipher.decrypt(encrypted_data)
            
            # Parse JSON
            license_data = json.loads(decrypted_data.decode())
            
            return license_data
            
        except Exception as e:
            print(f"Error loading license: {e}")
            return None
    
    def get_license_info(self):
        """Get license information"""
        license_data = self.load_license()
        if not license_data:
            return None
        
        return {
            'client_name': license_data.get('client_name', 'Unknown'),
            'license_key': license_data.get('license_key', 'Unknown'),
            'activation_date': license_data.get('activation_date', 'Unknown'),
            'expires': license_data.get('expires', 'Never'),
            'max_employees': license_data.get('max_employees', 1),
            'is_active': license_data.get('is_active', False),
            'is_trial': license_data.get('is_trial', False)
        }
    
    def deactivate_license(self):
        """Deactivate current license"""
        if os.path.exists(LICENSE_FILE):
            os.remove(LICENSE_FILE)
        if os.path.exists(LICENSE_KEY_FILE):
            os.remove(LICENSE_KEY_FILE)
    
    def validate_license_key(self, license_key):
        """
        Validate license key format
        Format: XXXX-XXXX-XXXX-XXXX
        """
        if not license_key:
            return False
        
        parts = license_key.split('-')
        # Allow TRIAL-XXXX-XXXX-XXXX, MON-XXXX-XXXX-XXXX, etc (usually 4 or 5 parts)
        if len(parts) < 2:
            return False
        
        return True
    
    def generate_license_key(self, client_name, prefix="PERP"):
        """
        Generate a secure license key based on client name and our Master Secret.
        Prefixes: TRIAL, MON, YEAR, PERP
        """
        # Create hash from client name + secret
        payload = f"{client_name}:{self.MASTER_SECRET}:{prefix}"
        hash_obj = hashlib.sha256(payload.encode())
        hash_hex = hash_obj.hexdigest()
        
        # Take characters and format
        key_part = hash_hex[:16].upper()
        license_key = f"{prefix}-{key_part[0:4]}-{key_part[4:8]}-{key_part[8:12]}-{key_part[12:16]}"
        
        return license_key


if __name__ == "__main__":
    # Test license manager
    lm = LicenseManager()
    
    print("License Manager Test")
    print("=" * 50)
    
    # Generate a test license key
    test_key = lm.generate_license_key("Test Client")
    print(f"Generated License Key: {test_key}")
    
    # Activate
    lm.activate_license(test_key, "Test Client")
    print("License activated!")
    
    # Check if licensed
    print(f"Is Licensed: {lm.is_licensed()}")
    
    # Get info
    info = lm.get_license_info()
    print("\nLicense Info:")
    for key, value in info.items():
        print(f"  {key}: {value}")
