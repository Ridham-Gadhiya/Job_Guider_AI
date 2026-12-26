from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.limiter import limiter
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.database import get_db
from app.models.candidate_profile import CandidateProfile
from app.models.job import Job
from app.models.user import User
from app.models.user_activity import UserActivity
from app.models.user_saved_job import UserSavedJob
from app.schemas.user_schema import (
    PasswordChange,
    UserLogin,
    UserOut,
    UserSignup,
    UserUpdate,
)
from app.services.job_guider.guider_service import build_job_guidance
from services.recommender.hybrid_matcher import compute_hybrid_match
from services.recommender.recommender import recommend_jobs

router = APIRouter()


def _user_profile_payload(user: User, db: Session) -> dict:
    applications = (
        db.query(func.count(UserActivity.id))
        .filter(UserActivity.user_id == user.id, UserActivity.action == "apply")
        .scalar()
        or 0
    )
    clicks = (
        db.query(func.count(UserActivity.id))
        .filter(UserActivity.user_id == user.id, UserActivity.action == "click")
        .scalar()
        or 0
    )
    saved_count = (
        db.query(func.count(UserSavedJob.id))
        .filter(UserSavedJob.user_id == user.id)
        .scalar()
        or 0
    )
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "skills": user.skills or "",
        "preferences": user.preferences,
        "applications": applications,
        "saved_count": saved_count,
        "clicks": clicks,
    }


@router.post("/signup", status_code=201)
@limiter.limit("5/minute")
def signup(request: Request, data: UserSignup, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise AppError(
            status_code=409,
            code="EMAIL_EXISTS",
            message="An account with this email already exists.",
        )

    new_user = User(
        name=data.name,
        email=data.email,
        password=hash_password(data.password),
        role="user",
        skills=data.skills.strip(),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token(user_id=new_user.id, role=new_user.role)
    return {
        "message": "Account created.",
        "access_token": token,
        "token_type": "bearer",
        "user_id": new_user.id,
        "user": UserOut.model_validate(new_user).model_dump(),
    }


@router.post("/login")
@limiter.limit("10/minute")
def login(request: Request, data: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == data.email).first()
    if not db_user or not verify_password(data.password, db_user.password):
        raise AppError(
            status_code=401,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password.",
        )

    token = create_access_token(user_id=db_user.id, role=db_user.role)
    return {
        "message": "Login successful.",
        "access_token": token,
        "token_type": "bearer",
        "user_id": db_user.id,
        "user": UserOut.model_validate(db_user).model_dump(),
    }


@router.get("/me")
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _user_profile_payload(current_user, db)


@router.put("/me")
def update_me(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if data.name is not None:
        current_user.name = data.name.strip()
    if data.skills is not None:
        current_user.skills = data.skills.strip()
    if data.preferences is not None:
        current_user.preferences = data.preferences.strip()

    db.commit()
    db.refresh(current_user)
    return {
        "message": "Profile updated.",
        **_user_profile_payload(current_user, db),
    }


@router.put("/me/password")
def change_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.password:
        raise AppError(
            status_code=400,
            code="PASSWORD_NOT_SET",
            message="This account uses passwordless Email OTP sign-in.",
        )
    if not verify_password(data.current_password, current_user.password):
        raise AppError(
            status_code=400,
            code="WRONG_PASSWORD",
            message="Current password is incorrect.",
        )
    if data.current_password == data.new_password:
        raise AppError(
            status_code=400,
            code="PASSWORD_UNCHANGED",
            message="New password must be different from your current password.",
        )

    current_user.password = hash_password(data.new_password)
    db.commit()
    return {"message": "Password updated successfully."}


@router.delete("/me")
def delete_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.delete(current_user)
    db.commit()
    return {"message": "Account deleted."}


@router.get("/me/activity")
def get_my_activity(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(UserActivity, Job.title, Job.company)
        .join(Job, Job.id == UserActivity.job_id)
        .filter(UserActivity.user_id == current_user.id)
        .order_by(UserActivity.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": activity.id,
            "job_id": activity.job_id,
            "job_title": title or "Untitled Role",
            "company": company or "Unknown Company",
            "action": activity.action,
            "created_at": activity.created_at.isoformat() if activity.created_at else None,
        }
        for activity, title, company in rows
    ]


@router.get("/me/saved")
def get_my_saved_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jobs = (
        db.query(Job)
        .join(UserSavedJob, UserSavedJob.job_id == Job.id)
        .filter(UserSavedJob.user_id == current_user.id)
        .order_by(UserSavedJob.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [job.to_dict() for job in jobs]


@router.get("/recommend")
def get_recommendations(
    limit: int = Query(default=20, ge=1, le=50),
    min_match: int | None = Query(default=None, ge=0, le=100),
    max_missing: int | None = Query(default=None, ge=0, le=20),
    experience_match: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_skills = current_user.skills or ""
    user_skills = [s.strip().lower() for s in raw_skills.split(",") if s.strip()]

    profile = (
        db.query(CandidateProfile)
        .filter(CandidateProfile.user_id == current_user.id)
        .first()
    )
    candidate_text = (profile.raw_text or "") if profile else ""
    candidate_level = profile.experience_level if profile else None
    candidate_years = profile.years_experience if profile else None

    jobs = (
        db.query(Job)
        .filter(Job.status == "completed", Job.is_duplicate.is_(False))
        .all()
    )

    scored: list[dict] = []
    for job in jobs:
        match = compute_hybrid_match(
            user_skills=user_skills,
            job=job,
            candidate_text=candidate_text,
            candidate_level=candidate_level,
            candidate_years=candidate_years,
        )
        if min_match is not None and match["match_pct"] < min_match:
            continue
        if max_missing is not None and match["missing_count"] > max_missing:
            continue
        if experience_match and match["experience_fit"] != "match":
            continue

        payload = job.to_dict()
        payload.update(match)
        scored.append(payload)

    scored.sort(key=lambda item: (item["match_pct"], item.get("score") or 0), reverse=True)
    return scored[:limit]


@router.get("/job-guider")
def job_guider(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_skills = current_user.skills or ""
    user_skills = [s.strip().lower() for s in raw_skills.split(",") if s.strip()]

    jobs = (
        db.query(Job)
        .filter(Job.status == "completed", Job.is_duplicate.is_(False))
        .all()
    )
    recommended_jobs = recommend_jobs(
        user_skills=user_skills,
        jobs=jobs,
        user_id=current_user.id,
        db=db,
        limit=50,
    )
    guidance = build_job_guidance(user=current_user, recommended_jobs=recommended_jobs)

    return {
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "skills": current_user.skills or "",
        },
        **guidance,
    }
