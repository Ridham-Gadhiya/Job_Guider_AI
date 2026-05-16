import os
from PIL import ImageDraw, ImageFont
from services.image.template import load_template


def generate_image(job_id, title, company):
    img = load_template()
    draw = ImageDraw.Draw(img)

    # Default font (we'll improve later)
    try:
        font_title = ImageFont.truetype("arial.ttf", 40)
        font_company = ImageFont.truetype("arial.ttf", 25)
    except:
        font_title = ImageFont.load_default()
        font_company = ImageFont.load_default()

    # Draw text
    draw.text((50, 100), title or "No Title", fill=(255, 255, 255), font=font_title)
    draw.text((50, 180), company or "Unknown Company", fill=(200, 200, 200), font=font_company)

    # Save image
    os.makedirs("app/static/images", exist_ok=True)
    image_filename = f"job_{job_id}.png"
    image_path = f"app/static/images/{image_filename}"
    img.save(image_path)
    print("Saving image at:", image_path)

    return f"https://job-guider-admin.onrender.com/static/images/{image_filename}"

