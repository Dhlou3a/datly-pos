
import os
import re

file_path = r"c:\Users\amin\Desktop\Datly_Supermarket\disbursement_view.py"

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix showwarning("Sélection", ...)
content = re.sub(r'messagebox\.showwarning\("Sélection", "Veuillez sélectionner un document"\)', 
                 r'messagebox.showwarning("Sélection", "Veuillez sélectionner un document", parent=self.window)', content)

content = re.sub(r'messagebox\.showwarning\("Sélection", "Veuillez sélectionner une catégorie"\)', 
                 r'messagebox.showwarning("Sélection", "Veuillez sélectionner une catégorie", parent=self.window)', content)

# Fix showwarning("Mode", ...)
content = re.sub(r'messagebox\.showwarning\("Mode", "Veuillez passer en mode Liste pour cette action"\)', 
                 r'messagebox.showwarning("Mode", "Veuillez passer en mode Liste pour cette action", parent=self.window)', content)

# Fix showwarning("Intégrité SQL", ...)
content = re.sub(r'messagebox\.showerror\("Intégrité SQL",', 
                 r'messagebox.showerror("Intégrité SQL",', content) # Already handled in previous step maybe? No, let's just do a generic one.

# Let's do a more robust replacement for any messagebox call that doesn't have parent=
# But we need to be careful not to break existing ones.

# Fix the specific ones found in grep
content = content.replace('messagebox.showinfo("Impression",', 'messagebox.showinfo("Impression", parent=self.window,')
content = content.replace('messagebox.showinfo("Téléchargement",', 'messagebox.showinfo("Téléchargement", parent=self.window,')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Done")
