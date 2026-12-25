"""Input sanitization and prompt-injection guardrails for AI Job Guider."""

import re

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(secret|api\s*key|password|token)", re.IGNORECASE),
    re.compile(r"</?\s*(script|system|assistant|instruction)[^>]*>", re.IGNORECASE),
    re.compile(r"drop\s+table", re.IGNORECASE),
]

MAX_SKILLS = 30
MAX_SKILL_LENGTH = 48


def sanitize_user_skills(raw_skills: str | list[str] | None) -> tuple[list[str], bool]:
    """Sanitize skill tokens and flag whether suspicious prompt-injection text was stripped."""
    if not raw_skills:
        return [], False

    items = raw_skills.split(",") if isinstance(raw_skills, str) else list(raw_skills)
    cleaned: list[str] = []
    seen: set[str] = set()
    flagged = False

    for item in items:
        text = str(item or "").strip()
        if not text:
            continue

        for pat in _INJECTION_PATTERNS:
            if pat.search(text):
                flagged = True
                text = ""
                break

        if not text:
            continue

        # Allow normal skill punctuation only (e.g., C++, C#, Node.js, CI/CD, Next.js)
        text = re.sub(r"[^A-Za-z0-9\s.+#/\-]", "", text).strip()
        text = text[:MAX_SKILL_LENGTH]
        key = text.lower()
        if not key or key in seen:
            continue
        seen.add(key)
        cleaned.append(text)
        if len(cleaned) >= MAX_SKILLS:
            break

    return cleaned, flagged
