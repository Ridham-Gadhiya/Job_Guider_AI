import re


def clean_text(text: str) -> str:
    if not text:
        return ""

    # Remove HTML tags
    text = re.sub(r"<.*?>", "", text)

    # Remove extra spaces
    text = re.sub(r"\s+", " ", text)

    # Remove special characters (optional tuning later)
    text = re.sub(r"[^a-zA-Z0-9., ]", "", text)

    return text.strip()