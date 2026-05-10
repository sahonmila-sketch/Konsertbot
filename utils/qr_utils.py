import qrcode
from PIL import Image, ImageDraw, ImageFont
import io
from pyzbar.pyzbar import decode

def generate_ticket_qr(ticket_id: str, concert_name: str, row: int, seat: int, user_name: str, date_time: str) -> io.BytesIO:
    """
    Generates a premium 800x400 ticket image with a QR code and text information.
    """
    # Create dark cyberpunk-style background
    bg_color = (20, 24, 34)  # Dark blue-gray
    ticket_img = Image.new('RGB', (800, 400), color=bg_color)
    draw = ImageDraw.Draw(ticket_img)

    # Draw border
    border_color = (0, 255, 170)  # Neon mint/green
    draw.rectangle([10, 10, 790, 390], outline=border_color, width=4)
    # Inner border
    draw.rectangle([18, 18, 782, 382], outline=(50, 60, 80), width=1)

    # 1. Generate QR Code
    qr_data = f"TICKET_{ticket_id}"
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=1,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    # Custom colored QR
    qr_img = qr.make_image(fill_color="black", back_color="white").convert('RGB')
    qr_img = qr_img.resize((240, 240))

    # Add a white background box for QR to make it easy to scan
    draw.rectangle([45, 75, 295, 325], fill="white")
    ticket_img.paste(qr_img, (50, 80))

    # 2. Add text
    try:
        font_title = ImageFont.truetype("arialbd.ttf", 42)
        font_label = ImageFont.truetype("arial.ttf", 20)
        font_value = ImageFont.truetype("arialbd.ttf", 28)
        font_small = ImageFont.truetype("arial.ttf", 16)
    except Exception:
        font_title = ImageFont.load_default()
        font_label = ImageFont.load_default()
        font_value = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Draw Dashed Separator Line
    start_y = 30
    end_y = 370
    x_pos = 340
    for y in range(start_y, end_y, 20):
        draw.line([(x_pos, y), (x_pos, y+10)], fill=border_color, width=2)

    # Draw Title
    title = concert_name[:20].upper()
    draw.text((380, 40), "CHIPTA", font=font_title, fill=border_color)
    draw.text((380, 95), title, font=font_value, fill=(255, 255, 255))

    # ID also near top for visibility
    draw.text((650, 45), f"#{ticket_id}", font=font_small, fill=border_color)

    # Draw Details Grid
    draw.text((380, 160), "ISM:", font=font_label, fill=(150, 160, 180))
    draw.text((380, 185), user_name.upper()[:25], font=font_value, fill=(255, 255, 255))

    draw.text((380, 240), "QATOR:", font=font_label, fill=(150, 160, 180))
    draw.text((380, 265), str(row), font=font_value, fill=(0, 255, 170)) # Neon mint

    draw.text((500, 240), "JOY:", font=font_label, fill=(150, 160, 180))
    draw.text((500, 265), str(seat), font=font_value, fill=(0, 255, 170)) # Neon mint

    draw.text((380, 320), "VAQT:", font=font_label, fill=(150, 160, 180))
    draw.text((380, 345), date_time, font=font_label, fill=(255, 255, 255))

    # Add a small note at bottom
    draw.text((380, 375), "Haqiqiy bilet faqat QR skanerlanganda aniqlanadi.", font=font_small, fill=(100, 110, 130))

    # Save to BytesIO
    bio = io.BytesIO()
    bio.name = f"ticket_{ticket_id}.png"
    ticket_img.save(bio, "PNG")
    bio.seek(0)
    
    return bio

def decode_ticket_qr(image_bytes: bytes) -> str:
    """
    Decodes QR from image bytes. Returns qr_data if found, else empty string.
    """
    try:
        img = Image.open(io.BytesIO(image_bytes))
        decoded_objects = decode(img)
        if decoded_objects:
            # Assuming there's only one QR code
            return decoded_objects[0].data.decode('utf-8')
        return ""
    except Exception as e:
        print(f"Error decoding QR: {e}")
        return ""
