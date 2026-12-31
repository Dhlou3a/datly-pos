
import tkinter as tk
from comprehensive_product_form import ComprehensiveProductForm

root = tk.Tk()
btn = tk.Button(root, text="Open Form", command=lambda: ComprehensiveProductForm(root))
btn.pack(padx=50, pady=50)
root.mainloop()
