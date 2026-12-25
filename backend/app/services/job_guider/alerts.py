def generate_alerts(user, recommended_jobs, missing_skills):
    alerts = []

    total_jobs = len(recommended_jobs)

    # High job count alert
    if total_jobs >= 10:
        alerts.append({
            "type": "success",
            "icon": "🚀",
            "message": f"{total_jobs} strong job matches are available."
        })
    elif total_jobs > 0:
        alerts.append({
            "type": "info",
            "icon": "🎯",
            "message": f"{total_jobs} relevant opportunities are available today."
        })
    else:
        alerts.append({
            "type": "warning",
            "icon": "📭",
            "message": "No strong matches were found today."
        })

    # Skill gap alert
    if missing_skills:
        alerts.append({
            "type": "learning",
            "icon": "📘",
            "message": (
                f"Learning {missing_skills[0]} could unlock more opportunities."
            )
        })

    # Action alert
    if total_jobs >= 5:
        alerts.append({
            "type": "action",
            "icon": "🔥",
            "message": "Apply to your top 5 jobs today."
        })

    return alerts