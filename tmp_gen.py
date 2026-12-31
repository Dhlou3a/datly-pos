from license_generator import LicenseGenerator
gen = LicenseGenerator()
info = gen.generate_license('Hbib')
output = []
output.append('='*50)
output.append('DATLY POS - ACTIVATION PRÊTE')
output.append('='*50)
output.append(f'CLIENT: {info["client_name"]}')
output.append(f'NUMÉRO DE LICENCE: {info["license_key"]}')
output.append(f'DATE DE GÉNÉRATION: {info["generation_date"]}')
output.append('='*50)

with open('license_hbib.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(output))

print("License generated and saved to license_hbib.txt")
