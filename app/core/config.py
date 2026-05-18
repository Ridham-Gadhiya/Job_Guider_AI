import os
from dotenv import load_dotenv

load_dotenv()

LOCAL_DATABASE_URL = "sqlite:///./app/job_ai.db"


def _truthy(value: str | None) -> bool:
    return (value or "").lower() in {"1", "true", "yes", "on"}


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
        print(
            "DATABASE_URL points to a Render private database hostname, "
            f"which is not reachable locally. Using {LOCAL_DATABASE_URL} instead."
        )
        return LOCAL_DATABASE_URL

    return database_url.replace("postgres://", "postgresql://", 1)


class Settings:
    RUNNING_ON_RENDER = _truthy(os.getenv("RENDER"))
    DATABASE_URL = resolve_database_url(os.getenv("DATABASE_URL"), RUNNING_ON_RENDER)
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_HOURS = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "24")
    )
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    AUTO_CREATE_TABLES = _truthy(os.getenv("AUTO_CREATE_TABLES")) or not RUNNING_ON_RENDER

    @property
    def is_production(self):
        return not self.DEBUG


settings = Settings()
