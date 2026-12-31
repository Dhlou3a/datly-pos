import print_fiscal
print("Import successful")
cart = [{'name': 'Test', 'quantity': 1, 'price': 10.0}]
res = print_fiscal.generate_escpos_ticket("TEST", cart, 10.0, "Espèces", client_info={'nom': 'Ali', 'adresse': 'Tunis', 'telephone': '123'})
print(res)
