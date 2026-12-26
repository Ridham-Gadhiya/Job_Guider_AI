"""Async Email Service for OTP verification codes (SMTP + Console fallback).

Supports Gmail App Passwords, Brevo, Resend SMTP, or any standard STARTTLS SMTP
server without requiring extra binary dependencies (`smtplib` in asyncio executor).
When EMAIL_PROVIDER=console (or SMTP credentials are missing in dev), cleanly prints
the formatted OTP box to the backend terminal so local testing never stalls.
"""
from __future__ import annotations

import asyncio
import html
import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.core.logger import logger


def _render_otp_email(otp_code: str, purpose: str, ttl_minutes: int) -> tuple[str, str, str]:
    action_label = "create your JobAI account" if purpose == "register" else "sign in to JobAI"
    subject = f"{otp_code} is your JobAI verification code"
    text_body = (
        f"Your JobAI verification code is: {otp_code}\n\n"
        f"Use this 6-digit code to {action_label}.\n"
        f"This code expires in {ttl_minutes} minutes and can only be used once.\n\n"
        "If you did not request this code, you can safely ignore this email."
    )
    safe_code = html.escape(otp_code)
    safe_action = html.escape(action_label)
    html_body = f"""\
<!doctype html>
<html>
  <body style="margin:0;padding:24px;background:#070708;font-family:Inter,Arial,sans-serif;color:#f4f4f5;">
    <div style="max-width:460px;margin:0 auto;background:#0e0e11;border:1px solid rgba(255,255,255,0.08);border-radius:14px;padding:28px;">
      <div style="font-size:14px;font-weight:700;letter-spacing:-0.02em;color:#f4f4f5;margin-bottom:18px;">JobAI</div>
      <h1 style="font-size:20px;margin:0 0 8px;color:#f4f4f5;">Your verification code</h1>
      <p style="font-size:14px;line-height:1.5;color:#a1a1aa;margin:0 0 20px;">
        Enter the code below to {safe_action}. It expires in <strong style="color:#f4f4f5;">{ttl_minutes} minutes</strong>.
      </p>
      <div style="background:#16161a;border:1px solid rgba(255,255,255,0.12);border-radius:10px;padding:16px;text-align:center;margin-bottom:20px;">
        <span style="font-family:ui-monospace,Menlo,Consolas,monospace;font-size:30px;font-weight:700;letter-spacing:8px;color:#34d399;">{safe_code}</span>
      </div>
      <p style="font-size:12px;line-height:1.5;color:#71717a;margin:0;">
        For your security, never share this single-use code. If you didn&apos;t request it, ignore this email.
      </p>
    </div>
  </body>
</html>"""
    return subject, text_body, html_body


def _send_smtp_sync(
    *,
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str,
) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
        server.ehlo()
        if settings.SMTP_USE_TLS:
            server.starttls()
            server.ehlo()
        if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(msg)


def _should_use_smtp() -> bool:
    return (
        settings.EMAIL_PROVIDER == "smtp"
        and bool(settings.SMTP_HOST)
        and bool(settings.SMTP_USERNAME)
        and bool(settings.SMTP_PASSWORD)
    )


async def send_otp_email(
    *,
    to_email: str,
    otp_code: str,
    purpose: str = "login",
    ttl_minutes: int = 5,
) -> str:
    """Dispatch OTP email via SMTP or log formatted console box in dev.

    Returns:
        "smtp" or "console"
    """
    subject, text_body, html_body = _render_otp_email(otp_code, purpose, ttl_minutes)

    if _should_use_smtp():
        await asyncio.to_thread(
            _send_smtp_sync,
            to_email=to_email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )
        logger.info("OTP email dispatched via SMTP to %s (purpose=%s)", to_email, purpose)
        return "smtp"

    # Dev/Console fallback (never leaks in SMTP mode)
    border = "=" * 48
    logger.info(
        "\n%s\n  JobAI Email OTP (CONSOLE MODE)\n  To:      %s\n  Purpose: %s\n  Code:    %s\n  Expires: %d minutes\n%s",
        border,
        to_email,
        purpose,
        otp_code,
        ttl_minutes,
        border,
    )
    print(
        f"\n{border}\n"
        f"  JobAI Email OTP (CONSOLE MODE)\n"
        f"  To:      {to_email}\n"
        f"  Purpose: {purpose}\n"
        f"  Code:    {otp_code}\n"
        f"  Expires: {ttl_minutes} minutes\n"
        f"{border}\n",
        flush=True,
    )
    return "console"
