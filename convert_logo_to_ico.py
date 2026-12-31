"""
Convert PNG logo to ICO format for Windows application icon
"""
from PIL import Image
import os

# Load the PNG logo
logo_path = "datly_logo.png"
ico_path = "datly_logo.ico"

if os.path.exists(logo_path):
    # Open the image
    img = Image.open(logo_path)
    
    # Convert to RGBA if not already
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    
    # Create multiple sizes for the ICO file
    # Windows uses different sizes in different contexts
    sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    
    # Resize and save as ICO
    img.save(ico_path, format='ICO', sizes=sizes)
    
    print(f"SUCCESS: Created {ico_path}")
    print(f"   Sizes included: {sizes}")
else:
    print(f"ERROR: {logo_path} not found!")
