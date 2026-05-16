def summarize_text(text: str) -> str:
    if not text:
        return ""

    sentences = text.split(".")

    # Take first 2–3 sentences
    summary = ". ".join(sentences[:3])

    return summary.strip()