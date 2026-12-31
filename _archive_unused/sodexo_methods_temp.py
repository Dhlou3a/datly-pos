    def open_sodexo_direct(self):
        """Open Sodexo dialog directly from main keypad"""
        print("DEBUG: open_sodexo_direct called")
        if not self.cart_items:
            messagebox.showwarning("Panier Vide", "Veuillez ajouter des produits avant de procéder au paiement.")
            return
        
        # Calculate total
        total = sum(item['total'] for item in self.cart_items)
        print(f"DEBUG: Total = {total}")
        
        try:
            # Open Sodexo dialog
            print("DEBUG: Creating SodexoDialog...")
            SodexoDialog(self.frame, total, callback=self.on_sodexo_direct_validated)
            print("DEBUG: SodexoDialog created")
        except Exception as e:
            print(f"ERROR in open_sodexo_direct: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Erreur", f"Erreur lors de l'ouverture du dialogue Sodexo: {str(e)}")
    
    def on_sodexo_direct_validated(self, sodexo_info):
        """Handle Sodexo payment from main keypad"""
        print(f"DEBUG: Sodexo validated: {sodexo_info}")
        if sodexo_info and isinstance(sodexo_info, dict):
            # Process the sale
            try:
                conn = sqlite3.connect(DB_NAME)
                cursor = conn.cursor()
                
                amount = sodexo_info.get('amount', 0)
                
                # Record payment
                cursor.execute("""
                    INSERT INTO caisse (date, description, amount, type)
                    VALUES (?, ?, ?, 'income')
                """, (
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    f"Vente (SODEXO - {sodexo_info.get('fournisseur')}) - {len(self.cart_items)} produits",
                    amount
                ))
                
                # Update stock
                for item in self.cart_items:
                    cursor.execute("""
                        UPDATE products 
                        SET stock = stock - ? 
                        WHERE barcode = ?
                    """, (item['quantity'], item['barcode']))
                
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Paiement Réussi", 
                                  f"Vente terminée!\nTotal: {amount:.3f} TND\nMéthode: Sodexo ({sodexo_info.get('fournisseur')})")
                
                # Clear cart
                self.clear_cart()
                
            except Exception as e:
                print(f"ERROR saving Sodexo payment: {e}")
                messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement: {str(e)}")
