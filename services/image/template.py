from PIL import Image, ImageDraw, ImageFont


def load_template():
    # Create simple background (we'll upgrade later)
    img = Image.new("RGB", (800, 400), color=(30, 30, 30))
    return img