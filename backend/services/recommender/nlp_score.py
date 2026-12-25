import re

def calculate_nlp_score(user_skills, job):
    if not job.description:
        return 0

    desc = job.description.lower()
    score = 0

    for skill in user_skills:
        # Use word boundaries to avoid matching sub-strings (e.g. "ai" matching "maintain")
        pattern = rf"\b{re.escape(skill.lower())}\b"
        if re.search(pattern, desc):
            score += 10 # Increased weight for description matches

    return score