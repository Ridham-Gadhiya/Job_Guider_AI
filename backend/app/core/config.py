import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from backend/ or repo root if present
_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent
for _env_path in (_BACKEND_DIR / ".env", _ROOT_DIR / ".env"):
    if _env_path.exists():
        load_dotenv(_env_path, override=False)

LOCAL_DATABASE_URL = "sqlite:///./app/job_ai.db"
_WEAK_SECRETS = {"", "dev-secret", "SECRET123", "secret", "changeme", "replace-with-a-strong-random-secret-at-least-32-chars"}


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def _uses_render_private_host(database_url: str | None) -> bool:
    return bool(
        database_url
        and "@dpg-" in database_url
        and ".oregon-postgres.render.com" not in database_url
    )


def resolve_database_url(database_url: str | None, running_on_render: bool) -> str:
    if not database_url:
        return LOCAL_DATABASE_URL

    if _uses_render_private_host(database_url) and not running_on_render:
        return LOCAL_DATABASE_URL

    return database_url.replace("postgres://", "postgresql://", 1)


def _parse_origins(raw: str | None) -> list[str]:
    defaults = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ]
    if not raw:
        return defaults
    parsed = [item.strip() for item in raw.split(",") if item.strip()]
    return parsed or defaults


class Settings:
    def __init__(self) -> None:
        self.RUNNING_ON_RENDER: bool = _truthy(os.getenv("RENDER"))
        self.DEBUG: bool = _truthy(os.getenv("DEBUG", "true"))
        self.DATABASE_URL: str = resolve_database_url(
            os.getenv("DATABASE_URL"), self.RUNNING_ON_RENDER
        )
        self.ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_HOURS: int = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "24")
        )
        self.AUTO_CREATE_TABLES: bool = _truthy(os.getenv("AUTO_CREATE_TABLES", "false"))
        self.ALLOWED_ORIGINS: list[str] = _parse_origins(os.getenv("ALLOWED_ORIGINS"))

        raw_secret = os.getenv("SECRET_KEY", "").strip()
        if not self.DEBUG and (raw_secret in _WEAK_SECRETS or len(raw_secret) < 32):
            raise RuntimeError(
                "SECRET_KEY must be set to a strong random value (>=32 chars) when DEBUG=false."
            )
        self.SECRET_KEY: str = raw_secret or "dev-only-insecure-secret-key-change-in-production"

        # Scraper
        self.ENABLE_BROWSER_SCRAPER: str = os.getenv("ENABLE_BROWSER_SCRAPER", "false")

        # Live public job API auto-sync (Remotive, Arbeitnow, RemoteOK, Jobicy, Himalayas, Greenhouse)
        self.AUTO_FETCH_LIVE_JOBS: bool = _truthy(os.getenv("AUTO_FETCH_LIVE_JOBS", "true"))
        self.LIVE_SYNC_INTERVAL_MINUTES: int = int(os.getenv("LIVE_SYNC_INTERVAL_MINUTES", "60"))
        self.LIVE_SYNC_MAX_PER_SOURCE: int = int(os.getenv("LIVE_SYNC_MAX_PER_SOURCE", "25"))
        raw_gh = os.getenv("GREENHOUSE_BOARDS", "").strip()
        self.GREENHOUSE_BOARDS: list[str] = [b.strip() for b in raw_gh.split(",") if b.strip()]

        # Applied AI Provider (auto = Gemini -> OpenAI-compatible -> Deterministic circuit breaker)
        self.AI_PROVIDER: str = os.getenv("AI_PROVIDER", "auto").strip().lower()
        self.GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
        self.GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
        self.AI_API_KEY: str = os.getenv("AI_API_KEY", "").strip()
        self.AI_MODEL: str = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
        self.AI_API_BASE: str = os.getenv("AI_API_BASE", "https://api.openai.com/v1").strip().rstrip("/")
        self.AI_TIMEOUT_SECONDS: float = float(os.getenv("AI_TIMEOUT_SECONDS", "12"))

        # Email OTP Authentication & Optional Redis Store
        self.REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
        self.EMAIL_PROVIDER: str = os.getenv("EMAIL_PROVIDER", "console").strip().lower()
        self.SMTP_HOST: str = os.getenv("SMTP_HOST", "").strip()
        self.SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
        self.SMTP_USERNAME: str = os.getenv("SMTP_USERNAME", "").strip()
        self.SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "").strip()
        self.SMTP_FROM_EMAIL: str = os.getenv("SMTP_FROM_EMAIL", "no-reply@jobai.local").strip()
        self.SMTP_FROM_NAME: str = os.getenv("SMTP_FROM_NAME", "JobAI").strip()
        self.SMTP_USE_TLS: bool = _truthy(os.getenv("SMTP_USE_TLS", "true"))
        self.REDIS_URL: str = os.getenv("REDIS_URL", "").strip()
        self.OTP_TTL_SECONDS: int = int(os.getenv("OTP_TTL_SECONDS", "300"))
        self.OTP_COOLDOWN_SECONDS: int = int(os.getenv("OTP_COOLDOWN_SECONDS", "60"))
        self.OTP_MAX_ATTEMPTS: int = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))

    @property
    def is_production(self) -> bool:
        return not self.DEBUG


settings = Settings()
