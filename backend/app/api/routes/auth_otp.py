"""Unified Passwordless Email OTP Authentication endpoints (`/auth/otp/*`)."""
from __future__ import annotations

import math
import re
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.limiter import limiter
from app.core.security import create_access_token, create_refresh_token
from app.db.database import get_db
from app.models.candidate_profile import CandidateProfile
from app.models.user import User
from app.schemas.user_schema import UserOut, _normalize_email
from app.services.email_service import send_otp_email
from app.services.otp_service import issue_otp, verify_and_consume_otp

router = APIRouter()
_OTP_RE = re.compile(r"^\d{6}$")


class OtpSendRequest(BaseModel):
    email: str
    purpose: Literal["login", "register"] = "login"

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        return _normalize_email(value)


class OtpVerifyRequest(BaseModel):
    email: str
    otp: str = Field(min_length=6, max_length=6)
    full_name: str | None = Field(default=None, max_length=120)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("otp")
    @classmethod
    def check_otp(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not _OTP_RE.match(cleaned):
            raise ValueError("Verification code must be exactly 6 digits.")
        return cleaned


def _derive_name_from_email(email: str) -> str:
    local = email.split("@", 1)[0]
    cleaned = re.sub(r"[._\-+]+", " ", local).strip()
    return (cleaned.title() or "Candidate")[:120]


@router.post("/otp/send")
@limiter.limit("5/minute")
async def send_otp(request: Request, data: OtpSendRequest):
    otp_code, ttl_seconds, cooldown_seconds = issue_otp(data.email, purpose=data.purpose)
    ttl_minutes = max(1, math.ceil(ttl_seconds / 60))
    delivery = await send_otp_email(
        to_email=data.email,
        otp_code=otp_code,
        purpose=data.purpose,
        ttl_minutes=ttl_minutes,
    )
    return {
        "message": f"Verification code sent to {data.email}.",
        "email": data.email,
        "expires_in": ttl_seconds,
        "cooldown_seconds": cooldown_seconds,
        "delivery": delivery,
    }


@router.post("/otp/verify")
@limiter.limit("10/minute")
def verify_otp(request: Request, data: OtpVerifyRequest, db: Session = Depends(get_db)):
    verify_and_consume_otp(data.email, data.otp)

    user = db.query(User).filter(User.email == data.email).first()
    is_new_user = False

    if not user:
        is_new_user = True
        display_name = (data.full_name or "").strip() or _derive_name_from_email(data.email)
        user = User(
            name=display_name,
            email=data.email,
            password=None,
            is_email_verified=True,
            role="user",
            skills="",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    elif not user.is_email_verified:
        user.is_email_verified = True
        db.commit()
        db.refresh(user)

    has_resume = (
        db.query(CandidateProfile.id)
        .filter(CandidateProfile.user_id == user.id)
        .first()
        is not None
    )

    access_token = create_access_token(user_id=user.id, role=user.role)
    refresh_token = create_refresh_token(user_id=user.id, role=user.role)

    return {
        "message": "Verification successful.",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "is_new_user": is_new_user,
        "has_resume": has_resume,
        "user_id": user.id,
        "user": UserOut.model_validate(user).model_dump(),
    }
