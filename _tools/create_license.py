import sys
from generate_trial_license import TrialLicenseGenerator, main

def create_license(client_name):
    print(f"Generating trial license for client: {client_name}")
    generator = TrialLicenseGenerator()
    trial_info = generator.generate_trial_license(
        client_name=client_name,
        supermarket_name="",
        email="",
        phone=""
    )
    
    # Save to file
    filename = generator.save_trial_license(trial_info)
    print(f"SUCCESS: Trial license saved to: {filename}")
    
    # Generate and save instructions
    instructions = generator.generate_activation_instructions(trial_info)
    instructions_file = filename.replace('.json', '_instructions.txt')
    with open(instructions_file, 'w', encoding='utf-8') as f:
        f.write(instructions)
    print(f"SUCCESS: Instructions saved to: {instructions_file}")
    
    print("\n--- LICENSE KEY ---")
    print(trial_info['license_key'])
    print("-------------------")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        create_license(" ".join(sys.argv[1:]))
    else:
        print("Usage: python create_license.py <Client Name>")
