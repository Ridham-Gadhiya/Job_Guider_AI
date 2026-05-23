from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.schemas.user_schema import UserCreate, UserOut, UserSignup, UserLogin
from app.models.user import User
from app.models.job import Job
from app.services.user_service import create_user, get_user
from app.services.auth_service import hash_password, verify_password, create_token
from services.recommender.recommender import recommend_jobs
from app.db.database import get_db
from jose import jwt
from app.services.job_guider.skill_gap import get_skill_gap
from app.services.job_guider.summary_generator import generate_daily_summary
from app.services.job_guider.alerts import generate_alerts
from app.services.job_guider.guider_service import build_job_guidance
from fastapi import Request
from app.core.limiter import limiter
from utils.jwt_handler import create_access_token


from app.core.config import settings

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM


router = APIRouter()

@router.post("/", response_model=UserOut)
def create_user_api(data: UserCreate, db: Session = Depends(get_db)):
    return create_user(db, data)

@router.get("/recommend")
def get_recommendations(
    user_id: int,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        return []

    # Parse user skills — gracefully handle missing/empty
    raw_skills = user.skills or ""
    user_skills = [s.strip().lower() for s in raw_skills.split(",") if s.strip()]

    jobs = db.query(Job).filter(
        Job.status == "completed",
        or_(Job.is_duplicate.is_(False), Job.is_duplicate.is_(None))
    ).all()

    recommended = recommend_jobs(user_skills, jobs, user_id=user.id, db=db, limit=limit)

    # Serialize to dict so the response is consistent with the jobs/search endpoint
    return [job.to_dict() for job in recommended]

def get_current_user_id(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing token")

    try:
        token = authorization.replace("Bearer ", "")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload["user_id"]
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


@router.get("/me")
def get_me(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "skills": user.skills or ""
    }


@router.put("/me")
def update_me(
    data: dict,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.skills = data.get("skills", user.skills)

    db.commit()

    return {
        "message": "Profile updated",
        "skills": user.skills
    }

@router.get("/job-guider")
def job_guider(
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Parse user skills
    user_skills = []
    if user.skills:
        user_skills = [
            skill.strip().lower()
            for skill in user.skills.split(",")
            if skill.strip()
        ]

    # Get all completed, non-duplicate jobs
    jobs = db.query(Job).filter(
        Job.status == "completed",
        Job.is_duplicate.is_(False)
    ).all()

    # Generate personalized recommendations
    recommended_jobs = recommend_jobs(
        user_skills=user_skills,
        jobs=jobs,
        user_id=user.id,
        db=db
    )

    # Build AI guidance
    guidance = build_job_guidance(
        user=user,
        recommended_jobs=recommended_jobs[:50]
    )

    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "skills": user.skills or ""
        },
        **guidance
    }

@router.get("/{user_id}", response_model=UserOut)
def get_user_api(user_id: int, db: Session = Depends(get_db)):
    user = get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("/signup")
@limiter.limit("5/minute")
def signup(request: Request, user: UserSignup, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user.email).first()

    if existing:
        return {"error": "User already exists"}

    new_user = User(
        name=user.name,
        email=user.email,
        password=hash_password(user.password),
        skills=user.skills
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_token({"user_id": new_user.id})

    return {
        "message": "User created",
        "token": token,
        "user_id": new_user.id
    }

@router.post("/login")
@limiter.limit("10/minute")
def login(request: Request, user: UserLogin, db: Session = Depends(get_db)):

    db_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if not db_user:
        return {
            "error": "User not found"
        }

    if not verify_password(user.password, db_user.password):
        return {
            "error": "Invalid password"
        }

    # Create the same token structure as signup for consistency
    token = create_token({"user_id": db_user.id})
    
    # Also create the access_token in case any legacy client depends on it
    access_token = create_access_token(
        data={
            "sub": db_user.email
        }
    )

    return {
        "message": "Login successful",
        "token": token,
        "user_id": db_user.id,
        "access_token": access_token,
        "token_type": "bearer"
    }




