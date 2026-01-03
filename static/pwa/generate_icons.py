from PIL import Image, ImageDraw, ImageFont
import os

def create_icon(size, text, bg_color, text_color, output_path):
    # Create a new image with the given size and background color
    img = Image.new('RGBA', (size, size), bg_color)
    d = ImageDraw.Draw(img)
    
    # Add text (scaled to fit)
    font_size = size // 4
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        font = ImageFont.load_default()
    
    # Draw the text in the center
    text_bbox = d.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]
    position = ((size - text_width) // 2, (size - text_height) // 2)
    d.text(position, text, fill=text_color, font=font)
    
    # Save the image
    img.save(output_path, 'PNG')

# Create icons directory if it doesn't exist
os.makedirs('icons', exist_ok=True)

# Generate icons
create_icon(192, '192x192', (13, 110, 253, 255), (255, 255, 255, 255), 'icons/icon-192x192.png')
create_icon(512, '512x512', (13, 110, 253, 255), (255, 255, 255, 255), 'icons/icon-512x512.png')
create_icon(512, 'MASK', (13, 110, 253, 255), (255, 255, 255, 255), 'icons/maskable-512x512.png')

print("Icons generated successfully in the 'icons' directory!")
