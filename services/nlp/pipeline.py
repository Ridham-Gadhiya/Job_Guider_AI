from services.nlp.cleaner import clean_text
from services.nlp.extractor import extract_skills
from services.nlp.summarizer import summarize_text


def process_text(description: str):
    clean_desc = clean_text(description)
    skills = extract_skills(clean_desc)
    summary = summarize_text(clean_desc)

    return clean_desc, skills, summary