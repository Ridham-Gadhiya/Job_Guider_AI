import json

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import get_current_user
from app.db.database import get_db
from app.models.candidate_profile import CandidateProfile
from app.models.resume_audit import ResumeAudit
from app.models.user import User
from app.services.resume import MAX_RESUME_BYTES, audit_and_parse_resume, extract_resume_text

router = APIRouter()


def _serialize_audit(audit: ResumeAudit | None) -> dict | None:
    if not audit:
        return None
    return {
        "id": audit.id,
        "overall_score": audit.overall_score,
        "strengths": json.loads(audit.strengths_json or "[]"),
        "red_flags": json.loads(audit.red_flags_json or "[]"),
        "missing_skills": json.loads(audit.missing_skills_json or "[]"),
        "quick_fixes": json.loads(audit.quick_fixes_json or "[]"),
        "provider": audit.provider,
        "used_fallback": bool(audit.used_fallback),
        "prompt_version": audit.prompt_version,
        "created_at": audit.created_at.isoformat() if audit.created_at else None,
    }


def _serialize_profile(profile: CandidateProfile | None, audit: ResumeAudit | None) -> dict | None:
    if not profile:
        return None
    return {
        "id": profile.id,
        "headline": profile.headline,
        "filename": profile.filename,
        "mime_type": profile.mime_type,
        "years_experience": profile.years_experience,
        "experience_level": profile.experience_level,
        "target_roles": json.loads(profile.target_roles_json or "[]"),
        "skills": json.loads(profile.skills_json or "[]"),
        "experience_bullets": json.loads(profile.experience_bullets_json or "[]"),
        "links": json.loads(profile.links_json or "{}"),
        "latest_audit": _serialize_audit(audit),
        "updated_at": profile.updated_at.isoformat() if profile.updated_at else None,
    }


@router.post("/me/resume")
async def upload_and_audit_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = await file.read(MAX_RESUME_BYTES + 1)
    cleaned_text, canonical_mime = extract_resume_text(
        filename=file.filename or "",
        content_type=file.content_type,
        data=data,
    )

    parsed, audit_result = audit_and_parse_resume(cleaned_text)

    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if profile:
        profile.headline = parsed.headline
        profile.raw_text = cleaned_text
        profile.filename = (file.filename or "resume")[:255]
        profile.mime_type = canonical_mime
        profile.years_experience = parsed.years_experience
        profile.experience_level = parsed.experience_level
        profile.target_roles_json = json.dumps(parsed.target_roles)
        profile.skills_json = json.dumps(parsed.skills)
        profile.experience_bullets_json = json.dumps(parsed.experience_bullets)
        profile.links_json = json.dumps(parsed.links)
    else:
        profile = CandidateProfile(
            user_id=current_user.id,
            headline=parsed.headline,
            raw_text=cleaned_text,
            filename=(file.filename or "resume")[:255],
            mime_type=canonical_mime,
            years_experience=parsed.years_experience,
            experience_level=parsed.experience_level,
            target_roles_json=json.dumps(parsed.target_roles),
            skills_json=json.dumps(parsed.skills),
            experience_bullets_json=json.dumps(parsed.experience_bullets),
            links_json=json.dumps(parsed.links),
        )
        db.add(profile)
    db.flush()

    audit = ResumeAudit(
        user_id=current_user.id,
        profile_id=profile.id,
        overall_score=audit_result.overall_score,
        strengths_json=json.dumps(audit_result.strengths),
        red_flags_json=json.dumps(audit_result.red_flags),
        missing_skills_json=json.dumps(audit_result.missing_skills),
        quick_fixes_json=json.dumps(audit_result.quick_fixes),
        provider=audit_result.provider,
        used_fallback=audit_result.used_fallback,
        prompt_version=audit_result.prompt_version,
    )
    db.add(audit)

    # Merge parsed resume skills onto User.skills so existing recommendation endpoints work immediately
    existing_skills = [s.strip() for s in (current_user.skills or "").split(",") if s.strip()]
    seen = {s.lower() for s in existing_skills}
    for skill in parsed.skills:
        if skill.lower() not in seen:
            existing_skills.append(skill)
            seen.add(skill.lower())
    current_user.skills = ", ".join(existing_skills)

    db.commit()
    db.refresh(profile)
    db.refresh(audit)

    return {
        "message": "Resume parsed and audited successfully.",
        "profile": _serialize_profile(profile, audit),
        "audit": _serialize_audit(audit),
    }


@router.get("/me/profile")
def get_candidate_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not profile:
        return {"profile": None}
    audit = (
        db.query(ResumeAudit)
        .filter(ResumeAudit.profile_id == profile.id)
        .order_by(ResumeAudit.created_at.desc())
        .first()
    )
    return {"profile": _serialize_profile(profile, audit)}


@router.get("/me/resume/audit")
def get_latest_resume_audit(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    audit = (
        db.query(ResumeAudit)
        .filter(ResumeAudit.user_id == current_user.id)
        .order_by(ResumeAudit.created_at.desc())
        .first()
    )
    if not audit:
        raise AppError(
            status_code=404,
            code="AUDIT_NOT_FOUND",
            message="No resume audit found. Upload a PDF or DOCX resume first.",
        )
    return _serialize_audit(audit)
