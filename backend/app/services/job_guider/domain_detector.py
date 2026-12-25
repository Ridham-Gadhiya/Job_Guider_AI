def normalize_skills(skills):
    """
    Accepts either a comma-separated string or a list.
    Returns a set of normalized skill names.
    """
    if isinstance(skills, str):
        skills = skills.split(",")

    return {
        skill.strip().lower()
        for skill in skills
        if skill and skill.strip()
    }


DOMAIN_KEYWORDS = {
    "java_backend": {
        "java",
        "spring",
        "spring boot",
        "hibernate",
        "maven",
        "jpa",
    },
    "python_backend": {
        "python",
        "django",
        "flask",
        "fastapi",
    },
    "data_science": {
        "pandas",
        "numpy",
        "scikit-learn",
        "machine learning",
        "deep learning",
        "tensorflow",
        "pytorch",
        "data science",
    },
    "frontend": {
        "html",
        "css",
        "javascript",
        "typescript",
        "react",
        "next.js",
        "vue",
        "angular",
    },
    "devops": {
        "docker",
        "kubernetes",
        "jenkins",
        "terraform",
        "ansible",
        "aws",
        "azure",
        "gcp",
    },
    "mobile": {
        "flutter",
        "dart",
        "react native",
        "android",
        "kotlin",
        "swift",
        "ios",
    },
    "ui_ux": {
        "figma",
        "adobe xd",
        "sketch",
        "wireframing",
        "prototyping",
    },
    "digital_marketing": {
        "seo",
        "sem",
        "google ads",
        "meta ads",
        "content marketing",
        "analytics",
    },
    "product_management": {
        "product management",
        "roadmapping",
        "user stories",
        "agile",
        "scrum",
    },
    "qa_testing": {
        "selenium",
        "cypress",
        "playwright",
        "manual testing",
        "qa",
        "testing",
    },
}


def detect_user_domain(user_skills):
    """
    Determine the user's strongest domain based on skill overlap.
    Returns:
        - domain name (e.g. 'java_backend')
        - overlap score
    """
    skill_set = normalize_skills(user_skills)

    best_domain = "general"
    best_score = 0

    for domain, keywords in DOMAIN_KEYWORDS.items():
        score = len(skill_set.intersection(keywords))

        if score > best_score:
            best_domain = domain
            best_score = score

    return best_domain, best_score