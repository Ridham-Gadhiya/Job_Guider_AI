from app.models.user_activity import UserActivity

id="behaviorscore1"
def get_behavior_score(user_id, job_id, db):

    actions = db.query(UserActivity).filter(
        UserActivity.user_id == user_id,
        UserActivity.job_id == job_id
    ).all()

    score = 0

    for action in actions:
        if action.action == "click":
            score += 2
        elif action.action == "save":
            score += 5
        elif action.action == "apply":
            score += 10

    return score