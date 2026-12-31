"""
Demo script to showcase the new professional dialogs
"""
import tkinter as tk
import pro_dialog as messagebox

def show_demos():
    root = tk.Tk()
    root.withdraw()  # Hide main window
    
    print("=" * 60)
    print("PROFESSIONAL DIALOG SYSTEM DEMO")
    print("=" * 60)
    
    # Success dialog
    print("\n1. Showing SUCCESS dialog...")
    messagebox.showsuccess("Succès", 
                          "Opération réussie!\n\nLe paiement a été enregistré correctement.")
    
    # Info dialog
    print("2. Showing INFO dialog...")
    messagebox.showinfo("Information", 
                       "Ceci est un message d'information.\n\nVoici quelques détails importants.")
    
    # Warning dialog
    print("3. Showing WARNING dialog...")
    messagebox.showwarning("Attention", 
                          "Veuillez vérifier les informations avant de continuer.")
    
    # Error dialog
    print("4. Showing ERROR dialog...")
    messagebox.showerror("Erreur", 
                        "Une erreur s'est produite lors de l'opération.")
    
    # Question dialog
    print("5. Showing QUESTION dialog...")
    result = messagebox.askyesno("Confirmation", 
                                "Voulez-vous vraiment continuer?")
    print(f"   User selected: {'Yes' if result else 'No'}")
    
    print("\n" + "=" * 60)
    print("DEMO COMPLETED!")
    print("All dialogs are now professional and colorful!")
    print("=" * 60)
    
    root.destroy()

if __name__ == "__main__":
    show_demos()
