from PIL import Image, ImageDraw, ImageFont
import os

def create_icon():
    # Create a 256x256 image with transparent background
    size = 256
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Draw a rounded rectangle as background
    draw.rounded_rectangle([10, 10, size-10, size-10], radius=40, fill='#2b8a3e')
    
    # Add text
    try:
        # Try to use Arial, fallback to default if not available
        font = ImageFont.truetype("arial.ttf", 80)
    except:
        font = ImageFont.load_default()
    
    # Draw the text in the center
    text = "NC"
    text_bbox = draw.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]
    
    position = ((size - text_width) // 2, (size - text_height) // 2)
    draw.text(position, text, fill='white', font=font)
    
    # Save the icon
    img.save('icon.ico', format='ICO', sizes=[(256, 256)])
    print("Icon created successfully!")

if __name__ == "__main__":
    create_icon()
