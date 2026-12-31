"""
License Manager
Handles license validation, activation, and verification
"""

import json
import os
import hmac
import platform
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
import hashlib
from hardware_fingerprint import get_hardware_fingerprint

def get_config_dir():
    if platform.system() == "Windows":
        appdata = os.getenv('APPDATA')
        config_dir = os.path.join(appdata, 'Datly_Supermarket')
    else:
        home = os.path.expanduser('~')
        config_dir = os.path.join(home, '.datly')
    os.makedirs(config_dir, exist_ok=True)
    return config_dir

CONFIG_DIR = get_config_dir()
LICENSE_FILE = os.path.join(CONFIG_DIR, "license.dat")
LICENSE_KEY_FILE = os.path.join(CONFIG_DIR, ".license_key")
ENCRYPTION_KEY_FILE = os.path.join(CONFIG_DIR, ".encryption_key")
TRIAL_HISTORY_FILE = os.path.join(os.path.expanduser('~'), ".datly_sys_h") # Hidden marker in home



class LicenseManager:
    """Manage software licensing"""
    
    def __init__(self):
        self.encryption_key = self._get_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        self.MASTER_SECRET = os.environ.get("DATLY_LICENSE_SECRET", "")
    
    def _get_signing_key(self) -> bytes:
        """Return signing key from environment variable or per-install key (never hardcoded)."""
        if self.MASTER_SECRET:
            return self.MASTER_SECRET.encode("utf-8")
        return self.encryption_key
    
    def _get_encryption_key(self):
        """Get or create a valid Fernet encryption key (self-heals corrupt/empty key files)."""
        key_file = ENCRYPTION_KEY_FILE
        if os.path.exists(key_file):
            try:
                with open(key_file, 'rb') as f:
                    raw = f.read().strip()
                Fernet(raw)
                return raw
            except Exception:
                pass
        key = Fernet.generate_key()
        with open(key_file, 'wb') as f:
            f.write(key)
        return key
    
    def is_developer(self):
        """Check if running in developer mode (disabled in production; requires explicit signed env token)."""
        dev_token = os.environ.get("DATLY_DEV_TOKEN", "")
        if not dev_token or not self.MASTER_SECRET:
            return False
        expected = hmac.new(
            self.MASTER_SECRET.encode("utf-8"),
            b"DATLY_DEV_MODE",
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(dev_token, expected)
    
    def is_licensed(self):
        """Check if software is licensed"""
        status, _ = self.get_license_status()
        return status == "valid"
    
    def get_license_status(self):
        """Get detailed license status"""
        # Developer bypass (only if cryptographically signed env var is set)
        if self.is_developer():
            return "valid", "Developer Mode"
            
        if not os.path.exists(LICENSE_FILE):
            return "missing", "Aucune licence trouvée."
        
        try:
            license_data = self.load_license()
            if not license_data:
                return "invalid", "Fichier de licence corrompu."
                
            # Check hardware fingerprint
            current_fingerprint = get_hardware_fingerprint()
            if license_data.get('hardware_id') != current_fingerprint:
                return "invalid", "Licence liée à un autre ordinateur."
            
            now = datetime.now()
            # Monotonic clock-rollback detection
            last_seen_str = license_data.get('last_seen')
            if last_seen_str:
                try:
                    last_seen = datetime.fromisoformat(last_seen_str)
                    if now < last_seen - timedelta(hours=1):
                        return "invalid", "Horloge système modifiée (retour arrière détecté)."
                except ValueError:
                    return "invalid", "Horodatage de licence invalide."
            
            # Check expiry
            if 'expires' in license_data:
                expiry = datetime.fromisoformat(license_data['expires'])
                if now > expiry:
                    if license_data.get('is_trial'):
                        return "expired", f"Période d'essai expirée le {expiry.strftime('%d/%m/%Y')}."
                    else:
                        return "expired", f"Licence expirée le {expiry.strftime('%d/%m/%Y')}."
            
            # Check if active
            if not license_data.get('is_active', True):
                return "inactive", "Licence désactivée par l'administrateur."

            # Update monotonic last_seen timestamp
            if not last_seen_str or now > datetime.fromisoformat(last_seen_str):
                license_data['last_seen'] = now.isoformat()
                try:
                    self.save_license(license_data)
                except OSError:
                    pass
            
            return "valid", "Licence valide."
            
        except Exception as e:
            print(f"License validation error: {e}")
            return "error", str(e)
    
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
        
        is_trial = license_key.startswith("TRIAL-") or license_key.startswith("DEMO-")
        
        # Check trial history if they try to activate a trial
        if is_trial:
            if os.path.exists(TRIAL_HISTORY_FILE):
                try:
                    with open(TRIAL_HISTORY_FILE, 'r') as f:
                        hist = json.loads(f.read())
                        if hist.get('hw') == hardware_id:
                            return False, "Un essai gratuit a déjà été activé sur cet ordinateur."
                except Exception:
                    # If corrupted, safe bet is to block
                    return False, "Erreur de vérification de l'historique d'essai."
                
        if is_trial:
            expiry_days = 15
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
        
        # Store trial marker independently
        if is_trial:
            try:
                with open(TRIAL_HISTORY_FILE, 'w') as f:
                    f.write(json.dumps({
                        'activated_at': datetime.now().isoformat(),
                        'client': client_name,
                        'hw': hardware_id
                    }))
                if os.name == 'nt': # Hide file on Windows
                    import ctypes
                    ctypes.windll.kernel32.SetFileAttributesW(TRIAL_HISTORY_FILE, 2)
            except Exception:
                pass

        return True, "Activation réussie"
    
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
    
    def validate_license_key(self, license_key, client_name=None):
        """
        Validate license key format and cryptographic signature.
        Format: PREFIX-XXXX-XXXX-XXXX-XXXX (16 uppercase hex chars).
        """
        import hmac, re
        if not license_key or not isinstance(license_key, str):
            return False
        
        parts = license_key.strip().upper().split('-')
        valid_prefixes = {"TRIAL", "DEMO", "MON", "YEAR", "PERP"}
        if len(parts) != 5 or parts[0] not in valid_prefixes:
            return False
        if not all(re.fullmatch(r"[0-9A-F]{4}", seg) for seg in parts[1:]):
            return False
        if client_name and self.MASTER_SECRET:
            expected = self.generate_license_key(client_name, prefix=parts[0])
            return hmac.compare_digest(license_key.strip().upper(), expected)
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
