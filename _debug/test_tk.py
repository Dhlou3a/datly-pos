import tkinter as tk
import sys

print("Tkinter start")
try:
    root = tk.Tk()
    root.title("Test")
    label = tk.Label(root, text="Hello World")
    label.pack()
    print("Tkinter window created")
    root.after(2000, root.destroy)
    root.mainloop()
    print("Tkinter success")
except Exception as e:
    print(f"Tkinter error: {e}")
    sys.exit(1)
