from PIL import Image, ImageDraw


def load_template(accent: tuple[int, int, int] = (59, 130, 246)) -> Image.Image:
    """Create a sleek dark editorial banner template (800x400)."""
    width, height = 800, 400
    img = Image.new("RGB", (width, height), color=(15, 19, 26))
    draw = ImageDraw.Draw(img)

    # Subtle top accent bar
    draw.rectangle([(0, 0), (width, 6)], fill=accent)

    # Subtle geometric grid accent on the right
    for x in range(520, width, 40):
        draw.line([(x, 0), (x, height)], fill=(26, 33, 44), width=1)
    for y in range(0, height, 40):
        draw.line([(520, y), (width, y)], fill=(26, 33, 44), width=1)

    # Border frame
    draw.rectangle([(0, 0), (width - 1, height - 1)], outline=(36, 43, 53), width=2)
    return img
