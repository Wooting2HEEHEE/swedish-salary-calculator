from PIL import Image, ImageDraw, ImageFont
import os

def create_icon():
    # Create a new image with a white background
    img = Image.new('RGBA', (256, 256), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    
    # Draw a blue circle
    d.ellipse([(10, 10), (246, 246)], fill='#1e88e5')
    
    # Add text
    try:
        # Try to use a nice font if available
        font = ImageFont.truetype("arial.ttf", 100)
    except IOError:
        # Fall back to default font
        font = ImageFont.load_default()
    
    # Calculate text position to center it
    text = "ON"
    text_bbox = d.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]
    x = (256 - text_width) / 2
    y = (256 - text_height) / 2 - 20  # Slightly up to account for descenders
    
    # Draw the text
    d.text((x, y), text, font=font, fill='white')
    
    # Save the icon
    img.save('icon.ico', format='ICO', sizes=[(256, 256)])

if __name__ == '__main__':
    create_icon()
    print("Icon created as 'icon.ico'")
