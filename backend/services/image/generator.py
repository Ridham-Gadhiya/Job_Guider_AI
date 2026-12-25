from pathlib import Path

from PIL import ImageDraw, ImageFont
from services.image.template import load_template

_IMAGES_DIR = Path(__file__).resolve().parents[2] / "app" / "static" / "images"

_CATEGORY_ACCENTS: dict[str, tuple[int, int, int]] = {
    "Software Engineering": (59, 130, 246),   # blue
    "Data Science & AI": (16, 185, 129),      # emerald
    "Frontend": (139, 92, 246),               # violet
    "Cloud & DevOps": (245, 158, 11),         # amber
    "Design & UX": (236, 72, 153),            # pink
    "Mobile Development": (6, 182, 212),      # cyan
}


def generate_image(
    job_id: int,
    title: str | None,
    company: str | None,
    category: str | None = None,
) -> str:
    accent = _CATEGORY_ACCENTS.get(category or "", (59, 130, 246))
    img = load_template(accent=accent)
    draw = ImageDraw.Draw(img)

    try:
        font_tag = ImageFont.truetype("arial.ttf", 18)
        font_title = ImageFont.truetype("arial.ttf", 36)
        font_company = ImageFont.truetype("arial.ttf", 24)
    except OSError:
        font_tag = ImageFont.load_default()
        font_title = ImageFont.load_default()
        font_company = ImageFont.load_default()

    safe_tag = (category or "ENGINEERING ROLE").upper()[:36]
    safe_title = (title or "Untitled Role")[:34]
    safe_company = (company or "Unknown Company")[:44]

    draw.text((48, 86), safe_tag, fill=accent, font=font_tag)
    draw.text((48, 132), safe_title, fill=(241, 245, 249), font=font_title)
    draw.text((48, 200), safe_company, fill=(148, 163, 184), font=font_company)
    draw.text((48, 330), "JOBAI  ·  VERIFIED LISTING", fill=(100, 116, 139), font=font_tag)

    _IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    image_filename = f"job_{job_id}.png"
    img.save(_IMAGES_DIR / image_filename)

    return f"/static/images/{image_filename}"
