import re


def clean_text(text: str) -> str:
    if not text:
        return ""

    # remove extra spaces, line breaks
    text = re.sub(r'\s+', ' ', text)

    # remove unwanted symbols
    text = re.sub(r'[^\w\s.,₹-]', '', text)

    return text.strip()

SKILLS_DB = [
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "php", "ruby", "swift", "kotlin", "scala",
    # Frontend
    "react", "angular", "vue", "next.js", "nuxt", "svelte", "html", "css", "tailwind", "sass", "less", "redux", "jquery",
    # Backend
    "node", "node.js", "express", "django", "flask", "fastapi", "spring", "springboot", "laravel", "rails", "asp.net", "nest.js",
    # Mobile
    "flutter", "react native", "android", "ios",
    # AI/ML
    "machine learning", "ml", "deep learning", "ai", "nlp", "computer vision", "tensorflow", "pytorch", "keras", "scikit-learn", "pandas", "numpy", "matplotlib", "seaborn",
    # Databases
    "sql", "mysql", "postgresql", "postgres", "mongodb", "redis", "elasticsearch", "oracle", "mariadb", "cassandra", "dynamodb",
    # Cloud/DevOps
    "aws", "azure", "gcp", "docker", "kubernetes", "jenkins", "terraform", "ansible", "terraform", "ci/cd", "devops", "cloud",
    # Tools/Others
    "git", "github", "jira", "linux", "graphql", "rest api", "microservices", "testing", "agile", "scrum"
]


def extract_skills(text: str):
    text = text.lower()

    found_skills = set()

    for skill in SKILLS_DB:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text):
            found_skills.add(skill)

    return list(found_skills)


def generate_summary(text: str):
    if not text:
        return ""

    sentences = text.split(".")

    # take first 2–3 sentences
    summary = ". ".join(sentences[:3])

    return summary.strip()


def detect_category(text: str):
    text = text.lower()

    # Data Science & AI
    if any(k in text for k in ["data science", "machine learning", "artificial intelligence", " ai ", " ml ", "nlp", "data analyst", "deep learning"]):
        return "Data Science & AI"

    # Frontend Development
    if any(k in text for k in ["frontend", "front-end", "react ", "angular", "vue", "javascript developer", "css", "html"]):
        return "Frontend"

    # Backend / Software Engineering
    if any(k in text for k in ["backend", "back-end", "django", "node.js", "java ", "c++", "python developer", "fastapi", "spring boot", "fullstack", "full-stack"]):
        return "Software Engineering"

    # Cloud & DevOps
    if any(k in text for k in ["devops", "aws", "azure", "gcp", "kubernetes", "docker", "ci/cd", "cloud engineer"]):
        return "Cloud & DevOps"

    # Mobile Development
    if any(k in text for k in ["mobile developer", "ios ", "android", "flutter", "react native", "swift", "kotlin"]):
        return "Mobile Development"

    # Design
    if any(k in text for k in ["designer", "figma", "ui design", "user experience", "ui/ux"]):
        return "Design & UX"

    return "General IT"


def process_text(text: str):
    cleaned = clean_text(text)
    skills = extract_skills(cleaned)
    summary = generate_summary(cleaned)
    category = detect_category(cleaned)

    return {
        "clean_text": cleaned,
        "skills": skills,
        "summary": summary,
        "category": category
    }

