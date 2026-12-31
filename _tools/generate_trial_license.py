"""
Trial License Generator - Simple Version
Generates 14-day trial licenses for potential clients
"""

import hashlib
import secrets
from datetime import datetime, timedelta
import json
import os

class TrialLicenseGenerator:
    def __init__(self):
        self.secret_key = "SUPERETTE_TRIAL_SECRET_2026"
    
    def generate_trial_license(self, client_name, supermarket_name="", email="", phone=""):
        """Generate a 14-day trial license for a client"""
        
        # Create a unique token
        unique_token = secrets.token_hex(8)
        license_data = f"{client_name}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{unique_token}"
        license_hash = hashlib.sha256((license_data + self.secret_key).encode()).hexdigest()
        
        # Format: TRIAL-XXXX-XXXX-XXXX-XXXX
        part1 = license_hash[0:4].upper()
        part2 = license_hash[4:8].upper()
        part3 = license_hash[8:12].upper()
        part4 = license_hash[12:16].upper()
        
        license_key = f"TRIAL-{part1}-{part2}-{part3}-{part4}"
        
        # Calculate expiry date (15 days from now)
        activation_date = datetime.now()
        expiry_date = activation_date + timedelta(days=15)
        
        trial_info = {
            'license_key': license_key,
            'client_name': client_name,
            'supermarket_name': supermarket_name,
            'email': email,
            'phone': phone,
            'is_trial': True,
            'trial_days': 15,
            'generation_date': activation_date.strftime('%Y-%m-%d %H:%M:%S'),
            'expiry_date': expiry_date.strftime('%Y-%m-%d %H:%M:%S'),
            'max_employees': 5,  # Trial allows up to 5 employees
            'features': [
                'Full POS functionality',
                'Inventory management',
                'Purchase orders',
                'Supplier management',
                'Sales reports',
                'Employee management (up to 5 users)'
            ],
            'restrictions': [
                'Limited to 15 days only',
                'Hardware-locked to one computer (cannot be transferred)',
                'Maximum 5 employees',
                'No cloud sync during trial'
            ]
        }
        
        return trial_info
    
    def save_trial_license(self, trial_info, filename=None):
        """Save trial license information to a JSON file"""
        if filename is None:
            # Create filename based on client name and date
            safe_name = trial_info['client_name'].replace(' ', '_').replace('/', '_')
            filename = f"trial_license_{safe_name}_{datetime.now().strftime('%Y%m%d')}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(trial_info, f, indent=2, ensure_ascii=False)
        
        return filename
    
    def generate_activation_instructions(self, trial_info):
        """Generate instructions for the client"""
        instructions = f"""
================================================================================
                         DATLY - TRIAL LICENSE                                
                       2-Day Free Trial Activation                            
================================================================================

CLIENT INFORMATION:
--------------------------------------------------------------------------------
  Client Name:      {trial_info['client_name']}
  Supermarket:      {trial_info['supermarket_name'] or 'N/A'}
  Email:            {trial_info['email'] or 'N/A'}
  Phone:            {trial_info['phone'] or 'N/A'}

TRIAL LICENSE KEY:
--------------------------------------------------------------------------------
  
  {trial_info['license_key']}
  
--------------------------------------------------------------------------------

TRIAL PERIOD:
--------------------------------------------------------------------------------
  Start Date:       {trial_info['generation_date']}
  Expiry Date:      {trial_info['expiry_date']}
  Duration:         15 days ONLY

ACTIVATION INSTRUCTIONS:
--------------------------------------------------------------------------------
  1. Install the Datly application on your computer
  2. Launch the application
  3. When prompted for activation, enter the license key above
  4. Enter your client name: {trial_info['client_name']}
  5. Click "Activate" to start your 14-day trial

TRIAL FEATURES:
--------------------------------------------------------------------------------
"""
        for feature in trial_info['features']:
            instructions += f"  * {feature}\n"
        
        instructions += f"""
TRIAL LIMITATIONS:
--------------------------------------------------------------------------------
"""
        for restriction in trial_info['restrictions']:
            instructions += f"  - {restriction}\n"
        
        instructions += f"""
SUPPORT:
--------------------------------------------------------------------------------
  If you have any questions or need assistance during your trial period,
  please contact us.

UPGRADE TO FULL LICENSE:
--------------------------------------------------------------------------------
  After your trial period, you can upgrade to a full license to continue
  using all features without interruption. Contact us for pricing and
  upgrade options.

================================================================================
                    Thank you for trying Datly!                               
================================================================================
"""
        return instructions


def main():
    """Interactive trial license generator"""
    print("=" * 80)
    print("                    DATLY - TRIAL LICENSE GENERATOR")
    print("=" * 80)
    print()
    
    # Get client information
    print("Enter client information:")
    print("-" * 80)
    client_name = input("Client Name (required): ").strip()
    if not client_name:
        print("ERROR: Client name is required!")
        return
    
    supermarket_name = input("Supermarket Name (optional): ").strip()
    email = input("Email (optional): ").strip()
    phone = input("Phone (optional): ").strip()
    
    print()
    print("Generating trial license...")
    print()
    
    # Generate trial license
    generator = TrialLicenseGenerator()
    trial_info = generator.generate_trial_license(
        client_name=client_name,
        supermarket_name=supermarket_name,
        email=email,
        phone=phone
    )
    
    # Save to file
    filename = generator.save_trial_license(trial_info)
    print(f"SUCCESS: Trial license saved to: {filename}")
    print()
    
    # Generate and save instructions
    instructions = generator.generate_activation_instructions(trial_info)
    instructions_file = filename.replace('.json', '_instructions.txt')
    with open(instructions_file, 'w', encoding='utf-8') as f:
        f.write(instructions)
    print(f"SUCCESS: Instructions saved to: {instructions_file}")
    print()
    
    # Display instructions
    print(instructions)
    
    # Ask if user wants to generate another
    print()
    another = input("Generate another trial license? (y/n): ").lower().strip()
    if another == 'y':
        print()
        main()


if __name__ == "__main__":
    main()
