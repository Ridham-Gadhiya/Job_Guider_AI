import spacy

nlp = spacy.load("en_core_web_sm")

# Basic skill keywords (we will improve later)
SKILLS = [
    "python", "java", "sql", "machine learning",
    "data analysis", "django", "react", "aws"
]


def extract_skills(text: str) -> str:
    doc = nlp(text.lower())

    found_skills = set()

    for token in doc:
        if token.text in SKILLS:
            found_skills.add(token.text)

    return ", ".join(found_skills)