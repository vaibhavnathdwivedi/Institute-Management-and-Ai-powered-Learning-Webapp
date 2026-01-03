from PIL import Image
import os

# Create favicon.ico from your logo
logo_path = os.path.join('..', '..', 'static', 'images', 'logos', 'THT Learnify Logo.png')
output_path = os.path.join('..', '..', 'static', 'favicon.ico')

if os.path.exists(logo_path):
    # Open the image
    img = Image.open(logo_path)
    
    # Resize to 32x32 (standard favicon size)
    img = img.resize((32, 32), Image.Resampling.LANCZOS)
    
    # Save as favicon.ico
    img.save(output_path, format='ICO')
    print(f"Favicon created at: {output_path}")
else:
    print(f"Logo not found at: {logo_path}")
    print("Creating a simple favicon as fallback...")
    # Create a simple blue favicon as fallback
    img = Image.new('RGBA', (32, 32), (13, 110, 253, 255))
    img.save(output_path, format='ICO')
    print(f"Fallback favicon created at: {output_path}")
