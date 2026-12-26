"""Secure OTP storage & verification service (Redis + thread-safe in-memory fallback).

Security invariants:
  - Cryptographically secure 6-digit numeric codes (`secrets.randbelow`).
  - Plain-text OTPs are NEVER stored — salted HMAC-SHA256 using SECRET_KEY.
  - Constant-time digest comparison (`hmac.compare_digest`).
  - Strict 5-minute TTL (300 s), 60-second resend cooldown, max 5 attempts per OTP.
  - Single-use deletion immediately upon successful verification or lockout.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import secrets
import threading
import time
from typing import Any

from app.core.config import settings
from app.core.errors import AppError
from app.core.logger import logger


class _InMemoryTTLStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[str, tuple[str, float]] = {}

    def _purge_expired(self, key: str, now: float) -> None:
        entry = self._data.get(key)
        if entry and entry[1] <= now:
            del self._data[key]

    def get(self, key: str) -> str | None:
        now = time.monotonic()
        with self._lock:
            self._purge_expired(key, now)
            entry = self._data.get(key)
            return entry[0] if entry else None

    def setex(self, key: str, ttl_seconds: int, value: str) -> None:
        expire_at = time.monotonic() + max(1, ttl_seconds)
        with self._lock:
            self._data[key] = (value, expire_at)

    def ttl(self, key: str) -> int:
        now = time.monotonic()
        with self._lock:
            self._purge_expired(key, now)
            entry = self._data.get(key)
            if not entry:
                return -2
            return max(0, int(math.ceil(entry[1] - now)))

    def delete(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()


_MEMORY_STORE = _InMemoryTTLStore()
_REDIS_CLIENT: Any = None
_REDIS_INIT_DONE = False
_REDIS_LOCK = threading.Lock()


def _get_store():
    global _REDIS_CLIENT, _REDIS_INIT_DONE
    if not settings.REDIS_URL:
        return _MEMORY_STORE

    with _REDIS_LOCK:
        if not _REDIS_INIT_DONE:
            _REDIS_INIT_DONE = True
            try:
                import redis

                client = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_timeout=2)
                client.ping()
                _REDIS_CLIENT = client
                logger.info("OTPService connected to Redis.")
            except Exception as exc:
                logger.warning("Redis unavailable (%s); falling back to in-memory OTP TTL store.", exc)
                _REDIS_CLIENT = None
        if _REDIS_CLIENT is not None:
            return _REDIS_CLIENT
    return _MEMORY_STORE


def reset_otp_store() -> None:
    """Clear in-memory OTP store (for tests)."""
    _MEMORY_STORE.clear()


def _otp_key(email: str) -> str:
    return f"otp:auth:{email}"


def _cooldown_key(email: str) -> str:
    return f"otp:cooldown:{email}"


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(email: str, otp_code: str) -> str:
    payload = f"{email.strip().lower()}:{otp_code.strip()}".encode("utf-8")
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def issue_otp(email: str, purpose: str = "login") -> tuple[str, int, int]:
    """Generate and persist a hashed OTP if resend cooldown allows.

    Returns:
        (plain_otp_for_email_dispatch, ttl_seconds, cooldown_seconds)
    """
    norm_email = email.strip().lower()
    store = _get_store()
    cd_key = _cooldown_key(norm_email)

    remaining = store.ttl(cd_key)
    if remaining and remaining > 0:
        raise AppError(
            status_code=429,
            code="OTP_COOLDOWN",
            message=f"Please wait {remaining} seconds before requesting a new code.",
            headers={"Retry-After": str(remaining)},
        )

    otp_code = generate_otp_code()
    record = {
        "hash": hash_otp(norm_email, otp_code),
        "attempts": 0,
        "purpose": purpose,
    }
    ttl_seconds = settings.OTP_TTL_SECONDS
    cooldown_seconds = settings.OTP_COOLDOWN_SECONDS
    store.setex(_otp_key(norm_email), ttl_seconds, json.dumps(record))
    store.setex(cd_key, cooldown_seconds, "1")
    return otp_code, ttl_seconds, cooldown_seconds


def verify_and_consume_otp(email: str, otp_code: str) -> dict[str, Any]:
    """Verify submitted OTP against stored HMAC hash; enforces max attempts & single-use."""
    norm_email = email.strip().lower()
    store = _get_store()
    key = _otp_key(norm_email)

    raw = store.get(key)
    if not raw:
        raise AppError(
            status_code=400,
            code="OTP_EXPIRED",
            message="Verification code expired or not found. Request a new code.",
        )

    record = json.loads(raw)
    attempts = int(record.get("attempts", 0))
    max_attempts = settings.OTP_MAX_ATTEMPTS

    if attempts >= max_attempts:
        store.delete(key)
        raise AppError(
            status_code=429,
            code="OTP_LOCKED",
            message="Too many invalid attempts. Request a new verification code.",
        )

    candidate_hash = hash_otp(norm_email, otp_code)
    stored_hash = str(record.get("hash", ""))
    if hmac.compare_digest(candidate_hash, stored_hash):
        store.delete(key)
        store.delete(_cooldown_key(norm_email))
        return record

    # Wrong code: increment counter while preserving remaining TTL
    new_attempts = attempts + 1
    if new_attempts >= max_attempts:
        store.delete(key)
        raise AppError(
            status_code=429,
            code="OTP_LOCKED",
            message="Too many invalid attempts. This code is locked — request a new one.",
        )

    record["attempts"] = new_attempts
    remaining_ttl = store.ttl(key)
    store.setex(key, max(1, remaining_ttl if remaining_ttl and remaining_ttl > 0 else settings.OTP_TTL_SECONDS), json.dumps(record))
    left = max_attempts - new_attempts
    raise AppError(
        status_code=400,
        code="OTP_INVALID",
        message=f"Invalid verification code. {left} attempt{'s' if left != 1 else ''} remaining.",
    )
