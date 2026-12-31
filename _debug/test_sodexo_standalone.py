import tkinter as tk
from tkinter import ttk, messagebox
import sys
sys.path.insert(0, 'C:/Users/amin/Desktop/Datly')

# Import the SodexoDialog from caisse
from caisse import SodexoDialog

def test_sodexo():
    root = tk.Tk()
    root.title("Test Sodexo Dialog")
    root.geometry("300x200")
    
    def open_dialog():
        def on_complete(info):
            messagebox.showinfo("Success", f"Sodexo payment completed!\nAmount: {info.get('amount', 0):.3f} TND\nProvider: {info.get('fournisseur')}")
        
        SodexoDialog(root, 179.0, callback=on_complete)
    
    btn = tk.Button(root, text="Open Sodexo Dialog", command=open_dialog, 
                   font=("Arial", 14), bg="#3498db", fg="white", padx=20, pady=10)
    btn.pack(expand=True)
    
    tk.Label(root, text="Click the button to test the Sodexo dialog", 
            font=("Arial", 10)).pack(pady=10)
    
    root.mainloop()

if __name__ == "__main__":
    test_sodexo()
