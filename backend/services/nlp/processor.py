import re


def clean_text(text: str | None) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s.,+#/₹-]", "", text)
    return text.strip()


SKILLS_DB = [
    # Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "php", "ruby",
    "swift", "kotlin", "scala",
    # Frontend
    "react", "angular", "vue", "next.js", "nuxt", "svelte", "html", "css", "tailwind", "sass",
    "less", "redux", "jquery",
    # Backend
    "node", "node.js", "express", "django", "flask", "fastapi", "spring", "springboot",
    "laravel", "rails", "asp.net", "nest.js",
    # Mobile
    "flutter", "react native", "android", "ios",
    # AI/ML
    "machine learning", "ml", "deep learning", "ai", "nlp", "computer vision", "tensorflow",
    "pytorch", "keras", "scikit-learn", "pandas", "numpy", "matplotlib", "seaborn", "llm", "rag",
    # Databases
    "sql", "mysql", "postgresql", "postgres", "mongodb", "redis", "elasticsearch", "oracle",
    "mariadb", "cassandra", "dynamodb",
    # Cloud/DevOps
    "aws", "azure", "gcp", "docker", "kubernetes", "jenkins", "terraform", "ansible", "ci/cd",
    "devops", "cloud",
    # Design & Tools
    "figma", "prototyping", "wireframing", "git", "github", "jira", "linux", "graphql",
    "rest api", "microservices", "testing", "agile", "scrum",
]


def _skill_pattern(skill: str) -> str:
    escaped = re.escape(skill)
    # Word boundaries break on trailing symbols like c++, c#, ci/cd
    if skill[-1].isalnum():
        return rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])"
    return rf"(?<![A-Za-z0-9]){escaped}(?!\w)"


def extract_skills(text: str | None) -> list[str]:
    if not text:
        return []
    lowered = text.lower()
    found: list[str] = []
    seen: set[str] = set()
    for skill in SKILLS_DB:
        if skill in seen:
            continue
        if re.search(_skill_pattern(skill), lowered):
            seen.add(skill)
            found.append(skill)
    return found


def generate_summary(text: str | None, max_sentences: int = 3) -> str:
    if not text:
        return ""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    return " ".join(sentences[:max_sentences]).strip()


def detect_category(text: str | None) -> str:
    if not text:
        return "General IT"
    lowered = f" {text.lower()} "

    # Explicit role-title cues beat incidental stack keywords (fixes L-001)
    rules: list[tuple[str, list[str], list[str]]] = [
        (
            "Data Science & AI",
            ["data scientist", "data science", "machine learning engineer", "applied ai", "ml engineer", "data analyst"],
            ["machine learning", "artificial intelligence", " ai ", " ml ", "nlp", "deep learning", "pytorch", "tensorflow"],
        ),
        (
            "Design & UX",
            ["product designer", "ui/ux", "ux designer", "ui designer"],
            ["designer", "figma", "ui design", "user experience", "prototyping"],
        ),
        (
            "Cloud & DevOps",
            ["devops engineer", "cloud engineer", "site reliability", "platform engineer", "sre "],
            ["devops", "terraform", "kubernetes", "ci/cd", "ansible"],
        ),
        (
            "Mobile Development",
            ["mobile developer", "android developer", "ios developer", "flutter developer"],
            ["ios ", "android", "flutter", "react native", "swift", "kotlin"],
        ),
        (
            "Frontend",
            ["frontend engineer", "front-end engineer", "frontend developer", "ui engineer"],
            ["frontend", "front-end", "react", "angular", "vue", "javascript developer", "next.js", "tailwind"],
        ),
        (
            "Software Engineering",
            ["backend engineer", "back-end engineer", "fullstack engineer", "full-stack engineer", "software engineer", "python developer", "java developer"],
            ["backend", "back-end", "django", "node.js", "fastapi", "spring boot", "springboot", "fullstack", "full-stack"],
        ),
    ]

    best_category = "General IT"
    best_score = 0
    for category, title_cues, stack_cues in rules:
        score = sum(3 for cue in title_cues if cue in lowered) + sum(
            1 for cue in stack_cues if cue in lowered
        )
        if score > best_score:
            best_score = score
            best_category = category

    return best_category


def detect_job_type(text: str | None) -> str | None:
    if not text:
        return None
    lowered = text.lower()
    if any(k in lowered for k in ("internship", "intern ", "internships")):
        return "Internship"
    if any(k in lowered for k in ("part-time", "part time")):
        return "Part-time"
    if "contract" in lowered:
        return "Contract"
    if "freelance" in lowered:
        return "Freelance"
    if any(k in lowered for k in ("full-time", "full time")):
        return "Full-time"
    return None


def detect_is_remote(text: str | None) -> bool:
    if not text:
        return False
    lowered = text.lower()
    return any(k in lowered for k in ("remote", "work from home", "wfh", "remote-first"))


def process_text(text: str | None) -> dict:
    cleaned = clean_text(text)
    skills = extract_skills(cleaned)
    summary = generate_summary(cleaned)
    category = detect_category(cleaned)
    job_type = detect_job_type(cleaned)
    is_remote = detect_is_remote(cleaned)

    return {
        "clean_text": cleaned,
        "skills": skills,
        "summary": summary,
        "category": category,
        "job_type": job_type,
        "is_remote": is_remote,
    }
