def generate_daily_summary(user, recommended_jobs, missing_skills):
    """
    Generate a natural-language daily guidance summary.
    """

    total_jobs = len(recommended_jobs)

    # Parse user skills
    user_skills = []
    if user.skills:
        user_skills = [
            skill.strip()
            for skill in user.skills.split(",")
            if skill.strip()
        ]

    top_user_skills = user_skills[:3]
    top_missing_skills = missing_skills[:3]

    # Match quality
    if total_jobs >= 20:
        intro = f"You are a strong match for {total_jobs} jobs."
    elif total_jobs >= 5:
        intro = f"You are a good match for {total_jobs} jobs."
    elif total_jobs > 0:
        intro = f"You have {total_jobs} relevant job opportunities."
    else:
        intro = "No strong matches were found today."

    # Strongest skills section
    if top_user_skills:
        strongest_skills = (
            "Your strongest skills: " +
            ", ".join(top_user_skills) + "."
        )
    else:
        strongest_skills = (
            "Add your skills to receive better recommendations."
        )

    # Missing skills section
    if top_missing_skills:
        missing_section = (
            "Skills you should learn next: " +
            ", ".join(top_missing_skills) + "."
        )
        recommended_action = (
            f"Apply to the top 5 jobs today and improve your "
            f"{top_missing_skills[0]} skills."
        )
    else:
        missing_section = (
            "Your profile is well aligned with current opportunities."
        )
        recommended_action = (
            "Apply to the top matching jobs today."
        )

    return {
        "headline": intro,
        "strongest_skills": top_user_skills,
        "missing_skills": top_missing_skills,
        "action": recommended_action,
        "full_summary": (
            f"{intro}\n\n"
            f"{strongest_skills}\n\n"
            f"{missing_section}\n\n"
            f"Recommended action: {recommended_action}"
        )
    }