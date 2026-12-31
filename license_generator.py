# license_generator.py
import hashlib
from datetime import datetime
import json
import secrets
import random
import string

class LicenseGenerator:
    def __init__(self, secret_key=None):
        self.secret_key = secret_key or "SUPERETTE_SECRET_" + secrets.token_hex(8)
    
    def generate_license(self, client_name):
        """Generate a secure license key for a client"""
        # Create a unique token
        unique_token = secrets.token_hex(8)
        license_data = f"{client_name}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{unique_token}"
        license_hash = hashlib.sha256((license_data + self.secret_key).encode()).hexdigest()
        
        # Enhanced format: SUP-XXXX-XXXX-XXXX-XXXX (mixed letters and numbers)
        part1 = self._create_mixed_segment(license_hash[0:4])
        part2 = self._create_mixed_segment(license_hash[4:8])
        part3 = self._create_mixed_segment(license_hash[8:12])
        part4 = self._create_mixed_segment(license_hash[12:16])
        
        license_key = f"SUP-{part1}-{part2}-{part3}-{part4}"
        
        return {
            'client_name': client_name,
            'license_key': license_key,
            'generation_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'secret': self.secret_key  # Keep this secret!
        }
    
    def _create_mixed_segment(self, hash_part):
        """Create a segment with mixed letters and numbers"""
        # Convert to uppercase and ensure mix of letters and numbers
        segment = hash_part.upper()
        
        # If no letters, add one
        if not any(c.isalpha() for c in segment):
            pos = random.randint(0, 3)
            segment = segment[:pos] + random.choice(string.ascii_uppercase) + segment[pos+1:]
        
        # If no numbers, add one
        if not any(c.isdigit() for c in segment):
            pos = random.randint(0, 3)
            segment = segment[:pos] + random.choice(string.digits) + segment[pos+1:]
            
        return segment
    
    def generate_batch(self, clients):
        """Generate licenses for multiple clients"""
        licenses = []
        for client in clients:
            licenses.append(self.generate_license(client))
        return licenses
    
    def save_to_file(self, licenses, filename="licenses.json"):
        """Save licenses to a file"""
        with open(filename, 'w') as f:
            json.dump(licenses, f, indent=2)
        print(f"✅ Licenses saved to {filename}")

# Example usage
if __name__ == "__main__":
    generator = LicenseGenerator()
    
    # Generate license for a client
    client_name = input("Enter client name: ").strip()
    if not client_name:
        client_name = "Superette_Oumayma"
        
    license_info = generator.generate_license(client_name)
    
    print("=" * 50)
    print("GÉNÉRATEUR DE LICENCES")
    print("=" * 50)
    print(f"Client: {license_info['client_name']}")
    print(f"Clé: {license_info['license_key']}")
    print(f"Générée le: {license_info['generation_date']}")
    print("=" * 50)
    
    # Save to file
    save = input("Save to file? (y/n): ").lower().strip()
    if save == 'y':
        generator.save_to_file([license_info])