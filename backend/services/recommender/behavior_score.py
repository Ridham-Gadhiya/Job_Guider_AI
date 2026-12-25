from app.models.user_activity import UserActivity

_ACTION_WEIGHTS = {
    "click": 2,
    "save": 5,
    "apply": 10,
}


def build_behavior_score_map(user_id: int, db) -> dict[int, int]:
    """Fetch all activity scores for a user in a single query (eliminates N+1)."""
    rows = (
        db.query(UserActivity.job_id, UserActivity.action)
        .filter(UserActivity.user_id == user_id)
        .all()
    )
    scores: dict[int, int] = {}
    for job_id, action in rows:
        scores[job_id] = scores.get(job_id, 0) + _ACTION_WEIGHTS.get(action, 0)
    return scores


def get_behavior_score(user_id: int, job_id: int, db) -> int:
    rows = (
        db.query(UserActivity.action)
        .filter(UserActivity.user_id == user_id, UserActivity.job_id == job_id)
        .all()
    )
    return sum(_ACTION_WEIGHTS.get(action, 0) for (action,) in rows)
