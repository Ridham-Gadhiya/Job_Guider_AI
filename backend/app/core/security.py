from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from fastapi import Depends, Header
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.db.database import get_db


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str | None) -> bool:
    if not plain or not hashed:
        return False
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_refresh_token(
    *,
    user_id: int,
    role: str = "user",
    expires_days: int | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    days = expires_days if expires_days is not None else settings.REFRESH_TOKEN_EXPIRE_DAYS
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "user_id": user_id,
        "role": role,
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": now + timedelta(days=days),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(
    *,
    user_id: int,
    role: str = "user",
    expires_hours: int | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    hours = expires_hours if expires_hours is not None else settings.ACCESS_TOKEN_EXPIRE_HOURS
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "user_id": user_id,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": now + timedelta(hours=hours),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise AppError(
            status_code=401,
            code="INVALID_TOKEN",
            message="Invalid or expired authentication token.",
        ) from exc

    if payload.get("type") == "refresh":
        raise AppError(
            status_code=401,
            code="INVALID_TOKEN",
            message="Refresh token cannot be used as an access token.",
        )
    user_id = payload.get("user_id")
    if not isinstance(user_id, int):
        sub = payload.get("sub")
        if sub is None or not str(sub).isdigit():
            raise AppError(
                status_code=401,
                code="INVALID_TOKEN",
                message="Invalid authentication token payload.",
            )
        payload["user_id"] = int(sub)
    return payload


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise AppError(
            status_code=401,
            code="MISSING_TOKEN",
            message="Authentication required.",
        )
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise AppError(
            status_code=401,
            code="INVALID_AUTH_HEADER",
            message="Authorization header must use Bearer <token>.",
        )
    return parts[1].strip()


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    from app.models.user import User

    token = _extract_bearer_token(authorization)
    payload = decode_access_token(token)
    user = db.query(User).filter(User.id == payload["user_id"]).first()
    if not user:
        raise AppError(
            status_code=401,
            code="USER_NOT_FOUND",
            message="Account no longer exists.",
        )
    return user


def require_admin(current_user=Depends(get_current_user)):
    if getattr(current_user, "role", "user") != "admin":
        raise AppError(
            status_code=403,
            code="FORBIDDEN",
            message="Admin privileges are required for this action.",
        )
    return current_user
